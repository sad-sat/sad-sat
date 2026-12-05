#!/usr/bin/env python3
"""Build Sad's GitHub profile README: custom SVG art (text converted to glyph outlines so
Persian renders identically everywhere) + the README itself.

    uv run --with uharfbuzz --with fonttools --with pillow python build.py
"""
from __future__ import annotations

import base64
import io
import os
import shutil
from pathlib import Path

import uharfbuzz as hb
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont
from PIL import Image

ROOT = Path(__file__).resolve().parent
ASSETS = ROOT / "assets"
PROJ = ASSETS / "projects"
SRC = Path("/home/sadra/portfolio-vcard")

INK = "#0b0b0c"
INK_2 = "#131315"
LINE = "#2a2a2d"
GOLD = "#e9c46a"
GOLD_2 = "#c9a227"
TEXT = "#ededee"
MUTED = "#9a9aa2"

FONT_DIR = Path("/home/sadra/.fonts")
FONTS = {
    "bold": FONT_DIR / "Vazirmatn-Bold.ttf",
    "semi": FONT_DIR / "Vazirmatn-SemiBold.ttf",
    "medium": FONT_DIR / "Vazirmatn-Medium.ttf",
    "regular": FONT_DIR / "Vazirmatn-Regular.ttf",
}

_cache: dict[str, tuple[TTFont, object, int, bytes]] = {}


def _font(kind: str):
    if kind not in _cache:
        path = FONTS[kind]
        data = path.read_bytes()
        tt = TTFont(path)
        _cache[kind] = (tt, tt.getGlyphSet(), tt["head"].unitsPerEm, data)
    return _cache[kind]


def shape(text: str, kind: str, size: float, tracking: float = 0.0) -> tuple[str, float]:
    """Return (path data in font units, advance width in px). RTL handled by HarfBuzz."""
    tt, glyph_set, upem, data = _font(kind)
    face = hb.Face(data)
    font = hb.Font(face)
    font.scale = (upem, upem)
    buf = hb.Buffer()
    buf.add_str(text)
    buf.guess_segment_properties()
    hb.shape(font, buf)

    order = tt.getGlyphOrder()
    scale = size / upem
    pen_cmds: list[str] = []
    x = 0.0
    for info, pos in zip(buf.glyph_infos, buf.glyph_positions):
        name = order[info.codepoint]
        pen = SVGPathPen(glyph_set)
        glyph_set[name].draw(TransformPen(pen, (1, 0, 0, 1, x + pos.x_offset, pos.y_offset)))
        cmd = pen.getCommands()
        if cmd:
            pen_cmds.append(cmd)
        x += pos.x_advance + (tracking / scale if tracking else 0)
    return " ".join(pen_cmds), x * scale


TEXT_MODE = bool(os.environ.get("TEXT_MODE"))

_WEIGHT = {"bold": 700, "semi": 600, "medium": 500, "regular": 400}


def svg_text(text: str, kind: str, size: float, x: float, y: float, fill: str,
             anchor: str = "start", tracking: float = 0.0, opacity: float = 1.0) -> str:
    if TEXT_MODE:  # debug: real <text> instead of outlines, for A/B pixel comparison
        return (f'<text x="{x:.2f}" y="{y:.2f}" fill="{fill}" font-family="Vazirmatn" '
                f'font-size="{size:.1f}" font-weight="{_WEIGHT[kind]}" '
                f'letter-spacing="{tracking}" text-anchor="{anchor}" xml:lang="fa">{text}</text>')
    d, width = shape(text, kind, size, tracking)
    x0 = x - width if anchor == "end" else (x - width / 2 if anchor == "middle" else x)
    return (f'<path d="{d}" transform="translate({x0:.2f} {y:.2f}) scale({size / _font(kind)[2]:.6f} '
            f'{-size / _font(kind)[2]:.6f})" fill="{fill}" opacity="{opacity}"/>')


def text_width(text: str, kind: str, size: float, tracking: float = 0.0) -> float:
    return shape(text, kind, size, tracking)[1]


