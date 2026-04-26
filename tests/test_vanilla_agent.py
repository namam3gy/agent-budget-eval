"""Pure tests for the vanilla agent's helpers.

Live-vllm tests live in their own file (not yet written) and require both
the bridge and the vllm server to be running.

Budget-enforcement tests use a `DummyClient` (duck-types `openai.OpenAI`)
combined with the real `WebShopEnv` so we exercise the actual `run_episode`
loop end-to-end against the bridge — not a mocked agent.
"""
from __future__ import annotations

from types import SimpleNamespace
from typing import Callable, Optional

import pytest
import requests

from agent_budget_eval.agents.vanilla import (
    SYSTEM_PROMPT,
    VanillaAgent,
    _build_messages,
    _format_user_text,
    _parse_action,
    _safe_fallback,
)
from agent_budget_eval.env import Observation, WebShopEnv
from agent_budget_eval.env_client import DEFAULT_BASE_URL


def _bridge_reachable() -> bool:
    try:
        requests.get(f"{DEFAULT_BASE_URL}/info", timeout=2).raise_for_status()
        return True
    except Exception:
        return False


bridge_required = pytest.mark.skipif(
    not _bridge_reachable(),
    reason=f"WebShop bridge not running at {DEFAULT_BASE_URL}",
)


class DummyClient:
    """Minimal duck-type of `openai.OpenAI`.

    Exposes a `chat.completions.create(...)` call that returns an object with
    `.choices[0].message.content` and `.usage.{prompt_tokens, completion_tokens}`,
    matching what `VanillaAgent._generate_action_at_step` reads. The action
    string is supplied per call by `action_fn(messages)` so tests can drive
    different behaviours per turn.
    """

    def __init__(self, action_fn: Callable[[list[dict]], str]) -> None:
        self.action_fn = action_fn
        self.calls: list[list[dict]] = []
        self.chat = SimpleNamespace(
            completions=SimpleNamespace(create=self._create)
        )

    def _create(self, *, model: str, messages: list[dict], **_kwargs):
        self.calls.append(messages)
        text = self.action_fn(messages)
        return SimpleNamespace(
            choices=[SimpleNamespace(message=SimpleNamespace(content=text))],
            usage=SimpleNamespace(prompt_tokens=1, completion_tokens=1),
        )


# -- _parse_action ----------------------------------------------------------


def test_parse_action_search():
    assert _parse_action("search[shoes]") == "search[shoes]"


def test_parse_action_click():
    assert _parse_action("click[b094rbns2k]") == "click[b094rbns2k]"


def test_parse_action_handles_extra_text():
    # Model sometimes leaks rationale despite the prompt — still recover the action.
    assert _parse_action("Sure, I will search[shoes].") == "search[shoes]"
    assert _parse_action("My choice: click[buy now]") == "click[buy now]"


def test_parse_action_case_insensitive_lowercases_verb():
    assert _parse_action("Click[b094rbns2k]") == "click[b094rbns2k]"
    assert _parse_action("SEARCH[shoes]") == "search[shoes]"


def test_parse_action_tolerates_whitespace():
    assert _parse_action("click[ buy now ]") == "click[buy now]"


def test_parse_action_returns_none_on_garbage():
    assert _parse_action("I'm not sure what to do") is None
    assert _parse_action("") is None


# -- _safe_fallback ---------------------------------------------------------


def test_safe_fallback_prefers_back_to_search():
    obs = Observation(
        text="...",
        image_urls=[],
        available_actions={
            "has_search_bar": False,
            "clickables": ["back to search", "< prev", "buy now"],
        },
    )
    assert _safe_fallback(obs) == "click[back to search]"


def test_safe_fallback_searches_when_search_bar_present():
    obs = Observation(
        text="...",
        image_urls=[],
        available_actions={"has_search_bar": True, "clickables": ["search"]},
    )
    assert _safe_fallback(obs).startswith("search[")


def test_safe_fallback_clicks_first_when_no_back():
    obs = Observation(
        text="...",
        image_urls=[],
        available_actions={
            "has_search_bar": False,
            "clickables": ["b09xxxxxxx", "next >"],
        },
    )
    assert _safe_fallback(obs) == "click[b09xxxxxxx]"


# -- prompt assembly --------------------------------------------------------


def test_format_user_text_lists_clickables_and_search_flag():
    obs = Observation(
        text="WebShop [SEP] Instruction: [SEP] find me X [SEP] Search",
        image_urls=[],
        available_actions={"has_search_bar": True, "clickables": ["search"]},
    )
    text = _format_user_text(obs)
    assert "PAGE TEXT:" in text
    assert "find me X" in text
    assert "CLICKABLES: search" in text
    assert "HAS_SEARCH_BAR: yes" in text


