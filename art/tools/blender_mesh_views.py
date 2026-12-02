"""정리한 생물 메시(GLB)를 검수 시점으로 찍는다 — 앞 · 왼쪽 옆 · 뒤 · 위 · 뒤 사선(위 뒤 45°) · 앞 사선.
젬냥 판 S 교훈: 옆모습에서 겹친 날개 · 지느러미 · 뿔 사이에 Tripo 가 세로 판(막)을 만들 때가 있다 — 위 · 뒤 사선에서만 보인다.

    "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" -b --factory-startup -P art/tools/blender_mesh_views.py -- <메시.glb> <결과 폴더> [크기 px]
    → <결과 폴더>/<이름>_{front,left,back,top,backq,frontq}.png (+ _views.png 한 장 묶음)
"""
import math
import os
import sys

import bpy
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
SRC, OUT = os.path.abspath(argv[0]), os.path.abspath(argv[1])
WITH = argv[argv.index("--with") + 1].split(",") if "--with" in argv else []   # 같은 원점의 따로 만든 부위(리본 카드 등)도 함께
if "--with" in argv:
    i = argv.index("--with")
    argv = argv[:i] + argv[i + 2:]
SIZE = int(argv[2]) if len(argv) > 2 else 640
NAME = os.path.splitext(os.path.basename(SRC))[0]
os.makedirs(OUT, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=SRC)
for extra in WITH:
    bpy.ops.import_scene.gltf(filepath=os.path.abspath(extra))
meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
lo = Vector((min(min((o.matrix_world @ Vector(c)).x for c in o.bound_box) for o in meshes),
             min(min((o.matrix_world @ Vector(c)).y for c in o.bound_box) for o in meshes),
             min(min((o.matrix_world @ Vector(c)).z for c in o.bound_box) for o in meshes)))
hi = Vector((max(max((o.matrix_world @ Vector(c)).x for c in o.bound_box) for o in meshes),
             max(max((o.matrix_world @ Vector(c)).y for c in o.bound_box) for o in meshes),
             max(max((o.matrix_world @ Vector(c)).z for c in o.bound_box) for o in meshes)))
center = (lo + hi) / 2
span = max(hi - lo)

sc = bpy.context.scene
sc.render.engine = "BLENDER_EEVEE"
sc.render.resolution_x = sc.render.resolution_y = SIZE
sc.render.film_transparent = False
w = bpy.data.worlds.new("W")
w.use_nodes = True
w.node_tree.nodes["Background"].inputs["Color"].default_value = (0.42, 0.44, 0.47, 1)
w.node_tree.nodes["Background"].inputs["Strength"].default_value = 1.0
sc.world = w
for rot, e in (((math.radians(50), 0, math.radians(30)), 3.0), ((math.radians(60), 0, math.radians(210)), 1.2)):
    sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
    sun.data.energy = e
    sun.rotation_euler = rot
    sc.collection.objects.link(sun)
cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
cam.data.type = "ORTHO"
cam.data.ortho_scale = span * 1.15
sc.collection.objects.link(cam)
sc.camera = cam
D = span * 4
# 블렌더 glTF 가져오기: 앞(+Y 앞을 보던 Tripo 정면) — 정면 카메라는 -Y 쪽에서 본다
VIEWS = {
    "front": Vector((0, -1, 0)), "left": Vector((-1, 0, 0)), "back": Vector((0, 1, 0)),
    "top": Vector((0, -0.001, 1)), "backq": Vector((0.6, 0.6, 0.55)), "frontq": Vector((-0.6, -0.6, 0.35)),
}
paths = []
for key, d in VIEWS.items():
    d = d.normalized()
    cam.location = center + d * D
    cam.rotation_euler = (center - cam.location).to_track_quat("-Z", "Y").to_euler()
    p = os.path.join(OUT, f"{NAME}_{key}.png")
    sc.render.filepath = p
    bpy.ops.render.render(write_still=True)
    paths.append(p)
try:
    from PIL import Image
    ims = [Image.open(p).convert("RGB") for p in paths]
    sheet = Image.new("RGB", (SIZE * 3, SIZE * 2))
    for i, im in enumerate(ims):
        sheet.paste(im, ((i % 3) * SIZE, (i // 3) * SIZE))
    sheet.save(os.path.join(OUT, f"{NAME}_views.png"))
except ImportError:
    pass
print("[views]", NAME, [round(v, 1) for v in (hi - lo) * 100], "cm")
