"""폭풍 해파리 텍스처 아틀라스(2048) — 블렌더 직접 모델링 종(2026-12-02). 시스템 파이썬(PIL · numpy).

    python art/tools/storm_jelly_textures.py
    → art/creatures/storm-jelly/tex/T_StormJelly_BC.png · _RM.png · _N.png

아틀라스 칸(UV — blender_storm_jelly.py 가 같은 칸에 맞춘다):
- 우산 u 0 ~ 0.5 · v 0.5 ~ 1: 시트 ② 위에서 내려다본 칸(art/creatures/raw/storm-jelly-sheet.png)의 원을 그대로 잘라 붙인다.
  정사영으로 본 돔은 위 투영 UV 와 꼭 맞는다 — 구름 · 노란 번개 가지 무늬가 칸 그대로 우산에 앉는다.
- 촉수 리본 u 0.5 ~ 1 · v 0 ~ 1: 연청 · 우윳빛 구름 결 + 가운데를 지그재그로 흐르는 노란 번개 한 줄(가는 곁가지).
- 입 팔 u 0 ~ 0.5 · v 0.25 ~ 0.5: 흰 · 연청 주름 막. 기포 u 0 ~ 0.5 · v 0 ~ 0.25: 맑은 연청.
노란 번개는 색으로 고르는 발광 마스크(make_creature_materials.py StormJelly — 색상 0.13 근처 · 채도 높음)가 잡는다. 구름은 채도가 낮아 안 잡힌다.
"""
import math
import os
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "creatures"))
SHEET = os.path.join(ROOT, "raw", "storm-jelly-sheet.png")
OUT = os.path.join(ROOT, "storm-jelly", "tex")
N = 2048
# 시트 ② 칸(512 × 512, 가로 512 ~ 1024 · 세로 0 ~ 512) 안 우산 원 — 가운데 (256, 235) · 반지름 176(겉 가장자리, 기포 안쪽)
CELL = (512, 0, 1024, 512)
CX, CY, CR = 256, 235, 168            # 가장자리 몇 px 안쪽만 쓴다(배경 · 기포가 섞이지 않게)
BELL_PX = 500                          # 아틀라스 우산 칸(1024)에서 반지름 R 이 차지하는 px — blender_storm_jelly.py 와 같은 값

YELLOW = np.array([246, 206, 72], float)
BLUE = np.array([150, 170, 210], float)
WHITE = np.array([232, 236, 244], float)
rng = np.random.default_rng(7)
random.seed(7)


