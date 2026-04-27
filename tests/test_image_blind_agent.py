"""Tests for the image-blind ablation agent.

`ImageBlindAgent` is a `VanillaAgent` subclass that strips image content
blocks from the user message. The env-step budget loop is inherited
verbatim — these tests verify the inheritance path is intact and that the
image-stripping behaviour is unchanged.
"""
from __future__ import annotations

from types import SimpleNamespace
from typing import Callable

import pytest
import requests

from agent_budget_eval.agents.image_blind import ImageBlindAgent
from agent_budget_eval.env import Observation, WebShopEnv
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


class RecordingDummyClient:
    """Records every prompt the agent emits so tests can inspect content blocks."""

    def __init__(self, action_fn: Callable[[list[dict]], str]) -> None:
        self.action_fn = action_fn
        self.recorded_messages: list[list[dict]] = []
        self.chat = SimpleNamespace(
            completions=SimpleNamespace(create=self._create)
        )

    def _create(self, *, model: str, messages: list[dict], **_kwargs):
        self.recorded_messages.append(messages)
        text = self.action_fn(messages)
        return SimpleNamespace(
            choices=[SimpleNamespace(message=SimpleNamespace(content=text))],
            usage=SimpleNamespace(prompt_tokens=1, completion_tokens=1),
        )


def _user_content(messages: list[dict]) -> list[dict]:
    user = next(m for m in messages if m["role"] == "user")
    content = user["content"]
    if isinstance(content, str):
        return [{"type": "text", "text": content}]
    return content


# -- pure: image-stripping behaviour ---------------------------------------


def test_image_blind_strips_image_blocks_from_prompt():
    """Direct unit test of the override: with images in the observation, the
    user message should have *zero* image_url blocks (text block survives)."""
    env = object.__new__(WebShopEnv)
    client = RecordingDummyClient(action_fn=lambda _msgs: "search[x]")
    agent = ImageBlindAgent(env=env, client=client, env_step_budget=3)

    obs = Observation(
        text="results [SEP] B06Y3VLDFB [SEP] thing",
        image_urls=["http://img/a.jpg", "http://img/b.jpg"],
        available_actions={"has_search_bar": False, "clickables": ["b06y3vldfb"]},
    )
    msgs = agent._build_messages_for_step(obs, step=0)

    user_blocks = _user_content(msgs)
    image_blocks = [b for b in user_blocks if b.get("type") == "image_url"]
    text_blocks = [b for b in user_blocks if b.get("type") == "text"]
    assert image_blocks == [], "image-blind agent must drop image_url blocks"
    assert len(text_blocks) >= 1, "text payload must survive"
    assert "PAGE TEXT:" in text_blocks[0]["text"]


# -- env-step budget enforcement (inherited from VanillaAgent) -------------


def test_image_blind_no_commit_on_exhaust_kwarg():
    env = object.__new__(WebShopEnv)
    client = RecordingDummyClient(action_fn=lambda _msgs: "search[x]")
    with pytest.raises(TypeError):
        ImageBlindAgent(env=env, client=client, env_step_budget=3, commit_on_exhaust=True)


def test_image_blind_no_max_steps_kwarg():
    env = object.__new__(WebShopEnv)
    client = RecordingDummyClient(action_fn=lambda _msgs: "search[x]")
    with pytest.raises(TypeError):
        ImageBlindAgent(env=env, client=client, max_steps=3)


@bridge_required
def test_image_blind_terminates_at_env_step_budget():
    env = WebShopEnv()
    try:
        client = RecordingDummyClient(action_fn=lambda _msgs: "search[never_match_xyz]")
        agent = ImageBlindAgent(env=env, client=client, env_step_budget=3)
        ep = agent.run_episode(session="0")
        assert ep.env_step_count == 3
        assert ep.terminated_by == "budget_exhausted"
        assert ep.final_reward == 0.0
    finally:
        env.close()


@bridge_required
def test_image_blind_strips_images_in_real_episode():
    """End-to-end: every prompt the agent sent during a real episode against
    the bridge must contain zero image_url blocks (even on search-results
    pages where the catalog supplied multiple thumbnails)."""
    env = WebShopEnv()
    try:
        client = RecordingDummyClient(action_fn=lambda _msgs: "search[shoes]")
        agent = ImageBlindAgent(env=env, client=client, env_step_budget=2)
        agent.run_episode(session="0")
        assert len(client.recorded_messages) == 2
        for messages in client.recorded_messages:
            blocks = _user_content(messages)
            image_blocks = [b for b in blocks if b.get("type") == "image_url"]
            assert image_blocks == [], (
                f"image-blind agent leaked image blocks in a real episode: {blocks}"
            )
    finally:
        env.close()
