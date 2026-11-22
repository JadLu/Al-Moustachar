"""Minimal OpenAI-compatible chat client (OpenRouter by default) + tiny .env loader.

Configure in `.env` (git-ignored):
    AL_MOUSTACHAR_LLM_API_KEY=...        (or OPENROUTER_API_KEY)
    AL_MOUSTACHAR_LLM_MODEL=...          (required; model id as the provider names it)
    AL_MOUSTACHAR_LLM_BASE_URL=...       (optional; default https://openrouter.ai/api/v1; any OpenAI-compatible server)
Without key+model the system runs in extractive mode (retrieved passages, no generation).
"""
from __future__ import annotations

import os
import time
from dataclasses import dataclass
from pathlib import Path

import httpx

REPO_ROOT = Path(__file__).resolve().parents[2]


def load_env(path: Path = REPO_ROOT / ".env") -> None:
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


@dataclass
class LLMResult:
    text: str
    model: str
    latency_ms: int
    prompt_tokens: int | None
    completion_tokens: int | None


class LLMError(RuntimeError):
    pass


class LLMClient:
    def __init__(self, api_key: str, model: str, base_url: str, timeout: float = 60.0, max_retries: int = 1):
        self.api_key, self.model, self.base_url = api_key, model, base_url.rstrip("/")
        self.timeout, self.max_retries = timeout, max_retries

    @classmethod
    def from_env(cls) -> "LLMClient | None":
        load_env()
        key = os.environ.get("AL_MOUSTACHAR_LLM_API_KEY") or os.environ.get("OPENROUTER_API_KEY")
        model = os.environ.get("AL_MOUSTACHAR_LLM_MODEL")
        if not (key and model):
            return None
        return cls(key, model, os.environ.get("AL_MOUSTACHAR_LLM_BASE_URL", "https://openrouter.ai/api/v1"))

    def chat(self, messages: list[dict], *, temperature: float = 0.1, max_tokens: int = 900) -> LLMResult:
        body = {"model": self.model, "messages": messages, "temperature": temperature, "max_tokens": max_tokens}
        headers = {"Authorization": f"Bearer {self.api_key}"}
        last: Exception | None = None
        for attempt in range(self.max_retries + 1):  # bounded retries (cahier §10.1)
            t0 = time.time()
            try:
                r = httpx.post(f"{self.base_url}/chat/completions", json=body, headers=headers, timeout=self.timeout)
                if r.status_code in (429, 500, 502, 503, 504) and attempt < self.max_retries:
                    time.sleep(1.5 * (attempt + 1))
                    continue
                r.raise_for_status()
                data = r.json()
                usage = data.get("usage") or {}
                return LLMResult(
                    text=(data["choices"][0]["message"]["content"] or "").strip(),
                    model=data.get("model", self.model),
                    latency_ms=int((time.time() - t0) * 1000),
                    prompt_tokens=usage.get("prompt_tokens"),
                    completion_tokens=usage.get("completion_tokens"),
                )
            except (httpx.HTTPError, KeyError, IndexError, ValueError) as e:
                last = e
        # Do not leak the key or response body into logs/UI: report the exception type only.
        raise LLMError(f"LLM call failed ({type(last).__name__})")
