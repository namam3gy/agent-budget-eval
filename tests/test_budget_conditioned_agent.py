"""Pure tests for the budget-conditioned agent's prompt construction.

Live-vllm tests are kept out of pytest — drivers in `scripts/run_phase2_*` are
the integration smoke.
"""
from __future__ import annotations

from agent_budget_eval.agents.budget_conditioned import (
    BUDGET_SYSTEM_PROMPT,
    _format_budget_user_text,
)
from agent_budget_eval.agents.vanilla import SYSTEM_PROMPT
from agent_budget_eval.env import Observation


def _make_obs() -> Observation:
    return Observation(
        text="WebShop [SEP] Instruction: [SEP] find me X [SEP] Search",
        image_urls=[],
        available_actions={"has_search_bar": True, "clickables": ["search"]},
    )


def test_budget_system_prompt_extends_vanilla():
    # Budget prompt must contain everything the vanilla prompt does so we
    # don't lose the action-format spec.
    assert SYSTEM_PROMPT in BUDGET_SYSTEM_PROMPT
    assert "STEP BUDGET" in BUDGET_SYSTEM_PROMPT
    assert "[Remaining steps:" in BUDGET_SYSTEM_PROMPT


def test_budget_header_at_step_zero_shows_full_budget():
    text = _format_budget_user_text(_make_obs(), step=0, max_steps=8)
    assert text.startswith("[Remaining steps: 8 of 8]")
    assert "PAGE TEXT:" in text  # vanilla payload preserved


def test_budget_header_decrements_each_step():
    obs = _make_obs()
    a = _format_budget_user_text(obs, step=0, max_steps=8)
    b = _format_budget_user_text(obs, step=3, max_steps=8)
    c = _format_budget_user_text(obs, step=7, max_steps=8)
    assert "[Remaining steps: 8 of 8]" in a
    assert "[Remaining steps: 5 of 8]" in b
    assert "[Remaining steps: 1 of 8]" in c


def test_budget_header_works_at_min_budget_one():
    text = _format_budget_user_text(_make_obs(), step=0, max_steps=1)
    assert text.startswith("[Remaining steps: 1 of 1]")
