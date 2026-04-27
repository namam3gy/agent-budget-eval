"""Rule-based agent: 0 LLM calls, pure deterministic policy.

Architecture-comparison floor for Phase D. The headline trade-off this
agent embodies: search query is built by `extract_search_query` (rule:
≤4 content words from the goal text), navigation is "click first ASIN
on results, click buy_now on product page". No LLM is consulted, so
`StepRecord.{prompt_tokens, completion_tokens}` are 0 every step.

Schema parity (B-as-env-step rework, 2026-04-26):
- Constructor: `RuleBasedAgent(env, env_step_budget)`. No `client`,
  `model_client`, or `commit_on_exhaust` keyword.
- `run_episode(session=...) -> EpisodeRecord` matches `VanillaAgent`'s
  shape so the same `analyze_budget_sweep.py` rolls up trajectories.
- `terminated_by` ∈ {"done", "budget_exhausted"}.

Every `env.step(...)` consumes one budget unit, even on no-op (the env
returns `info["invalid"]=True` for invalid actions but still counts).
"""
from __future__ import annotations

from typing import Optional

from ..env import Observation, WebShopEnv
from ..option_aware import _LOWER_ASIN_RE, _NAV_CLICKABLES, extract_search_query
from .vanilla import EpisodeRecord, StepRecord


class RuleBasedAgent:
    """0-LLM-call rule policy: search → first ASIN → buy_now."""

    def __init__(self, env: WebShopEnv, env_step_budget: int = 15) -> None:
        if not isinstance(env_step_budget, int) or env_step_budget < 1:
            raise ValueError(
                f"env_step_budget must be a positive int, got {env_step_budget!r}"
            )
        self.env = env
        self.env_step_budget = env_step_budget

    # -- pure policy --------------------------------------------------------

    def _choose_action(self, obs: Observation) -> str:
        """Pick the next action given the current observation.

        Order:
          1. If `buy now` is clickable, commit immediately.
          2. Else if the search bar is available, search with the rule-extracted query.
          3. Else if there is an ASIN-shaped clickable, click the first one.
          4. Else fall back to the first non-nav clickable.
          5. Else click the first clickable (worst-case nav-only page).
        """
        clickables = obs.available_actions.get("clickables", []) or []
        clickables_lower = [c.lower() for c in clickables]

        # 1) commit if we can
        if "buy now" in clickables_lower:
            return "click[buy now]"

        # 2) search if the page has a search bar
        if obs.available_actions.get("has_search_bar", False):
            query = extract_search_query(obs.text)
            return f"search[{query}]"

        # 3) first ASIN-shaped clickable
        for c in clickables:
            if _LOWER_ASIN_RE.match(c.lower()):
                return f"click[{c}]"

        # 4) first non-nav clickable
        for c in clickables:
            if c.lower() not in _NAV_CLICKABLES:
                return f"click[{c}]"

        # 5) absolute fallback — click the first clickable so we still tick
        # the budget rather than crash. If there are no clickables at all
        # the env will reject the action and `info.invalid=True` will
        # surface; the budget still ticks.
        if clickables:
            return f"click[{clickables[0]}]"
        return "click[search]"

    # -- episode loop -------------------------------------------------------

    def run_episode(
        self,
        session: Optional[str] = None,
        instruction_text: Optional[str] = None,
    ) -> EpisodeRecord:
        obs = self.env.reset(session=session, instruction_text=instruction_text)
        ep = EpisodeRecord(initial_observation=obs.text, session=session)
        for step in range(self.env_step_budget):
            action = self._choose_action(obs)
            new_obs, info = self.env.step(action)
            invalid = bool(info.info and info.info.get("invalid"))
            ep.steps.append(
                StepRecord(
                    step=step,
                    observation=obs.text,
                    image_urls=list(obs.image_urls),
                    available_actions=dict(obs.available_actions),
                    action=action,
                    raw_completion="",
                    prompt_tokens=0,
                    completion_tokens=0,
                    reward=info.reward,
                    done=info.done,
                    parse_failed=False,
                    invalid=invalid,
                )
            )
            ep.final_reward = info.reward
            if invalid:
                ep.invalid_action_count += 1
            obs = new_obs
            if info.done:
                ep.done = True
                ep.terminated_by = "done"
                break
        ep.n_steps = len(ep.steps)
        if not ep.done:
            ep.terminated_by = "budget_exhausted"
        return ep
