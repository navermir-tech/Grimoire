"""유니콘 메시를 검수 시점으로 찍는다(직교 카메라 — 크기를 그대로 견준다). 문서 그림으로 묶는 일은 publish.py.

    "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" -b --factory-startup -P art/creatures/ruin-guardian/mesh_shots.py -- <메시.glb> <결과 폴더>
    → front · side · back · top · frontq · backq · under.png(700 × 700, 세로 5.6 m) · concept.png(콘셉트와 같은 쪽)
"""
import math
import os
import sys

import bpy
from mathutils import Vector

src, out = (os.path.abspath(a) for a in sys.argv[sys.argv.index("--") + 1:][:2])
os.makedirs(out, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src)
sc = bpy.context.scene
sc.render.engine = "BLENDER_EEVEE"
world = bpy.data.worlds.new("W")
world.use_nodes = True
world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.16, 0.17, 0.19, 1)
world.node_tree.nodes["Background"].inputs["Strength"].default_value = 1.6
sc.world = world
for rot, e in (((50, 0, 60), 3.0), ((60, 0, 230), 1.4)):
    sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
    sun.data.energy = e
    sun.rotation_euler = [math.radians(a) for a in rot]
    sc.collection.objects.link(sun)
cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
cam.data.type = "ORTHO"
sc.collection.objects.link(cam)
sc.camera = cam
VIEWS = {  # 얼굴이 -Y 를 본다. +X 쪽에서 보면 콘셉트처럼 머리가 왼쪽
    "front": (0, -1, 0), "side": (1, 0, 0), "back": (0, 1, 0), "top": (0, -0.001, 1),
    "frontq": (0.75, -0.75, 0.3), "backq": (0.75, 0.75, 0.3), "under": (0.55, 0.75, -0.7), "concept": (0.9, -0.42, 0.08),
}
center = Vector((0, 0, 2.14))
for name, d in VIEWS.items():
    wide = name == "concept"
    sc.render.resolution_x, sc.render.resolution_y = (1200, 800) if wide else (700, 700)
    cam.data.ortho_scale = 7.2 if wide else 5.6
    cam.location = center + Vector(d).normalized() * 20
    cam.rotation_euler = (center - cam.location).to_track_quat("-Z", "Y").to_euler()
    sc.render.filepath = os.path.join(out, name + ".png")
    bpy.ops.render.render(write_still=True)
