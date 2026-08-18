# Content Repurposing Pipeline

Turn **one source** (a URL or pasted text) into a **complete multi-format content
pack** — social posts, a quote-card image, carousel scripts, and an audio summary —
all tracked in a JSON manifest.

```
 one source
     │
 1. INTAKE                     realtext source.txt + metadata
 2. FORMAT STRATEGY            which formats fit (listicle→carousel, opinion→thread)
 3. TEXT ARTIFACTS             LinkedIn · X thread · Instagram caption · carousel
 4. VISUAL ARTIFACT            card.png (1080×1080 quote card, Pillow)
 5. AUDIO ARTIFACT             audio.mp3 (60–90s Edge TTS summary)
 6. MANIFEST & PACKAGING       manifest.json · list_packs
     ▼
 artifacts/<pack_id>/
```

## What you get per pack

| Artifact | File | Notes |
|---|---|---|
| Source | `source.txt` | cleaned text + metadata header |
| LinkedIn post | `post_linkedin.md` | hook, 2–5 paragraphs, 1–2 CTAs, hashtags |
| X (Twitter) thread | `post_x.md` | 3–5 tweets, each <280 chars |
| Instagram caption | `post_ig.md` | caption 150–300 chars + hashtags + emoji |
| Carousel script | `carousel.md` | slide-by-slide headline + support lines |
| Quote card | `card.png` | 1080×1080, Hoardy navy `#212a5a` / steel `#579eca` |
| Audio summary | `audio.mp3` | Edge TTS, 60–90s |
| Audio script | `audio_script.txt` | the spoken-word script behind the MP3 |
| Manifest | `manifest.json` | every artifact type/path/status/generated_at |

## Quickstart

```bash
# 1. Install deps
pip install -r requirements.txt

# 2. Configure your DeepSeek key (see .env.example)
cp .env.example .env
#    edit .env → DEEPSEEK_API_KEY=sk-...

# 3. Build a pack from a URL
python cli.py build "https://www.paulgraham.com/greatwork.html"

#    ...or from pasted text
python cli.py build "Paste your full article here..."

# 4. Inspect packs
python cli.py list            # all packs, artifact counts, types
python cli.py pack <pack_id>  # detail for one pack
```

The pipeline is **fully runnable without an API key** — every generator has a
deterministic offline fallback, so you get complete (if templated) packs even
offline. Drop a key in `.env` to get genuinely LLM-generated, platform-native text.

## Tech stack

- **LLM:** DeepSeek native API (`api.deepseek.com/chat/completions`, `deepseek-chat`)
- **Image:** Pillow
- **Audio:** Edge TTS
- **HTTP:** httpx
- **Extraction:** stdlib `html.parser`
- **Python 3.11**

> **Why DeepSeek native and not OpenRouter?** The key for this project is a
> DeepSeek-native `sk-...` key. It authenticates against `api.deepseek.com` but is
> rejected (401) by OpenRouter. The pipeline therefore targets DeepSeek's own
> OpenAI-compatible endpoint, matching how the surrounding tooling is already
> configured. Swap `LLM_BASE_URL`/`DEEPSEEK_API_KEY` in `.env` to change provider —
> no code change needed.

## Repository layout

```
content_repurposing_pipeline/
├── cli.py                 # build <url|text> · list · pack <id>
├── src/pipeline/
│   ├── config.py          # settings, brand colors, fonts, endpoints
│   ├── intake.py          # stage 1 — URL/text → source
│   ├── analyze.py         # stage 2 — format strategy + strongest quote
│   ├── textgen.py         # stage 3 — platform text artifacts
│   ├── visual.py          # stage 4 — quote-card renderer
│   ├── audio.py           # stage 5 — Edge TTS MP3
│   ├── manifest.py        # stage 6 — manifest + list_packs
│   └── pipeline.py        # orchestrator
├── artifacts/             # generated packs (git-ignored)
├── input/                 # seed sources
├── docs/
│   ├── design.md          # architecture & decisions
│   └── prompts.md         # all LLM prompt templates
├── requirements.txt
├── .env.example
└── README.md
```

## Configuration

`.env` (git-ignored) — copy from `.env.example`:

| Variable | Default | Purpose |
|---|---|---|
| `DEEPSEEK_API_KEY` | — | DeepSeek API key (required for real LLM text) |
| `LLM_MODEL` | `deepseek-chat` | DeepSeek model id |
| `LLM_BASE_URL` | `https://api.deepseek.com/chat/completions` | OpenAI-compatible endpoint |
| `TTS_VOICE` | `en-US-JennyNeural` | Edge TTS voice |

## Branding

Quote cards render in the **Hoardy** palette: navy `#212a5a` background, steel
`#579eca` accents. These are single-source constants in `config.py` and overridable
per-call in `visual.render_quote_card(...)`.

## Documentation

- **Design doc:** [`docs/design.md`](docs/design.md) — architecture, decisions, success criteria
- **Prompt templates:** [`docs/prompts.md`](docs/prompts.md) — every LLM prompt, why per-platform

## License

MIT
