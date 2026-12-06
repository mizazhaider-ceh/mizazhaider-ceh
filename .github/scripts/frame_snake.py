#!/usr/bin/env python3
"""Wrap the generated snake SVG in a full-bleed dark frame so it never shows a
white background, in GitHub light or dark mode."""
import re, sys

src_path, out_path = sys.argv[1], sys.argv[2]
light = len(sys.argv) > 3 and sys.argv[3] == "light"
BG, PANEL, BORDER = ("#FFFFFF", "#F7FAF8", "#D3DCD6") if light else ("#0D1117", "#0A0F0B", "#283028")
src = open(src_path).read()
head = re.search(r"<svg[^>]*>", src)
vb = re.search(r'viewBox="([^"]+)"', head.group(0)).group(1).split()
vx, vy, vw, vh = map(float, vb)
inner = src[head.end():src.rfind("</svg>")]
W, pad = 1200, 24
iw = W - 2 * pad - 48
ih = iw * vh / vw
H = round(8 + 24 + ih + 24 + 24)
out = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">'
       f'<rect width="{W}" height="{H}" fill="{BG}"/>'
       f'<rect x="{pad}" y="8" width="{W-2*pad}" height="{H-32}" rx="18" fill="{PANEL}" stroke="{BORDER}"/>'
       f'<svg x="{pad+24}" y="32" width="{iw:.1f}" height="{ih:.1f}" viewBox="{vx} {vy} {vw} {vh}">{inner}</svg></svg>')
open(out_path, "w").write(out)
print(f"framed {src_path} -> {out_path} ({W}x{H})")
