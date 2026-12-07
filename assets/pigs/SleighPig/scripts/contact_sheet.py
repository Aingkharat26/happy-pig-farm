"""Tile rendered frames into one sheet. Usage: python contact_sheet.py <dir> <out.png> [cols] [scale]"""
import sys
import os
from PIL import Image, ImageDraw

d, out = sys.argv[1], sys.argv[2]
cols = int(sys.argv[3]) if len(sys.argv) > 3 else 5
scale = float(sys.argv[4]) if len(sys.argv) > 4 else 0.5
files = sorted(f for f in os.listdir(d) if f.endswith(".png"))
ims = [Image.open(os.path.join(d, f)).convert("RGB") for f in files]
w, h = int(ims[0].width * scale), int(ims[0].height * scale)
rows = (len(ims) + cols - 1) // cols
sheet = Image.new("RGB", (w * cols, h * rows), "black")
dr = ImageDraw.Draw(sheet)
for i, (f, im) in enumerate(zip(files, ims)):
    x, y = (i % cols) * w, (i // cols) * h
    sheet.paste(im.resize((w, h)), (x, y))
    dr.text((x + 6, y + 4), f[:-4], fill=(255, 255, 0))
sheet.save(out)
print(out, len(ims))
