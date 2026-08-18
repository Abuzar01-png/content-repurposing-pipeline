# Content Repurposing Pipeline — Design Document

## 1. Goal

An agentic content transformation system that takes a **single source** (a URL or
pasted text) and automatically produces a **complete multi-format content pack**:
social media posts, a quote-card image, carousel scripts, and an audio summary —
all tracked in a JSON manifest.

One source in → five derivative artifact types out, each genuinely native to its
platform rather than a rephrased blob.

## 2. Core Pipeline (6 stages)

```
 raw input (URL or pasted text)
   │
   1. INTAKE ─────────────► clean source.txt + metadata (title, url, timestamp, words)
   │
   2. FORMAT STRATEGY ────► decide which formats fit (listicle→carousel, opinion→thread)
   │
   3. TEXT ARTIFACTS ─────► post_linkedin.md · post_x.md · post_ig.md · carousel.md
   │
   4. VISUAL ARTIFACT ────► card.png (1080×1080 quote card, Pillow)
   │
   5. AUDIO ARTIFACT ─────► audio.mp3 (60–90s Edge TTS summary)
   │
   6. MANIFEST & PACKAGE ─► manifest.json + list_packs
   ▼
 artifacts/<pack_id>/
```

### Stage 1 — Intake (`intake.py`)
- Detects whether input is an `http(s)` URL or pasted text.
- URLs: fetch with a browser User-Agent, then extract visible text using a
  stdlib `html.parser`-based extractor (no heavy scraping dependency).
- Persists `source.txt` with a metadata header (`TITLE`, `URL`, `FETCHED_AT`,
  `CONTENT_TYPE`, `WORDS`).

### Stage 2 — Format Strategy (`analyze.py`)
The LLM reads the source and returns a JSON verdict of which formats fit and the
strongest quote. Every format outputs `true` by fallback so packs stay complete,
but the strategy records which ones to **feature** (e.g. opinion → `x_thread`,
listicle → `carousel`).

```json
{"formats": {"linkedin": true, "x_thread": true, "instagram": false, "carousel": true, "quote": true},
 "strongest_quote": "...", "quote_attribution": "..."}
```

### Stage 3 — Text Artifacts (`textgen.py`)
Each generator has platform-specific instructions and its own deterministic
offline fallback so the pipeline is always runnable even without an API key.
| Artifact | File | Platform-native rules |
|---|---|---|
| LinkedIn | `post_linkedin.md` | hook first line, 2–5 short paragraphs, 1–2 CTAs, ~4–6 hashtags, ≤250 words |
| X thread | `post_x.md` | 3–5 tweets, each <280 chars, hook + argument + CTA |
| Instagram | `post_ig.md` | caption body 150–300 chars, visual-first, emoji, 8–12 hashtags |
| Carousel | `carousel.md` | slide-by-slide script (`headline — support`), opens with a hook, closes with a CTA |
| Audio script | `audio_script.txt` | 140–165 words (~60–90s read), written for the ear with `[pause]` markers |

### Stage 4 — Visual Artifact (`visual.py`)
Renders a **1080×1080** PNG quote card with Pillow:
- Hoardy **navy `#212a5a`** background
- Hoardy **steel `#579eca`** accents (brand bar, opening quote mark, glow)
- Largest quote in readable Georgia type (auto-fits within a bounding box)
- Source attribution + clipped title footer
- Font family resolved from installed Windows fonts with graceful fallback

### Stage 5 — Audio Artifact (`audio.py`)
Edge TTS (`en-US-JennyNeural`) synthesizes the audio script to MP3. Script length
is hard-capped (~175 words) and enforced programmatically so output reliably lands
in the **60–90 second** window regardless of the model output.

### Stage 6 — Manifest & Packaging (`manifest.py`)
Each pack gets a `manifest.json`:
```json
{
  "source_url": "https://...",
  "title": "How to Do Great Work",
  "created_at": "...", "updated_at": "...",
  "artifacts": [ {"type": "post_linkedin", "path": "...", "status": "ok", "generated_at": "..."}, ... ],
  "strategy": {"linkedin": true, "x_thread": true, ...},
  "quote": {"text": "...", "attribution": "..."}
}
```
`list_packs` scans the artifacts directory and returns a summary table; `pack <id>`
prints the detail for one pack.

## 3. Tech Stack

| Concern | Tool |
|---|---|
| LLM | **DeepSeek native API** (`https://api.deepseek.com/chat/completions`, model `deepseek-chat`) — OpenAI-compatible |
| Image | Pillow ≥10 |
| Audio | `edge-tts` ≥6.1 |
| HTTP | `httpx` |
| Extraction | stdlib `html.parser` |
| Language | Python 3.11 |

### Why DeepSeek native and not OpenRouter?
The user's existing API key is a **DeepSeek-native** key (`sk-` + 32 hex). It
authenticates successfully against `api.deepseek.com` but is returned **401** by
OpenRouter. The pipeline therefore calls DeepSeek's own endpoint (mirroring how
Hermes itself is configured). This choice is centralised in `config.py` and can be
swapped by changing `LLM_BASE_URL` / `DEEPSEEK_API_KEY` — no code change needed.

## 4. Environment / Configuration

Read from `.env` (git-ignored) or the shell:
```
DEEPSEEK_API_KEY=sk-...      # DeepSeek key
LLM_MODEL=deepseek-chat
LLM_BASE_URL=https://api.deepseek.com/chat/completions
TTS_VOICE=en-US-JennyNeural
```
Secrets never live in code. `.env.example` is committed as a template.

## 5. Reliability & Fallbacks

- **No API key / call failure** → all generators drop to deterministic local
  templates that still respect platform conventions. The pipeline never crashes
  or produces empty artifacts.
- **URL extraction** → handles table-based and font-based legacy pages (Paul Graham
  etc.) by correctly treating void elements (`link`, `meta`, `img`) as non-nested.
- **Audio length** → prompt constraint **plus** a programmatic word-cap ensures the
  60–90s target.
- **Manifest** → merge-on-write, so regenerating a single artifact preserves the rest.

## 6. Folder Structure

```
content_repurposing_pipeline/
├── cli.py              # build <url|text> | list | pack <id>
├── src/pipeline/
│   ├── config.py       # settings, colors, fonts, endpoints
│   ├── intake.py       # stage 1
│   ├── analyze.py      # stage 2
│   ├── textgen.py      # stage 3
│   ├── visual.py       # stage 4
│   ├── audio.py        # stage 5
│   ├── manifest.py     # stage 6
│   └── pipeline.py     # orchestrator
├── artifacts/          # generated packs (git-ignored)
├── input/              # seed source files
├── docs/               # design.md, prompts.md
├── requirements.txt
├── .env.example
└── README.md
```

## 7. Success Criteria

| Criterion | Status |
|---|---|
| 1 source → 4+ artifact types | ✅ Every pack: source + 4 text + card + audio |
| Platform-specific text (not rephrased) | ✅ Distinct prompts + verified output |
| Working quote cards (PNG) | ✅ 1080×1080, navy/steel palette, verified pixels |
| Generated audio (MP3) | ✅ Edge TTS, 60–90s verified |
| Tracking manifests | ✅ `manifest.json` per pack + `list_packs` |

## 8. Future Improvements

- Batch processing of multiple sources.
- Configurable brand palettes (extend `visual.py`).
- Queue/retry helpers for large corpora.
- Optional image card for carousel thumbnails / OG images.
