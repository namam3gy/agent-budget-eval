"""Tests for the hybrid + option-aware agent (Task D3).

`HybridOptionAwareAgent` makes 1 LLM call (search query) at step 0, then
delegates each subsequent step to an `OptionAwareCommitter`. The committer
handles search-results → first-ASIN, product-page → goal-option-clicks →
buy_now. So the only LLM call is at step 0; steps 1+ have 0 tokens.
"""
from __future__ import annotations

from types import SimpleNamespace
from typing import Callable

import pytest
import requests

from agent_budget_eval.agents.hybrid_option_aware import HybridOptionAwareAgent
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


def test_hybrid_option_aware_no_commit_on_exhaust_kwarg():
    env = object.__new__(WebShopEnv)
    client = RecordingDummyClient(action_fn=lambda _msgs: "shoes")
    with pytest.raises(TypeError):
        HybridOptionAwareAgent(
            env=env, client=client, env_step_budget=3, commit_on_exhaust=True
        )


# -- env-step budget enforcement (integration) -----------------------------


@bridge_required
def test_hybrid_option_aware_makes_exactly_one_llm_call():
    """Only step 0 calls the LLM (for query). Every subsequent step is rule."""
    env = WebShopEnv()
    try:
        client = RecordingDummyClient(action_fn=lambda _msgs: "shoes")
        agent = HybridOptionAwareAgent(env=env, client=client, env_step_budget=10)
        ep = agent.run_episode(session="0")
        assert len(client.recorded_messages) == 1
        assert ep.steps[0].prompt_tokens == 42
        assert ep.steps[0].completion_tokens == 7
        for s in ep.steps[1:]:
            assert s.prompt_tokens == 0
            assert s.completion_tokens == 0
        assert ep.total_prompt_tokens == 42
        assert ep.total_completion_tokens == 7
    finally:
        env.close()


@bridge_required
def test_hybrid_option_aware_uses_llm_query_at_step_0():
    env = WebShopEnv()
    try:
        client = RecordingDummyClient(action_fn=lambda _msgs: "men t-shirt")
        agent = HybridOptionAwareAgent(env=env, client=client, env_step_budget=2)
        ep = agent.run_episode(session="0")
        assert ep.steps[0].action == "search[men t-shirt]"
    finally:
        env.close()


def test_hybrid_option_aware_uses_committer_for_step_1_plus():
    """Pure test of the agent's step-1+ delegation. Build a stub env that
    serves a product-page observation and verify the agent (after step 0)
    emits an option click matching the goal text, then buy_now. No bridge."""

    # Stage: home page → product page (with size options) → product page (after click).
    home_obs = Observation(
        text="WebShop [SEP] Instruction: [SEP] find me a t-shirt with size: large [SEP] Search",
        image_urls=[],
        available_actions={"has_search_bar": True, "clickables": ["search"]},
    )
    product_obs = Observation(
        text="Instruction: [SEP] find me a t-shirt with size: large [SEP] Buy Now",
        image_urls=[],
        available_actions={
            "has_search_bar": False,
            "clickables": ["back to search", "buy now", "small", "large"],
        },
    )

    class StubInfo:
        def __init__(self, reward=0.0, done=False, info=None):
            self.reward = reward
            self.done = done
            self.info = info or {}

    class StubEnv:
        def __init__(self):
            self.actions: list[str] = []

        def reset(self, session=None, instruction_text=None):
            return home_obs

        def step(self, action: str):
            self.actions.append(action)
            return product_obs, StubInfo(reward=0.0, done=False)

        def close(self):
            pass

    env = StubEnv()
    client = RecordingDummyClient(action_fn=lambda _msgs: "t-shirt")
    agent = HybridOptionAwareAgent(env=env, client=client, env_step_budget=4)
    ep = agent.run_episode(session="0")

    # Step 0: LLM search query.
    assert env.actions[0] == "search[t-shirt]"
    # Step 1+: committer takes over. Since we always serve `product_obs`,
    # the committer should click the matching size option, then buy_now.
    # Step 1 → click[large], Step 2 → click[buy now], step 3 → click[buy now]
    # (committer keeps emitting buy_now once everything is addressed).
    assert env.actions[1] == "click[large]", (
        f"committer should click the matching size option, got {env.actions}"
    )
    assert env.actions[2] == "click[buy now]", (
        f"committer should commit after option clicks, got {env.actions}"
    )
    # Token bookkeeping: only step 0 has LLM tokens.
    assert ep.steps[0].prompt_tokens == 42
    assert ep.steps[0].completion_tokens == 7
    for s in ep.steps[1:]:
        assert s.prompt_tokens == 0
        assert s.completion_tokens == 0


