"""Vanilla VLM agent: action-only prompt, multi-image observation, no CoT.

This is the Phase 0d baseline. The headline metric line in `references/project.md`
('cost-of-pass on a Pareto sweep') is measured against agents like this one
*before* any budget conditioning is applied.

Design:
- Backend: vllm OpenAI-compatible server (default `http://127.0.0.1:8000/v1`)
  on GPU 1, model `Qwen/Qwen2.5-VL-7B-Instruct`.
- Prompt format: a single system message and a single user message per turn.
  No conversation history is fed back — each turn is conditioned only on the
  current observation. This is the right baseline before measuring whether
  short-context is the bottleneck (Phase 1+).
- Output format: strictly `action[arg]`, e.g. `search[shoes]` or `click[b09xxx]`.
- Image policy: every URL in `Observation.image_urls` is passed as an
  `image_url` content block. On a search page that's N thumbnails.
- Token counting: `response.usage.{prompt_tokens, completion_tokens}` from
  the vllm response — these include image tokens.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Optional

from openai import OpenAI

from ..env import Observation, WebShopEnv


DEFAULT_VLLM_BASE_URL = "http://127.0.0.1:8001/v1"  # 8000 is evo_agents' Qwen2.5-32B
DEFAULT_MODEL = "Qwen/Qwen2.5-VL-7B-Instruct"

SYSTEM_PROMPT = (
    "You are a shopping agent on the WebShop website. Each turn you see the "
    "current page (text + images of any visible products) and a list of "
    "clickable actions. Your job is to find a product that matches the "
    "instruction and click the 'Buy Now' button.\n\n"
    "Two action types:\n"
    "- search[<your free-text query>]  — only valid when HAS_SEARCH_BAR is yes. "
    "Build the query from key terms in the instruction; do not paste the whole "
    "instruction verbatim.\n"
    "- click[<exact token from CLICKABLES>]  — pick one of the listed clickables. "
    "Only the listed clickables are valid; anything else is rejected.\n\n"
    "Examples of well-formed actions: search[red running shoes], "
    "click[b09abcdef0], click[buy now], click[back to search]\n\n"
    "OUTPUT EXACTLY ONE ACTION PER TURN. Do not output reasoning, explanation, "
    "or any text other than the single action."
)

# Tolerate optional whitespace and casing.
_ACTION_RE = re.compile(r"\b(search|click)\s*\[\s*(.+?)\s*\]", re.IGNORECASE | re.DOTALL)


@dataclass
class StepRecord:
    step: int
    observation: str
    image_urls: list[str]
    available_actions: dict
    action: str
    raw_completion: str
    prompt_tokens: int
    completion_tokens: int
    reward: float
    done: bool
    parse_failed: bool = False


@dataclass
class EpisodeRecord:
    initial_observation: str
    steps: list[StepRecord] = field(default_factory=list)
    total_prompt_tokens: int = 0
    total_completion_tokens: int = 0
    final_reward: float = 0.0
    done: bool = False
    n_steps: int = 0
    # WebShop session ID — needed by Phase 1 oracle to replay this trajectory
    # against the same goal. Set by the caller (e.g. baseline driver) so we
    # have a deterministic session-to-goal mapping; stays None if not used.
    session: Optional[str] = None
    # Phase 2: deterministic forced-commit fallback when budget exhausts and
    # the agent has not yet clicked Buy Now. These are env steps with no LLM
    # cost — recorded separately so `steps` stays the LLM-driven trajectory
    # (Phase 1 oracle replay still works on `steps`).
    commit_fallback_actions: list[str] = field(default_factory=list)
    commit_fallback_rewards: list[float] = field(default_factory=list)
    n_commit_fallback_steps: int = 0
    commit_fallback_done: bool = False


def _format_user_text(obs: Observation) -> str:
    clickables = obs.available_actions.get("clickables", [])
    has_search = obs.available_actions.get("has_search_bar", False)
    return (
        "PAGE TEXT:\n"
        f"{obs.text}\n\n"
        f"CLICKABLES: {', '.join(clickables) if clickables else '(none)'}\n"
        f"HAS_SEARCH_BAR: {'yes' if has_search else 'no'}"
    )


def _build_messages(obs: Observation) -> list[dict]:
    content: list[dict] = [{"type": "text", "text": _format_user_text(obs)}]
    for url in obs.image_urls:
        content.append({"type": "image_url", "image_url": {"url": url}})
    return [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": content},
    ]


def _parse_action(completion: str) -> Optional[str]:
    m = _ACTION_RE.search(completion)
    if not m:
        return None
    return f"{m.group(1).lower()}[{m.group(2).strip()}]"


def _safe_fallback(obs: Observation) -> str:
    """Pick a benign action when the model output cannot be parsed.

    Prefer `click[back to search]` to reset state without ending the episode;
    if that's unavailable, click the first clickable; if there are no
    clickables, the agent is stuck and returns a sentinel that the bridge will
    reject (and the episode will burn a step).
    """
    clickables = obs.available_actions.get("clickables", [])
    if "back to search" in clickables:
        return "click[back to search]"
    if obs.available_actions.get("has_search_bar"):
        return "search[item]"
    if clickables:
        return f"click[{clickables[0]}]"
    return "click[search]"


class VanillaAgent:
    def __init__(
        self,
        env: WebShopEnv,
        client: Optional[OpenAI] = None,
        model: str = DEFAULT_MODEL,
        max_tokens: int = 64,
        temperature: float = 0.0,
        max_steps: int = 15,
    ) -> None:
        self.env = env
        self.client = client or OpenAI(base_url=DEFAULT_VLLM_BASE_URL, api_key="EMPTY")
        self.model = model
        self.max_tokens = max_tokens
        self.temperature = temperature
        self.max_steps = max_steps

    def _format_user_text_for_step(self, obs: Observation, step: int) -> str:
        """Hook for subclasses (e.g. BudgetConditionedAgent) to inject a
        per-turn prefix into the user message. Default is the vanilla format."""
        return _format_user_text(obs)

    def _build_messages_for_step(self, obs: Observation, step: int) -> list[dict]:
        content: list[dict] = [
            {"type": "text", "text": self._format_user_text_for_step(obs, step)}
        ]
        for url in obs.image_urls:
            content.append({"type": "image_url", "image_url": {"url": url}})
        return [
            {"role": "system", "content": self._system_prompt()},
            {"role": "user", "content": content},
        ]

    def _system_prompt(self) -> str:
        return SYSTEM_PROMPT

    def _generate_action_at_step(
        self, obs: Observation, step: int
    ) -> tuple[str, str, int, int, bool]:
        messages = self._build_messages_for_step(obs, step)
        resp = self.client.chat.completions.create(
            model=self.model,
            messages=messages,
            max_tokens=self.max_tokens,
            temperature=self.temperature,
        )
        raw = resp.choices[0].message.content or ""
        parsed = _parse_action(raw)
        action = parsed if parsed is not None else _safe_fallback(obs)
        usage = resp.usage
        return action, raw, usage.prompt_tokens, usage.completion_tokens, parsed is None

    def _run_commit_fallback(
        self,
        ep: EpisodeRecord,
        obs: Observation,
        max_commit_steps: int,
        option_aware: bool = False,
    ) -> None:
        """Deterministic fallback after the budget is exhausted.

        Default reuses `oracle.forced_commit_action` (buy_now > search >
        first_asin > first_non_nav) — Phase 2 policy. With `option_aware=True`,
        uses `option_aware.OptionAwareCommitter` instead, which on a product
        page selects matching options before clicking Buy Now (Phase 3b).
        Either way, fallback steps go into `commit_fallback_*` fields and
        cost zero LLM tokens.
        """
        # Deferred imports to avoid a circular reference at module load.
        if option_aware:
            from ..option_aware import OptionAwareCommitter

            committer = OptionAwareCommitter()
            policy = committer.next_action
        else:
            from ..oracle import forced_commit_action

            policy = forced_commit_action

        for _ in range(max_commit_steps):
            action = policy(obs)
            if action is None:
                break
            new_obs, info = self.env.step(action)
            ep.commit_fallback_actions.append(action)
            ep.commit_fallback_rewards.append(info.reward)
            ep.final_reward = info.reward
            obs = new_obs
            if info.done:
                ep.commit_fallback_done = True
                ep.done = True
                break
        ep.n_commit_fallback_steps = len(ep.commit_fallback_actions)

    def run_episode(
        self,
        session: Optional[str] = None,
        instruction_text: Optional[str] = None,
        commit_on_exhaust: bool = False,
        max_commit_steps: int = 6,
        option_aware_commit: bool = False,
    ) -> EpisodeRecord:
        obs = self.env.reset(session=session, instruction_text=instruction_text)
        ep = EpisodeRecord(initial_observation=obs.text, session=session)
        for step in range(self.max_steps):
            action, raw, p_toks, c_toks, parse_failed = self._generate_action_at_step(obs, step)
            new_obs, info = self.env.step(action)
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
                    parse_failed=parse_failed,
                )
            )
            ep.total_prompt_tokens += p_toks
            ep.total_completion_tokens += c_toks
            ep.final_reward = info.reward
            obs = new_obs
            if info.done:
                ep.done = True
                break
        ep.n_steps = len(ep.steps)
        if commit_on_exhaust and not ep.done:
            self._run_commit_fallback(
                ep, obs, max_commit_steps, option_aware=option_aware_commit
            )
        return ep

    def _generate_action(self, obs: Observation) -> tuple[str, str, int, int, bool]:
        """Backwards-compat shim — Phase 0d/0e tests call this directly."""
        return self._generate_action_at_step(obs, 0)
