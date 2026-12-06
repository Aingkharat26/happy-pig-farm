"""Generate crisp 1024x1024 stylized chibi PBR textures from scratch for PinkPigGirl Vendor NPC."""
import os
import math
from PIL import Image, ImageDraw, ImageFilter

TEX_DIR = r"D:\ModelPigHappyPigFarm\VendorNPC_PinkPigGirl\textures"
os.makedirs(TEX_DIR, exist_ok=True)


def save_solid_rgba(name, rgb, size=256):
    im = Image.new("RGBA", (size, size), (*rgb, 255))
    im.save(os.path.join(TEX_DIR, name))


def make_face_tex():
    sz = 1024
    im = Image.new("RGBA", (sz, sz), (255, 224, 206, 255))
    ov = Image.new("RGBA", (sz, sz), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    for cx in (int(sz * 0.30), int(sz * 0.70)):
        cy = int(sz * 0.56)
        for r, a in ((82, 24), (58, 38), (36, 52)):
            d.ellipse((cx - r, cy - int(r * 0.72), cx + r, cy + int(r * 0.72)), fill=(255, 126, 144, a))
    d.ellipse((sz // 2 - 14, int(sz * 0.53) - 8, sz // 2 + 14, int(sz * 0.53) + 8), fill=(255, 165, 165, 55))
    ov = ov.filter(ImageFilter.GaussianBlur(14))
    im = Image.alpha_composite(im, ov)
    im.save(os.path.join(TEX_DIR, "T_Vendor_Face.png"))


def make_eye_tex():
    sz = 512
    im = Image.new("RGBA", (sz, sz), (40, 16, 12, 255))
    d = ImageDraw.Draw(im)
    cx, cy = sz // 2, sz // 2
    d.ellipse((24, 24, sz - 24, sz - 24), fill=(68, 28, 16, 255))
    d.ellipse((52, 52, sz - 52, sz - 52), fill=(116, 50, 22, 255))
    cres = Image.new("RGBA", (sz, sz), (0, 0, 0, 0))
    cd = ImageDraw.Draw(cres)
    cd.ellipse((78, 142, sz - 78, sz - 40), fill=(240, 156, 58, 215))
    cres = cres.filter(ImageFilter.GaussianBlur(16))
    im = Image.alpha_composite(im, cres)
    d = ImageDraw.Draw(im)
    d.ellipse((cx - 72, cy - 82, cx + 72, cy + 68), fill=(24, 10, 8, 255))
    d.ellipse((cx - 108, cy - 122, cx - 26, cy - 38), fill=(255, 255, 255, 255))
    d.ellipse((cx + 46, cy + 52, cx + 84, cy + 90), fill=(255, 252, 240, 245))
    d.ellipse((cx + 76, cy - 92, cx + 96, cy - 72), fill=(255, 255, 255, 215))
    im.save(os.path.join(TEX_DIR, "T_Vendor_Eye.png"))


def make_hair_tex():
    # Smooth vibrant glossy bubblegum-pink hair gradient (no harsh stripes!)
    sz = 512
    im = Image.new("RGBA", (sz, sz), (244, 92, 152, 255))
    d = ImageDraw.Draw(im)
    for y in range(sz):
        v = y / (sz - 1)
        hl = math.exp(-((v - 0.32) / 0.14) ** 2) * 38.0
        r = int(min(255, max(0, 244 - 16 * v + hl)))
        g = int(min(255, max(0, 96 - 18 * v + hl * 1.25)))
        b = int(min(255, max(0, 154 - 14 * v + hl * 0.95)))
        d.line([(0, y), (sz, y)], fill=(r, g, b, 255))
    im.save(os.path.join(TEX_DIR, "T_Vendor_Hair.png"))


def make_apron_tex():
    sz = 1024
    im = Image.new("RGBA", (sz, sz), (252, 246, 250, 255))
    d = ImageDraw.Draw(im)
    # Soft pastel pink border along bottom & sides
    d.rectangle((0, sz - 110, sz, sz), fill=(246, 148, 184, 255))
    d.rectangle((0, sz - 122, sz, sz - 110), fill=(228, 104, 152, 255))
    # Rounded decorative apron pocket
    d.rounded_rectangle((290, 330, 734, 745), radius=56, fill=(255, 238, 245, 255), outline=(235, 124, 166, 255), width=10)
    # Cute piggy animal motif inside pocket
    cx, cy = 512, 542
    d.polygon([(cx - 106, cy - 54), (cx - 126, cy - 128), (cx - 48, cy - 92)], fill=(255, 176, 198, 255), outline=(218, 108, 140, 255))
    d.polygon([(cx + 106, cy - 54), (cx + 126, cy - 128), (cx + 48, cy - 92)], fill=(255, 176, 198, 255), outline=(218, 108, 140, 255))
    d.ellipse((cx - 118, cy - 96, cx + 118, cy + 104), fill=(255, 194, 210, 255), outline=(218, 108, 140, 255), width=7)
    d.ellipse((cx - 48, cy - 12, cx + 48, cy + 52), fill=(255, 146, 172, 255), outline=(205, 92, 126, 255), width=5)
    d.ellipse((cx - 22, cy + 8, cx - 8, cy + 32), fill=(115, 42, 62, 255))
    d.ellipse((cx + 8, cy + 8, cx + 22, cy + 32), fill=(115, 42, 62, 255))
    d.ellipse((cx - 70, cy - 44, cx - 44, cy - 18), fill=(52, 24, 24, 255))
    d.ellipse((cx + 44, cy - 44, cx + 70, cy - 18), fill=(52, 24, 24, 255))
    d.ellipse((cx - 66, cy - 40, cx - 56, cy - 30), fill=(255, 255, 255, 255))
    d.ellipse((cx + 48, cy - 40, cx + 58, cy - 30), fill=(255, 255, 255, 255))
    d.ellipse((cx - 94, cy + 2, cx - 58, cy + 28), fill=(255, 132, 158, 180))
    d.ellipse((cx + 58, cy + 2, cx + 94, cy + 28), fill=(255, 132, 158, 180))
    im.save(os.path.join(TEX_DIR, "T_Vendor_Apron.png"))


def make_leather_tex():
    # Rich smooth warm fantasy brown leather gradient
    sz = 512
    im = Image.new("RGBA", (sz, sz), (132, 74, 42, 255))
    d = ImageDraw.Draw(im)
    for y in range(sz):
        v = y / (sz - 1)
        r = int(146 - 28 * v)
        g = int(84 - 18 * v)
        b = int(48 - 12 * v)
        d.line([(0, y), (sz, y)], fill=(r, g, b, 255))
    im.save(os.path.join(TEX_DIR, "T_Vendor_Leather.png"))


def main():
    save_solid_rgba("T_Vendor_Skin.png", (255, 224, 206))
    make_face_tex()
    make_eye_tex()
    make_hair_tex()
    make_apron_tex()
    make_leather_tex()
    save_solid_rgba("T_Vendor_White.png", (252, 250, 252))
    save_solid_rgba("T_Vendor_PinkDress.png", (244, 114, 164))
    save_solid_rgba("T_Vendor_RedRibbon.png", (218, 42, 60))
    save_solid_rgba("T_Vendor_Gold.png", (245, 198, 66))
    save_solid_rgba("T_Vendor_Dark.png", (44, 22, 22))
    print("Generated all Vendor NPC textures in", TEX_DIR)


if __name__ == "__main__":
    main()
