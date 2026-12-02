"""두 발 새 정적 메시: 몸을 엉덩이 둘레로 세우거나 눕힌다 — 무게중심을 두 발 위로(2026-12-02, 새 다시 뽑기 · 리깅 요구서 7 판).

    "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" -b --factory-startup -P art/tools/blender_bird_pitch.py -- <메시.glb> \
        --hip <엉덩이 높이 m> --deg 10 [--back 0] [--split 0 --split-y <m>] [--feet-back 0] [--blend 0.15] [--pivot-y <m>] [--out <결과.glb>]

- 엉덩이 높이(--hip) 위의 정점을 X 축(몸 옆) 둘레로 --deg 만큼 돌린다 — 양수 = 몸을 세움(가슴 · 머리가 위 · 뒤로, 꽁지가 아래로).
  --blend m 동안 부드럽게(아래는 다리 그대로). 돌림 축 y 는 --pivot-y(없으면 땅에 닿은 발 정점 y 평균 — 두 발 가운데).
- 까닭: Tripo 새는 몸통이 발보다 앞에 쏠리기 쉽다(번개매 시험: 몸통 가운데가 발보다 몸 길이의 9 ~ 12 % 앞, 한도 5 %, 몸 축 41° — 맹금 50 ~ 70°).
  발을 앞으로 옮기면 정강이가 기울어 「거꾸로 무릎」이 틀어지므로 몸을 세운다 — 몸 축도 함께 맹금 범위로 들어간다.
- --back m: 엉덩이 위를 뒤(+Y)로 m 만큼 민다 — 몸이 누운 종(페리톤 몸 축 10 ~ 30°)은 세우면 축이 넘쳐 미는 쪽으로 무게중심을 발 위에.
- 날개 · 꽁지도 몸과 함께 돈다(날개 젖힘 · 깃 면이 deg 만큼 바뀜 — `bird_wing_metrics.py` 로 다시 잰다). 결과는 --out(없으면 덮어씀) + .blend.
"""
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector

argv = sys.argv[sys.argv.index("--") + 1:]
SRC = os.path.abspath(argv[0])


def opt(name, default=None, cast=float):
    return cast(argv[argv.index(name) + 1]) if name in argv else default


HIP, DEG, BL, BACK = opt("--hip"), opt("--deg", 10.0), opt("--blend", 0.15), opt("--back", 0.0)
SPLIT = opt("--split", 0.0)
SPLITY = opt("--split-y", 1e9)   # 이 y(뒤 +Y) 뒤는 벌리지 않는다(꽁지 — 0.1 m 동안 부드럽게)
FEETBACK = opt("--feet-back", 0.0)   # m: 엉덩이 아래 다리를 발 쪽으로 갈수록 뒤(+Y)로 — 앞으로 기운 다리를 곧게(페리톤)
OUT = os.path.abspath(opt("--out", SRC, str))
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=SRC)
o = next(o for o in bpy.context.scene.objects if o.type == "MESH")
mw = o.matrix_world.copy()
o.data.transform(mw)
o.matrix_world = Matrix.Identity(4)
V = o.data.vertices
P = np.array([tuple(v.co) for v in V])
z0 = P[:, 2].min()
H = P[:, 2].max() - z0
feet = P[P[:, 2] < z0 + 0.03 * H]
PY = opt("--pivot-y", float(feet[:, 1].mean()))
piv = Vector((0.0, PY, HIP))
R = Matrix.Rotation(-math.radians(DEG), 3, "X")   # 머리 −Y: X 둘레 음수 = 앞이 위로(세움)
for v in V:
    t = (v.co.z - HIP) / BL
    w = 0.0 if t <= 0 else 1.0 if t >= 1 else t * t * (3 - 2 * t)
    if w:
        d = v.co - piv
        v.co = piv + d.lerp(R @ d, w) + Vector((0.0, BACK * w, 0.0))
if SPLIT:   # 엉덩이 높이까지는 다 벌리고, 그 위 --blend 동안 0 으로(자른 자리 끝 = 엉덩이에서도 틈이 다 나게)
    for v in V:
        t = (HIP + BL - v.co.z) / BL
        w = 0.0 if t <= 0 else 1.0 if t >= 1 else t * t * (3 - 2 * t)
        ty = (SPLITY + 0.1 - v.co.y) / 0.1
        w *= 0.0 if ty <= 0 else 1.0 if ty >= 1 else ty * ty * (3 - 2 * ty)
        if w and abs(v.co.x) > 1e-6:
            v.co.x += math.copysign(SPLIT / 2 * w, v.co.x)
if FEETBACK:
    for v in V:
        if v.co.z < HIP:
            v.co.y += FEETBACK * (1 - v.co.z / HIP)
o.data.update()
zmin = min(v.co.z for v in V)
if zmin < z0 - 0.002:
    print(f"[pitch] 경고: 땅 아래로 내려간 정점 {z0 - zmin:.3f} m(꽁지?) — deg 를 줄인다")
bpy.ops.object.select_all(action="SELECT")
bpy.ops.export_scene.gltf(filepath=OUT, export_format="GLB", use_selection=True, export_texcoords=True, export_normals=True, export_materials="EXPORT")
bpy.ops.wm.save_as_mainfile(filepath=os.path.splitext(OUT)[0] + ".blend")
print(f"[pitch] 엉덩이 {HIP:.2f} m · 축 y {PY:.2f} · {DEG:+.0f}° → {OUT}")
