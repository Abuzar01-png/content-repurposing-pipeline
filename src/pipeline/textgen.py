"""Platform-specific text artifact generation (LinkedIn, X thread, IG, carousel).

Each generator produces content that is genuinely native to its platform — not
a rephrased blob. Uses the LLM when available; otherwise deterministic templates
that still respect platform conventions (character limits, hashtags, thread
structure, slide-by-slide carousel script).
"""
from __future__ import annotations

from .intake import Source
from .llm import generate_text


# ---------------------------------------------------------------------------
# Shared helpers
# ---------------------------------------------------------------------------

def _clip(text: str, limit: int) -> str:
    if len(text) <= limit:
        return text
    cut = text[: limit - 1].rstrip()
    return cut + "…"


def _top_hashtags(source: Source, n: int = 5) -> list[str]:
    words = [w for w in source.text.split() if len(w) > 4 and w.isalpha()]
    from collections import Counter
    common = [w.lower() for w, _ in Counter(w.lower() for w in words).most_common(n * 3)]
    seen: list[str] = []
    for w in common:
        tag = "#" + w.strip(".").replace(" ", "")
        if tag not in seen:
            seen.append(tag)
            if len(seen) >= n:
                break
    return seen[:n]


def _title_slug(source: Source) -> str:
    return source.title.strip().strip('"').strip()


# ---------------------------------------------------------------------------
# LinkedIn post
# ---------------------------------------------------------------------------

_LINKEDIN_PROMPT = """Write a genuinely-native LinkedIn post from the source below. Requirements:
- Professional but conversational tone, not corporate boilerplate.
- On-topic hook in the first line (no "I'm excited to share" cliches).
- 2-5 short paragraphs, each punchy.
- One or two clear calls to action (a question to spark comments, or an invitation to discuss).
- Include 4-6 topical, relevant hashtags on their own lines.
- Max ~250 words.
Do NOT use markdown headers. Do NOT wrap in code fences. Return ONLY the post body.

Source title: {title}
Source ({words} words):
{text}
"""

_LINKEDIN_FALLBACK = (
    "The most useful idea buried in this piece is simpler than most of us admit: "
    "focus on the signal and drop the noise.\n\nIf you want to go deeper, read the "
    "full source — the payoff is real.\n\nWhat's the one takeaway you'd add?\n\n"
    "#Strategy #Growth #Focus #Work"
)


def gen_linkedin(source: Source) -> str:
    prompt = _LINKEDIN_PROMPT.format(
        title=_title_slug(source), words=source.word_count, text=source.text[:6000]
    )
    fallback = _LINKEDIN_FALLBACK
    out = generate_text(prompt, max_tokens=600, temperature=0.85)
    return out if out else fallback


# ---------------------------------------------------------------------------
# X thread
# ---------------------------------------------------------------------------

_X_PROMPT = """Write an X (Twitter) thread from the source below. Requirements:
- Exactly 3-5 tweets.
- Each tweet is punchy, scannable, and self-contained under 280 chars.
- Tweet 1 is the hook; it ends with a reason to keep reading.
- The thread builds an argument or tells a story; last tweet has a CTA + hashtags.
- Use the format below EXACTLY, one tweet per line, prefixed by its number:
1| <hook>
2| <point 2>
3| <point 3>
...
No markdown, no code fences. Return ONLY the numbered lines.

Source title: {title}
Source ({words} words):
{text}
"""

_X_FALLBACK = (
    "1| The best content doesn't just inform — it changes how you think.\n"
    "2| Most readers skim. That's why one sharp idea beats a thousand dull words.\n"
    "3| Cut the fluff. Keep the signal. The reader who finishes is the reader who acts.\n"
    "4| Want to build a habit of sharper thinking? Follow and turn on notifications.\n"
    "#ContentStrategy #DeepWork"
)


def gen_x_thread(source: Source) -> list[str]:
    prompt = _X_PROMPT.format(
        title=_title_slug(source), words=source.word_count, text=source.text[:6000]
    )
    fallback_tweets = _X_FALLBACK.splitlines()
    raw = generate_text(prompt, max_tokens=800, temperature=0.9)

    if raw:
        lines = [ln.strip() for ln in raw.splitlines() if ln.strip()]
        tweets: list[str] = []
        for ln in lines:
            parts = ln.split("|", 1)
            body = parts[1].strip() if len(parts) == 2 else ln.strip()
            if body:
                tweets.append(_clip(body, 280))
        if 3 <= len(tweets) <= 6:
            return tweets
    return [_clip(l.split("|", 1)[1].strip(), 280) for l in fallback_tweets]


# ---------------------------------------------------------------------------
# Instagram caption
# ---------------------------------------------------------------------------

_IG_PROMPT = """Write an Instagram caption from the source below. Requirements:
- 150-300 characters of caption body (hook + a vivid line).
- Visual-first: describe/link the feeling or image the post evokes.
- Natural place for 3-6 emoji (not overdone).
- 8-12 relevant hashtags at the end.
- Return EXACTLY this shape, one section per line:
CAPTION: <150-300 chars>
HASHTAGS: <comma or space separated hashtags>
No markdown fences. Return ONLY those two lines.

Source title: {title}
Source ({words} words):
{text}
"""

_IG_FALLBACK_FMT = "CAPTION: When your feed moves you to stop scrolling — that's the signal worth keeping. Save this for later 👀✨\nHASHTAGS: {tags}"


