"""마법탑 꾸밈 텍스처(2a 곡면 시험 조각 둘째 판) — 색유리 · 물때 줄 데칼.

python -X utf8 art/tools/make_tower_deco_textures.py [폴더=art/env/materials]

- T_GrimEnv_StainedGlass_BC.png(1024², RGBA): 1 UV = 2 m(키트 셸과 같은 UV)에 되풀이되는 마름모 납틀 유리. 조각 색은 꿀빛 · 호박 · 금빛이 대부분,
  드물게 청록 · 장미 · 남빛(Q345 — 「따뜻한 속빛, 다 비치지 않게」). A = 불투명도(납틀 1 · 유리 0.6 ~ 0.75). 장미 · 별 꼴은 놋쇠 창살 메시가 만든다.
- T_GrimEnv_Streak_Mask.png(1024 × 256, L — 데칼 UV 꼴로 돌림: x = 위로, y = 가로): 위에서 아래로 옅어지는 물때 줄 — 창턱 · 층 띠 · 까치발 밑에 데칼로(M_GrimEnv_StreakDecal).
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
D = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "art/env/materials"


def periodic_noise(h, w, freqs, seed):
    """이어지는 잡음(정수 주파수 사인 합) — 타일 가장자리가 맞는다"""
    rng = np.random.default_rng(seed)
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    out = np.zeros((h, w), np.float32)
    for f in freqs:
        for _ in range(3):
            fx, fy = rng.integers(-f, f + 1), rng.integers(-f, f + 1)
            ph = rng.uniform(0, 2 * np.pi)
            out += np.sin(2 * np.pi * (fx * x / w + fy * y / h) + ph) / max(f, 1)
    out -= out.min()
    return out / max(out.max(), 1e-6)


import json  # noqa: E402
GT = json.load(open(ROOT / "art/tools/tower_kit/tower_style.json", encoding="utf-8"))["glass_texture"]   # tower_style.json 「glass_texture」


def stained_glass(n=1024, cells=GT["cells_per_2m"]):
    y, x = np.mgrid[0:n, 0:n].astype(np.float32) / n * cells
    # 마름모 격자: 45° 돌린 좌표
    u, v = x + y, x - y
    iu, iv = np.floor(u), np.floor(v)
    fu, fv = u - iu, v - iv
    lead_w = GT["lead_width"]
    lead = (np.minimum(np.minimum(fu, 1 - fu), np.minimum(fv, 1 - fv)) < lead_w).astype(np.float32)
    # 조각 색 — 마름모 번호 해시(주기 2·cells 로 감아 타일 가장자리에서 같은 조각)
    key = (np.mod(iu, 2 * cells) * 131 + np.mod(iv, 2 * cells) * 71).astype(np.float32)
    r = np.abs(np.modf(np.sin(key * 12.9898) * 43758.5453)[0])
    pal = np.array(GT["colors"], np.float32)
    cdf = np.cumsum(GT["weights"])
    idx = np.searchsorted(cdf / cdf[-1], r)
    col = pal[np.clip(idx, 0, len(pal) - 1)]
    mott = periodic_noise(n, n, (4, 9, 17), 7)[..., None]
    col = col * (0.82 + 0.3 * mott)
    lead_col = np.array([0.10, 0.09, 0.08], np.float32)
    col = col * (1 - lead[..., None]) + lead_col * lead[..., None]
    alpha = GT["alpha"][0] + (GT["alpha"][1] - GT["alpha"][0]) * (1 - mott[..., 0])
    alpha = alpha * (1 - lead) + lead
    rgba = np.concatenate([np.clip(col, 0, 1), alpha[..., None]], axis=-1)
    Image.fromarray((rgba * 255).astype(np.uint8), "RGBA").save(D / "T_GrimEnv_StainedGlass_BC.png")


def streak(w=256, h=1024, seed=3):
    rng = np.random.default_rng(seed)
    x = np.arange(w, dtype=np.float32) / w
    y = np.arange(h, dtype=np.float32)[:, None] / h            # 0 = 위(턱 밑) → 1 = 아래
    m = np.zeros((h, w), np.float32)
    for _ in range(22):                   # 첫 판(가는 줄 26)은 촬영 거리에서 거의 안 보였다 — 더 굵고 길게
        cx = rng.uniform(0.08, 0.92)
        wd = rng.uniform(0.02, 0.07)
        ln = rng.uniform(0.45, 1.0)
        a = rng.uniform(0.5, 1.0)
        col = np.exp(-((x - cx) / wd) ** 2)[None, :]
        fall = np.clip(1 - y / ln, 0, 1) ** 1.4
        m = np.maximum(m, col * fall * a)
    m = np.maximum(m, 0.55 * np.clip(1 - y / 0.22, 0, 1) ** 1.5 * np.ones_like(x)[None, :])   # 턱 바로 밑 옅은 그늘 띠
    edge = np.clip(np.minimum(x, 1 - x) / 0.08, 0, 1)[None, :]     # 좌우 끝은 0(데칼 상자 경계가 안 보이게)
    top = np.clip(y / 0.02, 0, 1)
    m = m * edge * top
    m = np.clip(m * (0.75 + 0.25 * periodic_noise(h, w, (6, 13), 5)), 0, 1)
    # 데칼 UV 는 U = 위(아래 0 → 위 1) · V = 가로라서, 그림 x = 위로 · y = 가로가 되게 돌려 저장한다(1024 × 256)
    m = m.T[:, ::-1]
    Image.fromarray((np.ascontiguousarray(m) * 255).astype(np.uint8), "L").save(D / "T_GrimEnv_Streak_Mask.png")


stained_glass()
streak()
print(f"색유리 · 물때 줄 → {D}")
