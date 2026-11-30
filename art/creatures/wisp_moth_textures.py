"""위스프 나방(Q252 — Tripo 대신 블렌더 + FX)의 텍스처를 모델링 시트의 등 쪽 칸에서 만든다.

    python -X utf8 art/creatures/wisp_moth_textures.py

입력: art/creatures/raw/wisp-moth-sheet.png 의 왼쪽 위 칸(위에서 내려다본 모습, 512 × 512).
결과(art/creatures/wisp-moth/):
- T_WispMoth_D.png — 색 + 알파(배경 회색을 가장자리부터 번져 지움 — 날개 속 회녹색은 남는다), 1024 × 1024
- T_WispMoth_E.png — 발광 마스크(배 · 가슴의 호박빛과 날개의 금빛 맥), 1024 × 1024 회색조
메시(art/tools/blender_wisp_moth.py)는 이 그림을 위에서 그대로 투영한 UV 를 쓴다 — 그림 512 px = 나방 칸 하나.
"""
import colorsys
import math
import os
from collections import deque

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "wisp-moth")
SIZE = 1024

# 더듬이 띠(뿌리 → 끝, 폭 px)와 아틀라스에 옮길 자리(그림 아래쪽 빈 귀퉁이). blender_wisp_moth.py 와 같은 값.
# 날개 평면이 더듬이 그림까지 덮어 더듬이가 두 번 보였다 → 더듬이 그림을 빈 자리로 옮기고 원래 자리는 지운다.
ANTENNAE = [((246, 190), (160, 102)), ((266, 190), (352, 102))]
ANTENNA_W = 52
ATLAS = [(2, 378), (380, 378)]  # 128 × 130 띠 상자가 512 안에 들어가게


def strip_poly(base, tip, width, t0=0.0, t1=1.0):
    bx, by = base
    dx, dy = tip[0] - bx, tip[1] - by
    ln = math.hypot(dx, dy)
    nx, ny = -dy / ln * width / 2, dx / ln * width / 2
    a = (bx + dx * t0, by + dy * t0)
    b = (bx + dx * t1, by + dy * t1)
    return [(a[0] + nx, a[1] + ny), (b[0] + nx, b[1] + ny), (b[0] - nx, b[1] - ny), (a[0] - nx, a[1] - ny)]


def strip_bbox(base, tip, width):
    pts = strip_poly(base, tip, width)
    return (math.floor(min(p[0] for p in pts)) - 2, math.floor(min(p[1] for p in pts)) - 2,
            math.ceil(max(p[0] for p in pts)) + 2, math.ceil(max(p[1] for p in pts)) + 2)