def gen_instagram(source: Source) -> tuple[str, str]:
    prompt = _IG_PROMPT.format(
        title=_title_slug(source), words=source.word_count, text=source.text[:6000]
    )
    raw = generate_text(prompt, max_tokens=400, temperature=0.9)

    tags = " ".join(_top_hashtags(source, 8)) or "#ContentStrategy #Ideas"

    if raw:
        caption = ""
        for line in raw.splitlines():
            line = line.strip()
            if line.lower().startswith("caption:"):
                caption = line.split(":", 1)[1].strip()
            elif line.lower().startswith("hashtags:"):
                t = line.split(":", 1)[1].strip()
                if t:
                    tags = t
        if caption:
            caption = _clip(caption, 300)
            return caption, tags
    return _IG_FALLBACK_FMT.format(tags=tags).split("\n")[0].split(":", 1)[1].strip(), tags


# ---------------------------------------------------------------------------
# Carousel script
# ---------------------------------------------------------------------------

_CAROUSEL_PROMPT = """Write a carousel script (multi-slide post) from the source below.
Each slide = a short headline + 1-2 punchy supporting lines.
Structure:
- Slide 1: Title/hook slide
- Slides 2-N: the core value, steps, or points (break the source into 4-6 slides)
- Final slide: takeaway + CTA
Return EXACTLY one slide per line, using the delimiter '||':
1| <headline> || <supporting line>
2| <headline> || <supporting line>
...
No markdown fences. Return ONLY the numbered lines.

Source title: {title}
Source ({words} words):
{text}
"""

_CAROUSEL_FALLBACK = (
    "1| One idea, stripped down || The core message, minus the fluff.\n"
    "2| Why it matters || The problem this solves for you.\n"
    "3| The first step || Small action, big shift.\n"
    "4| The second step || Pack momentum into your routine.\n"
    "5| The payoff || The outcome that makes it all worth it.\n"
    "6| Your move || Follow for more. Save this for later."
)


def gen_carousel(source: Source) -> list[dict[str, str]]:
    prompt = _CAROUSEL_PROMPT.format(
        title=_title_slug(source), words=source.word_count, text=source.text[:6000]
    )
    fallback_lines = _CAROUSEL_FALLBACK.splitlines()
    raw = generate_text(prompt, max_tokens=900, temperature=0.85)

    slides: list[dict[str, str]] = []
    if raw:
        for line in raw.splitlines():
            line = line.strip()
            if "||" not in line:
                continue
            idx, _, content = line.partition("||")
            idx = idx.strip().rstrip("|").strip()
            parts = content.strip().split("||", 1) if "||" in content else [content.strip()]
            headline = parts[0].strip()
            support = parts[1].strip() if len(parts) > 1 else ""
            if headline:
                slides.append({"headline": headline, "support": support})
    if not slides:
        for line in fallback_lines:
            idx, _, content = line.partition("||")
            idx = idx.strip().rstrip("|").strip()
            parts = content.strip().split("||", 1) if "||" in content else [content.strip()]
            slides.append({"headline": parts[0].strip(),
                           "support": parts[1].strip() if len(parts) > 1 else ""})
    return slides


# ---------------------------------------------------------------------------
# Audio summary script (60-90s spoken)
# ---------------------------------------------------------------------------

_AUDIO_PROMPT = """Write a spoken-word audio summary of the source below that reads aloud in
about 70 seconds (aim for 140-165 words — this is a hard cap, do NOT exceed ~170 words).
Requirements:
- Conversational, easy to read aloud (no headings, no bullet symbols, no hashtags, no markdown).
- Hook in line 1, then 3 key points, then a short closing takeaway line.
- Write for the ear: short sentences. use " [pause] " between ideas.
- Trim ruthlessly: you may only keep the most essential points.
Return ONLY the script text.

Source title: {title}
Source ({words} words):
{text}
"""

_AUDIO_FALLBACK = (
    "Here's the key idea in under a minute. [pause] "
    "Most of us drown in information, but what actually moves thinking forward is one "
    "clear insight applied consistently. [pause] "
    "First, identify the core message and restate it in your own words. "
    "Second, cut every detail that doesn't serve that message. "
    "Finally, turn the idea into an action you can take today. [pause] "
    "Because understanding matters less than what you do with it. "
    "That's the takeaway worth keeping."
)

_MAX_AUDIO_WORDS = 175


def _enforce_audio_length(script: str, max_words: int = _MAX_AUDIO_WORDS) -> str:
    """Guarantee the script fits the 60-90s window (~150-175 words)."""
    words = script.split()
    if len(words) <= max_words:
        return script
    # Cut to budget on the last sentence boundary.
    budget = words[: max_words - 8]
    snippet = " ".join(budget)
    last_end = snippet.rfind(". ")
    if last_end > len(snippet) * 0.55:
        snippet = snippet[: last_end + 1]
    return snippet + " That's the key idea."


def gen_audio_script(source: Source) -> str:
    prompt = _AUDIO_PROMPT.format(
        title=_title_slug(source), words=source.word_count, text=source.text[:6000]
    )
    out = generate_text(prompt, max_tokens=500, temperature=0.8)
    script = _enforce_audio_length(out) if out else _AUDIO_FALLBACK
    return _enforce_audio_length(script)
