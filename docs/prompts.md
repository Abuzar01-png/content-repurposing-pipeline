# Prompt Templates

All prompts are defined in `src/pipeline/textgen.py` and `src/pipeline/analyze.py`.
The LLM backend is DeepSeek's native OpenAI-compatible endpoint
(`https://api.deepseek.com/chat/completions`, model `deepseek-chat`).

Each generator has a matching **deterministic offline fallback** embedded in the
code, so the pipeline functions even without an API key.

---

## 1. Format Strategy (`analyze.py`)

System: *"You are a precise content strategist. Return ONLY valid JSON. No prose,
no markdown fences, no commentary."*

```
You are a content repurposing strategist. Given the source below, decide which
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
```

---

## 2. LinkedIn post (`textgen.py`)

```
Write a genuinely-native LinkedIn post from the source below. Requirements:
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
```

---

## 3. X thread (`textgen.py`)

```
Write an X (Twitter) thread from the source below. Requirements:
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
```

---

## 4. Instagram caption (`textgen.py`)

```
Write an Instagram caption from the source below. Requirements:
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
```

---

## 5. Carousel script (`textgen.py`)

```
Write a carousel script (multi-slide post) from the source below.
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
```

---

## 6. Audio summary script (`textgen.py`)

```
Write a spoken-word audio summary of the source below that reads aloud in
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
```

> **Note:** The audio script is additionally enforced programmatically
> (`_enforce_audio_length`) to cap ~175 words, guaranteeing a 60–90s MP3.

---

## Why separate prompts per platform?

A single generic "repurpose this" prompt produces near-identical rephrasings for
every channel. Each platform prompt instead encodes the **native conventions** of
that channel (character limits, hashtag density, thread structure, slide structure,
spoken-word pacing), which is what yields genuinely platform-appropriate output.
