"""타일 마름돌 바탕색 · ORM 합성(굽기 art/tools/blender_ashlar_tile.py 다음).

python -X utf8 art/tools/make_ashlar_tile_textures.py [폴더=art/env/materials]

- 돌 바탕: T_GrimEnv_Stone_BC(키트 돌과 같은 텍스처 — 1 UV = 2 m)를 8 m 타일에 4 × 4 번 깐다 — 겉켜 메시 띠와 같은 결.
- 돌마다(ID) 색: 겉켜 메시와 같은 돌 색 표(kit_stone.PALETTE_BODY — 따뜻 · 차가운 · 밝은 · 꿀빛)를 표 평균으로 나눈 비 —
  재질 Tint 가 평균 색이라 Tint × 비 = 메시 돌 색. 밝기 ±7 %, 돌 열에 하나쯤은 풍화(어둡고 잿빛).
- 줄눈(높이 맵 낮은 곳): 모르타르 색(어두운 잿빛) · 그늘 깊게 · 거칠기 높게 — 메시 띠의 실제 줄눈 그늘(3.5 cm 뒤 모르타르 판)과 맞춘다.
  돌 가장자리 깎임(높이 중간)은 어둡게.
- ORM: R = AO(굽기) × 줄눈 그늘, G = T_GrimEnv_Stone_ORM 의 거칠기 + 줄눈, B = 0.
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
D = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "art/env/materials"
RAW = D / "raw"
N = Image.open(D / "T_GrimEnv_AshlarTile_N.png").size[0]
import json  # noqa: E402
STYLE = json.load(open(ROOT / "art/tools/tower_kit/tower_style.json", encoding="utf-8"))   # 값은 tower_style.json — kit_stone 과 같은 돌 색 표
PALETTE_BODY = [(tuple(c), w) for c, w in STYLE["stone"]["palette_body"]]
TS = STYLE["tile"]


def load(p, mode="L"):
    return np.asarray(Image.open(p).convert(mode).resize((N, N), Image.BILINEAR), dtype=np.float32) / 255.0


def tiled(p, reps, mode="RGB"):
    im = Image.open(p).convert(mode).resize((N // reps, N // reps), Image.LANCZOS)
    a = np.asarray(im, dtype=np.float32) / 255.0
    return np.tile(a, (reps, reps, 1) if a.ndim == 3 else (reps, reps))


def hash01(x, k):
    return np.abs(np.modf(np.sin(x * 12.9898 * k + k * 3.17) * 43758.5453)[0])


H = load(RAW / "T_GrimEnv_AshlarTile_H.png")
AO = load(RAW / "T_GrimEnv_AshlarTile_AO.png")
ID = load(RAW / "T_GrimEnv_AshlarTile_ID.png")
base = tiled(ROOT / "art/env/materials/T_GrimEnv_Stone_BC.png", 4)
orm0 = tiled(ROOT / "art/env/materials/T_GrimEnv_Stone_ORM.png", 4)
# 줄눈 · 깎임 마스크(높이 0 = 줄눈 바탕, 1 = 가장 나온 곳)
joint = np.clip((0.42 - H) / 0.2, 0, 1)
edge = np.clip((0.70 - H) / 0.3, 0, 1) * (1 - joint)
# 돌마다 색(ID → 결정적 해시 → 표에서 무게대로)
cols = np.array([c for c, _ in PALETTE_BODY], dtype=np.float32)
wts = np.array([w for _, w in PALETTE_BODY], dtype=np.float32)
mean = (cols * wts[:, None]).sum(0) / wts.sum()
cdf = np.cumsum(wts) / wts.sum()
r1, r2, r3 = hash01(ID, 78.233), hash01(ID, 39.425), hash01(ID, 11.71)
idx = np.searchsorted(cdf, r1)
ratio = cols[np.clip(idx, 0, len(cols) - 1)] / mean
ratio = 1 + (ratio - 1) * TS["color_strength"]        # 표 그대로(1)면 타일(Tint × 비)에서 조각보로 보였다 — 폭을 줄인다
bright = TS["brightness"][0] + r2 * (TS["brightness"][1] - TS["brightness"][0])
weathered = (r3 < TS["weathered_ratio"]).astype(np.float32)          # 풍화 돌: 어둡고 잿빛
col = base * ratio * bright[..., None]
grey = col.mean(axis=2, keepdims=True)
col = col * (1 - 0.18 * weathered[..., None]) * (1 - 0.35 * weathered[..., None]) + grey * 0.82 * 0.35 * weathered[..., None]
mortar = np.array(TS["mortar"], dtype=np.float32)
col = col * (1 - TS["edge_dark"] * edge[..., None])
col = col * (1 - joint[..., None]) + mortar * joint[..., None] * base.mean(axis=2, keepdims=True) / max(base.mean(), 1e-3)
Image.fromarray((np.clip(col, 0, 1) * 255).astype(np.uint8), "RGB").save(D / "T_GrimEnv_AshlarTile_BC.png")
ao = np.clip(AO * (1 - TS["joint_ao"] * joint) * (1 - 0.18 * edge), 0, 1)
rough = np.clip(orm0[..., 1] * (1 - joint) + 0.95 * joint, 0, 1)
orm = np.stack([ao, rough, np.zeros_like(ao)], axis=-1)
Image.fromarray((orm * 255).astype(np.uint8), "RGB").save(D / "T_GrimEnv_AshlarTile_ORM.png")
print(f"타일 바탕색 · ORM {N}² → {D}")
