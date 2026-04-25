"""Tests for the option-aware deterministic commit policy (Phase 3b)."""
from __future__ import annotations

from agent_budget_eval.env import Observation
from agent_budget_eval.option_aware import (
    OptionAwareCommitter,
    _match_option_clickable,
    extract_goal_options,
)


def _product_page_obs(goal: str, clickables: list[str]) -> Observation:
    text = f"Instruction: [SEP] {goal} [SEP] Buy Now"
    return Observation(
        text=text,
        image_urls=[],
        available_actions={"has_search_bar": False, "clickables": clickables},
    )


def test_extract_goal_options_color_size():
    obs_text = (
        "Instruction: [SEP] Find me machine wash men's t-shirts with long sleeve "
        "with color: black, and size: xx-large, and price lower than 60.00 dollars "
        "[SEP] Search"
    )
    opts = extract_goal_options(obs_text)
    assert opts["color"] == "black"
    assert opts["size"] == "xx-large"


def test_extract_goal_options_handles_compound_color():
    obs_text = (
        "Instruction: [SEP] Find me a thing with color: light blue, size: large "
        "[SEP] Search"
    )
    opts = extract_goal_options(obs_text)
    assert opts["color"] == "light blue"
    assert opts["size"] == "large"


def test_extract_goal_options_no_options():
    obs_text = "Instruction: [SEP] Find me a coffee table [SEP] Search"
    opts = extract_goal_options(obs_text)
    assert opts == {}


def test_match_option_exact_priority():
    out = _match_option_clickable(
        "xx-large",
        ["small", "medium", "xx-large", "3x-large"],
        set(),
    )
    assert out == "xx-large"


def test_match_option_skips_already_clicked():
    out = _match_option_clickable(
        "xx-large",
        ["xx-large", "3x-large"],
        already_clicked={"xx-large"},
    )
    assert out is None  # exact match was already clicked, no other "xx-large"


def test_match_option_substring_fallback():
    # goal says "country", clickable is "country style"
    out = _match_option_clickable(
        "country", ["black", "country style", "white"], set()
    )
    assert out == "country style"


def test_match_option_no_match_returns_none():
    out = _match_option_clickable("country", ["black", "white"], set())
    assert out is None


def test_committer_clicks_size_then_buy_now():
    c = OptionAwareCommitter()
    obs = _product_page_obs(
        goal="Find me a t-shirt with size: xx-large",
        clickables=["back to search", "buy now", "small", "xx-large"],
    )
    a1 = c.next_action(obs)
    assert a1 == "click[xx-large]"
    # Simulate: same page after click — committer should now go to buy_now.
    a2 = c.next_action(obs)
    assert a2 == "click[buy now]"


def test_committer_clicks_color_and_size_in_order():
    c = OptionAwareCommitter()
    obs = _product_page_obs(
        goal="Find me a t-shirt with color: black, and size: large",
        clickables=["back to search", "buy now", "black", "white", "small", "large"],
    )
    a1 = c.next_action(obs)
    assert a1 == "click[black]"
    a2 = c.next_action(obs)
    assert a2 == "click[large]"
    a3 = c.next_action(obs)
    assert a3 == "click[buy now]"


def test_committer_skips_unmatched_color():
    """If goal asks for `color: country` but the page only has black/white,
    the committer should give up on color and click buy_now (after addressing
    every other matchable spec)."""
    c = OptionAwareCommitter()
    obs = _product_page_obs(
        goal="Find me a t-shirt with color: country, and size: medium",
        clickables=["back to search", "buy now", "black", "white", "medium", "small"],
    )
    a1 = c.next_action(obs)
    # No exact "country" or substring match — should skip to size.
    assert a1 == "click[medium]"
    a2 = c.next_action(obs)
    assert a2 == "click[buy now]"


def test_committer_uses_search_when_no_search_bar_yet():
    obs = Observation(
        text="Instruction: [SEP] Find me red shoes [SEP] Search",
        image_urls=[],
        available_actions={"has_search_bar": True, "clickables": ["search"]},
    )
    c = OptionAwareCommitter()
    a = c.next_action(obs)
    assert a is not None
    assert a.startswith("search[")


def test_committer_clicks_first_asin_on_search_results():
    # WebShop ASINs are exactly 10 chars: B + 9 alphanumerics.
    obs = Observation(
        text="results [SEP] B012345678 [SEP] thing",
        image_urls=[],
        available_actions={
            "has_search_bar": False,
            "clickables": ["back to search", "next >", "b012345678", "b09abcdef0"],
        },
    )
    c = OptionAwareCommitter()
    a = c.next_action(obs)
    assert a == "click[b012345678]"


# Phase 3d-i: synonym + prefix-strip matcher tests.


def test_match_option_strips_xnj_prefix():
    out = _match_option_clickable(
        "xnj-tshirt334-gray", ["black", "gray", "light blue"], set()
    )
    assert out == "gray"


def test_match_option_strips_e_prefix():
    out = _match_option_clickable("e-purple", ["black", "purple", "white"], set())
    assert out == "purple"


def test_match_option_strips_z_prefix():
    out = _match_option_clickable(
        "z-dark khaki", ["dark khaki", "khaki", "black"], set()
    )
    assert out == "dark khaki"


def test_match_option_grey_to_gray_synonym():
    out = _match_option_clickable("heather grey", ["gray", "black", "white"], set())
    assert out == "gray"


def test_match_option_does_not_break_xx_large():
    # Regression: prefix-strip must not trigger on size names.
    out = _match_option_clickable(
        "xx-large", ["small", "medium", "xx-large", "3x-large"], set()
    )
    assert out == "xx-large"


def test_match_option_does_not_strip_to_already_clicked():
    out = _match_option_clickable(
        "xnj-tshirt334-gray", ["gray"], already_clicked={"gray"}
    )
    assert out is None