def test_build_messages_emits_one_image_block_per_url():
    obs = Observation(
        text="results [SEP] B06Y3VLDFB [SEP] thing",
        image_urls=["http://img/a.jpg", "http://img/b.jpg"],
        available_actions={"has_search_bar": False, "clickables": ["b06y3vldfb"]},
    )
    msgs = _build_messages(obs)
    assert len(msgs) == 2
    assert msgs[0]["role"] == "system"
    assert msgs[0]["content"] == SYSTEM_PROMPT
    assert msgs[1]["role"] == "user"
    image_blocks = [c for c in msgs[1]["content"] if c["type"] == "image_url"]
    assert len(image_blocks) == 2
    assert image_blocks[0]["image_url"]["url"] == "http://img/a.jpg"


def test_build_messages_text_only_when_no_images():
    obs = Observation(
        text="WebShop [SEP] Instruction: [SEP] x [SEP] Search",
        image_urls=[],
        available_actions={"has_search_bar": True, "clickables": ["search"]},
    )
    msgs = _build_messages(obs)
    image_blocks = [c for c in msgs[1]["content"] if c["type"] == "image_url"]
    assert image_blocks == []


# -- env-step budget enforcement -------------------------------------------


def test_vanilla_agent_no_commit_on_exhaust_kwarg():
    """`commit_on_exhaust` is not a valid constructor kwarg any more."""
    env = object.__new__(WebShopEnv)  # bypass __init__; constructor must reject before any env use
    client = DummyClient(action_fn=lambda _msgs: "search[x]")
    with pytest.raises(TypeError):
        VanillaAgent(
            env=env,
            client=client,
            env_step_budget=3,
            commit_on_exhaust=True,
        )


def test_vanilla_agent_run_episode_no_commit_on_exhaust_kwarg():
    """`commit_on_exhaust` must also be rejected at the run_episode boundary —
    the old API used to expose it there, not on the constructor."""
    env = object.__new__(WebShopEnv)
    client = DummyClient(action_fn=lambda _msgs: "search[x]")
    agent = VanillaAgent(env=env, client=client, env_step_budget=3)
    with pytest.raises(TypeError):
        agent.run_episode(commit_on_exhaust=True)


@bridge_required
def test_vanilla_agent_terminates_at_env_step_budget():
    """Budget exhausted with no buy_now → terminated_by="budget_exhausted",
    final_reward=0.0, env_step_count == budget."""
    env = WebShopEnv()
    try:
        # Always emit the same junk-search action so we never reach buy_now.
        client = DummyClient(action_fn=lambda _msgs: "search[never_match_xyz]")
        agent = VanillaAgent(env=env, client=client, env_step_budget=3)
        ep = agent.run_episode(session="0")
        assert ep.env_step_count == 3
        assert ep.n_steps == 3  # legacy alias still works
        assert ep.final_reward == 0.0
        assert ep.terminated_by == "budget_exhausted"
        assert ep.done is False
    finally:
        env.close()


@bridge_required
def test_vanilla_agent_invalid_action_consumes_budget():
    """Every invalid action consumes one env step. After all 5 are spent,
    the episode terminates with budget_exhausted and invalid_action_count
    reflects every step that came back with info.invalid=True."""
    env = WebShopEnv()
    try:
        # `click[FAKE_ASIN]` is invalid on the home page (no such clickable),
        # so the env returns the same observation each time and the LLM keeps
        # emitting the same action. Every step is invalid.
        client = DummyClient(action_fn=lambda _msgs: "click[FAKE_ASIN]")
        agent = VanillaAgent(env=env, client=client, env_step_budget=5)
        ep = agent.run_episode(session="0")
        assert ep.env_step_count == 5
        # All 5 steps must be invalid: the action parses cleanly so the agent
        # never falls back, and the env rejects it on every step because no
        # FAKE_ASIN clickable exists. Tight equality catches any silent slip
        # (e.g. fallback path being taken on parse failures).
        assert ep.invalid_action_count == 5, (
            f"expected exactly 5 invalid steps, got {ep.invalid_action_count}"
        )
        assert ep.terminated_by == "budget_exhausted"
    finally:
        env.close()


@bridge_required
def test_vanilla_agent_no_oracle_import_left():
    """Defensive: importing the agent must not pull in the deleted oracle
    module (would raise ModuleNotFoundError at construction time)."""
    env = object.__new__(WebShopEnv)
    client = DummyClient(action_fn=lambda _msgs: "search[x]")
    # Simply constructing the agent must not import oracle.
    VanillaAgent(env=env, client=client, env_step_budget=3)
