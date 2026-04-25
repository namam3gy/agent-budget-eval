"""Phase 3d-ii: search + LLM ASIN disambiguation + option-aware fallback.

The Phase 3b miss decomposition (㉙) found 27 / 53 strict misses are bounded
by ASIN choice — the deterministic fallback's "first ASIN" pick lands on
a product whose option page does not contain the goal's color or size. A
single LLM call to pick the best ASIN from the search-results page targets
those misses directly.

Flow:
  step 0 — LLM generates a search query (same as Phase 2 vanilla).
  step 1 — LLM picks an ASIN from the search-results page given the goal
           (custom prompt constrains output to `click[<asin>]`).
  after  — option-aware deterministic fallback (`commit_on_exhaust=True`,
           `option_aware_commit=True`) clicks goal-matching options and
           Buy Now.

Total LLM calls per episode: 2 (vs Phase 3b's 1). Token cost roughly
doubles, but if the lift in strict success is large the cost-of-pass(strict)
trade-off can still be favourable.
"""
from __future__ import annotations

from typing import Optional

from openai import OpenAI

from ..env import Observation, WebShopEnv
from .vanilla import (
    SYSTEM_PROMPT,
    VanillaAgent,
    _format_user_text,
)


ASIN_PICK_SYSTEM_PROMPT = (
    "You are a shopping agent on the WebShop website. The user has just searched "
    "for products matching their goal, and is now looking at the search-results "
    "page. Your job is to pick the single product (ASIN) whose title best matches "
    "the goal. Inspect the product titles in the page text and reply with EXACTLY "
    "one action of the form `click[<asin>]` where `<asin>` is one of the b-prefixed "
    "clickables visible on the page.\n\n"
    "Output format: `click[bxxxxxxxxx]` (10-char ASIN, lowercase). Do not include "
    "any reasoning or other text."
)


def _format_asin_pick_text(obs: Observation) -> str:
    clickables = obs.available_actions.get("clickables", [])
    asins = [c for c in clickables if c.lower().startswith("b") and len(c) == 10]
    return (
        "PAGE TEXT (search results):\n"
        f"{obs.text}\n\n"
        f"AVAILABLE ASINs: {', '.join(asins) if asins else '(none)'}\n\n"
        "Pick the ASIN whose title best matches the original goal."
    )


class AsinDisambigAgent(VanillaAgent):
    """Two-step agent: search + LLM ASIN pick. max_steps is always 2."""

    def __init__(
        self,
        env: WebShopEnv,
        client: Optional[OpenAI] = None,
        max_tokens: int = 64,
        temperature: float = 0.0,
        model: Optional[str] = None,
    ) -> None:
        kwargs = {}
        if model is not None:
            kwargs["model"] = model
        super().__init__(
            env=env,
            client=client,
            max_tokens=max_tokens,
            temperature=temperature,
            max_steps=2,
            **kwargs,
        )

    def _system_prompt_for_step(self, step: int) -> str:
        return ASIN_PICK_SYSTEM_PROMPT if step == 1 else SYSTEM_PROMPT

    def _format_user_text_for_step(self, obs: Observation, step: int) -> str:
        if step == 1:
            return _format_asin_pick_text(obs)
        return _format_user_text(obs)

    def _build_messages_for_step(self, obs: Observation, step: int) -> list[dict]:
        # Override _system_prompt() since per-step system prompt depends on step.
        content: list[dict] = [
            {"type": "text", "text": self._format_user_text_for_step(obs, step)}
        ]
        for url in obs.image_urls:
            content.append({"type": "image_url", "image_url": {"url": url}})
        return [
            {"role": "system", "content": self._system_prompt_for_step(step)},
            {"role": "user", "content": content},
        ]
