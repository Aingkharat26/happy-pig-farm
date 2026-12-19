"""Resize the 7 owner-supplied birth reveal frames (2336x1752) to 1024x768 for Roblox upload.

Usage: python -I tools/make_birth_reveal_1024.py
Input : assets/ui/birth_reveal/BirthReveal_<Rarity>.png
Output: assets/ui/birth_reveal/upload1024/BirthReveal_<Rarity>_1024.png
"""
import os
from PIL import Image

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "ui", "birth_reveal")
NAMES = ["Common", "Uncommon", "Rare", "Epic", "Legend", "Spacial", "Secret"]

for n in NAMES:
    src = os.path.join(ROOT, f"BirthReveal_{n}.png")
    im = Image.open(src).convert("RGBA")
    out = im.resize((1024, 768), Image.LANCZOS)
    dst = os.path.join(ROOT, "upload1024", f"BirthReveal_{n}_1024.png")
    out.save(dst, optimize=True)
    print(n, im.size, "->", out.size, "bbox", im.getchannel("A").getbbox())
