# 회화풍 색보정 LUT(아트 톤 2차 1단계, 2026-12-01 — docs/art/art-tone-pass2.md 「1. 색보정 · 대기 · 노을」).
#   python art/tools/make_grade_lut.py            → art/env/grade/T_Grim_GradeLUT.png(256 × 16, 언리얼 색 보정 LUT 배치)
#   python art/tools/make_grade_lut.py --preview <그림.jpg>  → 같은 변환을 그림 한 장에 걸어 옆에 둔다(<그림>-graded.jpg)
#
# 언리얼 LUT 배치: 가로 16 칸(파랑 0 → 1), 칸 안에서 x = 빨강, y = 초록(sRGB 값). 중립 LUT 에 아래 변환을 건 값을 적는다.
# 변환(약하게 — 전역 색 보정 볼륨 WorldLook_Grade 의 따뜻한 밝은 곳 · 푸른 그림자와 함께 걸린다):
#   1) 원색 초록 누르기: 색상이 초록(75~165°)인 곳의 채도를 깎고 노란 쪽으로 조금 돌린다 — 「형광 초록 잔디」를 올리브 · 황록으로
#   2) 그림자 청록 · 밝은 곳 크림: 밝기에 따라 색을 조금 섞는다(분할 톤)
#   3) 부드러운 S 곡선 + 검정 들어 올림(필름 · 그림 느낌, 새까만 곳이 없게)
import colorsys
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "env", "grade", "T_Grim_GradeLUT.png")

GREEN_LO, GREEN_HI = 75.0, 165.0      # 누를 초록 색상 범위(도)
GREEN_DESAT = 0.42                    # 그 가운데에서 채도를 42 % 덜어 낸다
GREEN_SHIFT = -10.0                   # 노란 쪽으로 10° 돌린다
GREEN_DARKEN = 0.07                   # 밝기도 7 % 낮춘다(형광빛 빼기)
SHADOW_TINT = np.array([0.93, 1.00, 1.06])   # 그림자 청록
LIGHT_TINT = np.array([1.04, 1.01, 0.94])    # 밝은 곳 크림
SPLIT = 0.18                          # 분할 톤 세기
LIFT = 0.025                          # 검정 들어 올림
S_CURVE = 0.10                        # S 곡선 세기


def grade(rgb):
    """rgb: (..., 3) sRGB 0~1 → 보정한 sRGB 0~1"""
    flat = rgb.reshape(-1, 3)
    out = np.empty_like(flat)
    for i, (r, g, b) in enumerate(flat):
        h, s, v = colorsys.rgb_to_hsv(r, g, b)
        hd = h * 360.0
        if GREEN_LO < hd < GREEN_HI and s > 0.05:
            w = np.sin((hd - GREEN_LO) / (GREEN_HI - GREEN_LO) * np.pi)   # 범위 가운데에서 가장 세게
            s *= 1.0 - GREEN_DESAT * w * min(1.0, s * 1.6)                  # 짙은 원색일수록 많이
            hd += GREEN_SHIFT * w
            v *= 1.0 - GREEN_DARKEN * w * min(1.0, s * 2.0)
        out[i] = colorsys.hsv_to_rgb((hd % 360.0) / 360.0, s, v)
    lum = (out @ np.array([0.2126, 0.7152, 0.0722]))[:, None]
    tint = SHADOW_TINT * (1.0 - lum) + LIGHT_TINT * lum
    out = out * (1.0 + SPLIT * (tint - 1.0))
    out = out + S_CURVE * (out - 0.5) * (1.0 - np.abs(2.0 * out - 1.0))      # 가운데만 대비 ↑, 끝은 그대로
    out = LIFT + out * (1.0 - LIFT)
    return np.clip(out, 0.0, 1.0).reshape(rgb.shape)


def make_lut():
    n = 16
    lut = np.zeros((n, n * n, 3))
    for bi in range(n):
        for gi in range(n):
            for ri in range(n):
                lut[gi, bi * n + ri] = (ri / (n - 1), gi / (n - 1), bi / (n - 1))
    graded = grade(lut)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    Image.fromarray((graded * 255 + 0.5).astype(np.uint8)).save(OUT)
    print("LUT", os.path.abspath(OUT))


def preview(path):
    im = np.asarray(Image.open(path).convert("RGB").resize((960, 540))) / 255.0
    # LUT 와 같은 결과를 보려고 16³ 표를 거쳐 보간한다(빠르게 — 같은 grade 를 칸 꼭짓점에만)
    n = 16
    grid = np.stack(np.meshgrid(np.linspace(0, 1, n), np.linspace(0, 1, n), np.linspace(0, 1, n), indexing="ij"), -1)   # r, g, b
    table = grade(grid.reshape(-1, 3)).reshape(n, n, n, 3)
    idx = im * (n - 1)
    i0 = np.floor(idx).astype(int).clip(0, n - 2)
    f = idx - i0
    out = np.zeros_like(im)
    for dr in (0, 1):
        for dg in (0, 1):
            for db in (0, 1):
                w = (f[..., 0] if dr else 1 - f[..., 0]) * (f[..., 1] if dg else 1 - f[..., 1]) * (f[..., 2] if db else 1 - f[..., 2])
                out += w[..., None] * table[i0[..., 0] + dr, i0[..., 1] + dg, i0[..., 2] + db]
    both = np.concatenate([im, out], 1)
    dst = os.path.splitext(path)[0] + "-graded.jpg"
    Image.fromarray((both * 255).astype(np.uint8)).save(dst, quality=90)
    print("preview", dst)


if __name__ == "__main__":
    if len(sys.argv) > 2 and sys.argv[1] == "--preview":
        preview(sys.argv[2])
    else:
        make_lut()
