#!/usr/bin/env python3
"""IRAVYA Enterprise branded post generator.

Usage:
  python3 tools/make_post.py spec.json OUTDIR

spec.json:
{
  "kind": "post" | "story",          # post = 1080x1350 (4:5), story = 1080x1920
  "slides": [                         # 1 slide = single post, 2-10 = carousel
    {
      "tag": "AI TIP #1",             # small gold label at top (optional)
      "headline": "Big bold hook text",
      "body": ["line or bullet", "..."],   # optional, each item a bullet
      "cta": "DM 'AI' to get started"      # optional gold button at bottom
    }
  ]
}
Writes slide_01.jpg, slide_02.jpg ... into OUTDIR and prints their paths.
"""
import json, os, sys, textwrap
from PIL import Image, ImageChops, ImageDraw, ImageFont, ImageFilter

NAVY_DARK = (6, 16, 36)
NAVY = (14, 33, 66)
GOLD = (212, 175, 55)
GOLD_LIGHT = (240, 210, 120)
WHITE = (245, 245, 245)
MUTED = (175, 188, 210)
GREEN = (76, 175, 80)

FONT_DIR = "/usr/share/fonts/truetype/google-fonts"
def font(name, size):
    for p in (f"{FONT_DIR}/{name}", f"{FONT_DIR}/ofl/poppins/{name}"):
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", size)

def bg(w, h):
    img = Image.new("RGB", (w, h), NAVY_DARK)
    d = ImageDraw.Draw(img)
    for y in range(h):  # vertical gradient
        t = y / h
        c = tuple(int(NAVY_DARK[i] * (1 - t) + NAVY[i] * t) for i in range(3))
        d.line([(0, y), (w, y)], fill=c)
    glow = Image.new("RGB", (w, h), (0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.ellipse([w * 0.55, -h * 0.12, w * 1.25, h * 0.32], fill=(60, 48, 12))
    gd.ellipse([-w * 0.4, h * 0.6, w * 0.7, h * 1.25], fill=(20, 50, 110))
    glow = glow.filter(ImageFilter.GaussianBlur(160))
    img = ImageChops.add(img, glow)
    d = ImageDraw.Draw(img)
    for x in range(0, w, 54):  # subtle dot grid
        for y in range(0, h, 54):
            d.point((x, y), fill=(40, 60, 95))
    return img

def wrap(draw, text, fnt, max_w):
    words, lines, cur = text.split(), [], ""
    for wd in words:
        trial = (cur + " " + wd).strip()
        if draw.textlength(trial, font=fnt) <= max_w:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            cur = wd
    if cur:
        lines.append(cur)
    return lines

def fit_headline(draw, text, max_w, max_h, start=96, minimum=52):
    size = start
    while size >= minimum:
        f = font("Poppins-Bold.ttf", size)
        lines = wrap(draw, text, f, max_w)
        lh = int(size * 1.18)
        if lh * len(lines) <= max_h:
            return f, lines, lh
        size -= 4
    f = font("Poppins-Bold.ttf", minimum)
    return f, wrap(draw, text, f, max_w), int(minimum * 1.18)

def render(slide, idx, total, kind):
    W, H = (1080, 1920) if kind == "story" else (1080, 1350)
    img = bg(W, H)
    d = ImageDraw.Draw(img)
    M = 90
    top = 120 if kind == "story" else 80

    # brand header
    d.rectangle([M, top, M + 10, top + 52], fill=GOLD)
    d.text((M + 28, top - 4), "IRAVYA", font=font("Poppins-Bold.ttf", 38), fill=WHITE)
    d.text((M + 28, top + 36), "ENTERPRISE", font=font("Poppins-Medium.ttf", 18), fill=GOLD)
    if total > 1:
        lbl = f"{idx}/{total}"
        f = font("Poppins-Medium.ttf", 26)
        tw = d.textlength(lbl, font=f)
        d.rounded_rectangle([W - M - tw - 36, top + 4, W - M, top + 50], 22, outline=GOLD, width=2)
        d.text((W - M - tw - 18, top + 10), lbl, font=f, fill=GOLD)

    y = top + 150 if kind == "story" else top + 130
    if slide.get("tag"):
        f = font("Poppins-Bold.ttf", 28)
        tw = d.textlength(slide["tag"].upper(), font=f)
        d.rounded_rectangle([M, y, M + tw + 44, y + 54], 27, fill=GOLD)
        d.text((M + 22, y + 9), slide["tag"].upper(), font=f, fill=NAVY_DARK)
        y += 90

    footer_h = 150
    cta_h = 120 if slide.get("cta") else 0
    body = slide.get("body") or []
    body_f = font("Poppins-Regular.ttf", 38 if kind == "post" else 44)
    body_lines = []
    for b in body:
        ls = wrap(d, b, body_f, W - 2 * M - 60)
        body_lines.append(ls)
    body_h = sum(len(ls) * 54 + 26 for ls in body_lines)

    avail = H - y - footer_h - cta_h - body_h - 60
    hf, hlines, lh = fit_headline(d, slide["headline"], W - 2 * M, max(avail, 200),
                                  start=104 if kind == "story" else 92)
    block = lh * len(hlines) + 74 + body_h
    free = (H - footer_h - cta_h - 60) - y - block
    if free > 0:
        y += int(free * 0.42)
    for i, ln in enumerate(hlines):
        col = GOLD_LIGHT if i == len(hlines) - 1 and len(hlines) > 1 else WHITE
        d.text((M, y), ln, font=hf, fill=col)
        y += lh
    y += 24
    d.rectangle([M, y, M + 120, y + 6], fill=GOLD)
    y += 50

    for ls in body_lines:
        d.ellipse([M + 4, y + 18, M + 22, y + 36], fill=GOLD)
        for j, ln in enumerate(ls):
            d.text((M + 50, y + j * 54), ln, font=body_f, fill=WHITE if j == 0 else MUTED)
        y += len(ls) * 54 + 26

    if slide.get("cta"):
        f = font("Poppins-Bold.ttf", 36)
        cy = H - footer_h - 110
        d.rounded_rectangle([M, cy, W - M, cy + 92], 46, fill=GOLD)
        tw = d.textlength(slide["cta"], font=f)
        d.text(((W - tw) / 2, cy + 22), slide["cta"], font=f, fill=NAVY_DARK)

    # footer
    fy = H - footer_h + 30
    d.line([M, fy, W - M, fy], fill=(50, 70, 105), width=2)
    f = font("Poppins-Medium.ttf", 28)
    d.text((M, fy + 30), "@iravya_enterprise", font=f, fill=WHITE)
    right = "Bharuch, Gujarat"
    tw = d.textlength(right, font=f)
    d.text((W - M - tw, fy + 30), right, font=f, fill=MUTED)
    if total > 1 and idx < total:
        f2 = font("Poppins-Bold.ttf", 26)
        sw = "Swipe  >>"
        tw = d.textlength(sw, font=f2)
        d.text(((W - tw) / 2, fy - 50), sw, font=f2, fill=GOLD)
    return img

def main():
    spec = json.load(open(sys.argv[1]))
    out = sys.argv[2]
    os.makedirs(out, exist_ok=True)
    kind = spec.get("kind", "post")
    slides = spec["slides"]
    paths = []
    for i, s in enumerate(slides, 1):
        p = os.path.join(out, f"slide_{i:02d}.jpg")
        render(s, i, len(slides), kind).save(p, "JPEG", quality=92, optimize=True)
        paths.append(p)
    print("\n".join(paths))

if __name__ == "__main__":
    main()
