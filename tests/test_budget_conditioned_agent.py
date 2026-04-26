"""Pure + integration tests for the budget-conditioned agent.

Pure tests cover prompt construction; integration tests cover the env-step
budget loop and require the WebShop bridge.
"""
from __future__ import annotations

from types import SimpleNamespace
from typing import Callable

import pytest
import requests

from agent_budget_eval.agents.budget_conditioned import (
    BUDGET_SYSTEM_PROMPT,
    BudgetConditionedAgent,
    _format_budget_user_text,
)
from agent_budget_eval.agents.vanilla import SYSTEM_PROMPT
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
    """Duck-types `openai.OpenAI`. Records every prompt the agent emits so
    tests can assert on the user-message string (where the budget header lives)."""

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
            usage=SimpleNamespace(prompt_tokens=1, completion_tokens=1),
        )


def _user_text(messages: list[dict]) -> str:
    """Pull out the text content of the user message."""
    user = next(m for m in messages if m["role"] == "user")
    content = user["content"]
    if isinstance(content, str):
        return content
    return next(c["text"] for c in content if c.get("type") == "text")


def _make_obs() -> Observation:
    return Observation(
        text="WebShop [SEP] Instruction: [SEP] find me X [SEP] Search",
        image_urls=[],
        available_actions={"has_search_bar": True, "clickables": ["search"]},
    )


# -- prompt construction (pure) --------------------------------------------


def test_budget_system_prompt_extends_vanilla():
    # Budget prompt must contain everything the vanilla prompt does so we
    # don't lose the action-format spec.
    assert SYSTEM_PROMPT in BUDGET_SYSTEM_PROMPT
    assert "STEP BUDGET" in BUDGET_SYSTEM_PROMPT
    assert "[Remaining steps:" in BUDGET_SYSTEM_PROMPT


def test_budget_header_at_step_zero_shows_full_budget():
    text = _format_budget_user_text(_make_obs(), step=0, env_step_budget=8)
    assert text.startswith("[Remaining steps: 8 of 8]")
    assert "PAGE TEXT:" in text  # vanilla payload preserved


def test_budget_header_decrements_each_step():
    obs = _make_obs()
    a = _format_budget_user_text(obs, step=0, env_step_budget=8)
    b = _format_budget_user_text(obs, step=3, env_step_budget=8)
    c = _format_budget_user_text(obs, step=7, env_step_budget=8)
    assert "[Remaining steps: 8 of 8]" in a
    assert "[Remaining steps: 5 of 8]" in b
    assert "[Remaining steps: 1 of 8]" in c


def test_budget_header_works_at_min_budget_one():
    text = _format_budget_user_text(_make_obs(), step=0, env_step_budget=1)
    assert text.startswith("[Remaining steps: 1 of 1]")


# -- env-step budget enforcement (integration) -----------------------------


def test_budget_conditioned_agent_no_commit_on_exhaust_kwarg():
    env = object.__new__(WebShopEnv)
    client = RecordingDummyClient(action_fn=lambda _msgs: "search[x]")
    with pytest.raises(TypeError):
        BudgetConditionedAgent(
            env=env, client=client, env_step_budget=3, commit_on_exhaust=True
        )


def test_budget_conditioned_agent_no_max_steps_kwarg():
    """Old `max_steps` arg is gone — only `env_step_budget` is accepted."""
    env = object.__new__(WebShopEnv)
    client = RecordingDummyClient(action_fn=lambda _msgs: "search[x]")
    with pytest.raises(TypeError):
        BudgetConditionedAgent(env=env, client=client, max_steps=3)


@bridge_required
def test_budget_conditioned_agent_prompt_uses_env_step_budget_units():
    """The 'Remaining steps: K of N' header N must equal env_step_budget."""
    env = WebShopEnv()
    try:
        client = RecordingDummyClient(action_fn=lambda _msgs: "search[never_match_xyz]")
        agent = BudgetConditionedAgent(env=env, client=client, env_step_budget=8)
        agent.run_episode(session="0")
        first_user_text = _user_text(client.recorded_messages[0])
        assert first_user_text.startswith("[Remaining steps: 8 of 8]")
    finally:
        env.close()


@bridge_required
def test_budget_conditioned_agent_terminates_at_env_step_budget():
    env = WebShopEnv()
    try:
        client = RecordingDummyClient(action_fn=lambda _msgs: "search[never_match_xyz]")
        agent = BudgetConditionedAgent(env=env, client=client, env_step_budget=3)
        ep = agent.run_episode(session="0")
        assert ep.env_step_count == 3
        assert ep.terminated_by == "budget_exhausted"
        assert ep.final_reward == 0.0
    finally:
        env.close()
