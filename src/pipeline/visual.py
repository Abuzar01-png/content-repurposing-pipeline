"""Quote card image rendering (Pillow).

Renders a 1080x1080 PNG featuring the strongest quote from the source in large
readable type, with source attribution — using the Hoardy brand palette
(navy #212a5a, steel #579eca).
"""
from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

from .config import font_path

W, H = 1080, 1080
NAVY = (33, 42, 90, 255)       # #212a5a
STEEL = (87, 158, 202, 255)    # #579eca
OFF_WHITE = (245, 247, 251, 255)
SOFT_WHITE = (235, 241, 250, 255)


def _hex_to_rgb(hexstr: str) -> tuple[int, int, int, int]:
    h = hexstr.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4)) + (255,)


def _wrap_text(text: str, max_chars: int) -> list[str]:
    words = text.split()
    lines: list[str] = []
    cur = ""
    for w in words:
        if len(cur) + len(w) + 1 > max_chars:
            if cur:
                lines.append(cur)
            cur = w
        else:
            cur = (cur + " " + w).strip()
    if cur:
        lines.append(cur)
    return lines or [text]


def _fit_font(draw: ImageDraw.ImageDraw, quote: str, max_width: int,
              max_height: int, start_size: int, family: str) -> ImageFont.FreeTypeFont:
    """Reduce font size until the full quote fits in the box. Returns the font."""
    size = start_size
    while size > 24:
        font = ImageFont.truetype(family, size)
        wrapped = _wrap_text(quote, max_chars=int(max_width / (size * 0.5)))
        bbox = draw.multiline_textbbox((0, 0), "\n".join(wrapped), font=font, spacing=size * 0.32)
        text_h = bbox[3] - bbox[1]
        if len(wrapped) * (size * 0.32) + text_h <= max_height + size * 0.4:
            return font
        size -= 2
    return ImageFont.truetype(family, size)


def render_quote_card(
    quote: str,
    attribution: str,
    title: str,
    output_path: Path,
    *,
    navy: str = "#212a5a",
    steel: str = "#579eca",
) -> Path:
    """Render a branded 1080x1080 quote card. Returns the output path."""
    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)

    navy_rgb = _hex_to_rgb(navy)
    steel_rgb = _hex_to_rgb(steel)
    accent = steel_rgb

    img = Image.new("RGBA", (W, H), navy_rgb)
    draw = ImageDraw.Draw(img)

    # Subtle radial-ish glow behind the quote using blurred accent circles.
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    for cx, cy, r, a in [(820, 200, 300, 40), (180, 900, 260, 30)]:
        gd.ellipse([cx - r, cy - r, cx + r, cy + r], fill=steel_rgb[:3] + (a,))
    glow = glow.filter(ImageFilter.GaussianBlur(60))
    img = Image.alpha_composite(img, glow)
    draw = ImageDraw.Draw(img)

    # Brand mark (small "HOARDY" wordmark top-left).
    georgia_bold = font_path("georgia_bold")
    mark_font = ImageFont.truetype(georgia_bold, 44)
    draw.text((90, 84), "HOARDY", font=mark_font, fill=SOFT_WHITE)
    draw.rectangle([90, 140, 260, 146], fill=accent)

    # Quote block, centered.
    quote_family = font_path("georgia")
    font = _fit_font(draw, quote, max_width=900, max_height=560, start_size=84,
                     family=quote_family)
    wrapped = _wrap_text(quote, max_chars=int(900 / (font.size * 0.5)))
    line_height = font.size * 1.42
    block_h = len(wrapped) * line_height
    start_y = (H - 560) // 2 + 40

    y = start_y
    opening = ImageFont.truetype(georgia_bold, font.size)
    draw.text((90, y - font.size * 0.3), "“", font=opening, fill=accent)
    for ln in wrapped:
        draw.text((110, y), ln, font=font, fill=OFF_WHITE)
        y += line_height

    # Divider + attribution + title.
    draw.line([110, H - 300, 970, H - 300], fill=(255, 255, 255, 60), width=2)
    attr_font = ImageFont.truetype(georgia_bold, 38)
    title_font = ImageFont.truetype(font_path("arial"), 32)
    draw.text((110, H - 260), attribution, font=attr_font, fill=OFF_WHITE)
    # Title on a single line (clipped).
    title_clip = title if len(title) <= 42 else title[:41].rstrip() + "…"
    draw.text((110, H - 205), title_clip, font=title_font, fill=SOFT_WHITE)

    img.convert("RGB").save(out, format="PNG")
    return out