def avatar_data_uri(size: int = 420) -> str:
    src = Image.open(SRC / "assets/images/my-avatar.jpg").convert("RGB")
    src.thumbnail((size, size), Image.LANCZOS)
    side = min(src.size)
    left = (src.width - side) // 2
    top = (src.height - side) // 2
    src = src.crop((left, top, left + side, top + side))
    buf = io.BytesIO()
    src.save(buf, "JPEG", quality=88, optimize=True)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()


def chip(x: float, y: float, text: str, accent: bool = False) -> tuple[str, float]:
    w = text_width(text, "medium", 17) + 46
    stroke = GOLD_2 if accent else LINE
    fill = "#1c1a12" if accent else INK_2
    color = GOLD if accent else TEXT
    markup = (f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="42" rx="21" fill="{fill}" '
              f'stroke="{stroke}" stroke-width="1.2"/>'
              + svg_text(text, "medium", 17, x + w / 2, y + 27, color, anchor="middle"))
    return markup, w


def hero() -> None:
    W, H = 1200, 348
    cx, cy, r = 168, 174, 104
    uri = avatar_data_uri()
    right = 1112

    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
        f'role="img" aria-label="صدرا سطوت — توسعه‌دهنده محصول و زیرساخت">',
        "<defs>",
        '<radialGradient id="glow" cx="18%" cy="26%" r="72%">'
        f'<stop offset="0%" stop-color="{GOLD}" stop-opacity="0.20"/>'
        f'<stop offset="55%" stop-color="{GOLD}" stop-opacity="0.04"/>'
        f'<stop offset="100%" stop-color="{GOLD}" stop-opacity="0"/></radialGradient>',
        f'<linearGradient id="nameGrad" x1="0" y1="0" x2="1" y2="0">'
        f'<stop offset="0%" stop-color="#f6e3ab"/><stop offset="55%" stop-color="{GOLD}"/>'
        f'<stop offset="100%" stop-color="#b8892a"/></linearGradient>',
        f'<linearGradient id="rule" x1="0" y1="0" x2="1" y2="0">'
        f'<stop offset="0%" stop-color="{GOLD}" stop-opacity="0"/>'
        f'<stop offset="45%" stop-color="{GOLD}" stop-opacity="0.85"/>'
        f'<stop offset="100%" stop-color="{GOLD}" stop-opacity="0"/></linearGradient>',
        '<pattern id="dots" width="26" height="26" patternUnits="userSpaceOnUse">'
        f'<circle cx="1.4" cy="1.4" r="1.4" fill="{GOLD}" opacity="0.14"/></pattern>',
        f'<clipPath id="avatarClip"><circle cx="{cx}" cy="{cy}" r="{r}"/></clipPath>',
        "</defs>",
        f'<rect width="{W}" height="{H}" rx="18" fill="{INK}"/>',
        '<rect width="100%" height="100%" rx="18" fill="url(#dots)"/>',
        '<rect width="100%" height="100%" rx="18" fill="url(#glow)"/>',
        f'<rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="17" fill="none" stroke="{LINE}"/>',
        # avatar
        f'<circle cx="{cx}" cy="{cy}" r="{r + 13}" fill="{GOLD}" opacity="0.07"/>',
        f'<image href="{uri}" x="{cx - r}" y="{cy - r}" width="{2 * r}" height="{2 * r}" '
        f'clip-path="url(#avatarClip)" preserveAspectRatio="xMidYMid slice"/>',
        f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{GOLD}" stroke-width="2.4"/>',
        f'<circle cx="{cx}" cy="{cy}" r="{r + 12}" fill="none" stroke="{GOLD}" stroke-width="1" opacity="0.35"/>',
        # status dot
        f'<circle cx="{cx + r * 0.72:.0f}" cy="{cy + r * 0.72:.0f}" r="15" fill="{INK}"/>',
        f'<circle cx="{cx + r * 0.72:.0f}" cy="{cy + r * 0.72:.0f}" r="9" fill="#39d98a"/>',
        # text block
        svg_text("صدرا سطوت", "bold", 62, right, 122, "url(#nameGrad)", anchor="end"),
        svg_text("SADRA SATVAT", "medium", 19, right, 158, MUTED, anchor="end", tracking=6.4),
        svg_text("توسعه‌دهنده محصول و زیرساخت", "semi", 30, right, 204, TEXT, anchor="end"),
        svg_text("میکروتیک، شبکه و سرویس‌های خودمیزبان را به محصولی قابل استفاده تبدیل می‌کنم.",
                 "regular", 19, right, 240, MUTED, anchor="end"),
    ]

    # chips, laid out right-to-left
    x = right
    for text, accent in (("آماده همکاری و پروژه جدید", True), ("تهران، ایران", False),
                         ("Rust · Python · React", False)):
        w = text_width(text, "medium", 17) + 46
        markup, _ = chip(x - w, 284, text, accent=accent)
        out.append(markup)
        x -= w + 12

    out.append(f'<rect x="0" y="{H - 2}" width="{W}" height="2" fill="url(#rule)"/>')
    out.append("</svg>")
    (ASSETS / ("hero_text.svg" if TEXT_MODE else "hero.svg")).write_text("\n".join(out), encoding="utf-8")


