"""Centralised configuration and environment helpers.

Never hard-code secrets. The DeepSeek API key is read from the environment
variable DEEPSEEK_API_KEY (set via .env or the shell).
"""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path


# ---------------------------------------------------------------------------
# Brand palette (Hoardy) — singleton, used across text/visual/audio artifacts.
# ---------------------------------------------------------------------------
NAVY = "#212a5a"     # primary navy
STEEL = "#579eca"    # primary steel/blue accent
OFF_WHITE = "#f5f7fb"

# Fonts available on Windows. Fall back gracefully if one is missing.
_CANDIDATE_FONTS = [
    ("georgia", "C:/Windows/Fonts/georgia.ttf"),
    ("georgia_bold", "C:/Windows/Fonts/georgiab.ttf"),
    ("arial", "C:/Windows/Fonts/arial.ttf"),
    ("arial_bold", "C:/Windows/Fonts/arialbd.ttf"),
]
_FONT_CACHE: dict[str, str] = {}


def font_path(name: str) -> str:
    """Return an existing font file path matching ``name``, else a reliable fallback."""
    if name in _FONT_CACHE:
        return _FONT_CACHE[name]

    known = {"georgia", "georgia_bold", "arial", "arial_bold"}
    selected = known.intersection({name})
    for candidate, path in _CANDIDATE_FONTS:
        if (selected and candidate == name) or (not selected and candidate == "arial"):
            if os.path.exists(path):
                _FONT_CACHE[name] = path
                return path

    # Absolute last resort: everything failed, pick the first thing that exists.
    for _, path in _CANDIDATE_FONTS:
        if os.path.exists(path):
            _FONT_CACHE[name] = path
            return path
    raise FileNotFoundError("No usable font found on this system.")


# ---------------------------------------------------------------------------
# Settings
# ---------------------------------------------------------------------------

def _env(key: str, default: str = "") -> str:
    return os.environ.get(key, default).strip()


def _load_dotenv(path: Path) -> None:
    """Minimal .env loader (no external dep) so keys can live in a git-ignored file."""
    if not path.exists():
        return
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, _, v = line.partition("=")
        k, v = k.strip(), v.strip().strip('"').strip("'")
        if k and k not in os.environ:
            os.environ[k] = v


@dataclass
class Settings:
    """Centralised application settings loaded from env / .env."""

    # LLM — DeepSeek native endpoint (OpenAI-compatible). Model is 'deepseek-chat'.
    deepseek_api_key: str = field(default_factory=lambda: _env("DEEPSEEK_API_KEY"))
    llm_model: str = field(default_factory=lambda: _env("LLM_MODEL", "deepseek-chat"))
    llm_base_url: str = field(
        default_factory=lambda: _env("LLM_BASE_URL", "https://api.deepseek.com/chat/completions")
    )

    # TTS
    tts_voice: str = field(default_factory=lambda: _env("TTS_VOICE", "en-US-JennyNeural"))

    # Paths
    workspace_dir: Path = field(
        default_factory=lambda: Path(_env("WORKSPACE_DIR", str(Path(__file__).resolve().parent.parent.parent)))
    )
    artifacts_dir: Path = field(default_factory=lambda: Path(_env("ARTIFACTS_DIR", "artifacts")))
    input_dir: Path = field(default_factory=lambda: Path(_env("INPUT_DIR", "input")))

    @property
    def has_llm_key(self) -> bool:
        return bool(self.deepseek_api_key)

    def __post_init__(self) -> None:
        if not self.artifacts_dir.is_absolute():
            self.artifacts_dir = self.workspace_dir / self.artifacts_dir
        if not self.input_dir.is_absolute():
            self.input_dir = self.workspace_dir / self.input_dir


def get_settings() -> Settings:
    """Load settings once, applying .env from the project root."""
    root = Path(__file__).resolve().parent.parent.parent
    _load_dotenv(root / ".env")
    s = Settings()
    s.artifacts_dir.mkdir(parents=True, exist_ok=True)
    s.input_dir.mkdir(parents=True, exist_ok=True)
    return s
