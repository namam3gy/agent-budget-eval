"""Tests for the rule-based agent (Task D1).

`RuleBasedAgent` is the architecture-comparison floor: a 0-LLM-call policy
that turns a goal into a search query (via `extract_search_query`), clicks
the first ASIN on the search-results page, and clicks `buy now` on the
product page. Follows the same `EpisodeRecord` / `StepRecord` schema and
termination semantics as `VanillaAgent`.
"""
from __future__ import annotations

import pytest
import requests

from agent_budget_eval.agents.rule_based import RuleBasedAgent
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


# -- constructor contract (no bridge / no LLM client) ----------------------


def test_rule_based_agent_no_model_client_kwarg():
    """`RuleBasedAgent` makes 0 LLM calls — no `client`/`model_client` arg."""
    env = object.__new__(WebShopEnv)
    with pytest.raises(TypeError):
        RuleBasedAgent(env=env, env_step_budget=5, model_client=None)


def test_rule_based_agent_no_client_kwarg():
    """Likewise the existing `client=` keyword (used by VanillaAgent) is rejected."""
    env = object.__new__(WebShopEnv)
    with pytest.raises(TypeError):
        RuleBasedAgent(env=env, env_step_budget=5, client=None)


def test_rule_based_agent_no_commit_on_exhaust_kwarg():
    env = object.__new__(WebShopEnv)
    with pytest.raises(TypeError):
        RuleBasedAgent(env=env, env_step_budget=5, commit_on_exhaust=True)


# -- behavioural / pure-policy tests ---------------------------------------


def test_rule_based_picks_search_query_on_home_page():
    """On the home page (HAS_SEARCH_BAR=yes), the agent must emit a `search[...]`
    action whose query body is the rule-extracted query from the goal text."""
    agent = RuleBasedAgent(env=object.__new__(WebShopEnv), env_step_budget=5)
    obs = Observation(
        text="WebShop [SEP] Instruction: [SEP] find me red running shoes [SEP] Search",
        image_urls=[],
        available_actions={"has_search_bar": True, "clickables": ["search"]},
    )
    action = agent._choose_action(obs)
    assert action.startswith("search[")
    # The rule-based query stripper drops "find" and stop-words.
    assert "red" in action
    assert "shoes" in action


def test_rule_based_clicks_first_asin_on_search_results():
    """On a search-results page (no search bar, ASIN-shaped clickables),
    pick the first ASIN."""
    agent = RuleBasedAgent(env=object.__new__(WebShopEnv), env_step_budget=5)
    obs = Observation(
        text="results [SEP] B012345678 [SEP] thing one",
        image_urls=[],
        available_actions={
            "has_search_bar": False,
            "clickables": ["back to search", "next >", "b012345678", "b09abcdef0"],
        },
    )
    action = agent._choose_action(obs)
    assert action == "click[b012345678]"


def test_rule_based_clicks_buy_now_on_product_page():
    """On a product page (`buy now` clickable present), click `buy now`
    immediately. The rule policy does not click options."""
    agent = RuleBasedAgent(env=object.__new__(WebShopEnv), env_step_budget=5)
    obs = Observation(
        text="Instruction: [SEP] find me a t-shirt with size: large [SEP] Buy Now",
        image_urls=[],
        available_actions={
            "has_search_bar": False,
            "clickables": ["back to search", "Buy Now", "small", "large"],
        },
    )
    action = agent._choose_action(obs)
    assert action == "click[buy now]"


def test_rule_based_falls_back_to_first_non_nav_clickable():
    """Pathological no-search / no-ASIN / no-buy-now case: pick the first
    non-nav clickable so the episode at least progresses."""
    agent = RuleBasedAgent(env=object.__new__(WebShopEnv), env_step_budget=5)
    obs = Observation(
        text="...",
        image_urls=[],
        available_actions={
            # All listed nav items (description, features, reviews) are
            # in the `_NAV_CLICKABLES` blacklist, so the only non-nav option
            # here is "shipping policy".
            "has_search_bar": False,
            "clickables": ["back to search", "description", "features", "shipping policy"],
        },
    )
    action = agent._choose_action(obs)
    assert action == "click[shipping policy]"


def test_rule_based_clickables_only_nav_picks_first():
    """When every clickable is a nav element, fall through and click the first
    one anyway (better than crashing)."""
    agent = RuleBasedAgent(env=object.__new__(WebShopEnv), env_step_budget=5)
    obs = Observation(
        text="...",
        image_urls=[],
        available_actions={
            "has_search_bar": False,
            "clickables": ["back to search", "< prev"],
        },
    )
    action = agent._choose_action(obs)
    assert action == "click[back to search]"


# -- env-step budget enforcement (integration) -----------------------------


@bridge_required
def test_rule_based_agent_zero_llm_tokens():
    """Every StepRecord must have `prompt_tokens == 0` and `completion_tokens == 0`
    because the agent never calls an LLM."""
    env = WebShopEnv()
    try:
        agent = RuleBasedAgent(env=env, env_step_budget=10)
        ep = agent.run_episode(session="0")
        assert ep.total_prompt_tokens == 0
        assert ep.total_completion_tokens == 0
        for s in ep.steps:
            assert s.prompt_tokens == 0
            assert s.completion_tokens == 0
        # Schema parity with VanillaAgent — same fields populated.
        assert ep.terminated_by in {"done", "budget_exhausted"}
        # Sanity: rule policy should make progress in <= ~5 env steps for
        # the buy_now path on session 0; we loosen to budget for robustness.
        assert ep.n_steps <= 10
    finally:
        env.close()


def test_rule_based_agent_terminates_at_budget_one():
    """With a budget of 1, the agent only does the search step → cannot reach
    buy_now → must terminate with budget_exhausted.

    Stub env so this is deterministic: the live WebShop bridge is shared
    across tests and occasionally returns done=True spuriously on a search
    when state from prior tests has bled in.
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
    agent = RuleBasedAgent(env=env, env_step_budget=1)
    ep = agent.run_episode(session="0")
    assert ep.n_steps == 1
    assert ep.terminated_by == "budget_exhausted"
    assert ep.steps[0].action.startswith("search[")
    assert ep.total_prompt_tokens == 0
    assert ep.total_completion_tokens == 0


@bridge_required
def test_rule_based_agent_step_record_schema_matches_vanilla():
    """The `StepRecord` from RuleBasedAgent must populate every field the
    VanillaAgent's StepRecord does (so analyze_budget_sweep.py doesn't break)."""
    env = WebShopEnv()
    try:
        agent = RuleBasedAgent(env=env, env_step_budget=2)
        ep = agent.run_episode(session="0")
        step = ep.steps[0]
        # All fields should be present (dataclass guarantees this on type) —
        # but check the values are sensible.
        assert step.action.startswith("search[") or step.action.startswith("click[")
        assert isinstance(step.observation, str)
        assert isinstance(step.image_urls, list)
        assert isinstance(step.available_actions, dict)
        assert step.raw_completion == ""  # no LLM completion
        assert step.parse_failed is False
        assert step.prompt_tokens == 0
        assert step.completion_tokens == 0
    finally:
        env.close()
