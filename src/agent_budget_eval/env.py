"""Multi-modal env wrapper for WebShop.

Sits on top of `WebShopBridgeClient` (thin HTTP wrapper) and adds the
project's first-class concept: an observation that carries both the text page
and the URLs of any product images visible on that page. Images are surfaced
by parsing ASINs out of the observation text and looking them up in the local
product catalog (`items_shuffle_1000.json`).

This is the abstraction Phase 0d's vanilla agent and Phase 1+'s budget-tracking
layer build on. Image *fetching* is deferred to the caller — the env hands out
URLs so the agent can decide whether to actually load each one.
"""
from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

from .env_client import StepResult, WebShopBridgeClient


# WebShop ASINs are 10 chars: 'B' + 9 alphanumerics, all uppercase.
_ASIN_RE = re.compile(r"\bB[A-Z0-9]{9}\b")
# Lowercase ASIN appearing inside a click action — WebShop emits clickables
# in lowercase, so `click[b094rbns2k]` is how the agent navigates into a
# product page. Used to track the focused ASIN, since the product-page
# observation text does not echo the ASIN — only the product name.
_CLICK_ASIN_RE = re.compile(r"^click\[(b[a-z0-9]{9})\]\s*$", re.IGNORECASE)

# Default points at the small dataset that scripts/setup_webshop.sh installs.
_DEFAULT_CATALOG = Path(
    os.environ.get(
        "WEBSHOP_CATALOG_PATH",
        "/mnt/ddn/prod-runs/thyun.park/src/WebShop/data/items_shuffle_1000.json",
    )
)


@dataclass(frozen=True)
class Observation:
    text: str
    image_urls: list[str] = field(default_factory=list)
    available_actions: dict = field(default_factory=dict)


@dataclass(frozen=True)
class StepInfo:
    reward: float
    done: bool
    info: Optional[dict] = None


def _load_catalog(path: Path) -> dict[str, list[str]]:
    if not path.exists():
        return {}
    with path.open() as f:
        items = json.load(f)
    catalog: dict[str, list[str]] = {}
    for item in items:
        asin = item.get("asin")
        images = item.get("images") or []
        if asin and images:
            catalog[asin] = list(images)
    return catalog


def _extract_image_urls(
    observation: str, catalog: dict[str, list[str]], per_asin_limit: int = 1
) -> list[str]:
    """Return the catalog images for ASINs visible in `observation`.

    On a product page only one ASIN is referenced, and we surface up to its
    first `per_asin_limit` images. On a search-results page multiple ASINs are
    listed and we surface one image per result (so the agent can scan
    thumbnails). Order of appearance in the text is preserved.
    """
    seen_asins: list[str] = []
    for asin in _ASIN_RE.findall(observation):
        if asin in catalog and asin not in seen_asins:
            seen_asins.append(asin)
    urls: list[str] = []
    for asin in seen_asins:
        urls.extend(catalog[asin][:per_asin_limit])
    return urls


class WebShopEnv:
    """High-level env: bridge HTTP client + catalog-driven image surfacing."""

    def __init__(
        self,
        client: Optional[WebShopBridgeClient] = None,
        catalog_path: Optional[Path] = None,
    ) -> None:
        self.client = client or WebShopBridgeClient()
        path = Path(catalog_path) if catalog_path is not None else _DEFAULT_CATALOG
        self._catalog = _load_catalog(path)
        self._catalog_path = path
        # The most recently clicked ASIN, used as the image fallback on a
        # product page (whose observation text does not echo the ASIN).
        self._focused_asin: Optional[str] = None

    @property
    def catalog_size(self) -> int:
        return len(self._catalog)

    def _wrap(self, text: str, available_actions: dict) -> Observation:
        urls = _extract_image_urls(text, self._catalog)
        if not urls and self._focused_asin and self._focused_asin in self._catalog:
            urls = self._catalog[self._focused_asin][:1]
        return Observation(text=text, image_urls=urls, available_actions=available_actions)

    def _track_focus(self, action: str) -> None:
        m = _CLICK_ASIN_RE.match(action.strip())
        if m:
            self._focused_asin = m.group(1).upper()
        elif action.strip().lower() == "click[back to search]":
            self._focused_asin = None

    def info(self) -> dict:
        return {**self.client.info(), "catalog_size": self.catalog_size, "catalog_path": str(self._catalog_path)}

    def reset(
        self,
        session: Optional[str] = None,
        instruction_text: Optional[str] = None,
    ) -> Observation:
        self._focused_asin = None
        r = self.client.reset(session=session, instruction_text=instruction_text)
        return self._wrap(r["observation"], r["available_actions"])

    def step(self, action: str) -> tuple[Observation, StepInfo]:
        self._track_focus(action)
        r: StepResult = self.client.step(action)
        return (
            self._wrap(r.observation, r.available_actions),
            StepInfo(reward=r.reward, done=r.done, info=r.info),
        )

    def close(self) -> None:
        self.client.close()
