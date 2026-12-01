"""정리한 생물 메시를 모델링 시트와 같은 네 각도(앞 · 왼쪽 옆 · 뒤 · 오른쪽 옆)로 찍는다 — 시트 · 결과 비교 보드용.

    "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" -b --factory-startup -P art/tools/blender_views.py -- <SM_x.glb> <결과 폴더> [--size 512]

- 정사영 카메라, 시트 칸처럼 회색 배경 · 눈높이(몸 높이의 절반) · 고른 빛(구운 그늘이 보이게 강한 해 하나 대신 하늘빛 + 약한 해).
- 앞 = Tripo 결과의 정면(glTF +Z → 블렌더 -Y 쪽을 본다). 「왼쪽 옆」은 시트처럼 머리가 그림 왼쪽.
- 결과: <폴더>/front.png · left.png · back.png · right.png
"""
import math
import os
import sys

import bpy
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
SRC, OUT = os.path.abspath(argv[0]), os.path.abspath(argv[1])
SIZE = int(argv[argv.index("--size") + 1]) if "--size" in argv else 512
os.makedirs(OUT, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=SRC)
meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
pts = [o.matrix_world @ Vector(c) for o in meshes for c in o.bound_box]
lo = Vector((min(p[i] for p in pts) for i in range(3)))
hi = Vector((max(p[i] for p in pts) for i in range(3)))
mid = (lo + hi) / 2
dim = hi - lo

scene = bpy.context.scene
scene.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items.keys() else "BLENDER_EEVEE"
scene.render.resolution_x = SIZE
scene.render.resolution_y = SIZE
scene.view_settings.view_transform = "Standard"
world = bpy.data.worlds.new("World")
world.use_nodes = True
world.node_tree.nodes["Background"].inputs[0].default_value = (0.5, 0.5, 0.5, 1)
world.node_tree.nodes["Background"].inputs[1].default_value = 1.0
scene.world = world
sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
sun.data.energy = 1.5
sun.rotation_euler = (math.radians(40), 0, math.radians(20))
scene.collection.objects.link(sun)

cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
cam.data.type = "ORTHO"
cam.data.ortho_scale = max(dim.x, dim.y, dim.z) * 1.15
scene.collection.objects.link(cam)
scene.camera = cam
dist = max(dim) * 4
target = Vector((mid.x, mid.y, mid.z))
# 블렌더로 들여온 Tripo glTF 의 정면은 -Y 쪽. 왼쪽 옆(머리가 그림 왼쪽) = 생물의 오른쪽 옆구리를 본다 → +X 쪽 카메라.
views = {"front": Vector((0, -1, 0)), "left": Vector((1, 0, 0)), "back": Vector((0, 1, 0)), "right": Vector((-1, 0, 0))}
for name, d in views.items():
    cam.location = target + d * dist
    cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()
    scene.render.filepath = os.path.join(OUT, name + ".png")
    bpy.ops.render.render(write_still=True)
print(f"[views] {OUT} 크기 {dim.x:.2f} × {dim.y:.2f} × {dim.z:.2f} m")
