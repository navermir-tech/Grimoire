"""마법탑 리디자인 뼈대 키트 그림(블렌더, 화면 없이) — 층별 평면(위에서 · 그 층 1.5 m 높이로 자름) · 바깥 네 방향 정면도.

    "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" -b --factory-startup -P art/tools/blender_tower3_views.py -- <GLB 폴더> <결과 폴더>

- 평면: 정사영 카메라를 그 층 + 1.5 m 에 두고 아래를 본다(가까운 자름 0, 먼 자름 6 m) — 벽 · 계단 · 구멍이 잘린 면으로 보인다. 위 = 북.
- 정면도: 정사영 북 · 동 · 남 · 서에서. 재질 슬롯 색(kit_common 의 diffuse_color)으로 칠한다.
"""
import glob
import math
import os
import sys

import bpy
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
SRC = os.path.abspath(argv[0]) if argv else os.path.abspath("art/env/tower3-kit")
OUT = os.path.abspath(argv[1]) if len(argv) > 1 else os.path.join(SRC, "views")
os.makedirs(OUT, exist_ok=True)
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "Scripts", "Tutorial"))
import tower3_plan as P  # noqa: E402

COLORS = {"Stone": (0.78, 0.70, 0.56), "StoneDark": (0.55, 0.52, 0.47), "Flagstone": (0.62, 0.60, 0.55), "Slate": (0.15, 0.2, 0.42),
          "Wood": (0.55, 0.40, 0.26), "Brass": (0.85, 0.65, 0.30), "GlassClear": (0.55, 0.75, 0.85), "Rune": (0.95, 0.75, 0.25),
          "StoneIn": (0.86, 0.80, 0.70), "LightShaft": (0.7, 0.85, 1.0)}

bpy.ops.wm.read_factory_settings(use_empty=True)
for f in sorted(glob.glob(os.path.join(SRC, "SM_Tower3_*.glb"))):
    if "Collision" in f or "DiscBridge" in f:
        continue
    bpy.ops.import_scene.gltf(filepath=f)
for m in bpy.data.materials:
    key = m.name.split(".")[0]
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    c = COLORS.get(key, (0.7, 0.7, 0.7))
    if bsdf:
        bsdf.inputs["Base Color"].default_value = (*c, 1)
        bsdf.inputs["Roughness"].default_value = 0.8
        if "Alpha" in bsdf.inputs and key in ("GlassClear", "LightShaft"):
            bsdf.inputs["Alpha"].default_value = 0.25
scene = bpy.context.scene
engines = bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items.keys()
scene.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in engines else "BLENDER_EEVEE"
world = bpy.data.worlds.new("W")
world.use_nodes = True
world.node_tree.nodes["Background"].inputs[0].default_value = (0.92, 0.93, 0.95, 1)
world.node_tree.nodes["Background"].inputs[1].default_value = 0.8
scene.world = world
sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
sun.data.energy = 3.0
sun.rotation_euler = (math.radians(40), math.radians(10), math.radians(-30))
scene.collection.objects.link(sun)
cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
scene.collection.objects.link(cam)
scene.camera = cam
cam.data.type = "ORTHO"


def shot(path, loc, rot, ortho, clip=(0.01, 1000.0), res=(1200, 1200)):
    cam.location = loc
    cam.rotation_euler = rot
    cam.data.ortho_scale = ortho
    cam.data.clip_start, cam.data.clip_end = clip
    scene.render.resolution_x, scene.render.resolution_y = res
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    print(f"[views] {path}")


# 층별 평면 — 위 = 북(언리얼 +X = 블렌더 +X). 카메라가 아래를 보면 화면 위 = 블렌더 +Y 이므로 Z 로 −90° 돌려 +X 를 위로
levels = [("B1", P.B1_Z), ("F1", 0.0), ("M1", P.MEZZ_Z)] + [(lid, z) for lid, z, _, _ in P.LEVELS] + [("S70", P.GALLERY_FLOOR)]
for lid, z in levels:
    shot(os.path.join(OUT, f"plan_{lid}.png"), Vector((0, 0, z + 1.5)), (0, 0, math.radians(-90)), 2 * (P.BASE_R + 9.0), clip=(0.0, 6.0))   # 기단 + 정문 앞 계단까지
# 바깥 네 방향(정사영) — 북(정문) · 동 · 남(바다) · 서
for name, b in (("N", 0.0), ("E", 90.0), ("S", 180.0), ("W", 270.0)):
    a = math.radians(b)
    pos = Vector((300 * math.cos(a), -300 * math.sin(a), 47.0))
    d = (Vector((0, 0, 47.0)) - pos).normalized()
    rot = d.to_track_quat("-Z", "Y").to_euler()
    shot(os.path.join(OUT, f"elev_{name}.png"), pos, rot, 118.0, res=(900, 1200))   # 다 안 약 101 m