def main():
    from PIL import Image, ImageDraw, ImageFilter  # 블렌더 파이썬엔 PIL 이 없다 — 블렌더 스크립트는 위 상수만 가져다 쓴다

    os.makedirs(OUT, exist_ok=True)
    sheet = Image.open(os.path.join(HERE, "raw", "wisp-moth-sheet.png")).convert("RGB")
    cell = sheet.crop((0, 0, 512, 512))
    w, h = cell.size
    px = cell.load()
    # 배경색 = 네 귀퉁이 평균
    corners = [px[2, 2], px[w - 3, 2], px[2, h - 3], px[w - 3, h - 3]]
    bg = tuple(sum(c[i] for c in corners) / 4 for i in range(3))

    def dist(c):
        return sum((c[i] - bg[i]) ** 2 for i in range(3)) ** 0.5

    # 가장자리에서 배경과 가까운 픽셀만 번져 나간다(날개 안쪽의 배경 비슷한 색은 지우지 않는다)
    background = [[False] * h for _ in range(w)]
    q = deque((x, y) for x in range(w) for y in (0, h - 1))
    q.extend((x, y) for y in range(h) for x in (0, w - 1))
    while q:
        x, y = q.popleft()
        if not (0 <= x < w and 0 <= y < h) or background[x][y] or dist(px[x, y]) > 14:
            continue
        background[x][y] = True
        q.extend(((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)))

    rgba = Image.new("RGBA", (w, h))
    emis = Image.new("L", (w, h))
    rp, ep = rgba.load(), emis.load()
    for y in range(h):
        for x in range(w):
            r, g, b = px[x, y]
            a = 0 if background[x][y] else 255
            rp[x, y] = (r, g, b, a)
            hh, s, v = colorsys.rgb_to_hsv(r / 255, g / 255, b / 255)
            # 호박 · 금빛(색상 25 ~ 60°, 채도 · 밝기 높음)만 발광
            yellow = 25 / 360 <= hh <= 60 / 360
            e = max(0.0, (v - 0.55) / 0.45) * max(0.0, (s - 0.30) / 0.70) if yellow and a else 0.0
            ep[x, y] = int(min(1.0, e * 1.6) * 255)
    # 알파 가장자리를 1 px 부드럽게, 색은 알파 밖으로 번져 밉맵 테두리 회색 띠를 막는다
    alpha = rgba.getchannel("A").filter(ImageFilter.GaussianBlur(0.6))
    rgb = rgba.convert("RGB")
    dil = rgb.filter(ImageFilter.MaxFilter(5))
    rgb = Image.composite(rgb, dil, rgba.getchannel("A"))
    out = rgb.copy()
    out.putalpha(alpha)
    # 더듬이를 아틀라스 빈 자리로 옮기고(띠 모양으로 오려), 원래 자리는 뿌리 쪽 12 % 를 빼고 지운다(뿌리는 머리 메시가 덮는다)
    emis = emis.filter(ImageFilter.GaussianBlur(0.8))
    moved, moved_e, erase = [], [], Image.new("L", out.size, 0)
    for (base, tip), (ax, ay) in zip(ANTENNAE, ATLAS):
        x0, y0, x1, y1 = strip_bbox(base, tip, ANTENNA_W)
        assert ax + x1 - x0 <= w and ay + y1 - y0 <= h, "더듬이 아틀라스 자리가 그림 밖으로 나간다"
        m = Image.new("L", out.size, 0)
        ImageDraw.Draw(m).polygon(strip_poly(base, tip, ANTENNA_W), fill=255)
        piece = Image.new("RGBA", out.size, (0, 0, 0, 0))
        piece.paste(out, (0, 0), m)
        moved.append((piece.crop((x0, y0, x1, y1)), (ax, ay)))
        moved_e.append((Image.composite(emis, Image.new("L", out.size, 0), m).crop((x0, y0, x1, y1)), (ax, ay)))
        ImageDraw.Draw(erase).polygon(strip_poly(base, tip, ANTENNA_W + 4, 0.18, 1.0), fill=255)
    a = out.getchannel("A")
    a.paste(0, (0, 0), erase)
    out.putalpha(a)
    emis.paste(0, (0, 0), erase)
    for piece, pos in moved:
        out.alpha_composite(piece, pos)
    for piece, pos in moved_e:
        emis.paste(piece, pos)
    alpha = out.getchannel("A")
    out.resize((SIZE, SIZE), Image.LANCZOS).save(os.path.join(OUT, "T_WispMoth_D.png"))
    emis.resize((SIZE, SIZE), Image.LANCZOS).save(os.path.join(OUT, "T_WispMoth_E.png"))
    # 확인용: 검은 바탕에 올린 색 · 발광
    prev = Image.new("RGB", (w * 2, h), (20, 22, 30))
    prev.paste(out.convert("RGB"), (0, 0), alpha)
    prev.paste(Image.merge("RGB", [emis] * 3), (w, 0))
    prev.save(os.path.join(OUT, "textures_preview.png"))
    print(f"배경 {tuple(round(c) for c in bg)} → {OUT}")


if __name__ == "__main__":
    main()
