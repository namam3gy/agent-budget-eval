"""Pure tests for the vanilla agent's helpers.

Live-vllm tests live in their own file (not yet written) and require both
the bridge and the vllm server to be running.
"""
from __future__ import annotations

from agent_budget_eval.agents.vanilla import (
    SYSTEM_PROMPT,
    _build_messages,
    _format_user_text,
    _parse_action,
    _safe_fallback,
)
from agent_budget_eval.env import Observation


# -- _parse_action ----------------------------------------------------------


def test_parse_action_search():
    assert _parse_action("search[shoes]") == "search[shoes]"


def test_parse_action_click():
    assert _parse_action("click[b094rbns2k]") == "click[b094rbns2k]"


def test_parse_action_handles_extra_text():
    # Model sometimes leaks rationale despite the prompt — still recover the action.
    assert _parse_action("Sure, I will search[shoes].") == "search[shoes]"
    assert _parse_action("My choice: click[buy now]") == "click[buy now]"


def test_parse_action_case_insensitive_lowercases_verb():
    assert _parse_action("Click[b094rbns2k]") == "click[b094rbns2k]"
    assert _parse_action("SEARCH[shoes]") == "search[shoes]"


def test_parse_action_tolerates_whitespace():
    assert _parse_action("click[ buy now ]") == "click[buy now]"


def test_parse_action_returns_none_on_garbage():
    assert _parse_action("I'm not sure what to do") is None
    assert _parse_action("") is None


# -- _safe_fallback ---------------------------------------------------------


def test_safe_fallback_prefers_back_to_search():
    obs = Observation(
        text="...",
        image_urls=[],
        available_actions={
            "has_search_bar": False,
            "clickables": ["back to search", "< prev", "buy now"],
        },
    )
    assert _safe_fallback(obs) == "click[back to search]"


def test_safe_fallback_searches_when_search_bar_present():
    obs = Observation(
        text="...",
        image_urls=[],
        available_actions={"has_search_bar": True, "clickables": ["search"]},
    )
    assert _safe_fallback(obs).startswith("search[")


def test_safe_fallback_clicks_first_when_no_back():
    obs = Observation(
        text="...",
        image_urls=[],
        available_actions={
            "has_search_bar": False,
            "clickables": ["b09xxxxxxx", "next >"],
        },
    )
    assert _safe_fallback(obs) == "click[b09xxxxxxx]"


# -- prompt assembly --------------------------------------------------------


def test_format_user_text_lists_clickables_and_search_flag():
    obs = Observation(
        text="WebShop [SEP] Instruction: [SEP] find me X [SEP] Search",
        image_urls=[],
        available_actions={"has_search_bar": True, "clickables": ["search"]},
    )
    text = _format_user_text(obs)
    assert "PAGE TEXT:" in text
    assert "find me X" in text
    assert "CLICKABLES: search" in text
    assert "HAS_SEARCH_BAR: yes" in text


def test_build_messages_emits_one_image_block_per_url():
    obs = Observation(
        text="results [SEP] B06Y3VLDFB [SEP] thing",
        image_urls=["http://img/a.jpg", "http://img/b.jpg"],
        available_actions={"has_search_bar": False, "clickables": ["b06y3vldfb"]},
    )
    msgs = _build_messages(obs)
    assert len(msgs) == 2
    assert msgs[0]["role"] == "system"
    assert msgs[0]["content"] == SYSTEM_PROMPT
    assert msgs[1]["role"] == "user"
    image_blocks = [c for c in msgs[1]["content"] if c["type"] == "image_url"]
    assert len(image_blocks) == 2
    assert image_blocks[0]["image_url"]["url"] == "http://img/a.jpg"


def test_build_messages_text_only_when_no_images():
    obs = Observation(
        text="WebShop [SEP] Instruction: [SEP] x [SEP] Search",
        image_urls=[],
        available_actions={"has_search_bar": True, "clickables": ["search"]},
    )
    msgs = _build_messages(obs)
    image_blocks = [c for c in msgs[1]["content"] if c["type"] == "image_url"]
    assert image_blocks == []
