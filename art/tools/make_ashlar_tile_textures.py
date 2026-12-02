"""타일 마름돌 바탕색 · ORM 합성(굽기 art/tools/blender_ashlar_tile.py 다음).

python -X utf8 art/tools/make_ashlar_tile_textures.py [폴더=art/env/materials]

- 돌 바탕: T_GrimEnv_Stone_BC(키트 돌과 같은 텍스처 — 1 UV = 2 m)를 8 m 타일에 4 × 4 번 깐다 — 겉켜 메시 띠와 같은 결.
- 돌마다(ID) 밝기 ±9 % · 따뜻함 ±3 % 변이 — 메시 겉켜의 정점 색 변이(VariationAmount)와 같은 폭.
- 줄눈(높이 맵 낮은 곳): 모르타르 색(회색빛 어두움) · 거칠기 높게. 돌 가장자리 깎임(높이 중간)은 조금 어둡게.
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


def load(p, mode="L"):
    return np.asarray(Image.open(p).convert(mode).resize((N, N), Image.BILINEAR), dtype=np.float32) / 255.0


def tiled(p, reps, mode="RGB"):
    im = Image.open(p).convert(mode).resize((N // reps, N // reps), Image.LANCZOS)
    a = np.asarray(im, dtype=np.float32) / 255.0
    return np.tile(a, (reps, reps, 1) if a.ndim == 3 else (reps, reps))


H = load(RAW / "T_GrimEnv_AshlarTile_H.png")
AO = load(RAW / "T_GrimEnv_AshlarTile_AO.png")
ID = load(RAW / "T_GrimEnv_AshlarTile_ID.png")
base = tiled(ROOT / "art/env/materials/T_GrimEnv_Stone_BC.png", 4)
orm0 = tiled(ROOT / "art/env/materials/T_GrimEnv_Stone_ORM.png", 4)
# 줄눈 · 깎임 마스크(높이 0 = 줄눈 바탕, 1 = 가장 나온 곳)
joint = np.clip((0.42 - H) / 0.2, 0, 1)
edge = np.clip((0.70 - H) / 0.3, 0, 1) * (1 - joint)
# 돌마다 변이(ID → 결정적 해시)
rnd = np.modf(np.sin(ID * 12.9898 * 78.233) * 43758.5453)[0]
rnd = np.abs(rnd)
bright = 1.0 + (rnd - 0.5) * 0.18
warm = (np.modf(rnd * 7.13)[0] - 0.5) * 0.06
col = base * bright[..., None]
col[..., 0] *= 1 + warm
col[..., 2] *= 1 - warm
mortar = np.array([0.46, 0.44, 0.40], dtype=np.float32)
col = col * (1 - 0.18 * edge[..., None])
col = col * (1 - joint[..., None]) + mortar * joint[..., None] * base.mean(axis=2, keepdims=True) / max(base.mean(), 1e-3)
Image.fromarray((np.clip(col, 0, 1) * 255).astype(np.uint8), "RGB").save(D / "T_GrimEnv_AshlarTile_BC.png")
ao = np.clip(AO * (1 - 0.35 * joint) * (1 - 0.1 * edge), 0, 1)
rough = np.clip(orm0[..., 1] * (1 - joint) + 0.95 * joint, 0, 1)
orm = np.stack([ao, rough, np.zeros_like(ao)], axis=-1)
Image.fromarray((orm * 255).astype(np.uint8), "RGB").save(D / "T_GrimEnv_AshlarTile_ORM.png")
print(f"타일 바탕색 · ORM {N}² → {D}")
