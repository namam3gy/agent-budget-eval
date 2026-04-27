"""Integration tests for the WebShopEnv wrapper.

Skipped automatically when the bridge server is not reachable, so plain
`uv run python -m pytest` will not fail on a fresh checkout.
"""
from __future__ import annotations

import pytest
import requests

from agent_budget_eval.env import (
    Observation,
    StepInfo,
    WebShopEnv,
    _extract_image_urls,
)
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


# -- pure-function tests (no bridge required) -------------------------------


def test_extract_image_urls_no_asins():
    catalog = {"B06Y3VLDFB": ["http://img/a.jpg"]}
    assert _extract_image_urls("WebShop [SEP] Instruction: [SEP] hello", catalog) == []


def test_extract_image_urls_single_asin():
    catalog = {"B06Y3VLDFB": ["http://img/a.jpg", "http://img/b.jpg"]}
    obs = "Page 1 [SEP] B06Y3VLDFB [SEP] Awesome thing [SEP] $10"
    assert _extract_image_urls(obs, catalog, per_asin_limit=1) == ["http://img/a.jpg"]
    assert _extract_image_urls(obs, catalog, per_asin_limit=2) == [
        "http://img/a.jpg",
        "http://img/b.jpg",
    ]


def test_extract_image_urls_multi_asin_first_image_each():
    catalog = {
        "B06Y3VLDFB": ["http://img/a1.jpg", "http://img/a2.jpg"],
        "B08R3XSC65": ["http://img/b1.jpg"],
    }
    obs = "results [SEP] B06Y3VLDFB [SEP] thing one [SEP] B08R3XSC65 [SEP] thing two"
    assert _extract_image_urls(obs, catalog) == ["http://img/a1.jpg", "http://img/b1.jpg"]


def test_extract_image_urls_skips_unknown_asins():
    catalog = {"B06Y3VLDFB": ["http://img/a.jpg"]}
    obs = "B06Y3VLDFB and BFAKEFAKEX both shown"
    assert _extract_image_urls(obs, catalog) == ["http://img/a.jpg"]


# -- integration tests (bridge required) ------------------------------------


@bridge_required
def test_env_reset_returns_observation():
    env = WebShopEnv()
    try:
        obs = env.reset()
        assert isinstance(obs, Observation)
        assert "Instruction:" in obs.text
        assert isinstance(obs.image_urls, list)
        assert isinstance(obs.available_actions, dict)
        assert env.catalog_size > 0
    finally:
        env.close()


@bridge_required
def test_env_step_search_then_click_surfaces_images():
    import re

    asin_clickable = re.compile(r"^b[a-z0-9]{9}$")  # WebShop emits ASINs lowercased
    env = WebShopEnv()
    try:
        env.reset()
        obs, step_info = env.step("search[men shirt]")
        assert isinstance(step_info, StepInfo)
        # Search results page lists multiple ASINs; expect ≥1 image surfaced.
        assert len(obs.image_urls) > 0, f"expected images on search page, got obs.text={obs.text[:200]}"
        first_asin = next(
            (c for c in obs.available_actions["clickables"] if asin_clickable.match(c)),
            None,
        )
        assert first_asin, f"no asin clickable in {obs.available_actions}"
        obs2, _ = env.step(f"click[{first_asin}]")
        # On the product page, expect at least one image for that ASIN.
        assert len(obs2.image_urls) > 0, (
            f"expected image_urls on product page, got obs.text={obs2.text[:200]} "
            f"actions={obs2.available_actions}"
        )
    finally:
        env.close()


@bridge_required
def test_invalid_action_is_noop_with_invalid_flag():
    """An action that isn't valid in the current state must leave the env state
    unchanged, return reward=0 / done=False, and surface info.invalid=True so
    the agent loop can still tick the budget counter without consuming any
    real env progress.
    """
    env = WebShopEnv()
    try:
        obs0 = env.reset(session="0")
        # On the home page, click[<asin>] is invalid (no ASIN clickable yet —
        # only the "search" widget is exposed). The bridge should hand back
        # the same observation we already had.
        obs1, step_info = env.step("click[B07_DOES_NOT_EXIST]")
        assert isinstance(step_info, StepInfo)
        assert obs1 == obs0, "obs unchanged on invalid action"
        assert step_info.reward == 0
        assert step_info.done is False
        assert step_info.info is not None
        assert step_info.info.get("invalid") is True
    finally:
        env.close()


@bridge_required
def test_invalid_search_on_non_search_page_is_noop():
    """Once we leave the home page, search[...] is no longer a valid action
    (HAS_SEARCH_BAR=False on the search-results page) and must be treated as
    a no-op."""
    env = WebShopEnv()
    try:
        env.reset(session="0")
        # First a real search to get off the home page.
        obs_after_search, _ = env.step("search[shoes]")
        assert obs_after_search.available_actions.get("has_search_bar") is False, (
            "this assertion encodes the pre-condition for the invalid case below"
        )
        obs_after_invalid, info = env.step("search[anything]")
        assert obs_after_invalid == obs_after_search
        assert info.reward == 0
        assert info.done is False
        assert info.info is not None
        assert info.info.get("invalid") is True
    finally:
        env.close()
