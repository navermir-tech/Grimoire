"""두 발 새 공용 뼈대 시험용 도형 메시(새 · 페리톤) — 진짜 Tripo 메시가 나오기 전에 뼈대 맞춤 · 동작 · 검사를 돌려 보려고.

    "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" -b --factory-startup -P art/tools/blender_bird_testmesh.py -- <결과.glb> [--kind bird|peryton]

머리 -Y · 위 +Z · 땅 0(blender_cleanup.py 결과와 같은 방향). 도형(타원체 · 원기둥)을 합쳐 복셀로 다시 떠 닫힌 메시 하나로.
- bird: 몸 · 목 · 머리 · 부리 · 꼬리 깃 · 다리 둘(허벅지는 몸 속, 정강이 · 부척골 · 발가락 셋 + 뒤 하나) · 날개 둘(접어 몸 옆에 — 위팔 · 아래팔 · 손 · 깃 판).
- peryton: 새 몸 · 날개 + 사슴 머리(뿔) · 사슴 뒷다리 둘(정강이 · 대롱뼈 · 발굽 위 마디 · 굽) — 다리 둘(넷 아님).
"""
import math
import sys

import bpy
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
DST = argv[0]
KIND = argv[argv.index("--kind") + 1] if "--kind" in argv else "bird"
bpy.ops.wm.read_factory_settings(use_empty=True)
parts = []


def ell(c, r, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=16, location=c, rotation=rot)
    o = bpy.context.object
    o.scale = r
    parts.append(o)


def seg(a, b, r):
    a, b = Vector(a), Vector(b)
    bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=r, depth=(b - a).length, location=(a + b) / 2)
    o = bpy.context.object
    o.rotation_mode = "QUATERNION"
    o.rotation_quaternion = (b - a).to_track_quat("Z", "Y")
    parts.append(o)
    ell(b, (r * 1.05, r * 1.05, r * 1.05))


if KIND == "bird":
    ell((0, 0.0, 0.42), (0.13, 0.24, 0.15))            # 몸
    seg((0, -0.18, 0.48), (0, -0.26, 0.62), 0.06)        # 목
    ell((0, -0.29, 0.66), (0.065, 0.085, 0.065))         # 머리
    seg((0, -0.36, 0.66), (0, -0.44, 0.64), 0.02)        # 부리
    ell((0, 0.30, 0.42), (0.10, 0.16, 0.025), (math.radians(-8), 0, 0))  # 꼬리 깃
    for s in (1, -1):
        # 다리: 엉덩이(몸 속) → 무릎(몸 속, 앞) → 발목(몸 밖, 거꾸로 무릎 — 뒤) → 발 볼 → 발가락
        hip, knee, ankle, ball = (s * 0.07, 0.04, 0.40), (s * 0.08, -0.04, 0.30), (s * 0.08, 0.04, 0.17), (s * 0.08, 0.0, 0.03)
        seg(knee, ankle, 0.028)
        seg(ankle, ball, 0.016)
        for dx in (-0.03, 0.0, 0.03):
            seg(ball, (ball[0] + s * dx, ball[1] - 0.08, 0.012), 0.008)
        seg(ball, (ball[0], ball[1] + 0.05, 0.012), 0.007)
        # 날개(접음 — 몸 옆, 뒤로): 어깨 → 팔꿈치(뒤) → 손목(앞) → 끝(뒤)
        sh, el, wr, tip = (s * 0.12, -0.12, 0.50), (s * 0.15, 0.04, 0.46), (s * 0.15, -0.06, 0.48), (s * 0.13, 0.30, 0.47)
        seg(sh, el, 0.03)
        seg(el, wr, 0.022)
        seg(wr, tip, 0.016)
        ell(((el[0] + tip[0]) / 2 + s * 0.005, 0.12, 0.44), (0.018, 0.20, 0.07))  # 깃 판
else:  # peryton
    ell((0, 0.0, 0.95), (0.20, 0.38, 0.24))               # 새 몸(크게)
    seg((0, -0.30, 1.05), (0, -0.42, 1.30), 0.09)         # 목
    ell((0, -0.50, 1.36), (0.09, 0.17, 0.10), (math.radians(-15), 0, 0))  # 사슴 머리
    for s in (1, -1):
        seg((s * 0.05, -0.48, 1.44), (s * 0.15, -0.40, 1.68), 0.018)  # 뿔
        seg((s * 0.15, -0.40, 1.68), (s * 0.24, -0.52, 1.80), 0.012)
    ell((0, 0.45, 0.95), (0.16, 0.26, 0.04), (math.radians(-10), 0, 0))  # 꼬리 깃
    for s in (1, -1):
        # 사슴 뒷다리 둘: 엉덩이(몸 속) → 무릎(앞) → 뒷발목(뒤) → 발굽 위 마디 → 굽
        knee, hock, fet, hoof = (s * 0.13, -0.10, 0.62), (s * 0.13, 0.06, 0.36), (s * 0.13, 0.02, 0.09), (s * 0.13, -0.04, 0.02)
        seg((s * 0.12, -0.02, 0.85), knee, 0.07)
        seg(knee, hock, 0.045)
        seg(hock, fet, 0.03)
        seg(fet, hoof, 0.03)
        ell((hoof[0], hoof[1] - 0.02, 0.025), (0.035, 0.05, 0.025))  # 굽
        sh, el, wr, tip = (s * 0.20, -0.20, 1.10), (s * 0.24, 0.10, 1.04), (s * 0.24, -0.08, 1.08), (s * 0.22, 0.55, 1.06)
        seg(sh, el, 0.05)
        seg(el, wr, 0.035)
        seg(wr, tip, 0.025)
        ell(((el[0] + tip[0]) / 2 + s * 0.01, 0.22, 1.00), (0.03, 0.34, 0.12))
for o in parts:
    o.select_set(True)
bpy.context.view_layer.objects.active = parts[0]
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
bpy.ops.object.join()
m = bpy.context.object
rm = m.modifiers.new("r", "REMESH")
rm.mode, rm.voxel_size = "VOXEL", 0.008 if KIND == "bird" else 0.014
bpy.ops.object.modifier_apply(modifier=rm.name)
m.name = f"SM_Test_{KIND}"
z0 = min(v.co.z for v in m.data.vertices)
for v in m.data.vertices:
    v.co.z -= z0
bpy.ops.export_scene.gltf(filepath=DST, export_format="GLB")
print(f"[testmesh] {KIND} 면 {len(m.data.polygons)} → {DST}")
