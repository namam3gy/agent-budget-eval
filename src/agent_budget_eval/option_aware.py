"""Phase 3b: option-aware deterministic commit policy.

Extends `oracle.forced_commit_action` with one extra step: at a product page,
before clicking Buy Now, scan the goal text for option specs (size, color,
etc.) and click any matching option clickables that exist on the page.

Stateful (because each call returns a single action, but we want to click
multiple options before buy_now). Use the `OptionAwareCommitter` class:

    committer = OptionAwareCommitter()
    while not done:
        action = committer.next_action(obs)
        obs, info = env.step(action)
        done = info.done
"""
from __future__ import annotations

import re
from typing import Optional

from .env import Observation
from .oracle import _LOWER_ASIN_RE, _NAV_CLICKABLES, extract_search_query


# Patterns to lift option specs out of a goal sentence. Goals on this dataset
# look like "Find me X with color: black, and size: xx-large, and price < 60.00"
# — we read the value after `<key>:`.
_OPTION_KEYS = ("color", "size", "fit", "fit type", "style")


def extract_goal_options(observation: str) -> dict[str, str]:
    """Pull `{key: value}` option specs from the goal text in `observation`.

    Returns a dict like `{"color": "black", "size": "xx-large"}`. Values are
    lower-cased and stripped of punctuation. Keys not specified in the goal
    are absent from the dict.
    """
    m = re.search(r"Instruction:\s*\[SEP\]\s*(.+?)\s*\[SEP\]", observation, re.DOTALL)
    if not m:
        return {}
    goal = m.group(1)

    out: dict[str, str] = {}
    for key in _OPTION_KEYS:
        # Match `<key>: <value>` up to the next comma / period / "and" / EOL.
        # Allow alphanumerics, hyphens, spaces in value.
        pattern = rf"\b{re.escape(key)}\s*[:\-]\s*([a-z0-9][a-z0-9\- ]*?)(?:,| and | with |\.|$)"
        mm = re.search(pattern, goal, re.IGNORECASE)
        if mm:
            value = mm.group(1).strip().lower().rstrip(".,")
            if value:
                out[key] = value
    return out


def _match_option_clickable(
    spec_value: str, clickables: list[str], already_clicked: set[str]
) -> Optional[str]:
    """Find a clickable that matches `spec_value` and hasn't been clicked yet.

    Tries exact match first (case-insensitive), then substring containment
    in either direction. Skips clickables we've already clicked.
    """
    sv = spec_value.lower().strip()
    for c in clickables:
        cl = c.lower()
        if cl in already_clicked:
            continue
        if cl in _NAV_CLICKABLES:
            continue
        if cl == "buy now":
            continue
        if _LOWER_ASIN_RE.match(cl):
            continue
        if cl == sv:
            return c
    # Then try substring containment (goal "country" vs clickable "country style")
    for c in clickables:
        cl = c.lower()
        if cl in already_clicked:
            continue
        if cl in _NAV_CLICKABLES:
            continue
        if cl == "buy now":
            continue
        if _LOWER_ASIN_RE.match(cl):
            continue
        if sv in cl or cl in sv:
            return c
    return None


class OptionAwareCommitter:
    """Stateful deterministic policy that selects matching options before buy_now.

    Same priority as `forced_commit_action` for non-product-page states (search
    > first ASIN > first non-nav clickable). On a product page, walks goal
    options against page clickables and emits one option click per call,
    then `click[buy now]` once everything is done.

    Tracks which option specs we've **addressed** (either successfully clicked
    a matching option, or determined no match exists) to avoid repeating.
    """

    def __init__(self) -> None:
        self._goal_options: Optional[dict[str, str]] = None
        self._addressed_keys: set[str] = set()
        self._clicked_lower: set[str] = set()

    def reset(self) -> None:
        self._goal_options = None
        self._addressed_keys = set()
        self._clicked_lower = set()

    def _ensure_goal_options(self, obs: Observation) -> dict[str, str]:
        if self._goal_options is None:
            self._goal_options = extract_goal_options(obs.text)
        return self._goal_options

    def next_action(self, obs: Observation) -> Optional[str]:
        clickables = obs.available_actions.get("clickables", [])
        clickables_lower = [c.lower() for c in clickables]
        on_product_page = (
            "buy now" in clickables_lower
            and not obs.available_actions.get("has_search_bar", False)
        )

        if on_product_page:
            specs = self._ensure_goal_options(obs)
            for key in _OPTION_KEYS:
                if key in self._addressed_keys:
                    continue
                if key not in specs:
                    self._addressed_keys.add(key)
                    continue
                match = _match_option_clickable(
                    specs[key], clickables, self._clicked_lower
                )
                if match is None:
                    self._addressed_keys.add(key)
                    continue
                self._clicked_lower.add(match.lower())
                self._addressed_keys.add(key)
                return f"click[{match}]"
            return "click[buy now]"

        if obs.available_actions.get("has_search_bar"):
            return f"search[{extract_search_query(obs.text)}]"
        for c in clickables:
            if _LOWER_ASIN_RE.match(c.lower()):
                return f"click[{c}]"
        for c in clickables:
            if c.lower() not in _NAV_CLICKABLES:
                return f"click[{c}]"
        return None