def value_noise(h, w, cells=((6, 8, 0.5), (16, 24, 0.3), (48, 64, 0.2))):
    """(세로 칸 수, 가로 칸 수, 무게) 여럿을 더한 값 노이즈 — 칸 수를 따로 줘서 리본처럼 늘어난 UV 에도 둥근 결이 되게."""
    acc = np.zeros((h, w))
    for cy, cx, a in cells:
        g = rng.random((max(2, cy), max(2, cx)))
        acc += a * np.asarray(Image.fromarray((g * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC), float) / 255
    return (acc - acc.min()) / max(acc.max() - acc.min(), 1e-6)


def bell_region():
    src = Image.open(SHEET).convert("RGB").crop(CELL)
    big = np.asarray(src.resize((2048, 2048), Image.LANCZOS), float)   # 4 배 — 표본을 부드럽게
    k = 4.0
    ys, xs = np.mgrid[0:1024, 0:1024].astype(float)
    dx, dy = (xs - 512) / BELL_PX, (ys - 512) / BELL_PX
    r = np.sqrt(dx * dx + dy * dy)
    s = np.minimum(r, 0.995) / np.maximum(r, 1e-6)           # 원 밖은 가장자리 색을 바깥으로 늘인다(치마 · 안쪽 면)
    sx = (CX + dx * s * CR) * k
    sy = (CY + dy * s * CR) * k
    out = big[np.clip(sy.astype(int), 0, 2047), np.clip(sx.astype(int), 0, 2047)]
    rim = np.clip((r - 0.93) / 0.07, 0, 1)[..., None]          # 가장자리 띠는 우윳빛으로 조금 밝게
    return out * (1 - 0.35 * rim) + WHITE * 0.35 * rim


def ribbon_region():
    """리본 UV 는 폭 13 cm × 길이 약 200 cm 를 1024 × 2048 px 에 담는다 — 가로 약 80 px/cm · 세로 10 px/cm.
    그래서 구름 결은 가로 칸을 적게 · 세로 칸을 많이, 번개 줄은 가로로 굵게(9 mm ≈ 72 px) · 세로 꺾임 13 cm ≈ 130 px 로 그린다."""
    h, w = 2048, 1024
    n = value_noise(h, w, ((40, 3, 0.5), (110, 6, 0.35), (260, 10, 0.15)))
    base = BLUE[None, None] * (1 - n[..., None]) + WHITE[None, None] * n[..., None]
    across = np.abs(np.linspace(-1, 1, w))[None, :, None]
    base = base * (1 - 0.3 * across ** 3) + WHITE * 0.3 * across ** 3   # 리본 가장자리는 우윳빛
    m = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(m)
    rp = random.Random(11)
    pts, y = [], 0.0
    while y < h:
        x = w / 2 + 0.2 * w * math.sin(y / h * math.pi * 5.0) + rp.uniform(-0.07, 0.07) * w   # 느린 굽이 + 번개 꺾임
        pts.append((x, y))
        y += rp.uniform(90, 170)
    pts.append((w / 2, h))
    d.line(pts, fill=255, width=72, joint="curve")
    for i in range(1, len(pts) - 1, 2):                    # 짧은 곁가지 — 리본 가장자리 쪽으로
        if rp.random() < 0.7:
            bx, by = pts[i]
            sgn = 1 if bx < w / 2 else -1
            q = [(bx, by), (bx + sgn * rp.uniform(0.1, 0.18) * w, by + rp.uniform(30, 60)), (bx + sgn * rp.uniform(0.2, 0.3) * w, by + rp.uniform(70, 110))]
            d.line(q, fill=210, width=30, joint="curve")
    m = np.asarray(m.filter(ImageFilter.GaussianBlur(4)), float)[..., None] / 255
    return base * (1 - m) + YELLOW * m


def frill_region():
    h, w = 512, 1024
    n = value_noise(h, w, ((12, 20, 0.5), (32, 60, 0.5)))
    folds = 0.5 + 0.5 * np.sin(np.linspace(0, 40 * math.pi, w))[None, :]
    t = np.clip(0.55 * n + 0.45 * folds, 0, 1)[..., None]
    return WHITE * t + (BLUE * 0.6 + WHITE * 0.4) * (1 - t)


def bubble_region():
    h, w = 512, 1024
    g = np.linspace(0, 1, h)[:, None, None]
    return np.array([214, 232, 246], float) * (1 - 0.25 * g) + np.array([170, 200, 230], float) * 0.25 * g + np.zeros((h, w, 3))


def main():
    os.makedirs(OUT, exist_ok=True)
    bc = np.zeros((N, N, 3))
    bc[0:1024, 0:1024] = bell_region()          # v 0.5 ~ 1 = 그림 위 절반
    bc[:, 1024:2048] = ribbon_region()
    bc[1024:1536, 0:1024] = frill_region()       # v 0.25 ~ 0.5
    bc[1536:2048, 0:1024] = bubble_region()      # v 0 ~ 0.25
    Image.fromarray(np.clip(bc, 0, 255).astype(np.uint8)).save(os.path.join(OUT, "T_StormJelly_BC.png"))
    rm = np.zeros((512, 512, 3), np.uint8)
    rm[..., 0] = 255
    rm[0:256, 0:256, 1] = 90      # 우산 — 젖은 막
    rm[:, 256:512, 1] = 80        # 리본
    rm[256:384, 0:256, 1] = 130   # 입 팔
    rm[384:512, 0:256, 1] = 15    # 기포 — 맑게
    Image.fromarray(rm).save(os.path.join(OUT, "T_StormJelly_RM.png"))
    Image.new("RGB", (64, 64), (128, 128, 255)).save(os.path.join(OUT, "T_StormJelly_N.png"))
    print("[jelly-tex]", OUT)


main()
