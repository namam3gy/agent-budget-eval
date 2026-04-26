"""HTTP bridge for the WebShop env (princeton-nlp/WebShop).

Runs in WebShop's own Python 3.9 uv venv at /mnt/ddn/prod-runs/thyun.park/src/WebShop/.venv/.
The agent_budget_eval project (Python 3.11) talks to this over HTTP — see
src/agent_budget_eval/env_client.py.

Start with:
    cd /mnt/ddn/prod-runs/thyun.park/src/WebShop
    JAVA_HOME=$(pwd)/jdk-11 PATH=$(pwd)/jdk-11/bin:$PATH \
        ./.venv/bin/python /mnt/ddn/prod-runs/thyun.park/src/agent_budget_eval/scripts/webshop_server.py

Endpoints:
    GET  /info             → env metadata
    POST /reset            → start a new episode
    POST /step             → take an action
    POST /close            → release env resources
"""
from __future__ import annotations

import os
import sys
from typing import Any, Optional

# Make sure we can import web_agent_site even if PWD is elsewhere.
WEBSHOP_ROOT = os.environ.get(
    "WEBSHOP_ROOT", "/mnt/ddn/prod-runs/thyun.park/src/WebShop"
)
if WEBSHOP_ROOT not in sys.path:
    sys.path.insert(0, WEBSHOP_ROOT)

# Java is required by pyserini at env init time.
os.environ.setdefault("JAVA_HOME", os.path.join(WEBSHOP_ROOT, "jdk-11"))
os.environ["PATH"] = os.path.join(os.environ["JAVA_HOME"], "bin") + os.pathsep + os.environ.get("PATH", "")

import gym  # noqa: E402
from fastapi import FastAPI, HTTPException  # noqa: E402
from pydantic import BaseModel  # noqa: E402

from web_agent_site.envs import WebAgentTextEnv  # noqa: E402,F401  (registers gym id)
from web_agent_site.utils import DEBUG_PROD_SIZE  # noqa: E402


class ResetReq(BaseModel):
    session: Optional[str] = None
    instruction_text: Optional[str] = None


class StepReq(BaseModel):
    action: str


app = FastAPI(title="WebShop bridge", version="0.1.0")
_env: Optional[Any] = None


def _ensure_env() -> Any:
    global _env
    if _env is None:
        _env = gym.make(
            "WebAgentTextEnv-v0",
            observation_mode="text",
            num_products=DEBUG_PROD_SIZE,
        )
    return _env


@app.get("/info")
def info() -> dict:
    env = _ensure_env()
    return {
        "webshop_root": WEBSHOP_ROOT,
        "observation_mode": "text",
        "debug_prod_size": DEBUG_PROD_SIZE,
        "num_goals": getattr(env, "num_goals", None),
    }


@app.post("/reset")
def reset(req: ResetReq) -> dict:
    env = _ensure_env()
    env.reset(session=req.session, instruction_text=req.instruction_text)
    return {
        "observation": env.observation,
        "available_actions": env.get_available_actions(),
        "session": getattr(env, "session", None),
    }


@app.post("/step")
def step(req: StepReq) -> dict:
    env = _ensure_env()
    if _env is None:
        raise HTTPException(status_code=409, detail="env not reset")
    try:
        obs, reward, done, info = env.step(req.action)
        try:
            available_actions = env.get_available_actions()
        except Exception as e:
            available_actions = {"has_search_bar": False, "clickables": []}
            info = dict(info) if info else {}
            info["available_actions_error"] = repr(e)
    except Exception as e:
        # WebShop has known fragility on some product pages (e.g.
        # KeyError: 'options'). Convert internal env errors to a
        # graceful done-with-reward-0 so the sweep doesn't lose tasks.
        try:
            obs = env.observation
        except Exception:
            obs = ""
        return {
            "observation": obs,
            "reward": 0.0,
            "done": True,
            "info": {"env_error": repr(e), "terminated_by": "env_error"},
            "available_actions": {"has_search_bar": False, "clickables": []},
        }
    return {
        "observation": obs,
        "reward": reward,
        "done": done,
        "info": info,
        "available_actions": available_actions,
    }


@app.post("/close")
def close() -> dict:
    global _env
    if _env is not None:
        _env.close()
        _env = None
    return {"ok": True}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        app,
        host=os.environ.get("WEBSHOP_BRIDGE_HOST", "127.0.0.1"),
        port=int(os.environ.get("WEBSHOP_BRIDGE_PORT", "8765")),
        log_level="info",
    )
