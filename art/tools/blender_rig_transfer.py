"""고면 정적 메시에 리깅 메시의 뼈대 · 가중치 · 동작을 옮긴다 — Q307 견줌 B(나나이트 스켈레탈 — 고면 그대로)용.

    "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" -b --factory-startup -P art/tools/blender_rig_transfer.py -- <리깅.glb(저면 + 뼈대 + 동작)> <고면.glb> <결과.glb> [--transfer]

- 두 메시를 경계 상자(가로 가운데 · 바닥)로 맞춘다 — 같은 Tripo 모델에서 나온 것(리토폴로지 / 블렌더 줄임)이라 모양은 같고 기준점만 다르다.
- 가중치는 뼈 열(기본 — 이음 정점을 붙인 뒤), --transfer 면 저면 메시에서 가까운 면 보간으로 옮김(뒷다리가 찢어졌다). 고면 메시의 재질 · UV 는 그대로(정적 메시 텍스처).
- 저면 메시는 지우고 뼈대 · 동작과 고면 메시만 내보낸다.
"""
import sys

import bpy
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
RIG, HIGH, DST = argv[0], argv[1], argv[2]

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=RIG)
scene = bpy.context.scene
arm = next(o for o in scene.objects if o.type == "ARMATURE")
low = next(o for o in scene.objects if o.type == "MESH" and o.vertex_groups and len(o.data.polygons) > 200)
for o in list(scene.objects):
    if o.type == "MESH" and o != low:
        bpy.data.objects.remove(o, do_unlink=True)
before = set(scene.objects)
bpy.ops.import_scene.gltf(filepath=HIGH)
highs = [o for o in scene.objects if o not in before and o.type == "MESH"]
for o in list(scene.objects):
    if o not in before and o not in highs:
        bpy.data.objects.remove(o, do_unlink=True)
bpy.ops.object.select_all(action="DESELECT")
for o in highs:
    o.select_set(True)
bpy.context.view_layer.objects.active = highs[0]
if len(highs) > 1:
    bpy.ops.object.join()
high = bpy.context.view_layer.objects.active
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)


def box(o):
    vs = [o.matrix_world @ v.co for v in o.data.vertices]
    return Vector((min(v.x for v in vs), min(v.y for v in vs), min(v.z for v in vs))), Vector((max(v.x for v in vs), max(v.y for v in vs), max(v.z for v in vs)))


bpy.context.view_layer.update()
lmn, lmx = box(low)
hmn, hmx = box(high)
d = Vector(((lmn.x + lmx.x) / 2 - (hmn.x + hmx.x) / 2, (lmn.y + lmx.y) / 2 - (hmn.y + hmx.y) / 2, lmn.z - hmn.z))
high.location += d
bpy.ops.object.transform_apply(location=True)
print(f"[transfer] 저면 {len(low.data.polygons)} 면 {tuple(round(c, 3) for c in lmx - lmn)} · 고면 {len(high.data.polygons)} 면 {tuple(round(c, 3) for c in hmx - hmn)} · 옮김 {tuple(round(c, 3) for c in d)}")

# 가중치: 기본은 뼈 열(--heat). 처음 해 본 가까운 면 옮기기는 뒷다리 사이 정점이 반대쪽 다리 · 꼬리 가중치를 받아
# 걸을 때 조각이 찢어졌다(12-01). 뼈 열은 Tripo 메시 이음 정점을 붙여야 풀린다(③ 과 같음).
HEAT = "--transfer" not in argv
if HEAT:
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(high.data)
    nv = len(bm.verts)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0005)
    bm.to_mesh(high.data)
    bm.free()
    bpy.ops.object.select_all(action="DESELECT")
    high.select_set(True)
    arm.select_set(True)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.parent_set(type="ARMATURE_AUTO")
    empty = sum(1 for v in high.data.vertices if not v.groups)
    print(f"[transfer] 뼈 열 — 정점 붙임 {nv} → {len(high.data.vertices)}, 빈 정점 {empty}")
    bpy.data.objects.remove(low, do_unlink=True)
    bpy.ops.export_scene.gltf(filepath=DST, export_format="GLB", export_animations=True)
    print(f"[transfer] 저장 {DST}")
    raise SystemExit(0)
for g in low.vertex_groups:
    high.vertex_groups.new(name=g.name)
dt = high.modifiers.new("dt", "DATA_TRANSFER")
dt.object = low
dt.use_vert_data = True
dt.data_types_verts = {"VGROUP_WEIGHTS"}
dt.vert_mapping = "POLYINTERP_NEAREST"
dt.layers_vgroup_select_src = "ALL"
dt.layers_vgroup_select_dst = "NAME"
bpy.ops.object.select_all(action="DESELECT")
high.select_set(True)
bpy.context.view_layer.objects.active = high
bpy.ops.object.modifier_apply(modifier=dt.name)
empty = sum(1 for v in high.data.vertices if not v.groups)
print(f"[transfer] 가중치 그룹 {len(high.vertex_groups)} · 빈 정점 {empty}/{len(high.data.vertices)}")
high.parent = arm
high.matrix_parent_inverse = arm.matrix_world.inverted()
mod = high.modifiers.new("Armature", "ARMATURE")
mod.object = arm
bpy.data.objects.remove(low, do_unlink=True)
bpy.ops.export_scene.gltf(filepath=DST, export_format="GLB", export_animations=True)
print(f"[transfer] 저장 {DST}")
