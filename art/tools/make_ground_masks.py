# 땅 패치 데칼 마스크(탑 문턱 흥미지점 꾸밈, docs/dev/tower-poi.md 16차) — 흙 · 밟힌 길 · 자갈 · 이끼 · 재 자국을 땅에 「붙인 티」 없이 섞는다.
#   python art/tools/make_ground_masks.py   → art/env/materials/T_GrimEnv_GroundBlob_Mask.png (1024², RGBA)
# R · G · B = 모양이 다른 덩어리 셋(가장자리가 불규칙하게 바스러지고, 안쪽에도 성긴 구멍) · A = 잔 결(자갈 · 흙 알갱이 — 데칼이 촘촘히 되풀어 쓴다).
# 시드 고정이라 다시 돌려도 같다. 메시 패치(얇은 판)는 땅 풀(GT_Terrain_Meadow 원뿔)이 뚫고 나오고 가장자리가 칼로 자른 듯 보여 데칼로 간다.
import os

import numpy as np
from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
OUT = os.path.join(ROOT, "art", "env", "materials", "T_GrimEnv_GroundBlob_Mask.png")
N = 1024


def value_noise(rng, size, cells):
    """주기적인(타일되는) 값 잡음 하나 — cells × cells 격자를 부드럽게(코사인) 늘린다"""
    g = rng.random((cells, cells))
    t = np.linspace(0, cells, size, endpoint=False)
    i0 = np.floor(t).astype(int)
    f = t - i0
    f = (1 - np.cos(f * np.pi)) / 2
    i1 = (i0 + 1) % cells
    a = g[np.ix_(i0, i0)]
    b = g[np.ix_(i0, i1)]
    c = g[np.ix_(i1, i0)]
    d = g[np.ix_(i1, i1)]
    fy, fx = f[:, None], f[None, :]
    return (a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy


def fbm(rng, size, base, octaves):
    out = np.zeros((size, size))
    amp, total = 1.0, 0.0
    for k in range(octaves):
        out += amp * value_noise(rng, size, base * 2 ** k)
        total += amp
        amp *= 0.5
    return out / total


def smoothstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def blob(seed, stretch):
    rng = np.random.default_rng(seed)
    y, x = np.mgrid[0:N, 0:N] / (N - 1) * 2 - 1
    x = x / stretch[0]
    y = y / stretch[1]
    r = np.sqrt(x * x + y * y)
    edge = fbm(rng, N, 4, 5)                 # 가장자리 들쭉날쭉(큰 혀 · 잔 바스러짐)
    holes = fbm(rng, N, 8, 4)                # 안쪽 성긴 구멍(풀이 남은 자리)
    r = r + (edge - 0.5) * 0.55
    m = 1 - smoothstep(0.45, 0.88, r)        # 넓고 부드러운 가장자리
    m *= smoothstep(0.30, 0.55, holes) * 0.45 + 0.55
    m *= 1 - smoothstep(0.9, 0.98, np.maximum(np.abs(x * stretch[0]), np.abs(y * stretch[1])))   # 데칼 상자 끝에서 확실히 0
    return np.clip(m, 0, 1)


def grain():
    rng = np.random.default_rng(7)
    g = fbm(rng, N, 32, 4) * 0.6 + fbm(rng, N, 128, 2) * 0.4
    g = (g - g.min()) / (g.max() - g.min())
    return smoothstep(0.25, 0.85, g)


channels = [blob(11, (1.0, 1.0)), blob(23, (1.0, 0.62)), blob(37, (0.8, 1.0)), grain()]
img = np.stack([(c * 255).round().astype(np.uint8) for c in channels], axis=-1)
os.makedirs(os.path.dirname(OUT), exist_ok=True)
Image.fromarray(img, "RGBA").save(OUT)
print("make_ground_masks:", OUT, [round(float(c.mean()), 3) for c in channels])
Image.fromarray(np.concatenate([(c * 255).astype(np.uint8) for c in channels[:3]], axis=1)).save(
    os.path.join(os.path.dirname(OUT), "..", "..", "..", "Saved", "ground_masks_preview.png") if os.path.isdir(os.path.join(ROOT, "Saved")) else OUT + ".preview.png")
