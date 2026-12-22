"""Minimal browser bridge for HARRY. It exposes chat only; no OS/tool execution."""
from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

ROOT = Path(__file__).resolve().parent
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434").rstrip("/")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3.1")

app = FastAPI(title="HARRY Browser Assistant", version="0.1.0")


class Message(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(min_length=1, max_length=12000)


class ChatRequest(BaseModel):
    messages: list[Message] = Field(min_length=1, max_length=30)


@app.get("/")
def home():
    return FileResponse(ROOT / "index.html")


@app.get("/api/health")
def health():
    request = urllib.request.Request(f"{OLLAMA_BASE_URL}/api/tags", method="GET")
    try:
        with urllib.request.urlopen(request, timeout=4) as response:
            data = json.loads(response.read().decode("utf-8"))
        models = [item.get("name", "") for item in data.get("models", [])]
        return {
            "status": "connected",
            "model": OLLAMA_MODEL,
            "model_available": any(name == OLLAMA_MODEL or name.startswith(OLLAMA_MODEL + ":") for name in models),
            "ollama_url": OLLAMA_BASE_URL,
        }
    except Exception:
        return {
            "status": "not_connected",
            "model": OLLAMA_MODEL,
            "model_available": False,
            "hint": "Start Ollama where this server can reach it, then set OLLAMA_BASE_URL and OLLAMA_MODEL.",
        }


@app.post("/api/chat")
def chat(payload: ChatRequest):
    messages = [
        {
            "role": "system",
            "content": (
                "You are HARRY, a helpful personal assistant. "
                "Reply naturally and clearly. Support Telugu, English, and Hindi; "
                "follow the language used by the user. "
                "This browser preview can answer questions only. It cannot execute "
                "computer commands, change files, access the camera, or perform actions."
            ),
        }
    ]
    messages.extend({"role": item.role, "content": item.content} for item in payload.messages)
    body = json.dumps({"model": OLLAMA_MODEL, "messages": messages, "stream": False}).encode()
    request = urllib.request.Request(
        f"{OLLAMA_BASE_URL}/api/chat",
        data=body,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=120) as response:
            data = json.loads(response.read().decode("utf-8"))
        return {"reply": data.get("message", {}).get("content", "").strip(), "model": OLLAMA_MODEL}
    except urllib.error.URLError as exc:
        raise HTTPException(
            status_code=503,
            detail="Ollama is not reachable from this Codespace. Configure OLLAMA_BASE_URL to a reachable Ollama server.",
        ) from exc
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Model request failed: {exc}") from exc
