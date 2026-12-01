"""GLB 하나를 정면 · 왼쪽 · 뒤 · 오른쪽 네 각도로 찍는다 — Tripo 결과를 입력 시트와 같은 각도로 견주는 검수용.

    "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" -b --factory-startup -P art/tools/blender_views4.py -- <입력.glb> <결과 폴더> [--size 768] [--yaw 0]

- 정투영 카메라, 회색 배경(시트와 같은 #BDBDBD 쯤), 고른 빛(월드 빛 + 약한 해) — 시트처럼 재질 색이 그대로 보이게.
- 결과: <결과 폴더>/front.png · left.png · back.png · right.png. left = 머리가 그림 왼쪽(시트의 「왼쪽 옆」).
- --yaw: 모델의 정면이 카메라를 보지 않으면 돌릴 각도(도). glTF 를 블렌더로 들이면 보통 정면이 -Y 쪽이다.
- 면이 수백만이어도 읽기만 하므로 줄이지 않는다.
- 가까이(얼굴 등): --center x,y,z --ortho <m> --angles front:0,q30:30 — 그 점을 가운데로, 화면 폭 <m>, 이름:각도(도) 목록.
"""
import math
import os
import sys

import bpy
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
if len(argv) < 2:
    sys.exit(__doc__)
SRC, OUT = os.path.abspath(argv[0]), os.path.abspath(argv[1])
SIZE = int(argv[argv.index("--size") + 1]) if "--size" in argv else 768
YAW = float(argv[argv.index("--yaw") + 1]) if "--yaw" in argv else 0.0
CENTER = [float(v) for v in argv[argv.index("--center") + 1].split(",")] if "--center" in argv else None
ORTHO = float(argv[argv.index("--ortho") + 1]) if "--ortho" in argv else None
ANGLES = dict((a.split(":")[0], float(a.split(":")[1])) for a in argv[argv.index("--angles") + 1].split(",")) if "--angles" in argv else None
os.makedirs(OUT, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=SRC)
meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
if not meshes:
    sys.exit(f"메시가 없다: {SRC}")

corners = [o.matrix_world @ Vector(c) for o in meshes for c in o.bound_box]
low = Vector((min(c[i] for c in corners) for i in range(3)))
high = Vector((max(c[i] for c in corners) for i in range(3)))
center = (low + high) / 2
span = max(high - low)
print(f"[views4] 크기 {high.x - low.x:.3f} × {high.y - low.y:.3f} × {high.z - low.z:.3f}, 면 {sum(len(o.data.polygons) for o in meshes)}")

scene = bpy.context.scene
scene.render.engine = "BLENDER_EEVEE"
scene.render.resolution_x = scene.render.resolution_y = SIZE
scene.render.film_transparent = False
scene.view_settings.view_transform = "Standard"
world = bpy.data.worlds.new("W")
scene.world = world
world.use_nodes = True
bg = world.node_tree.nodes["Background"]
bg.inputs[0].default_value = (0.85, 0.85, 0.85, 1)
bg.inputs[1].default_value = 1.0

sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
sun.data.energy = 2.0
sun.rotation_euler = (math.radians(50), 0, math.radians(30))
scene.collection.objects.link(sun)

cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
cam.data.type = "ORTHO"
cam.data.ortho_scale = ORTHO or span * 1.15
if CENTER:
    center = Vector(CENTER)
scene.collection.objects.link(cam)
scene.camera = cam

# 시트와 같은 단색 배경: 카메라 뒤 평면 대신 합성 없이 월드 색만 쓰면 빛이 섞이므로, 배경은 렌더 뒤 투명 → 회색 합성.
scene.render.film_transparent = True
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGBA"

dist = span * 3
# 정면 = 모델이 카메라를 봄. glTF 정면(+Z) → 블렌더 -Y. 카메라를 -Y 쪽에 두고 +Y 를 보게.
views = ANGLES or {"front": 0, "left": 90, "back": 180, "right": -90}
for name, deg in views.items():
    a = math.radians(deg + YAW)
    # 카메라 위치: 정면은 (0, -dist). left(머리가 그림 왼쪽) = 생물의 왼쪽 옆구리를 봄.
    pos = Vector((math.sin(a) * dist, -math.cos(a) * dist, 0)) + Vector((center.x, center.y, center.z))
    cam.location = pos
    direction = Vector((center.x, center.y, center.z)) - pos
    cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    scene.render.filepath = os.path.join(OUT, name + ".png")
    bpy.ops.render.render(write_still=True)
    print(f"[views4] {name}")
