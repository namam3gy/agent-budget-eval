"""Hybrid + option-aware agent: 1 LLM call (query) + OptionAwareCommitter.

Phase D3: 1-LLM-call architecture that uses the deterministic
`OptionAwareCommitter` for navigation. The committer already does:

  - search-results page → click first ASIN
  - product page → click goal-matching option spec, then click `buy now`
  - intermediate pages → click first non-nav clickable

So this agent's body is:

  step 0 : LLM call → search[<llm_query>]   (1 LLM call)
  step 1 : committer.next_action(obs)        (rule, click first ASIN)
  step 2 : committer.next_action(obs)        (rule, click matching option)
  step 3 : committer.next_action(obs)        (rule, click buy now)
  ...

vs `HybridAgent` (Phase D2), the only difference is that step 1+ uses the
committer instead of the simpler "first ASIN → buy_now" rule. This lets us
cleanly attribute the value of option-aware navigation in the architecture
comparison.

Schema parity: same EpisodeRecord/StepRecord and `terminated_by` semantics
as `VanillaAgent`. Only step 0's StepRecord carries non-zero token counts.
"""
from __future__ import annotations

from typing import Optional

from openai import OpenAI

from ..env import WebShopEnv
from ..option_aware import OptionAwareCommitter
from .hybrid import HybridAgent
from .vanilla import DEFAULT_MODEL, EpisodeRecord, StepRecord


class HybridOptionAwareAgent(HybridAgent):
    """1-LLM-call agent with OptionAwareCommitter for steps 1+."""

    def __init__(
        self,
        env: WebShopEnv,
        client: Optional[OpenAI] = None,
        model: str = DEFAULT_MODEL,
        max_tokens: int = 32,
        temperature: float = 0.0,
        env_step_budget: int = 15,
    ) -> None:
        super().__init__(
            env=env,
            client=client,
            model=model,
            max_tokens=max_tokens,
            temperature=temperature,
            env_step_budget=env_step_budget,
        )
        self._committer: Optional[OptionAwareCommitter] = None

    # We override `run_episode` rather than `_rule_action` because the
    # committer is stateful across an episode (tracks which option keys it
    # has already addressed). It's reset at episode start.
    def run_episode(
        self,
        session: Optional[str] = None,
        instruction_text: Optional[str] = None,
    ) -> EpisodeRecord:
        committer = OptionAwareCommitter()
        obs = self.env.reset(session=session, instruction_text=instruction_text)
        ep = EpisodeRecord(initial_observation=obs.text, session=session)

        for step in range(self.env_step_budget):
            if step == 0:
                action, raw, p_toks, c_toks = self._generate_query(obs.text)
            else:
                committer_action = committer.next_action(obs)
                # `next_action` returns None only when there are no clickables
                # at all (extremely unusual). Fall back to the simpler rule.
                action = (
                    committer_action
                    if committer_action is not None
                    else self._rule_action(obs)
                )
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
