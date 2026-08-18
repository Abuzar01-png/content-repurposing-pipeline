"""Format strategy: decide which formats fit the source content.

Reads the source and returns a dict of booleans indicating which derivative
formats to produce, plus the strongest quote to feature on the visual card.
"""
from __future__ import annotations

import json
from typing import Any

from .config import NAVY, STEEL  # noqa: F401  (kept for visual consistency)
from .llm import generate_json
from .intake import Source


def _default_strategy(source: Source) -> dict[str, Any]:
    """Heuristic fallback used when no LLM is available."""
    words = source.word_count
    text_lc = source.text.lower()

    has_list = any(m in text_lc for m in ("\n- ", "\n* ", " 1. ", " 2. ", "firstly", "steps:"))
    # Listicles and how-to pieces work well as carousels.
    carousel = has_list or 400 <= words <= 2500

    # Opinion / argumentative / strong-position pieces suit X threads.
    opinion = any(m in text_lc for m in ("i think", "in my opinion", "we should", "the reality is",
                                         "argu", "why", "the truth", "no doubt", "believe"))

    return {
        "linkedin": True,          # most broadly useful
        "x_thread": bool(opinion) or words >= 400,
        "instagram": True,         # visual + caption works for almost anything
        "carousel": bool(carousel),
        "quote": words >= 80,      # need enough prose to pick a strong line
    }


_STRATEGY_PROMPT = """You are a content repurposing strategist. Given the source below, decide which
output formats are genuinely appropriate — not everything suits every format.

FORMATS:
- linkedin: professional long-form post (hook, insight, 1-2 CTAs). Suits opinion, insights, career/industry topics.
- x_thread: 3-5 punchy tweets. Suits controversial takes, arguments, listicles, strong opinions.
- instagram: visual-first caption 150-300 chars with hashtags + emoji. Suits lifestyle, aspirational, quotable, visual content.
- carousel: multi-slide script (intro, steps/points, outro). Suits listicles, how-to, step-by-step, ranked lists.
- quote: a single reusable pull-quote for an image card. Only if there is a strong, self-contained line.

Extract STRONGEST_QUOTE: the single most quotable, self-contained sentence/phrase from the source
(not a summary — an exact or near-exact vivid line). Include source attribution.

Source title: {title}
Source text:
{text}

Return ONLY JSON:
{{
  "formats": {{"linkedin": bool, "x_thread": bool, "instagram": bool, "carousel": bool, "quote": bool}},
  "strongest_quote": "exact quote text",
  "quote_attribution": "source / author"
}}
"""


def analyze(source: Source) -> dict[str, Any]:
    """Decide which formats fit, plus the strongest quote."""
    prompt = _STRATEGY_PROMPT.format(title=source.title, text=source.text[:6000])
    data = generate_json(prompt, max_tokens=800)

    if not data:
        return _default_strategy(source)

    fmts = data.get("formats")
    if not isinstance(fmts, dict):
        return _default_strategy(source)

    bol = _as_bools(fmts)
    quote = str(data.get("strongest_quote") or "").strip()
    attribution = str(data.get("quote_attribution") or "").strip()

    out = {
        "linkedin": bol.get("linkedin", True),
        "x_thread": bol.get("x_thread", True),
        "instagram": bol.get("instagram", True),
        "carousel": bol.get("carousel", True),
        "quote": bol.get("quote", True),
    }
    out["strongest_quote"] = quote or _pick_quote(source, out["quote"])
    out["quote_attribution"] = attribution or source.title
    return out


def _as_bools(mapping: dict) -> dict[str, bool]:
    out = {}
    for k, v in mapping.items():
        if isinstance(v, bool):
            out[str(k)] = v
        elif isinstance(v, str):
            out[str(k)] = v.lower() in ("true", "yes", "1")
    return out


def _punchiness(sentence: str) -> int:
    """Heuristic score preferring shorter, concrete, lower-case-balanced lines."""
    words = sentence.split()
    return int(20 <= len(sentence) <= 110) * 5 - len(sentence) // 10 - len(words)


def _pick_quote(source: Source, enabled: bool) -> str:
    """Deterministically pick a plausible pull-quote from the source."""
    if not enabled:
        return ""
    sentences = source.text.replace("\n", " ").split(". ")
    # Prefer a vivid, mid-length sentence.
    candidates = [s.strip(" ") for s in sentences if 12 <= len(s) <= 140]
    candidates.sort(key=lambda s: _punchiness(s), reverse=True)
    if candidates:
        return candidates[0].rstrip(".")
    big = " ".join(source.text.split())[:120]
    return big.rstrip() if big else source.title
