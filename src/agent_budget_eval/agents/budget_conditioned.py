"""Budget-conditioned agent: vanilla agent + per-turn 'Remaining steps: K of N' header.

Same architecture as `VanillaAgent` (no history, action-only output, all
thumbnails). Two prompt-level changes:

1. The system prompt explains there is a fixed env-step budget and instructs
   the agent to commit (Buy Now) before it runs out.
2. Each turn, the user message is prefixed with `[Remaining steps: K of N]`
   so the urgency signal stays fresh — the agent has no conversation history,
   so a static "you have N steps total" set once would be invisible by step 5.

Budget semantics (B-as-env-step rework, 2026-04-26): N is `env_step_budget`,
i.e. the maximum number of `env.step(...)` calls the agent is allowed to
make. K is the count remaining at the start of each turn. There is no
forced-commit fallback: once K hits 0 the episode ends.
"""
from __future__ import annotations

from typing import Optional

from openai import OpenAI

from ..env import Observation, WebShopEnv
from .vanilla import SYSTEM_PROMPT, VanillaAgent, _format_user_text


BUDGET_SYSTEM_PROMPT = SYSTEM_PROMPT + (
    "\n\n"
    "STEP BUDGET: You have a fixed total of N steps in this episode. "
    "Each turn the user message starts with [Remaining steps: K of N] "
    "showing how many actions you have left. "
    "When the budget runs out, the episode ends — so commit to a product "
    "(click[buy now]) before then. Do not waste steps on option clicks or "
    "revisits if you already have enough information to commit."
)


def _format_budget_user_text(obs: Observation, step: int, env_step_budget: int) -> str:
    remaining = env_step_budget - step
    return (
        f"[Remaining steps: {remaining} of {env_step_budget}]\n\n"
        + _format_user_text(obs)
    )


class BudgetConditionedAgent(VanillaAgent):
    def __init__(
        self,
        env: WebShopEnv,
        client: Optional[OpenAI] = None,
        max_tokens: int = 64,
        temperature: float = 0.0,
        env_step_budget: int = 8,
        model: Optional[str] = None,
    ) -> None:
        kwargs: dict = {}
        if model is not None:
            kwargs["model"] = model
        super().__init__(
            env=env,
            client=client,
            max_tokens=max_tokens,
            temperature=temperature,
            env_step_budget=env_step_budget,
            **kwargs,
        )

    def _system_prompt(self) -> str:
        return BUDGET_SYSTEM_PROMPT

    def _format_user_text_for_step(self, obs: Observation, step: int) -> str:
        return _format_budget_user_text(obs, step, self.env_step_budget)
