"""LLM access for text artifact generation.

Talks to DeepSeek's native OpenAI-compatible endpoint (this user's key is a
DeepSeek key — it works against https://api.deepseek.com and FAILS against
OpenRouter). When no key is available or the call fails, falls back to
deterministic local generation so the pipeline is always runnable and testable.
"""
from __future__ import annotations

import json
import re
from typing import Optional

import httpx

from .config import get_settings


def generate_text(
    prompt: str,
    *,
    system: Optional[str] = None,
    max_tokens: int = 1200,
    temperature: float = 0.8,
    fallback: str = "",
) -> str:
    """Call the LLM and return the text. If anything fails, return ``fallback``."""
    s = get_settings()
    if not s.has_llm_key:
        return fallback

    messages = []
    if system:
        messages.append({"role": "system", "content": system})
    messages.append({"role": "user", "content": prompt})

    payload = {
        "model": s.llm_model,
        "messages": messages,
        "temperature": temperature,
        "max_tokens": max_tokens,
        "stream": False,
    }
    headers = {
        "Authorization": f"Bearer {s.deepseek_api_key}",
        "Content-Type": "application/json",
    }

    try:
        resp = httpx.post(s.llm_base_url, json=payload, headers=headers, timeout=90)
        resp.raise_for_status()
        data = resp.json()
        content = data["choices"][0]["message"]["content"]
        return content.strip()
    except Exception as exc:  # noqa: BLE001 - degrade gracefully
        print(f"[llm] call failed ({type(exc).__name__}): {exc}")
        return fallback


def generate_json(prompt: str, *, max_tokens: int = 900) -> dict:
    """Ask the model for a JSON object, parsing it robustly. Falls back to {}."""
    system = (
        "You are a precise content strategist. Return ONLY valid JSON. "
        "No prose, no markdown fences, no commentary."
    )
    raw = generate_text(prompt, system=system, max_tokens=max_tokens, temperature=0.4)
    cleaned = re.sub(r"```(?:json)?", "", raw).strip()
    match = re.search(r"\{.*\}", cleaned, re.DOTALL)
    if not match:
        return {}
    try:
        return json.loads(match.group(0))
    except Exception:
        return {}
