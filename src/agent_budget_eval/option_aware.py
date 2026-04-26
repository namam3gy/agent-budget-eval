"""Option-aware deterministic commit primitive.

`OptionAwareCommitter` is a stateful primitive that, given an observation
of a WebShop product page, returns the next action a "click matching
options, then buy_now" policy would take. It is *not* an agent: nothing
calls it as a fallback. It is exposed as a utility for future agents
(e.g. RuleBased / Hybrid) to compose into their own loops — see the
B-as-env-step rework plan.

Usage:

    committer = OptionAwareCommitter()
    while not done:
        action = committer.next_action(obs)
        obs, info = env.step(action)
        done = info.done

The primitives `_LOWER_ASIN_RE`, `_NAV_CLICKABLES`, `extract_search_query`,
and `_STOPWORDS` were originally defined in the deleted `oracle` module
(removed in the B-as-env-step rework). They are kept here as private
module-level helpers because `OptionAwareCommitter.next_action` still
needs them for its non-product-page branches.
"""
from __future__ import annotations

import re
from typing import Optional

from .env import Observation


# WebShop ASIN clickables come back lowercased: `b094rbns2k` etc.
_LOWER_ASIN_RE = re.compile(r"^b[a-z0-9]{9}$")

# Clickables that are page-navigation, not product/option selectors. The
# committer skips these when looking for a meaningful click on a non-product
# page.
_NAV_CLICKABLES = {
    "back to search", "< prev", "next >", "description", "features",
    "reviews", "attributes",
}

# Stopwords stripped from goal text before turning it into a free-text
# search query. Tuned for the WebShop "Find me X" goal style.
_STOPWORDS = {
    "a", "an", "the", "with", "for", "and", "or", "of", "in", "to", "on",
    "by", "at", "from", "is", "me", "my", "i", "find", "buy", "get",
}


def extract_search_query(observation: str, max_words: int = 4) -> str:
    """Extract a short noun phrase from the goal text in the observation."""
    m = re.search(r"Instruction:\s*\[SEP\]\s*(.+?)\s*\[SEP\]", observation, re.DOTALL)
    goal = m.group(1) if m else observation
    after_find = re.sub(r"^\s*find me\s+", "", goal, flags=re.IGNORECASE)
    words = re.findall(r"[a-z][a-z']*", after_find.lower())
    content = [w for w in words if w not in _STOPWORDS][:max_words]
    return " ".join(content) if content else "item"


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


# Phase 3d-i: synonym table + prefix-strip rules. Captures the "weird
# color name" failures from ㉙ (`xnj-tshirt334-gray`, `e-purple`,
# `heather grey`) that the original substring-containment matcher missed.
_COLOR_SYNONYMS: dict[str, str] = {
    "grey": "gray",
    "navy": "navy",  # identity — included for clarity
    "khaki": "khaki",
}

# Prefix patterns we strip from spec values before matching. These match
# SKU-like decorations the dataset prepends to real colors:
# `xnj-tshirt334-gray`, `e-purple`, `z-dark khaki`, `a3-navy`. Each pattern
# requires either (a) ≥ 1 digit in the prefix or (b) a single-letter prefix
# followed by `-` — both are SKU-shaped, not size-shaped (`xx-large` has
# no digits and no single-letter prefix, so it's left alone).
_PREFIX_STRIP_PATTERNS = [
    re.compile(r"^[a-z]+\d+-"),       # `a3-`, `xnj-tshirt334-`, etc.
    re.compile(r"^[a-z]-(?=[a-z])"),  # `e-purple`, `z-dark` (single letter + `-`)
    re.compile(r"^[a-z]+\d+goo\d+"),  # `christmasgoo3302`, `cargoo5209`
]


def _normalize_spec_value(value: str) -> list[str]:
    """Generate normalised variants of a spec value to match against page
    clickables. Always includes the original; adds a prefix-stripped form
    and a synonym-replaced form when applicable.
    """
    variants: list[str] = [value.lower().strip()]
    base = value.lower().strip()

    for pat in _PREFIX_STRIP_PATTERNS:
        m = pat.match(base)
        if m:
            stripped = base[m.end():].strip()
            if stripped and stripped not in variants:
                variants.append(stripped)

    # Apply synonym replacements (independent of prefix stripping)
    for v in list(variants):
        for src, dst in _COLOR_SYNONYMS.items():
            if src in v:
                replaced = v.replace(src, dst)
                if replaced not in variants:
                    variants.append(replaced)

    # `heather <color>` → `<color>` and `heather` separately. Common WebShop
    # construction.
    for v in list(variants):
        if v.startswith("heather "):
            tail = v[len("heather "):].strip()
            if tail and tail not in variants:
                variants.append(tail)

    return variants


def _match_option_clickable(
    spec_value: str, clickables: list[str], already_clicked: set[str]
) -> Optional[str]:
    """Find a clickable that matches `spec_value` and hasn't been clicked yet.

    Tries exact match first (case-insensitive), then substring containment
    in either direction, then the same checks against synonym/prefix-strip
    variants of the spec value (Phase 3d-i, ㉛). Skips already-clicked or
    non-option clickables.
    """
    variants = _normalize_spec_value(spec_value)

    def _candidate(c: str) -> bool:
        cl = c.lower()
        if cl in already_clicked:
            return False
        if cl in _NAV_CLICKABLES:
            return False
        if cl == "buy now":
            return False
        if _LOWER_ASIN_RE.match(cl):
            return False
        return True

    # 1) exact match against any variant
    for v in variants:
        for c in clickables:
            if not _candidate(c):
                continue
            if c.lower() == v:
                return c
    # 2) substring containment against any variant
    for v in variants:
        for c in clickables:
            if not _candidate(c):
                continue
            cl = c.lower()
            if v in cl or cl in v:
                return c
    return None


class OptionAwareCommitter:
    """Stateful deterministic policy that selects matching options before buy_now.

    For non-product-page states the priority is the classic forced-commit
    ordering (search > first ASIN > first non-nav clickable). On a product
    page, walks goal options against page clickables and emits one option
    click per call, then `click[buy now]` once everything is done.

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
