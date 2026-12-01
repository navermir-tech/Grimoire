"""Tripo 자동 리깅 결과(GLB — 뼈대 · 애니메이션)를 게임용으로 정리한다 — docs/art/creature-3d.md 「리깅 시범」.

    "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" -b --factory-startup -P art/tools/blender_rig_cleanup.py -- <입력.glb> <결과.glb> <높이cm>

- 뼈대에 붙지 않은 메시(Tripo 내보내기에 섞여 오는 2 m Icosphere 등 — 정점 그룹 없음 · 뼈대 부모 없음)를 지운다.
- 실제 크기: 메시 높이가 <높이cm> 가 되게 뼈대 물체를 같은 비율로 키운다(Tripo 는 크기가 제멋대로 — 검은 개 0.81 m).
- 애니메이션은 그대로 내보낸다(제자리 걷기).
"""
import sys

import bpy

argv = sys.argv[sys.argv.index("--") + 1:]
SRC, DST, HEIGHT_CM = argv[0], argv[1], float(argv[2])
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=SRC)
arm = next(o for o in bpy.context.scene.objects if o.type == "ARMATURE")
for o in list(bpy.context.scene.objects):
    if o.type == "MESH" and (o.parent != arm or not o.vertex_groups):
        print(f"[rig] 지움 {o.name} (면 {len(o.data.polygons)})")
        bpy.data.objects.remove(o, do_unlink=True)
skin = [o for o in bpy.context.scene.objects if o.type == "MESH"]
bpy.context.view_layer.update()
zs = [(o.matrix_world @ v.co).z for o in skin for v in o.data.vertices]
h = max(zs) - min(zs)
k = (HEIGHT_CM / 100.0) / h
arm.scale = tuple(s * k for s in arm.scale)
bpy.context.view_layer.update()
print(f"[rig] 높이 {h:.3f} m → {HEIGHT_CM / 100:.2f} m (× {k:.3f}), 메시 {len(skin)}, 뼈 {len(arm.data.bones)}, 동작 {[a.name for a in bpy.data.actions]}")
bpy.ops.export_scene.gltf(filepath=DST, export_format="GLB", export_animations=True)
print(f"[rig] 저장 {DST}")
