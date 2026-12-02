"""리깅에 변형 없는 붙일 자리 뼈를 더한다(흙닭 떠 도는 돌 고리 — docs/art/rigging-guide.md 「붙일 자리 뼈」).

    "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" -b --factory-startup -P art/tools/blender_rig_add_bone.py -- <리깅.glb> <결과.glb>
        --name stone_ring --parent head --at -0.004,-0.084,0.674 [--len 0.05 | --tail x,y,z] [--deform 1]

무게 칠한 뒤 · 동작 굽기 앞에 쓴다(동작 스크립트는 이 뼈에 키를 넣지 않아 쉰 자리 그대로 머리를 따라간다).
뼈는 위(+Z)를 향하고 변형 없음(use_deform False — 정점 무게 없음). 언리얼은 뼈 이름 그대로 가져오므로(점은 밑줄로 바뀜 — 이름에 점을 쓰지 않는다)
붙일 컴포넌트가 이 뼈 이름을 소켓처럼 쓴다. 자리는 블렌더 월드 축(m).
"""
import sys

import bpy
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
SRC, DST = argv[0], argv[1]


def opt(n, d):
    return argv[argv.index(n) + 1] if n in argv else d


NAME = opt("--name", "stone_ring")
PARENT = opt("--parent", "head")
AT = Vector(tuple(float(x) for x in opt("--at", "0,0,0").split(",")))
LEN = float(opt("--len", "0.05"))
TAIL = Vector(tuple(float(x) for x in opt("--tail", "").split(","))) if opt("--tail", "") else AT + Vector((0, 0, LEN))
DEFORM = opt("--deform", "0") == "1"  # 1 = 무게를 받는 뼈(흙닭 가슴 — 무게 칠하기 앞에 더함)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=SRC)
arm = next(o for o in bpy.data.objects if o.type == "ARMATURE")
if PARENT not in arm.data.bones:
    raise SystemExit(f"[add_bone] 부모 뼈 없음 {PARENT}")
bpy.context.view_layer.objects.active = arm
bpy.ops.object.mode_set(mode="EDIT")
eb = arm.data.edit_bones
inv = arm.matrix_world.inverted()
b = eb.new(NAME)
b.head = inv @ AT
b.tail = inv @ TAIL
b.parent = eb[PARENT]
b.use_connect = False
b.use_deform = DEFORM
bpy.ops.object.mode_set(mode="OBJECT")
ph = arm.matrix_world @ arm.data.bones[PARENT].head_local
print(f"[add_bone] {NAME} 자리 {tuple(round(v, 3) for v in AT)} · 부모 {PARENT} 머리 {tuple(round(v, 3) for v in ph)} · 뼈 {len(arm.data.bones)}")
bpy.ops.export_scene.gltf(filepath=DST, export_format="GLB", export_animations=False, export_skins=True)
print("[add_bone] 저장", DST)
