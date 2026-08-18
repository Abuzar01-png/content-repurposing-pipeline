"""Content Repurposing Pipeline — package public API."""
from .config import get_settings, NAVY, STEEL  # noqa: F401
from .intake import Source, ingest, save_source  # noqa: F401
from .pipeline import build_pack, PackResult  # noqa: F401
from .manifest import list_packs, render_pack_list  # noqa: F401

__all__ = [
    "get_settings", "NAVY", "STEEL",
    "Source", "ingest", "save_source",
    "build_pack", "PackResult",
    "list_packs", "render_pack_list",
]
