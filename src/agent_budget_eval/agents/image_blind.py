"""Image-blind ablation: vanilla agent that drops all `image_url` blocks.

Phase 2d test of heritage prediction ㉒ ("vanilla abstention is image-content
blind"). On WebShop there is no abstain action, so the operational test is:
*does the agent's action sequence change when we strip the images?* If
behavior is unchanged, the model wasn't using the visual modality on this
task — exactly the WebShop translation of ㉒.

Same `VanillaAgent` machinery, just one prompt-construction tweak: keep the
text block, drop the `image_url` blocks.
"""
from __future__ import annotations

from ..env import Observation
from .vanilla import VanillaAgent


class ImageBlindAgent(VanillaAgent):
    def _build_messages_for_step(self, obs: Observation, step: int) -> list[dict]:
        msgs = super()._build_messages_for_step(obs, step)
        msgs[1]["content"] = [c for c in msgs[1]["content"] if c.get("type") == "text"]
        return msgs
