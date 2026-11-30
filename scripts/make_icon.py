"""Draw the application icon: a report sheet with a table and a check badge.

Usage:  python scripts/make_icon.py
Writes assets/app.ico (16-256 px) and docs/icon.png. Requires Pillow.
"""

from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent

S = 1024  # draw large, then downscale for smooth edges
TEAL, TEAL_DARK = (31, 107, 92, 255), (22, 80, 69, 255)
PAPER, LINE, HEAD = (255, 255, 255, 255), (150, 175, 170, 255), (214, 232, 228, 255)
GOLD = (233, 176, 64, 255)

im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
d = ImageDraw.Draw(im)
d.rounded_rectangle((40, 40, S - 40, S - 40), radius=200, fill=TEAL)

# sheet with folded corner
x0, y0, x1, y1, fold = 250, 170, 774, 860, 130
d.polygon([(x0, y0), (x1 - fold, y0), (x1, y0 + fold), (x1, y1), (x0, y1)], fill=PAPER)
d.polygon([(x1 - fold, y0), (x1 - fold, y0 + fold), (x1, y0 + fold)], fill=HEAD)

# title bar (right aligned, Hebrew-style)
d.rounded_rectangle((420, 250, 690, 300), radius=20, fill=TEAL)

# table: header row + rows, three columns
tx0, tx1, ty = 310, 714, 370
d.rectangle((tx0, ty, tx1, ty + 70), fill=HEAD)
rows = 5
for i in range(rows + 1):
    y = ty + 70 + i * 70 if i else ty
    d.line((tx0, y, tx1, y), fill=LINE, width=10)
d.line((tx0, ty + 70, tx1, ty + 70), fill=LINE, width=10)
bottom = ty + 70 * (rows + 1)
for x in (tx0, 450, 590, tx1):
    d.line((x, ty, x, bottom), fill=LINE, width=10)

# gold badge (a grade / star mark) on the corner
cx, cy, r = 740, 780, 150
d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=GOLD, outline=PAPER, width=26)
d.line((cx - 70, cy + 5, cx - 20, cy + 60), fill=PAPER, width=40)
d.line((cx - 20, cy + 60, cx + 75, cy - 55), fill=PAPER, width=40)

icon = im.resize((256, 256), Image.LANCZOS)
SIZES = [(n, n) for n in (16, 24, 32, 48, 64, 128, 256)]
icon.save(ROOT / "assets" / "app.ico", sizes=SIZES)
icon.save(ROOT / "docs" / "icon.png")
print("Saved assets/app.ico and docs/icon.png")
