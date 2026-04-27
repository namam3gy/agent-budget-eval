"""Hybrid agent: 1 LLM call (for search query) + rule-based navigation.

Phase D2: middle of the architecture-comparison spectrum. Uses the LLM
*only* to generate the initial search query (typically a better query
than the 4-content-word rule extractor produces), then falls back to the
deterministic policy from `RuleBasedAgent`:

  step 0 : search[<llm_query>]      (1 LLM call)
  step 1 : click[<first_asin>]      (rule)
  step 2 : click[<options_or_buy>]  (rule, click[buy now])
  ...

The LLM is asked for the query body only. We tolerate it ignoring the
instruction and emitting `search[...]` — `_extract_query` peels the wrapper
off. If the response is empty/unparseable, we fall back to the rule-based
extractor on the goal text, so the episode never crashes due to bad LLM output.

Schema parity (B-as-env-step rework, 2026-04-26):
- Constructor: `HybridAgent(env, client, env_step_budget, model=..., ...)`.
  Reject `commit_on_exhaust` kwarg.
- `run_episode(session=...)` returns the same `EpisodeRecord` shape as
  `VanillaAgent`. Step 0's `StepRecord` has `prompt_tokens`/`completion_tokens`
  populated from the LLM response; later steps have 0.
"""
from __future__ import annotations

import re
from typing import Optional

from openai import OpenAI

from ..env import Observation, WebShopEnv
from ..option_aware import _LOWER_ASIN_RE, _NAV_CLICKABLES, extract_search_query
from .vanilla import (
    DEFAULT_MODEL,
    DEFAULT_VLLM_BASE_URL,
    EpisodeRecord,
    StepRecord,
)


HYBRID_QUERY_SYSTEM_PROMPT = (
    "You are helping a shopping agent compose a single search query for a "
    "WebShop product database. Read the user's instruction and emit a short, "
    "high-signal query string (3–8 words). Output ONLY the query body — no "
    "`search[...]` wrapper, no quotes, no rationale. "
    "Example instruction: 'Find me men's red running shoes size 9 under $60.' "
    "Example output: red running shoes men size 9"
)


# Same shape regex as the vanilla agent's parser, but used here only to peel
# off any `search[...]` wrapping the LLM might emit despite instructions.
_SEARCH_WRAP_RE = re.compile(
    r"^\s*search\s*\[\s*(.+?)\s*\]\s*$", re.IGNORECASE | re.DOTALL
)


class HybridAgent:
    """1-LLM-call agent: LLM emits search query, rule navigates afterwards."""

    def __init__(
        self,
        env: WebShopEnv,
        client: Optional[OpenAI] = None,
        model: str = DEFAULT_MODEL,
        max_tokens: int = 32,
        temperature: float = 0.0,
        env_step_budget: int = 15,
    ) -> None:
        if not isinstance(env_step_budget, int) or env_step_budget < 1:
            raise ValueError(
                f"env_step_budget must be a positive int, got {env_step_budget!r}"
            )
        self.env = env
        self.client = client or OpenAI(base_url=DEFAULT_VLLM_BASE_URL, api_key="EMPTY")
        self.model = model
        self.max_tokens = max_tokens
        self.temperature = temperature
        self.env_step_budget = env_step_budget

    # -- LLM query path -----------------------------------------------------

    def _build_query_messages(self, goal_text: str) -> list[dict]:
        """The LLM receives just the system instruction + the goal text. No
        page state, no clickables — this is purely "rephrase the goal as a
        search query"."""
        return [
            {"role": "system", "content": HYBRID_QUERY_SYSTEM_PROMPT},
            {"role": "user", "content": goal_text},
        ]

    def _extract_query(
        self, raw: str, goal_text_for_fallback: Optional[str] = None
    ) -> str:
        """Extract the query body from the LLM's response.

        - If the response is `search[...]`, return the inner string.
        - If it's a plain string, strip whitespace and return it.
        - If it's empty / whitespace-only, fall back to the rule-based
          extractor on the goal text (so we never emit `search[]`).
        """
        s = (raw or "").strip().strip('"').strip("'")
        m = _SEARCH_WRAP_RE.match(s)
        if m:
            s = m.group(1).strip()
        if not s and goal_text_for_fallback is not None:
            return extract_search_query(goal_text_for_fallback)
        return s or "item"

    def _generate_query(self, goal_text: str) -> tuple[str, str, int, int]:
        """Make the single LLM call and return (action, raw, p_toks, c_toks)."""
        messages = self._build_query_messages(goal_text)
        resp = self.client.chat.completions.create(
            model=self.model,
            messages=messages,
            max_tokens=self.max_tokens,
            temperature=self.temperature,
        )
        raw = resp.choices[0].message.content or ""
        usage = resp.usage
        query = self._extract_query(raw, goal_text_for_fallback=goal_text)
        action = f"search[{query}]"
        return action, raw, usage.prompt_tokens, usage.completion_tokens

    # -- rule policy (mirrors RuleBasedAgent for steps 2+) -----------------

    def _rule_action(self, obs: Observation) -> str:
        clickables = obs.available_actions.get("clickables", []) or []
        clickables_lower = [c.lower() for c in clickables]
        if "buy now" in clickables_lower:
            return "click[buy now]"
        if obs.available_actions.get("has_search_bar", False):
            # Should be unreachable on the rule path (we already searched at
            # step 0), but cover it for robustness against unusual env states.
            return f"search[{extract_search_query(obs.text)}]"
        for c in clickables:
            if _LOWER_ASIN_RE.match(c.lower()):
                return f"click[{c}]"
        for c in clickables:
            if c.lower() not in _NAV_CLICKABLES:
                return f"click[{c}]"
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
            if step == 0:
                action, raw, p_toks, c_toks = self._generate_query(obs.text)
            else:
                action = self._rule_action(obs)
                raw = ""
                p_toks = 0
                c_toks = 0
            new_obs, info = self.env.step(action)
            invalid = bool(info.info and info.info.get("invalid"))
            ep.steps.append(
                StepRecord(
                    step=step,
                    observation=obs.text,
                    image_urls=list(obs.image_urls),
                    available_actions=dict(obs.available_actions),
                    action=action,
                    raw_completion=raw,
                    prompt_tokens=p_toks,
                    completion_tokens=c_toks,
                    reward=info.reward,
                    done=info.done,
                    parse_failed=False,
                    invalid=invalid,
                )
            )
            ep.total_prompt_tokens += p_toks
            ep.total_completion_tokens += c_toks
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
