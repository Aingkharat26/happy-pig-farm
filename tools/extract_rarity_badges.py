from pathlib import Path
from collections import deque
import math
from PIL import Image

SRC = Path(r"C:\Users\engka\.gemini\antigravity\brain\6a2e1df3-0cc2-4c62-b892-9292e7cb9367\pig_rarity_badges_sheet_1797328518631.jpg")
OUT_DIR = Path(r"c:\Users\engka\OneDrive\เอกสาร\Raise a Pigs\Raise a Pigs\assets\ui\rarity_badges")
QA_OUT = Path(r"C:\Users\engka\.gemini\antigravity\brain\6a2e1df3-0cc2-4c62-b892-9292e7cb9367\rarity_badges_qa.png")

OUT_DIR.mkdir(parents=True, exist_ok=True)

im = Image.open(SRC).convert("RGB")

ROWS = [
    (145, 360),
    (360, 565),
    (565, 780),
    (768, 995),
]
COLS = [
    (20, 512),
    (512, 1004),
]
NAMES = [
    ["common", "uncommon"],
    ["rare", "epic"],
    ["legendary", "special"],
    ["secret", "limited"],
]


def color_dist(c1, c2):
    dr = c1[0] - c2[0]
    dg = c1[1] - c2[1]
    db = c1[2] - c2[2]
    return math.sqrt(dr * dr + dg * dg + db * db)


def is_parchment_or_shadow(rgb, bg, d):
    if d < 36:
        return True
    # Soft warm-beige drop shadow under badges: bright-ish, low saturation, close to cream hue
    r, g, b = rgb
    mx, mn = max(r, g, b), min(r, g, b)
    sat = (mx - mn) / max(1, mx)
    lum = 0.299 * r + 0.587 * g + 0.114 * b
    if d < 46 and sat < 0.18 and lum > 180:
        return True
    return False


def extract_badge(crop_im: Image.Image) -> Image.Image:
    w, h = crop_im.size
    px = crop_im.load()

    samples = []
    for sx in (1, 2, 3, w - 4, w - 3, w - 2):
        for sy in (1, 2, 3, h - 4, h - 3, h - 2):
            samples.append(px[sx, sy])
    bg = (
        sorted(c[0] for c in samples)[len(samples) // 2],
        sorted(c[1] for c in samples)[len(samples) // 2],
        sorted(c[2] for c in samples)[len(samples) // 2],
    )

    dist = [[color_dist(px[x, y], bg) for x in range(w)] for y in range(h)]
    bg_mask = [[False] * w for _ in range(h)]
    q = deque()

    for x in range(w):
        for y in (0, h - 1):
            if is_parchment_or_shadow(px[x, y], bg, dist[y][x]) and not bg_mask[y][x]:
                bg_mask[y][x] = True
                q.append((y, x))
    for y in range(h):
        for x in (0, w - 1):
            if is_parchment_or_shadow(px[x, y], bg, dist[y][x]) and not bg_mask[y][x]:
                bg_mask[y][x] = True
                q.append((y, x))

    while q:
        cy, cx = q.popleft()
        for ny, nx in ((cy - 1, cx), (cy + 1, cx), (cy, cx - 1), (cy, cx + 1)):
            if 0 <= ny < h and 0 <= nx < w and not bg_mask[ny][nx]:
                if is_parchment_or_shadow(px[nx, ny], bg, dist[ny][nx]):
                    bg_mask[ny][nx] = True
                    q.append((ny, nx))

    # Keep only the largest connected foreground component (eliminates stray specks!)
    visited = [[False] * w for _ in range(h)]
    best_comp = []
    for y in range(h):
        for x in range(w):
            if not bg_mask[y][x] and not visited[y][x]:
                comp = []
                cq = deque([(y, x)])
                visited[y][x] = True
                while cq:
                    cy, cx = cq.popleft()
                    comp.append((cy, cx))
                    for ny, nx in ((cy - 1, cx), (cy + 1, cx), (cy, cx - 1), (cy, cx + 1)):
                        if 0 <= ny < h and 0 <= nx < w and not bg_mask[ny][nx] and not visited[ny][nx]:
                            visited[ny][nx] = True
                            cq.append((ny, nx))
                if len(comp) > len(best_comp):
                    best_comp = comp

    fg_mask = [[False] * w for _ in range(h)]
    for cy, cx in best_comp:
        fg_mask[cy][cx] = True

    out = Image.new("RGBA", (w, h))
    opx = out.load()

    min_x, min_y, max_x, max_y = w, h, 0, 0
    for y in range(h):
        for x in range(w):
            r, g, b = px[x, y]
            if not fg_mask[y][x]:
                opx[x, y] = (r, g, b, 0)
            else:
                touches_bg = False
                for ny in (y - 1, y, y + 1):
                    for nx in (x - 1, x, x + 1):
                        if ny < 0 or ny >= h or nx < 0 or nx >= w or not fg_mask[ny][nx]:
                            touches_bg = True
                            break
                    if touches_bg:
                        break
                if touches_bg:
                    a = int(max(0.0, min(255.0, (dist[y][x] - 42.0) / 36.0 * 255.0)))
                else:
                    a = 255
                opx[x, y] = (r, g, b, a)
                if a > 20:
                    if x < min_x: min_x = x
                    if x > max_x: max_x = x
                    if y < min_y: min_y = y
                    if y > max_y: max_y = y

    x0 = max(0, min_x - 3)
    y0 = max(0, min_y - 3)
    x1 = min(w, max_x + 4)
    y1 = min(h, max_y + 4)
    return out.crop((x0, y0, x1, y1))


extracted = []
for r_idx, (y0, y1) in enumerate(ROWS):
    for c_idx, (x0, x1) in enumerate(COLS):
        name = NAMES[r_idx][c_idx]
        crop = im.crop((x0, y0, x1, y1))
        badge = extract_badge(crop)
        out_path = OUT_DIR / f"badge_{name}.png"
        badge.save(out_path, "PNG")
        extracted.append((name, badge))
        print(f"Saved {out_path.name}: {badge.size}")

cell_w, cell_h = 480, 200
qa = Image.new("RGBA", (cell_w * 2, cell_h * 4), (40, 44, 54, 255))
qpx = qa.load()
for y in range(qa.height):
    for x in range(qa.width):
        if ((x // 16) + (y // 16)) % 2 == 0:
            qpx[x, y] = (58, 64, 76, 255)

for idx, (name, badge) in enumerate(extracted):
    r, c = idx // 2, idx % 2
    b_copy = badge.copy()
    b_copy.thumbnail((cell_w - 24, cell_h - 24), Image.LANCZOS)
    px_x = c * cell_w + (cell_w - b_copy.width) // 2
    px_y = r * cell_h + (cell_h - b_copy.height) // 2
    qa.alpha_composite(b_copy, (px_x, py_y if False else px_y))

qa.save(QA_OUT, "PNG")
print("Saved QA sheet:", QA_OUT)
