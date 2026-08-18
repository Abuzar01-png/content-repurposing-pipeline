#!/usr/bin/env python
"""Command-line interface for the Content Repurposing Pipeline.

Usage:
  python cli.py build <url-or-text>   Build a complete content pack from a source.
  python cli.py list                  List all generated packs.
  python cli.py pack <pack_id>        Show artifact paths/summary for one pack.

Examples:
  python cli.py build "https://example.com/article" --quiet
  python cli.py build "paste your full text here..."
  python cli.py list
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

from pipeline import build_pack, list_packs, render_pack_list  # noqa: E402


def cmd_build(args: argparse.Namespace) -> int:
    result = build_pack(args.source, quiet=args.quiet)
    if not args.quiet:
        print("\n=== PACK SUMMARY ===")
        print(f"pack_id : {result.pack_id}")
        print(f"folder  : {result.pack_dir}")
        print(f"title   : {result.source.title}")
        print("\nArtifacts:")
        for a in result.artifacts:
            print(f"  - {a['type']:16} {Path(a['path']).name:22} status={a['status']}")
        print("\nQuote card quote:", (result.strategy.get("strongest_quote") or "")[:90])
    return 0


def cmd_list(_: argparse.Namespace) -> int:
    from pipeline import get_settings
    packs = list_packs(get_settings().artifacts_dir)
    print(render_pack_list(packs))
    return 0


def cmd_pack(args: argparse.Namespace) -> int:
    from pipeline import get_settings
    folder = get_settings().artifacts_dir / args.pack_id
    mf = folder / "manifest.json"
    if not mf.exists():
        print(f"No pack found for id: {args.pack_id}")
        return 1
    data = json.loads(mf.read_text(encoding="utf-8"))
    print(f"Pack: {args.pack_id}")
    print(f"Title: {data.get('title')}")
    print(f"Source URL: {data.get('source_url')}")
    print(f"Created: {data.get('created_at')}\n")
    print("Artifacts:")
    for a in data.get("artifacts", []):
        print(f"  - {a['type']:16} status={a.get('status')} path={a.get('path')}")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(prog="cli", description="Content Repurposing Pipeline")
    sub = parser.add_subparsers(dest="command", required=True)

    p_build = sub.add_parser("build", help="Build a content pack from a URL or pasted text")
    p_build.add_argument("source", help="URL or pasted text source")
    p_build.add_argument("--quiet", action="store_true", help="Suppress progress output")
    p_build.set_defaults(func=cmd_build)

    sub.add_parser("list", help="List all generated packs").set_defaults(func=cmd_list)

    p_pack = sub.add_parser("pack", help="Show summary for a specific pack")
    p_pack.add_argument("pack_id", help="Pack id (folder name under artifacts/)")
    p_pack.set_defaults(func=cmd_pack)

    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