def divider() -> None:
    W = 1200
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="2" viewBox="0 0 {W} 2">'
           f'<defs><linearGradient id="g" x1="0" x2="1"><stop offset="0%" stop-color="{GOLD}" stop-opacity="0"/>'
           f'<stop offset="50%" stop-color="{GOLD}" stop-opacity="0.55"/>'
           f'<stop offset="100%" stop-color="{GOLD}" stop-opacity="0"/></linearGradient></defs>'
           f'<rect width="{W}" height="2" fill="url(#g)"/></svg>')
    (ASSETS / "divider.svg").write_text(svg, encoding="utf-8")


def stats() -> None:
    """Plain honest numbers, checked against the GitHub API at build time."""
    import json
    import subprocess

    repos = json.loads(subprocess.check_output(
        ["gh", "api", "users/sad-sat/repos", "--paginate"], text=True))
    public = len(repos)
    langs = sorted({r["language"] for r in repos if r["language"]})
    fa = {ord(d): "۰۱۲۳۴۵۶۷۸۹"[int(d)] for d in "0123456789"}
    cells = [(str(public).translate(fa), "مخزن عمومی"), ("۳", "محصول زنده"),
             (str(len(langs)).translate(fa), "زبان اصلی"), ("۳", "سال فعالیت")]
    W, H = 1200, 124
    cell = W // 4
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">',
             f'<rect width="{W}" height="{H}" rx="16" fill="{INK}"/>',
             f'<rect x="1" y="1" width="{W-2}" height="{H-2}" rx="15" fill="none" stroke="{LINE}"/>']
    for i, (num, label) in enumerate(cells):
        cx = cell * i + cell / 2
        if i:
            parts.append(f'<line x1="{cell*i}" y1="26" x2="{cell*i}" y2="{H-26}" stroke="{LINE}"/>')
        parts.append(svg_text(num, "bold", 40, cx, 66, GOLD, anchor="middle"))
        parts.append(svg_text(label, "medium", 17, cx, 96, MUTED, anchor="middle"))
    parts.append("</svg>")
    (ASSETS / "stats.svg").write_text("\n".join(parts), encoding="utf-8")


THUMBS = ["bsepar", "salmony", "wgmik", "pingtunnel", "netbox-floorplan", "film-offline"]


def thumbnails() -> None:
    PROJ.mkdir(parents=True, exist_ok=True)
    for name in THUMBS:
        src = SRC / f"assets/images/projects/{name}.jpg"
        if src.exists():
            shutil.copy2(src, PROJ / src.name)
    live = SRC / "_shots/final_desktop.png"
    if live.exists():
        im = Image.open(live).convert("RGB")
        # hero shot of the vCard site -> 1200x600 2:1 cover
        target = 1200 / 600
        w, h = im.size
        if w / h > target:
            new_w = int(h * target)
            im = im.crop(((w - new_w) // 2, 0, (w + new_w) // 2, h))
        else:
            new_h = int(w / target)
            im = im.crop((0, 0, w, new_h))
        im.resize((1200, 600), Image.LANCZOS).save(PROJ / "vcard.jpg", quality=88, optimize=True)


if __name__ == "__main__":
    ASSETS.mkdir(exist_ok=True)
    hero()
    divider()
    stats()
    thumbnails()
    print("hero.svg", (ASSETS / "hero.svg").stat().st_size // 1024, "KB")
