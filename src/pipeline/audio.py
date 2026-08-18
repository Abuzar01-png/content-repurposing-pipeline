"""Audio summary generation via Edge TTS.

Converts the spoken-word script (from textgen) into an MP3 in the pack folder.
"""
from __future__ import annotations

import asyncio
from pathlib import Path

import edge_tts

from .config import get_settings


async def _synth(text: str, output_path: Path, voice: str) -> None:
    out = str(output_path)
    communicate = edge_tts.Communicate(text, voice)
    await communicate.save(out)


def generate_audio(
    script_text: str,
    output_path: Path,
    voice: str | None = None,
) -> Path:
    """Generate an MP3 from the script. Returns the path to the MP3.

    Raises RuntimeError if synthesis fails (e.g. no network to Edge).
    """
    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)

    v = voice or get_settings().tts_voice
    # Edge TTS is async; run its event loop to completion synchronously here.
    asyncio.run(_synth(script_text, out, v))

    if not out.exists() or out.stat().st_size == 0:
        raise RuntimeError("Edge TTS produced no audio output.")
    return out
