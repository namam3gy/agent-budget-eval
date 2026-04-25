"""HTTP client for the WebShop bridge server (scripts/webshop_server.py).

The bridge runs in WebShop's own Python 3.9 uv venv (`/mnt/ddn/prod-runs/thyun.park/src/WebShop/.venv/`)
because WebShop's pinned 2022-era deps (`torch==1.11.0`, `transformers==4.19.2`)
cannot share a venv with our Qwen2.5-VL stack. This module is the project-side
counterpart: thin requests-based client that exposes the env as plain methods.

Phase 0c will wrap this client into the full (text obs, image obs, action space,
reward, done) interface used by the budget-tracking agent.
"""
from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Any, Optional

import requests


DEFAULT_BASE_URL = os.environ.get("WEBSHOP_BRIDGE_URL", "http://127.0.0.1:8765")


@dataclass
class StepResult:
    observation: str
    reward: float
    done: bool
    info: Optional[dict]
    available_actions: dict


class WebShopBridgeClient:
    """Talks to the FastAPI bridge that wraps WebAgentTextEnv."""

    def __init__(self, base_url: str = DEFAULT_BASE_URL, timeout: float = 30.0) -> None:
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout

    def info(self) -> dict:
        r = requests.get(f"{self.base_url}/info", timeout=self.timeout)
        r.raise_for_status()
        return r.json()

    def reset(self, session: Optional[str] = None, instruction_text: Optional[str] = None) -> dict:
        payload: dict[str, Any] = {}
        if session is not None:
            payload["session"] = session
        if instruction_text is not None:
            payload["instruction_text"] = instruction_text
        r = requests.post(f"{self.base_url}/reset", json=payload, timeout=self.timeout)
        r.raise_for_status()
        return r.json()

    def step(self, action: str) -> StepResult:
        r = requests.post(f"{self.base_url}/step", json={"action": action}, timeout=self.timeout)
        r.raise_for_status()
        d = r.json()
        return StepResult(
            observation=d["observation"],
            reward=float(d["reward"]),
            done=bool(d["done"]),
            info=d.get("info"),
            available_actions=d["available_actions"],
        )

    def close(self) -> None:
        requests.post(f"{self.base_url}/close", timeout=self.timeout).raise_for_status()
