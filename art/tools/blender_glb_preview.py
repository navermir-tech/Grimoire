"""이미 다듬어 둔 GLB 에서 .blend · 미리보기 그림만 다시 만든다 — GLB 는 건드리지 않는다.

    "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" -b --factory-startup -P art/tools/blender_glb_preview.py -- <입력.glb> <결과 폴더> <이름>

`blender_cleanup.py` 는 합치기 · 크기 맞추기를 하고 GLB 를 다시 내보낸다. 블렌더 스크립트로 손본 뒤의 GLB(예: 볼퍼팅어 막 7 판 — 슬롯 둘)를
그대로 정적 메시 원본으로 쓸 때는 그 GLB 가 정본이므로, 여기서는 가져온 그대로(메시 이름 · 슬롯 · 크기 · 원점 손대지 않음) 저장만 한다.

- 결과: <이름>.blend(텍스처를 안에 넣음 — 사람이 다듬을 원본) · <이름>_preview.png(3/4 미리보기, `blender_cleanup.py` 와 같은 바닥 · 해 · 카메라).
- 로그 한 줄: 크기 cm · 정점 · 면 · 슬롯 이름 — GLB 와 같은지 견준다.
"""
import math
import os
import sys

import bpy
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
if len(argv) < 3:
    sys.exit(__doc__)
SRC, OUT_DIR, NAME = os.path.abspath(argv[0]), os.path.abspath(argv[1]), argv[2]
os.makedirs(OUT_DIR, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=SRC)
meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
if not meshes:
    sys.exit(f"메시가 없다: {SRC}")

corners = [o.matrix_world @ Vector(c) for o in meshes for c in o.bound_box]
low = Vector((min(c[i] for c in corners) for i in range(3)))
high = Vector((max(c[i] for c in corners) for i in range(3)))
size = high - low
verts = sum(len(o.data.vertices) for o in meshes)
faces = sum(len(o.data.polygons) for o in meshes)
slots = [s.material.name if s.material else "-" for o in meshes for s in o.material_slots]
print(f"[glb_preview] {NAME}: 크기 {size.x * 100:.1f} × {size.y * 100:.1f} × {size.z * 100:.1f} cm · 바닥 z {low.z * 100:.2f} cm · 정점 {verts} · 면 {faces} · 메시 {[o.data.name for o in meshes]} · 슬롯 {slots}")

bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT_DIR, NAME + ".blend"))

# 미리보기 — blender_cleanup.py 와 같은 차림(회색 바닥 · 해 · 3/4 카메라 · EEVEE). 저장한 뒤에 더하므로 .blend 에는 들어가지 않는다.
scene = bpy.context.scene
bpy.ops.mesh.primitive_plane_add(size=max(size.x, size.y) * 4, location=((low.x + high.x) / 2, (low.y + high.y) / 2, low.z))
ground = bpy.context.active_object
ground_mat = bpy.data.materials.new("Ground")
ground_mat.diffuse_color = (0.35, 0.36, 0.33, 1)
ground.data.materials.append(ground_mat)
sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
sun.data.energy = 3.0
sun.rotation_euler = (math.radians(50), 0, math.radians(35))
scene.collection.objects.link(sun)
world = bpy.data.worlds.new("World")
world.use_nodes = True
world.node_tree.nodes["Background"].inputs[0].default_value = (0.55, 0.62, 0.72, 1)
world.node_tree.nodes["Background"].inputs[1].default_value = 0.8
scene.world = world
center = Vector(((low.x + high.x) / 2, (low.y + high.y) / 2, low.z))
radius = max(size.x, size.y, size.z) * 1.9
cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
cam.location = center + Vector((radius * 0.8, -radius * 0.9, size.z * 0.5 + radius * 0.45))
direction = center + Vector((0, 0, size.z * 0.4)) - cam.location
cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
cam.data.clip_start = min(0.1, radius * 0.01)   # 작은 몸(수십 cm)이 가까운 면에서 잘리지 않게
scene.collection.objects.link(cam)
scene.camera = cam
scene.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items.keys() else "BLENDER_EEVEE"
scene.render.resolution_x = 1024
scene.render.resolution_y = 768
scene.render.filepath = os.path.join(OUT_DIR, NAME + "_preview.png")
bpy.ops.render.render(write_still=True)
print(f"[glb_preview] 저장 {OUT_DIR}/{NAME}.blend · _preview.png")
