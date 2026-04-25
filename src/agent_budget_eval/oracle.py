"""Phase 1 sufficiency-point oracle.

For a baseline trajectory `T = [a_0, a_1, ..., a_{n-1}]` produced on goal
identified by `session`, the oracle finds the earliest `k` for which a
deterministic forced-commit policy from `state_after(T[:k])` yields
reward ≥ θ. That `k` is the *sufficiency point*; everything after it is
wasted iteration.

Design notes: `docs/experiments/phase1_sufficiency_oracle_design.md`.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Callable, Optional

from .env import Observation, StepInfo, WebShopEnv
from .env_client import WebShopBridgeClient


# Re-use the smoke policy's keyword extraction for the oracle's "fall back to
# searching from the goal" branch.
_STOPWORDS = {
    "a", "an", "the", "with", "for", "and", "or", "of", "in", "to", "on",
    "by", "at", "from", "is", "me", "my", "i", "find", "buy", "get",
}
_NAV_CLICKABLES = {
    "back to search", "< prev", "next >", "description", "features",
    "reviews", "attributes",
}
_LOWER_ASIN_RE = re.compile(r"^b[a-z0-9]{9}$")


# Threshold predicates match `scripts/analyze_phase0e.py` so Phase 1
# numbers can be cross-walked to Phase 0e directly.
THRESHOLDS: dict[str, Callable[[float, bool], bool]] = {
    "loose_any_match": lambda r, done: done and r > 0,
    "medium_half": lambda r, done: done and r >= 0.5,
    "strict_perfect": lambda r, done: done and r >= 1.0,
}


def extract_search_query(observation: str, max_words: int = 4) -> str:
    """Extract a short noun phrase from the goal text in the observation."""
    m = re.search(r"Instruction:\s*\[SEP\]\s*(.+?)\s*\[SEP\]", observation, re.DOTALL)
    goal = m.group(1) if m else observation
    after_find = re.sub(r"^\s*find me\s+", "", goal, flags=re.IGNORECASE)
    words = re.findall(r"[a-z][a-z']*", after_find.lower())
    content = [w for w in words if w not in _STOPWORDS][:max_words]
    return " ".join(content) if content else "item"


def forced_commit_action(obs: Observation) -> Optional[str]:
    """Deterministic policy used by the oracle to terminate from state `obs`.

    Priority order:
      1. `click[buy now]` if it's a listed clickable — terminates the episode.
      2. `search[<goal keywords>]` if the search bar is visible (we're on the
         home or have backed out of a product page).
      3. First listed ASIN-shaped clickable — pick a product to inspect.
      4. First non-navigation clickable.
    """
    clickables = obs.available_actions.get("clickables", [])
    for c in clickables:
        if "buy now" in c.lower():
            return f"click[{c}]"
    if obs.available_actions.get("has_search_bar"):
        return f"search[{extract_search_query(obs.text)}]"
    for c in clickables:
        if _LOWER_ASIN_RE.match(c):
            return f"click[{c}]"
    for c in clickables:
        if c.lower() not in _NAV_CLICKABLES:
            return f"click[{c}]"
    return None  # truly stuck — should be rare


@dataclass
class OracleProbe:
    fork_step: int
    forced_commit_actions: list[str]
    final_reward: float
    done: bool


@dataclass
class OracleResult:
    task_idx: int
    session: str
    n_baseline_steps: int
    final_baseline_reward: float
    baseline_done: bool
    probes: list[OracleProbe] = field(default_factory=list)
    sufficiency_point: dict[str, Optional[int]] = field(default_factory=dict)
    wasted_iteration_rate: dict[str, Optional[float]] = field(default_factory=dict)


def _replay_then_commit(
    env: WebShopEnv,
    session: str,
    actions_to_replay: list[str],
    instruction_text: Optional[str] = None,
    max_commit_steps: int = 6,
) -> tuple[float, bool, list[str], Observation]:
    """Reset to `session`, replay `actions_to_replay`, then run forced commit.

    Returns `(final_reward, done, forced_commit_actions_taken, last_obs)`.
    """
    obs = env.reset(session=session, instruction_text=instruction_text)
    last_info: Optional[StepInfo] = None
    for a in actions_to_replay:
        obs, last_info = env.step(a)
        if last_info.done:
            return last_info.reward, True, [], obs
    commit_actions: list[str] = []
    for _ in range(max_commit_steps):
        action = forced_commit_action(obs)
        if action is None:
            break
        obs, last_info = env.step(action)
        commit_actions.append(action)
        if last_info.done:
            return last_info.reward, True, commit_actions, obs
    final_reward = last_info.reward if last_info is not None else 0.0
    final_done = last_info.done if last_info is not None else False
    return final_reward, final_done, commit_actions, obs


class SufficiencyOracle:
    """Probes a single baseline trajectory for its sufficiency point."""

    def __init__(
        self,
        env_factory: Callable[[], WebShopEnv],
        every_step: int = 1,
        max_commit_steps: int = 6,
    ) -> None:
        self.env_factory = env_factory
        self.every_step = every_step
        self.max_commit_steps = max_commit_steps

    def probe(self, baseline_traj: dict) -> OracleResult:
        n = baseline_traj["n_steps"]
        baseline_actions = [s["action"] for s in baseline_traj["steps"]]
        session = baseline_traj["session"]
        if session is None:
            raise ValueError(
                "baseline trajectory has no `session` — re-run baseline with "
                "scripts/run_vanilla_baseline.py (which sets session=str(task_idx))"
            )
        result = OracleResult(
            task_idx=baseline_traj["task_idx"],
            session=str(session),
            n_baseline_steps=n,
            final_baseline_reward=baseline_traj["final_reward"],
            baseline_done=baseline_traj["done"],
        )
        env = self.env_factory()
        # Probe k = 0, every_step, 2*every_step, …, n
        ks = list(range(0, n + 1, self.every_step))
        if ks[-1] != n:
            ks.append(n)
        for k in ks:
            actions_to_replay = baseline_actions[:k]
            reward, done, commit_actions, _obs = _replay_then_commit(
                env,
                session=str(session),
                actions_to_replay=actions_to_replay,
                max_commit_steps=self.max_commit_steps,
            )
            result.probes.append(
                OracleProbe(
                    fork_step=k,
                    forced_commit_actions=commit_actions,
                    final_reward=reward,
                    done=done,
                )
            )

        for name, pred in THRESHOLDS.items():
            point: Optional[int] = None
            for p in result.probes:
                if pred(p.final_reward, p.done):
                    point = p.fork_step
                    break
            result.sufficiency_point[name] = point
            if point is not None and n > 0:
                result.wasted_iteration_rate[name] = max(0, n - point) / n
            else:
                result.wasted_iteration_rate[name] = None
        return result
