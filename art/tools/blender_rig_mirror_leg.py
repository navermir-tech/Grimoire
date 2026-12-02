"""한쪽 다리 뼈 자리를 반대쪽 다리의 좌우 대칭 자리로 옮긴다(Rigify 네발 공용 뼈대) — docs/art/rigging-guide.md 「발바닥 보행」.

    "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" -b --factory-startup -P art/tools/blender_rig_mirror_leg.py -- <리깅.glb> <결과.glb>
        --leg front|hind --from L|R

좌우 대칭인 몸(그루터기거북)에서 맞춤이 한쪽 다리 기둥을 잘못 잡을 때(등딱지 치마 속에 숨은 앞다리 — 오른 앞다리가 0.27 m 앞에 잡혀
달리기에서 발 뼈 0.27 m 뒤 뒤꿈치가 땅을 팠다) 바른 쪽 다리 관절을 몸 가운데(x = 경계 가운데)에 거울로 비춰 다른 쪽에 놓는다.
무게는 그대로 — 뒤에 blender_rig_weights.py --region legs 로 다리를 다시 칠한다.
"""
import sys

import bpy
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
SRC, DST = argv[0], argv[1]


def opt(name, default):
    return argv[argv.index(name) + 1] if name in argv else default


LEG = opt("--leg", "front")
FROM = opt("--from", "L")
TO = "R" if FROM == "L" else "L"
CHAIN = ["shoulder", "front_thigh", "front_shin", "front_foot", "front_toe"] if LEG == "front" else ["thigh", "shin", "foot", "toe"]

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=SRC)
arm = next(o for o in bpy.context.scene.objects if o.type == "ARMATURE")
meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
xs = [(o.matrix_world @ v.co).x for o in meshes for v in o.data.vertices]
cx = (min(xs) + max(xs)) / 2
bpy.context.view_layer.objects.active = arm
bpy.ops.object.mode_set(mode="EDIT")
eb = arm.data.edit_bones
W = arm.matrix_world
Wi = W.inverted()
for n in CHAIN:
    a, b = eb.get(f"{n}.{FROM}"), eb.get(f"{n}.{TO}")
    if a is None or b is None:
        continue
    ha, ta = W @ a.head, W @ a.tail
    old = (W @ b.head).copy()
    b.head = Wi @ Vector((2 * cx - ha.x, ha.y, ha.z))
    b.tail = Wi @ Vector((2 * cx - ta.x, ta.y, ta.z))
    b.roll = -a.roll
    print(f"[mirror] {n}.{TO}: ({old.x:.3f}, {old.y:.3f}, {old.z:.3f}) → ({2 * cx - ha.x:.3f}, {ha.y:.3f}, {ha.z:.3f})")
bpy.ops.object.mode_set(mode="OBJECT")
bpy.ops.export_scene.gltf(filepath=DST, export_format="GLB", export_animations=False)
print(f"[mirror] 저장 {DST} — {LEG} {FROM} → {TO}, 가운데 x {cx:.3f}")
