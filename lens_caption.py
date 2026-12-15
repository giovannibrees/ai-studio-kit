#!/usr/bin/env python3
# Copyright (c) 2026 Giovanni Brees. Free to use, not for resale: see LICENSE.
"""Caption drawn as light on a lens or screen (first-person shots of smart glasses, a heads-up display): green additive text
with a soft dark dimming patch behind it, so it reads on white shirts and bright streets. Never ask the image or video model
to write the caption. Usage: python3 lens_caption.py src.png out.jpg "line one|line two" [SPEAKER]"""
import sys, os
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import numpy as np
def _font(size, bold=True):
    for p in (['/usr/share/fonts/opentype/inter/Inter-SemiBold.otf', '/System/Library/Fonts/Supplemental/Arial Bold.ttf', '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'] if bold else
              ['/usr/share/fonts/opentype/inter/Inter-Regular.otf', '/System/Library/Fonts/Supplemental/Arial.ttf', '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf']):
        if os.path.exists(p): return ImageFont.truetype(p, size)
    return ImageFont.load_default()
def caption(src, out, text, speaker="", cx=0.5, cy=0.74, color=(0.42, 1.0, 0.62)):
    im = Image.open(src).convert('RGB').resize((1920, 1080), Image.LANCZOS); W, H = im.size
    base = np.asarray(im).astype(np.float32) / 255
    layer = Image.new('L', (W, H), 0); d = ImageDraw.Draw(layer); f, sm = _font(46), _font(22, False)
    lines = text.split('|'); tw = max(d.textlength(l, font=f) for l in lines)
    x0 = int(W * cx - tw / 2); y0 = int(H * cy - 26 * (len(lines) - 1))
    if speaker: d.text((x0, y0 - 34), speaker, font=sm, fill=150)
    for i, l in enumerate(lines): d.text((x0, y0 + i * 58), l, font=f, fill=255)
    glow = layer.filter(ImageFilter.GaussianBlur(6))
    shade = np.asarray(layer.filter(ImageFilter.MaxFilter(15)).filter(ImageFilter.GaussianBlur(22)), np.float32) / 255
    base = base * (1 - 0.62 * np.clip(shade * 1.8, 0, 1)[..., None])
    L = np.clip((np.asarray(layer, np.float32) * 0.95 + np.asarray(glow, np.float32) * 0.55) / 255, 0, 1)[..., None]
    Image.fromarray((np.clip(base + L * np.array(color, np.float32) * 0.95, 0, 1) * 255).astype(np.uint8)).save(out, quality=94)
if __name__ == '__main__':
    caption(sys.argv[1], sys.argv[2], sys.argv[3], *(sys.argv[4:5]))
