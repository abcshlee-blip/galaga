#!/usr/bin/env python3
"""겔러그 (GALAGA) PWA 아이콘 생성기 — 깊은 우주 배경 위 픽셀 아트 전투기."""
import math
import random
from PIL import Image, ImageDraw, ImageFilter

BG_DEEP = (5, 7, 15)          # #05070f
GLOW_CYAN = (34, 211, 238)    # #22d3ee
W = 256, 238, 252             # 선체 하이라이트
S = 202, 216, 244             # 선체 그림자
RED = 255, 59, 92             # #ff3b5c
DARKRED = 176, 22, 52
CYAN = 34, 211, 238
BLUE = 59, 130, 246
YEL = 255, 212, 59

# 16x16 겔러그 전투기(플레이어 기체) 픽셀 도안
SHIP_BASE = [
    ".......WW.......",
    "......WSSW......",
    "......WCCW......",
    "......WCCW......",
    "......WSSW......",
    ".W....WRRW....W.",
    ".WW...WRRW...WW.",
    ".WSW..WRRW..WSW.",
    ".WSSW.WRRW.WSSW.",
    ".WSSWWWRRWWWSSW.",
    ".WRSWWRRRRWWSRW.",
    "..WRRWRRRRWRRW..",
    "...WRRRRRRRRW...",
    "....WWRRRRWW....",
    ".....WW..WW.....",
    ".....YY..YY.....",
]



def with_outline(grid):
    """실루엣 바깥 둘레에만 1px 어두운 외곽선을 둘러 픽셀 아트를 또렷하게."""
    h, w = len(grid), len(grid[0])

    def solid(r, c):
        return 0 <= r < h and 0 <= c < w and grid[r][c] != "."

    out = []
    for r in range(h):
        line = ""
        for c in range(w):
            if solid(r, c):
                line += grid[r][c]
                continue
            # 기체 사이 벌어진 틈(양쪽이 모두 채워진 칸)은 외곽선을 넣지 않는다
            gap_h = solid(r, c - 1) and solid(r, c + 1)
            gap_v = solid(r - 1, c) and solid(r + 1, c)
            near = any(solid(r + dr, c + dc)
                       for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1)))
            line += "O" if near and not (gap_h or gap_v) else "."
        out.append(line)
    return out


SHIP = with_outline(SHIP_BASE)

PALETTE = {
    "W": W,
    "S": S,
    "R": RED,
    "r": DARKRED,
    "C": CYAN,
    "B": BLUE,
    "Y": YEL,
    "O": (8, 13, 28),
}


def starfield(size, seed=7):
    """별이 총총한 우주 배경."""
    img = Image.new("RGB", (size, size), BG_DEEP)
    draw = ImageDraw.Draw(img)
    # 은은한 성운 그라데이션
    neb = Image.new("RGB", (size, size), BG_DEEP)
    nd = ImageDraw.Draw(neb)
    nd.ellipse([-size * 0.35, size * 0.05, size * 0.75, size * 0.95],
               fill=(10, 20, 46))
    nd.ellipse([size * 0.35, -size * 0.30, size * 1.30, size * 0.55],
               fill=(16, 12, 40))
    neb = neb.filter(ImageFilter.GaussianBlur(size * 0.10))
    img = Image.blend(img, neb, 0.75)
    draw = ImageDraw.Draw(img)

    rnd = random.Random(seed)
    for _ in range(int(size * 0.09)):
        x = rnd.randrange(size)
        y = rnd.randrange(size)
        pick = rnd.random()
        if pick < 0.08:
            r = 4 if size >= 384 else 2
            col = (255, 255, 255)
        elif pick < 0.30:
            r = 3 if size >= 384 else 2
            col = (196, 214, 248)
        else:
            r = 2 if size >= 384 else 1
            col = (120, 140, 180)
        draw.rectangle([x, y, x + r - 1, y + r - 1], fill=col)
    return img


def draw_ship(size, scale):
    """픽셀 아트 전투기를 정수배로 확대해 그린 RGBA 레이어."""
    grid = len(SHIP)
    px = max(1, round(size * scale / grid))
    side = grid * px
    sprite = Image.new("RGBA", (side, side), (0, 0, 0, 0))
    sd = ImageDraw.Draw(sprite)
    for row, line in enumerate(SHIP):
        for col, ch in enumerate(line):
            if ch == ".":
                continue
            x0, y0 = col * px, row * px
            sd.rectangle([x0, y0, x0 + px - 1, y0 + px - 1],
                         fill=PALETTE[ch] + (255,))
    # 픽셀 사이 이음새 제거용: 확대 후 NEAREST 유지
    return sprite, side


def build(size, scale=0.76, seed=7):
    base = starfield(size, seed=seed).convert("RGBA")

    sprite, side = draw_ship(size, scale)
    # 뒤쪽 발광(엔진/네온) — 부드러운 광휘
    glow = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    cx, cy = size // 2, size // 2
    gd.ellipse([cx - side * 0.46, cy - side * 0.46,
                cx + side * 0.46, cy + side * 0.46],
               fill=GLOW_CYAN + (46,))
    glow = glow.filter(ImageFilter.GaussianBlur(size * 0.055))
    base = Image.alpha_composite(base, glow)

    # 그림자 — 살짝 아래로 어두운 판
    shadow = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    sh = ImageDraw.Draw(shadow)
    sh.ellipse([cx - side * 0.34, cy + side * 0.24,
                cx + side * 0.34, cy + side * 0.46],
               fill=(0, 0, 0, 150))
    shadow = shadow.filter(ImageFilter.GaussianBlur(size * 0.03))
    base = Image.alpha_composite(base, shadow)

    layer = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    layer.paste(sprite, (cx - side // 2, cy - side // 2), sprite)
    return Image.alpha_composite(base, layer).convert("RGB")


def main():
    out = "downloads/galaga-pwa"
    build(512, 0.76, seed=7).save(f"{out}/icon-512.png", optimize=True)
    build(192, 0.84, seed=7).resize((192, 192), Image.NEAREST).save(
        f"{out}/icon-192.png", optimize=True)
    # maskable: 안전 영역(가운데 80%) 안에 들어오도록 조금 작게
    build(512, 0.58, seed=7).save(f"{out}/icon-maskable-512.png", optimize=True)
    # iOS 홈 화면 아이콘
    build(512, 0.72, seed=7).resize((180, 180), Image.LANCZOS).save(
        f"{out}/apple-touch-icon.png", optimize=True)
    # 미리보기(보고용)
    preview = Image.new("RGB", (512 + 192 + 512 + 40, 512), (24, 26, 34))
    preview.paste(Image.open(f"{out}/icon-512.png"), (0, 0))
    preview.paste(Image.open(f"{out}/icon-192.png"), (532, 0))
    preview.paste(Image.open(f"{out}/icon-maskable-512.png"), (744, 0))
    preview.save(f"{out}/icon-preview.png")


if __name__ == "__main__":
    main()
