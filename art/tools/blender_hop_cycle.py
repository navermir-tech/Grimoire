"""Tripo 네발 리깅(뼈 이름 tripo::Root · Spine_n · Head_n · 0_/1_<Left|Right>_Limb_n)에 제자리 「뜀(바운드)」 한 주기를 키로 넣는다
— Q253 ② 어색한 종 고치기(docs/art/creature-3d.md 「리깅 세 길 견줌」). Tripo 네발 프리셋은 걷기 하나뿐이고(12-01 확인),
글로 만드는 AI 동작은 사람형 뼈대에만 붙어 재칼로프에 못 썼다.

    "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" -b --factory-startup -P art/tools/blender_hop_cycle.py -- <리깅.glb> <결과.glb> [프레임 16]

- 뒷다리 둘이 함께 민다 → 몸이 뜨고 앞발이 먼저 닿는다 → 뒷발이 앞발 자리를 지나 닿는다(산토끼 바운드).
- 다리는 엉덩이 · 어깨(Limb_0)와 무릎(Limb_1)을 **월드 옆축(X)** 둘레로 돌린다(뼈마다 축이 달라도 같은 뜻이 되게).
- 원래 걷기 동작은 그대로 두고 「hop」 동작을 더해 둘 다 내보낸다(언리얼에서 애님 둘).
- 앞이 -Y(머리), 앞으로 휘두르기 = X 둘레 음의 각.
"""
import math
import sys

import bpy
from mathutils import Quaternion, Vector

argv = sys.argv[sys.argv.index("--") + 1:]
SRC, DST = argv[0], argv[1]
N = int(argv[2]) if len(argv) > 2 else 16

# 프레임(0 ~ N 비율) → (뒷다리 엉덩이°, 앞다리 어깨°, 척추°, 몸 높이 비율). 양수 = 다리 끝이 앞으로(머리 쪽).
KEYS = [
    (0.0, 35, -10, 10, 0.00),    # 웅크림: 뒷발이 앞에, 등 굽음
    (0.25, -40, -20, -8, 0.05),  # 뒷다리로 밂: 뒷다리 뒤로 뻗음, 등 펴짐
    (0.5, -25, 35, -10, 0.12),   # 공중: 앞발을 앞으로 뻗음
    (0.69, 5, 10, 0, 0.04),      # 앞발 닿음
    (0.88, 40, -25, 12, 0.00),   # 뒷발이 앞발 자리를 지나 닿음, 앞발은 뒤로 밂
    (1.0, 35, -10, 10, 0.00),
]

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=SRC)
scene = bpy.context.scene
arm = next(o for o in scene.objects if o.type == "ARMATURE")
meshes = [o for o in scene.objects if o.type == "MESH" and len(o.data.polygons) > 200]
for o in list(scene.objects):
    if o.type == "MESH" and o not in meshes:
        bpy.data.objects.remove(o, do_unlink=True)
bpy.context.view_layer.update()
zs = [(o.matrix_world @ v.co).z for o in meshes for v in o.data.vertices]
height = max(zs) - min(zs)
pb = arm.pose.bones


def find(*parts):
    return [b for b in pb if all(p in b.name for p in parts)]


hind = find("1_", "Limb_0")
hind_knee = find("1_", "Limb_1")
front = find("0_", "Limb_0")
front_knee = find("0_", "Limb_1")
spine = [b for b in pb if "Spine_0" in b.name or "Spine_1" in b.name]
head = [b for b in pb if "Head_0" in b.name]
root = next(b for b in pb if b.name.endswith("Root"))
print(f"[hop] 뒷다리 {[b.name for b in hind]} · 앞다리 {[b.name for b in front]} · 척추 {[b.name for b in spine]} · 키 {height:.2f} m")


def world_axis_rot(bone, deg, axis=Vector((1, 0, 0))):
    # 월드 축 → 뼈 쉰 자세 로컬 축(물체 회전은 무시 — glTF 가져오기는 뼈대 물체를 돌리지 않음)
    m = (arm.matrix_world.to_3x3() @ bone.bone.matrix_local.to_3x3()).inverted()
    return Quaternion((m @ axis).normalized(), math.radians(deg))


walk = arm.animation_data.action if arm.animation_data else None
hop = bpy.data.actions.new("hop")
if not arm.animation_data:
    arm.animation_data_create()
arm.animation_data.action = hop
for b in pb:
    b.rotation_mode = "QUATERNION"
    b.rotation_quaternion = Quaternion()
    b.location = Vector()
up_local = (arm.matrix_world.to_3x3() @ root.bone.matrix_local.to_3x3()).inverted() @ Vector((0, 0, 1))
for t, h, f, s, z in KEYS:
    frame = round(t * N)
    for b in hind:
        b.rotation_quaternion = world_axis_rot(b, -h)
    for b in hind_knee:
        b.rotation_quaternion = world_axis_rot(b, 0.6 * h)
    for b in front:
        b.rotation_quaternion = world_axis_rot(b, -f)
    for b in front_knee:
        b.rotation_quaternion = world_axis_rot(b, max(0.0, f) * 0.4)
    for b in spine:
        b.rotation_quaternion = world_axis_rot(b, s * 0.5)
    for b in head:
        b.rotation_quaternion = world_axis_rot(b, -s * 0.6)
    root.location = up_local * (z * height)  # 뼈대 물체 배율 1(blender_rig_cleanup.py 가 데이터에 굽는다)
    for b in hind + hind_knee + front + front_knee + spine + head:
        b.keyframe_insert("rotation_quaternion", frame=frame)
    root.keyframe_insert("location", frame=frame)
hop.use_fake_user = True
if walk:
    walk.use_fake_user = True
    # 두 동작을 NLA 트랙으로 — glTF 내보내기가 동작마다 애님 하나
    for act in (walk, hop):
        tr = arm.animation_data.nla_tracks.new()
        tr.name = act.name
        tr.strips.new(act.name, 0, act)
    arm.animation_data.action = None
scene.frame_start, scene.frame_end = 0, N
print(f"[hop] 동작 hop {N} 프레임 = {N / (scene.render.fps / scene.render.fps_base):.2f} s, 키 {len(KEYS)}")
bpy.ops.export_scene.gltf(filepath=DST, export_format="GLB", export_animations=True, export_animation_mode="ACTIONS",
                          export_vertex_color="ACTIVE" if any(o.data.color_attributes for o in meshes) else "MATERIAL")
print(f"[hop] 저장 {DST}")
