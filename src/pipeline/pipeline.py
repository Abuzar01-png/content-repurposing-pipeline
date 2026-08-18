"""Orchestrator: intake -> analyze -> generate artifacts -> manifest.

Builds a complete multi-format content pack for a single source.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from . import analyze, audio, intake, manifest, textgen, visual
from .config import get_settings


@dataclass
class PackResult:
    pack_id: str
    pack_dir: Path
    source: intake.Source
    strategy: dict[str, Any]
    artifacts: list[dict[str, Any]] = field(default_factory=list)

    @property
    def manifest_path(self) -> Path:
        return self.pack_dir / "manifest.json"


def build_pack(raw_input: str, *, quiet: bool = False) -> PackResult:
    """Run the full pipeline on a URL or pasted text. Returns a PackResult."""
    s = get_settings()

    # 1. Intake
    src = intake.ingest(raw_input)
    if not src.text.strip():
        raise ValueError("Source produced no usable text.")

    # 2. Pack folder
    pack_id = manifest.generate_pack_id(src.title)
    pack_dir = s.artifacts_dir / pack_id
    pack_dir.mkdir(parents=True, exist_ok=True)

    artifacts: list[dict[str, Any]] = []
    artifacts.append(manifest.build_artifact_entry(
        "source", intake.save_source(src, pack_dir)))

    # 3. Strategy
    strategy = analyze.analyze(src)
    _log(quiet, f"[1/6] intake: {src.title} ({src.word_count} words), URL={src.url or 'pasted'}")

    # 4. Text artifacts
    _log(quiet, "[2/6] generating LinkedIn post")
    post_li = textgen.gen_linkedin(src)
    (pack_dir / "post_linkedin.md").write_text(post_li, encoding="utf-8")
    artifacts.append(manifest.build_artifact_entry("post_linkedin", pack_dir / "post_linkedin.md"))

    _log(quiet, "[3/6] generating X thread")
    tweets = textgen.gen_x_thread(src)
    (pack_dir / "post_x.md").write_text("\n\n".join(tweets), encoding="utf-8")
    artifacts.append(manifest.build_artifact_entry("post_x", pack_dir / "post_x.md"))

    _log(quiet, "[4/6] generating Instagram caption")
    caption, hashtags = textgen.gen_instagram(src)
    (pack_dir / "post_ig.md").write_text(f"{caption}\n\n{hashtags}\n", encoding="utf-8")
    artifacts.append(manifest.build_artifact_entry("post_ig", pack_dir / "post_ig.md"))

    _log(quiet, "[4.5/6] generating carousel script")
    slides = textgen.gen_carousel(src)
    carousel_md = "\n".join(f"{i}. {sd['headline']} — {sd['support']}".rstrip(" — ")
                            for i, sd in enumerate(slides, 1))
    (pack_dir / "carousel.md").write_text(carousel_md, encoding="utf-8")
    artifacts.append(manifest.build_artifact_entry("carousel", pack_dir / "carousel.md"))

    # 5. Visual artifact (quote card)
    quote = strategy.get("strongest_quote") or src.title
    attribution = strategy.get("quote_attribution") or src.title
    _log(quiet, "[5/6] rendering quote card")
    card_path = visual.render_quote_card(quote, attribution, src.title, pack_dir / "card.png")
    card_size = card_path.exists() and card_path.stat().st_size or 0
    artifacts.append(manifest.build_artifact_entry(
        "card", card_path, status="ok" if card_size else "error",
        extra={"bytes": card_size}))

    # 6. Audio artifact
    _log(quiet, "[6/6] generating audio summary (Edge TTS)")
    script = textgen.gen_audio_script(src)
    (pack_dir / "audio_script.txt").write_text(script, encoding="utf-8")
    try:
        audio_path = audio.generate_audio(script, pack_dir / "audio.mp3")
        bytes_ = audio_path.stat().st_size
        artifacts.append(manifest.build_artifact_entry(
            "audio", audio_path, status="ok", extra={"bytes": bytes_}))
    except Exception as exc:  # noqa: BLE001
        _log(False, f"[audio] FAILED: {exc}")
        artifacts.append(manifest.build_artifact_entry("audio", pack_dir / "audio.mp3", status=f"error: {exc}"))

    # 7. Manifest
    manifest.write_manifest(pack_dir, source_url=src.url, title=src.title,
                            artifacts=artifacts, strategy=strategy)

    result = PackResult(pack_id=pack_id, pack_dir=pack_dir, source=src,
                        strategy=strategy, artifacts=artifacts)
    _log(quiet, f"pack complete -> {pack_dir}")
    return result


def _log(quiet: bool, msg: str) -> None:
    if not quiet:
        print(msg)
