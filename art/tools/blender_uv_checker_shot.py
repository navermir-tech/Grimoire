"""키트 메시를 UV 체커 무늬로 근접 촬영(블렌더, 화면 없이) — 돌 옆면 UV 늘어남 전 · 후 견줌(docs/art/tower-redesign.md 「UV 늘어남」).

    "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" -b --factory-startup -P art/tools/blender_uv_checker_shot.py -- <결과.png> <GLB> <카메라 x,y,z> <볼 곳 x,y,z> [렌즈 mm]

- 모든 재질을 UVMap 체커(1 UV = 8 칸 — 키트 1 UV = 2 m 라 한 칸 25 cm)로 바꾼다. 칸이 고르면 UV 가 고르고, 줄무늬로 늘어나면 그 면이 늘어났다.
- 좌표는 블렌더 m(키트 그대로 — 언리얼 Y 는 −Y).
"""
import math
import sys

import bpy
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
OUT, GLB = argv[0], argv[1]
CAM = Vector([float(v) for v in argv[2].split(",")])
TGT = Vector([float(v) for v in argv[3].split(",")])
LENS = float(argv[4]) if len(argv) > 4 else 35.0

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=GLB)
mat = bpy.data.materials.new("Checker")
mat.use_nodes = True
nt = mat.node_tree
bsdf = nt.nodes["Principled BSDF"]
uv = nt.nodes.new("ShaderNodeUVMap")
uv.uv_map = "UVMap"
chk = nt.nodes.new("ShaderNodeTexChecker")
chk.inputs["Scale"].default_value = 8.0
chk.inputs["Color1"].default_value = (0.92, 0.88, 0.80, 1)
chk.inputs["Color2"].default_value = (0.18, 0.22, 0.35, 1)
nt.links.new(uv.outputs["UV"], chk.inputs["Vector"])
nt.links.new(chk.outputs["Color"], bsdf.inputs["Base Color"])
bsdf.inputs["Roughness"].default_value = 0.85
for o in bpy.context.scene.objects:
    if o.type == "MESH":
        o.data.materials.clear()
        o.data.materials.append(mat)
scene = bpy.context.scene
engines = bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items.keys()
scene.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in engines else "BLENDER_EEVEE"
world = bpy.data.worlds.new("W")
world.use_nodes = True
world.node_tree.nodes["Background"].inputs[0].default_value = (0.75, 0.8, 0.88, 1)
world.node_tree.nodes["Background"].inputs[1].default_value = 0.7
scene.world = world
sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
sun.data.energy = 3.5
sun.rotation_euler = (math.radians(50), math.radians(15), math.radians(-40))
scene.collection.objects.link(sun)
cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
scene.collection.objects.link(cam)
cam.data.lens = LENS
cam.data.clip_start = 0.02
cam.location = CAM
cam.rotation_euler = (TGT - CAM).to_track_quat("-Z", "Y").to_euler()
scene.camera = cam
scene.render.resolution_x, scene.render.resolution_y = 960, 720
scene.render.filepath = OUT
bpy.ops.render.render(write_still=True)
print(f"[checker] {OUT}")
