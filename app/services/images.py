"""Pictures for the games, drawn with Pillow: menu banner, scam-trap card, result cards.

Every function returns PNG bytes, or None if drawing fails: the games then fall back to text.
"""
from __future__ import annotations

import io
import logging
from functools import lru_cache
from pathlib import Path

log = logging.getLogger(__name__)

FONTS = Path(__file__).resolve().parent.parent / "assets" / "fonts"
W, H = 1000, 520

GREEN = ((22, 163, 74), (74, 222, 128))
RED = ((185, 28, 28), (248, 113, 113))
BLUE = ((30, 64, 175), (56, 189, 248))
PURPLE = ((88, 28, 135), (236, 72, 153))
DARK = ((15, 23, 42), (51, 65, 85))


def _font(size: int, bold: bool = True):
    from PIL import ImageFont

    name = "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"
    try:
        return ImageFont.truetype(str(FONTS / name), size)
    except OSError:
        return ImageFont.load_default(size)


def _canvas(colors, w: int = W, h: int = H):
    """Diagonal gradient background with soft circles."""
    from PIL import Image, ImageDraw

    (r1, g1, b1), (r2, g2, b2) = colors
    small = Image.new("RGB", (2, 2))
    small.putpixel((0, 0), (r1, g1, b1))
    small.putpixel((1, 0), ((r1 + r2) // 2, (g1 + g2) // 2, (b1 + b2) // 2))
    small.putpixel((0, 1), ((r1 + r2) // 2, (g1 + g2) // 2, (b1 + b2) // 2))
    small.putpixel((1, 1), (r2, g2, b2))
    img = small.resize((w, h), Image.BILINEAR).convert("RGBA")
    over = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(over)
    for x, y, r, a in ((w * 0.85, h * 0.15, 180, 40), (w * 0.1, h * 0.95, 220, 35), (w * 0.55, h * 1.1, 160, 25)):
        d.ellipse((x - r, y - r, x + r, y + r), fill=(255, 255, 255, a))
    return Image.alpha_composite(img, over)


def _house(d, x: float, y: float, s: float, fill=(255, 255, 255, 235), window=(250, 204, 21, 255)) -> None:
    """A simple house icon: (x, y) is the bottom-left corner, s the width."""
    d.polygon([(x - s * 0.08, y - s * 0.62), (x + s / 2, y - s * 1.08), (x + s * 1.08, y - s * 0.62)], fill=fill)
    d.rectangle((x, y - s * 0.65, x + s, y), fill=fill)
    w = s * 0.2
    for wx in (x + s * 0.15, x + s * 0.65):
        d.rectangle((wx, y - s * 0.5, wx + w, y - s * 0.3), fill=window)
    d.rectangle((x + s * 0.4, y - s * 0.35, x + s * 0.6, y), fill=(120, 72, 32, 255))


def _center(d, text: str, y: float, font, fill=(255, 255, 255), w: int = W) -> None:
    box = d.textbbox((0, 0), text, font=font)
    d.text(((w - (box[2] - box[0])) / 2, y), text, font=font, fill=fill)


def _fit(d, text: str, max_w: int, size: int, bold: bool = True):
    """Largest font (down from size) that fits the text into max_w."""
    while size > 18:
        f = _font(size, bold)
        if d.textlength(text, font=f) <= max_w:
            return f
        size -= 4
    return _font(size, bold)


def _wrap(d, text: str, font, max_w: int) -> list[str]:
    lines, cur = [], ""
    for word in text.split(" "):  # non-breaking spaces (270\u00a0000) keep numbers together
        nxt = f"{cur} {word}".strip()
        if d.textlength(nxt, font=font) <= max_w:
            cur = nxt
        else:
            if cur:
                lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def _png(img) -> bytes:
    buf = io.BytesIO()
    img.convert("RGB").save(buf, format="PNG", optimize=True)
    return buf.getvalue()


@lru_cache(maxsize=16)
def menu_banner(title: str, subtitle: str) -> bytes | None:
    try:
        from PIL import ImageDraw

        img = _canvas(PURPLE)
        d = ImageDraw.Draw(img)
        for i, (x, s) in enumerate(((90, 150), (270, 110), (720, 120), (860, 160))):
            _house(d, x, H - 40, s, fill=(255, 255, 255, 200 if i % 2 else 235))
        _center(d, title, 70, _fit(d, title, W - 120, 84))
        _center(d, subtitle, 185, _fit(d, subtitle, W - 160, 40, bold=False), fill=(255, 240, 250))
        return _png(img)
    except Exception:
        log.exception("menu banner failed")
        return None


@lru_cache(maxsize=64)
def scam_card(title: str, subtitle: str, text: str, note: str) -> bytes | None:
    """A made-up listing drawn as a card, with a red "scam trap" header."""
    try:
        from PIL import ImageDraw

        img = _canvas(DARK, W, 620)
        d = ImageDraw.Draw(img)
        d.rounded_rectangle((40, 25, W - 40, 145), radius=24, fill=(220, 38, 38, 255))
        _center(d, title, 38, _fit(d, title, W - 200, 52))
        _center(d, subtitle, 102, _font(24, bold=False), fill=(254, 226, 226))
        d.rounded_rectangle((40, 160, W - 40, 590), radius=24, fill=(248, 250, 252, 255))
        d.rounded_rectangle((70, 190, 290, 400), radius=18, fill=(203, 213, 225, 255))
        _house(d, 110, 370, 140, fill=(100, 116, 139, 255), window=(250, 204, 21, 255))
        body = _font(26, bold=False)
        lines = _wrap(d, text, body, W - 40 - 320 - 30)
        y = 195
        for line in lines[:11]:
            d.text((320, y), line, font=body, fill=(15, 23, 42))
            y += 34
        d.ellipse((W - 190, 430, W - 70, 550), fill=(220, 38, 38, 255))
        q = _font(80)
        box = d.textbbox((0, 0), "?", font=q)
        d.text((W - 130 - (box[2] - box[0]) / 2, 490 - (box[3] - box[1]) / 2 - box[1]), "?", font=q, fill=(255, 255, 255))
        d.text((70, 545), note, font=_font(22, bold=False), fill=(100, 116, 139))
        return _png(img)
    except Exception:
        log.exception("scam card failed")
        return None


def _check(d, cx: float, cy: float, r: float) -> None:
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(255, 255, 255, 240))
    d.line([(cx - r * 0.45, cy), (cx - r * 0.1, cy + r * 0.38), (cx + r * 0.5, cy - r * 0.35)],
           fill=(22, 163, 74, 255), width=int(r * 0.22), joint="curve")


def _cross(d, cx: float, cy: float, r: float) -> None:
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(255, 255, 255, 240))
    k = r * 0.42
    for a, b in (((cx - k, cy - k), (cx + k, cy + k)), ((cx - k, cy + k), (cx + k, cy - k))):
        d.line([a, b], fill=(220, 38, 38, 255), width=int(r * 0.22))


@lru_cache(maxsize=64)
def result_card(correct: bool, headline: str, points: str, total: str, extra: str = "") -> bytes | None:
    try:
        from PIL import ImageDraw

        img = _canvas(GREEN if correct else RED)
        d = ImageDraw.Draw(img)
        (_check if correct else _cross)(d, 190, H / 2, 120)
        x0, maxw = 360, W - 360 - 50
        d.text((x0, 120), headline, font=_fit(d, headline, maxw, 76), fill=(255, 255, 255))
        if points:
            d.text((x0, 230), points, font=_fit(d, points, maxw, 64), fill=(254, 249, 195))
        d.text((x0, 330), total, font=_fit(d, total, maxw, 40, bold=False), fill=(255, 255, 255))
        if extra:
            d.text((x0, 390), extra, font=_fit(d, extra, maxw, 36, bold=False), fill=(255, 255, 255))
        return _png(img)
    except Exception:
        log.exception("result card failed")
        return None


@lru_cache(maxsize=8)
def hl_banner(title: str) -> bytes | None:
    """Used for Higher or lower when the flats have no photos."""
    try:
        from PIL import ImageDraw

        img = _canvas(BLUE)
        d = ImageDraw.Draw(img)
        _house(d, 140, 430, 220)
        _house(d, 640, 430, 220)
        for txt, x in (("A", 250), ("B", 750)):
            d.text((x - 25, 90), txt, font=_font(90), fill=(255, 255, 255))
        _center(d, "VS", 250, _font(70), fill=(250, 204, 21))
        _center(d, title, 455, _fit(d, title, W - 100, 44))
        return _png(img)
    except Exception:
        log.exception("higher-or-lower banner failed")
        return None
