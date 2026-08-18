"""Manifest & packaging.

Creates a JSON manifest for each pack and provides the list_packs command to
view all generated packs.
"""
from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def generate_pack_id(title: str) -> str:
    """Create a filesystem-safe, dated pack id from a title."""
    slug = re.sub(r"[^a-z0-9]+", "_", title.strip().lower()).strip("_")
    slug = re.sub(r"_+", "_", slug)[:40] or "untitled"
    ts = datetime.now().strftime("%Y%m%d")
    return f"{ts}_{slug}"


def write_manifest(
    pack_dir: Path,
    *,
    source_url: str,
    title: str,
    artifacts: list[dict[str, Any]],
    strategy: dict[str, Any] | None = None,
) -> Path:
    """Write (or update) manifest.json for a pack. Returns the manifest path."""
    manifest_path = pack_dir / "manifest.json"
    manifest: dict[str, Any] = {}
    if manifest_path.exists():
        try:
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        except Exception:
            manifest = {}

    manifest.update(
        {
            "source_url": source_url,
            "title": title,
            "created_at": manifest.get("created_at", _now()),
            "updated_at": _now(),
            "artifacts": artifacts,
        }
    )
    if strategy:
        quote_text = strategy.get("strongest_quote", "")
        attribution = strategy.get("quote_attribution", "")
        manifest["strategy"] = {k: v for k, v in strategy.items()
                                if not k.startswith(("strongest_quote", "quote_"))}
        manifest["quote"] = {"text": quote_text or "",
                             "attribution": attribution or ""}

    manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    return manifest_path


def build_artifact_entry(atype: str, path: Path, status: str = "ok", extra: dict | None = None) -> dict:
    """Standard artifact entry for the manifest."""
    entry: dict[str, Any] = {
        "type": atype,
        "path": str(path.resolve()),
        "status": status,
        "generated_at": _now(),
    }
    if extra:
        entry.update(extra)
    return entry


def list_packs(artifacts_dir: Path) -> list[dict[str, Any]]:
    """Return a summary of every pack (folder) under the artifacts dir."""
    packs: list[dict[str, Any]] = []
    if not artifacts_dir.exists():
        return packs

    for folder in sorted(artifacts_dir.iterdir(), reverse=True):
        if not folder.is_dir():
            continue
        manifest_path = folder / "manifest.json"
        if not manifest_path.exists():
            continue
        try:
            meta = json.loads(manifest_path.read_text(encoding="utf-8"))
        except Exception:
            continue

        artifacts = meta.get("artifacts", [])
        packs.append(
            {
                "pack_id": folder.name,
                "title": meta.get("title", ""),
                "source_url": meta.get("source_url", ""),
                "created_at": meta.get("created_at", ""),
                "num_artifacts": len(artifacts),
                "artifact_types": sorted({a.get("type", "?") for a in artifacts}),
            }
        )
    return packs


def render_pack_list(packs: list[dict[str, Any]]) -> str:
    """Human-friendly rendering of the pack list for the CLI."""
    if not packs:
        return "No packs found."
    lines = ["PACK_ID | TITLE | #ARTIFACTS | TYPES | CREATED"]
    lines.append("-" * 80)
    for p in packs:
        types = ", ".join(p["artifact_types"])
        lines.append(
            f"{p['pack_id']} | {p['title'][:34]} | {p['num_artifacts']} | {types[:40]} | {p['created_at'][:10]}"
        )
    return "\n".join(lines)
