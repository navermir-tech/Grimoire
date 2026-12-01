"""Tripo 자동 리깅 결과(GLB — 뼈대 · 애니메이션)를 게임용으로 정리한다 — docs/art/creature-3d.md 「리깅 시범」 · 「게임 안 리깅 몸」.

    "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" -b --factory-startup -P art/tools/blender_rig_cleanup.py -- <입력.glb> <결과.glb> <높이cm> [--mask-bones Head_0,Head_1] [--min-faces 200]

- 뼈대에 붙지 않은 메시(Tripo 내보내기에 섞여 오는 2 m Icosphere 등 — 정점 그룹 없음 · 뼈대 부모 없음)와
  면이 --min-faces 보다 적은 메시(뼈대에 붙어 와도 — 12-01 검은 개 Icosphere 80 면)를 지운다.
- 실제 크기: 메시 높이가 <높이cm> 가 되게 메시 · 뼈 · 위치 키를 같은 비율로 키운다(Tripo 는 크기가 제멋대로 — 검은 개 0.81 m). 물체 배율은 1.
- --mask-bones: 그 뼈들(이름 끝이 맞으면 — `tripo::Head_0` 은 `Head_0`)의 스킨 가중치 합을 정점 색 R 로 칠한다(나머지 0).
  재질 M_GrimCreature 의 성별 부풀림(SexPuff — Q254 「정점 마스크」)이 이 R 만큼 법선 방향으로 민다. 검은 개 = 목(Head_0 · Head_1) → 수컷 덥수룩한 목털.
- 애니메이션은 그대로 내보낸다(제자리 걷기).
"""
import sys

import bpy
from mathutils import Matrix

argv = sys.argv[sys.argv.index("--") + 1:]
SRC, DST, HEIGHT_CM = argv[0], argv[1], float(argv[2])


def opt(name, default):
    return argv[argv.index(name) + 1] if name in argv else default


MASK_BONES = [b for b in opt("--mask-bones", "").split(",") if b]
MIN_FACES = int(opt("--min-faces", "200"))

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=SRC)
arm = next(o for o in bpy.context.scene.objects if o.type == "ARMATURE")
for o in list(bpy.context.scene.objects):
    if o.type == "MESH" and (o.parent != arm or not o.vertex_groups or len(o.data.polygons) < MIN_FACES):
        print(f"[rig] 지움 {o.name} (면 {len(o.data.polygons)})")
        bpy.data.objects.remove(o, do_unlink=True)
skin = [o for o in bpy.context.scene.objects if o.type == "MESH"]
bpy.context.view_layer.update()
zs = [(o.matrix_world @ v.co).z for o in skin for v in o.data.vertices]
h = max(zs) - min(zs)
k = (HEIGHT_CM / 100.0) / h
# 크기는 물체 배율이 아니라 데이터에 굽는다 — 뼈대 물체 배율로 두면 언리얼(Interchange)이 노드 배율과 스킨을 겹쳐 두 번 키웠다
# (12-01 검은 개 1.15 m → 1.63 m, 재칼로프 0.55 → 0.31 m). 메시 정점 · 뼈 머리/꼬리 · 동작의 위치 키를 같은 비율로.
S = Matrix.Scale(k, 4)
for o in skin:
    o.data.transform(S)
bpy.context.view_layer.objects.active = arm
bpy.ops.object.mode_set(mode="EDIT")
for eb in arm.data.edit_bones:
    eb.head *= k
    eb.tail *= k
bpy.ops.object.mode_set(mode="OBJECT")


def fcurves(action):
    if hasattr(action, "layers") and action.layers:  # 블렌더 4.4+ 층 있는 동작
        for layer in action.layers:
            for strip in layer.strips:
                for bag in strip.channelbags:
                    yield from bag.fcurves
    else:
        yield from action.fcurves


for action in bpy.data.actions:
    for fc in fcurves(action):
        if fc.data_path.endswith(".location"):
            for kp in fc.keyframe_points:
                kp.co.y *= k
                kp.handle_left.y *= k
                kp.handle_right.y *= k
bpy.context.view_layer.update()
print(f"[rig] 높이 {h:.3f} m → {HEIGHT_CM / 100:.2f} m (× {k:.3f}), 메시 {len(skin)}, 뼈 {len(arm.data.bones)}, 동작 {[a.name for a in bpy.data.actions]}")

if MASK_BONES:
    for o in skin:
        groups = {g.index for g in o.vertex_groups if any(g.name == b or g.name.endswith("::" + b) for b in MASK_BONES)}
        attr = o.data.color_attributes.new(name="Col", type="BYTE_COLOR", domain="POINT")
        n = 0
        for v in o.data.vertices:
            w = min(1.0, sum(g.weight for g in v.groups if g.group in groups))
            attr.data[v.index].color = (w, 0.0, 0.0, 1.0)
            n += w > 0.05
        o.data.color_attributes.active_color = attr
        print(f"[rig] 정점 마스크 {o.name}: 뼈 {MASK_BONES} → 그룹 {len(groups)} · 정점 {n}/{len(o.data.vertices)}")

bpy.ops.export_scene.gltf(filepath=DST, export_format="GLB", export_animations=True,
                          export_vertex_color="ACTIVE" if MASK_BONES else "MATERIAL")
print(f"[rig] 저장 {DST}")
