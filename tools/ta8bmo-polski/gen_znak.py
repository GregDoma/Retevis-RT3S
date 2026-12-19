#!/usr/bin/env python3
# Generuje znak_m0sqq_96x171.gray: obraz 96x171, 8 bit szarości (jak zdjęcie
# w TA8BMO v2.x), czarne tło, biały napis M0SQQ. Wymaga Pillow i DejaVu Sans Bold.
# Autor: M0SQQ.
import os, sys
from PIL import Image, ImageDraw, ImageFont
W, H = 96, 171
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
img = Image.new("L", (W, H), 0)
dr = ImageDraw.Draw(img)
size = 40
while True:
    f = ImageFont.truetype(FONT, size)
    l, t, r, b = dr.textbbox((0, 0), "M0SQQ", font=f)
    if r - l <= W - 4 or size <= 8:
        break
    size -= 1
dr.text(((W - (r - l)) // 2 - l, (H - (b - t)) // 2 - t), "M0SQQ", font=f, fill=255)
out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "znak_m0sqq_96x171.gray")
open(out, "wb").write(img.tobytes())
if len(sys.argv) > 2:
    img.resize((W * 3, H * 3), Image.NEAREST).save(sys.argv[2])
print(out, size)
