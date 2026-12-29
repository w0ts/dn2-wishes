"""Contact sheet of emulator screenshots (MDUI agent, 2026-12-28): python sheet.py OUT.png COLS SCALE LABEL=PNG ...

Each PNG is scaled by SCALE (0.5 = half), drawn with its LABEL above it, COLS to a row. Run where PIL is (the bench image).
"""

from __future__ import annotations

import sys

from PIL import Image, ImageDraw


def main(argv: list[str]) -> int:
    if len(argv) < 4:
        print(__doc__)
        return 2
    out, cols, scale = argv[0], int(argv[1]), float(argv[2])
    items = [a.split("=", 1) for a in argv[3:]]
    if any(len(i) != 2 for i in items):
        print("every item must be LABEL=PNG")
        return 2
    ims = [(label, Image.open(path).convert("RGB")) for label, path in items]
    w = max(int(im.width * scale) for _, im in ims)
    h = max(int(im.height * scale) for _, im in ims)
    pad, lab = 8, 14
    rows = (len(ims) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * (w + pad) + pad, rows * (h + lab + pad) + pad), (90, 90, 90))
    d = ImageDraw.Draw(sheet)
    for k, (label, im) in enumerate(ims):
        x = pad + (k % cols) * (w + pad)
        y = pad + (k // cols) * (h + lab + pad)
        d.text((x, y), label, fill=(255, 255, 0))
        sheet.paste(im.resize((int(im.width * scale), int(im.height * scale)), Image.NEAREST), (x, y + lab))
    sheet.save(out)
    print(f"{out}: {len(ims)} shots")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
