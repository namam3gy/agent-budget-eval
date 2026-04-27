"""Tests for the hybrid agent (Task D2).

`HybridAgent` makes exactly 1 LLM call (to produce a search query at step 0)
and then runs the same `RuleBasedAgent` policy from step 1 onwards. The
LLM is asked for the query body only — `agent` strips any wrapping like
`search[...]` and feeds the raw string into the env as `search[<llm_query>]`.
"""
from __future__ import annotations

from types import SimpleNamespace
from typing import Callable

import pytest
import requests

from agent_budget_eval.agents.hybrid import HybridAgent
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


class RecordingDummyClient:
    """Duck-types `openai.OpenAI`. Logs every call so tests can assert that
    exactly N LLM calls were made and inspect the prompt content."""

    def __init__(self, action_fn: Callable[[list[dict]], str]) -> None:
        self.action_fn = action_fn
        self.recorded_messages: list[list[dict]] = []
        self.chat = SimpleNamespace(
            completions=SimpleNamespace(create=self._create)
        )

    def _create(self, *, model: str, messages: list[dict], **_kwargs):
        self.recorded_messages.append(messages)
        text = self.action_fn(messages)
        return SimpleNamespace(
            choices=[SimpleNamespace(message=SimpleNamespace(content=text))],
            usage=SimpleNamespace(prompt_tokens=42, completion_tokens=7),
        )


# -- constructor contract --------------------------------------------------


def test_hybrid_agent_no_commit_on_exhaust_kwarg():
    env = object.__new__(WebShopEnv)
    client = RecordingDummyClient(action_fn=lambda _msgs: "shoes")
    with pytest.raises(TypeError):
        HybridAgent(env=env, client=client, env_step_budget=3, commit_on_exhaust=True)


# -- pure: query extraction from LLM response ------------------------------


def test_hybrid_agent_extracts_plain_query():
    """If the LLM returns just the query body, use it verbatim."""
    agent = HybridAgent.__new__(HybridAgent)
    assert agent._extract_query("red running shoes") == "red running shoes"


def test_hybrid_agent_strips_search_wrapping():
    """If the LLM wraps the query in `search[...]` despite instructions,
    extract the body."""
    agent = HybridAgent.__new__(HybridAgent)
    assert agent._extract_query("search[red running shoes]") == "red running shoes"
    assert agent._extract_query("Search[shoes]") == "shoes"


def test_hybrid_agent_falls_back_to_rule_query_on_empty_response():
    """If the LLM returns nothing useful, fall back to the rule extractor."""
    agent = HybridAgent.__new__(HybridAgent)
    obs_text = "WebShop [SEP] Instruction: [SEP] find me red shoes [SEP] Search"
    q = agent._extract_query("", goal_text_for_fallback=obs_text)
    assert q != ""  # the rule extractor returned something


# -- env-step budget enforcement (integration) -----------------------------


@bridge_required
def test_hybrid_agent_makes_exactly_one_llm_call():
    """Step 1 calls the LLM once for the query; steps 2+ are rule-based."""
    env = WebShopEnv()
    try:
        client = RecordingDummyClient(action_fn=lambda _msgs: "shoes")
        agent = HybridAgent(env=env, client=client, env_step_budget=5)
        ep = agent.run_episode(session="0")
        assert len(client.recorded_messages) == 1, (
            f"expected exactly 1 LLM call (query gen at step 0), "
            f"got {len(client.recorded_messages)}"
        )
        # First step accumulates the LLM tokens; later steps must not.
        assert ep.steps[0].prompt_tokens == 42
        assert ep.steps[0].completion_tokens == 7
        for s in ep.steps[1:]:
            assert s.prompt_tokens == 0, f"step {s.step} leaked prompt tokens"
            assert s.completion_tokens == 0, (
                f"step {s.step} leaked completion tokens"
            )
        # Total tokens accounting matches step 0 only.
        assert ep.total_prompt_tokens == 42
        assert ep.total_completion_tokens == 7
    finally:
        env.close()


@bridge_required
def test_hybrid_agent_uses_llm_query_in_search():
    """The first env action must be `search[<llm_response>]`."""
    env = WebShopEnv()
    try:
        client = RecordingDummyClient(action_fn=lambda _msgs: "red shoes size 9")
        agent = HybridAgent(env=env, client=client, env_step_budget=2)
        ep = agent.run_episode(session="0")
        assert ep.steps[0].action == "search[red shoes size 9]"
    finally:
        env.close()


def test_hybrid_agent_terminates_at_budget_one():
    """With budget=1 we burn the slot on the LLM-query search step and end.

    Stubbed env so this is bridge-state-independent — the live bridge sometimes
    returns done=True spuriously on a single search call when state is
    polluted from preceding tests.
    """
    home_obs = Observation(
        text="WebShop [SEP] Instruction: [SEP] find me shoes [SEP] Search",
        image_urls=[],
        available_actions={"has_search_bar": True, "clickables": ["search"]},
    )

    class StubInfo:
        reward = 0.0
        done = False
        info: dict = {}

    class StubEnv:
        def reset(self, session=None, instruction_text=None):
            return home_obs

        def step(self, action):
            return home_obs, StubInfo()

        def close(self):
            pass

    env = StubEnv()
    client = RecordingDummyClient(action_fn=lambda _msgs: "shoes")
    agent = HybridAgent(env=env, client=client, env_step_budget=1)
    ep = agent.run_episode(session="0")
    assert ep.n_steps == 1
    assert ep.terminated_by == "budget_exhausted"
    assert ep.steps[0].action == "search[shoes]"


@bridge_required
def test_hybrid_agent_step_record_schema_matches_vanilla():
    env = WebShopEnv()
    try:
        client = RecordingDummyClient(action_fn=lambda _msgs: "shoes")
        agent = HybridAgent(env=env, client=client, env_step_budget=3)
        ep = agent.run_episode(session="0")
        # Step 0 (LLM-driven): raw_completion is the LLM's reply.
        assert ep.steps[0].raw_completion == "shoes"
        assert ep.steps[0].parse_failed is False
        # Step 1+ (rule-driven): no LLM, raw_completion empty.
        for s in ep.steps[1:]:
            assert s.raw_completion == ""
            assert s.parse_failed is False
    finally:
        env.close()