def test_hybrid_option_aware_resets_committer_each_episode():
    """The committer is stateful (tracks addressed option keys). A fresh
    episode must start with a fresh committer, otherwise the second episode
    silently skips option clicks. Run two episodes back-to-back on the same
    agent and verify both clicked the option."""

    home_obs = Observation(
        text="WebShop [SEP] Instruction: [SEP] find me a t-shirt with size: large [SEP] Search",
        image_urls=[],
        available_actions={"has_search_bar": True, "clickables": ["search"]},
    )
    product_obs = Observation(
        text="Instruction: [SEP] find me a t-shirt with size: large [SEP] Buy Now",
        image_urls=[],
        available_actions={
            "has_search_bar": False,
            "clickables": ["back to search", "buy now", "small", "large"],
        },
    )

    class StubInfo:
        def __init__(self):
            self.reward = 0.0
            self.done = False
            self.info = {}

    class StubEnv:
        def __init__(self):
            self.actions: list[str] = []

        def reset(self, session=None, instruction_text=None):
            return home_obs

        def step(self, action):
            self.actions.append(action)
            return product_obs, StubInfo()

        def close(self):
            pass

    env = StubEnv()
    client = RecordingDummyClient(action_fn=lambda _msgs: "t-shirt")
    agent = HybridOptionAwareAgent(env=env, client=client, env_step_budget=3)

    # Episode 1
    agent.run_episode(session="0")
    actions_1 = list(env.actions)
    env.actions.clear()
    # Episode 2 — the committer must have been re-initialised so that the
    # `large` option click happens again, not skipped as already-addressed.
    agent.run_episode(session="0")
    actions_2 = list(env.actions)

    assert "click[large]" in actions_1
    assert "click[large]" in actions_2, (
        "committer state leaked across episodes — second episode skipped the option click"
    )


def test_hybrid_option_aware_terminates_at_budget_one():
    """Pure test (stub env) so this is independent of bridge flakiness:
    with budget=1, the agent does the LLM-query search and terminates."""
    home_obs = Observation(
        text="WebShop [SEP] Instruction: [SEP] find me shoes [SEP] Search",
        image_urls=[],
        available_actions={"has_search_bar": True, "clickables": ["search"]},
    )
    next_obs = Observation(
        text="results [SEP] B012345678 [SEP] thing",
        image_urls=[],
        available_actions={
            "has_search_bar": False,
            "clickables": ["back to search", "b012345678"],
        },
    )

    class StubInfo:
        reward = 0.0
        done = False
        info: dict = {}

    class StubEnv:
        def reset(self, session=None, instruction_text=None):
            return home_obs

        def step(self, action):
            return next_obs, StubInfo()

        def close(self):
            pass

    env = StubEnv()
    client = RecordingDummyClient(action_fn=lambda _msgs: "shoes")
    agent = HybridOptionAwareAgent(env=env, client=client, env_step_budget=1)
    ep = agent.run_episode(session="0")
    assert ep.n_steps == 1
    assert ep.terminated_by == "budget_exhausted"
    assert ep.steps[0].action == "search[shoes]"


@bridge_required
def test_hybrid_option_aware_step_record_schema_matches_vanilla():
    env = WebShopEnv()
    try:
        client = RecordingDummyClient(action_fn=lambda _msgs: "shoes")
        agent = HybridOptionAwareAgent(env=env, client=client, env_step_budget=3)
        ep = agent.run_episode(session="0")
        assert ep.steps[0].raw_completion == "shoes"
        assert ep.steps[0].parse_failed is False
        for s in ep.steps[1:]:
            assert s.raw_completion == ""
            assert s.parse_failed is False
        assert ep.terminated_by in {"done", "budget_exhausted"}
    finally:
        env.close()
