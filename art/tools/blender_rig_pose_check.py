"""리깅 GLB 를 움직여 보고 그림으로 남긴다 — Q253 리깅 세 길 견줌(docs/art/creature-3d.md).

    "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" -b --factory-startup -P art/tools/blender_rig_pose_check.py -- <리깅.glb> <결과.png> [프레임들 0,15,30] [동작 이름]

- 애니메이션이 있으면 그 프레임들을, 없으면 시험 자세(다리 넷을 앞뒤로 25° · 머리 15° · 꼬리 20°)를 옆에서 찍어 가로로 잇는다.
- 맨 앞 칸은 쉰 자세(가중치 확인용 — 뼈에서 멀리 끌려간 정점이 보인다).
"""
import math
import sys

import bpy
from mathutils import Euler, Vector

argv = sys.argv[sys.argv.index("--") + 1:]
SRC, DST = argv[0], argv[1]
FRAMES = [int(f) for f in argv[2].split(",")] if len(argv) > 2 else [0, 15, 30]

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=SRC)
scene = bpy.context.scene
for o in list(scene.objects):
    if o.type == "MESH" and len(o.data.polygons) < 200:
        bpy.data.objects.remove(o, do_unlink=True)
arm = next(o for o in scene.objects if o.type == "ARMATURE")
meshes = [o for o in scene.objects if o.type == "MESH"]
bpy.context.view_layer.update()
vs = [o.matrix_world @ v.co for o in meshes for v in o.data.vertices]
mn = Vector((min(v.x for v in vs), min(v.y for v in vs), min(v.z for v in vs)))
mx = Vector((max(v.x for v in vs), max(v.y for v in vs), max(v.z for v in vs)))
c = (mn + mx) / 2
span = max(mx.y - mn.y, mx.z - mn.z) * 1.25

cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
scene.collection.objects.link(cam)
cam.data.type = "ORTHO"
cam.data.ortho_scale = span
cam.location = (c.x + 5, c.y, c.z)
cam.rotation_euler = Euler((math.radians(90), 0, math.radians(90)))
scene.camera = cam
sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
sun.data.energy = 3
sun.rotation_euler = Euler((math.radians(50), 0, math.radians(120)))
scene.collection.objects.link(sun)
scene.world = bpy.data.worlds.new("w")
scene.world.color = (0.35, 0.35, 0.37)
scene.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in {e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items} else "BLENDER_EEVEE"
scene.render.resolution_x = 480
scene.render.resolution_y = 400
scene.render.film_transparent = False

if len(argv) > 3:  # 동작이 여럿이면(걷기 · hop) 고른다
    act = next(a for a in bpy.data.actions if a.name == argv[3] or a.name.endswith(argv[3]))
    arm.animation_data.action = act
    for tr in list(arm.animation_data.nla_tracks):
        arm.animation_data.nla_tracks.remove(tr)
has_anim = bool(arm.animation_data and arm.animation_data.action)
shots = []


def shoot(tag):
    path = DST.replace(".png", f"_{tag}.png")
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    shots.append(path)


if has_anim:
    for f in FRAMES:
        scene.frame_set(f)
        shoot(f"f{f}")
else:
    shoot("rest")
    for pb in arm.pose.bones:
        n = pb.name.lower()
        pb.rotation_mode = "XYZ"
        if any(k in n for k in ("thigh", "upper", "limb_0", "limb_1")):
            front = "front" in n or n.startswith("tripo::0_") or "0_" in n
            left = n.endswith(".l") or "left" in n
            ang = 25 if (front == left) else -25
            pb.rotation_euler = Euler((math.radians(ang), 0, 0))
        elif n in ("spine.010", "spine.011") or "head_1" in n:
            pb.rotation_euler = Euler((math.radians(15), 0, 0))
        elif n in ("spine.001", "spine") or "tail_1" in n:
            pb.rotation_euler = Euler((0, 0, math.radians(20)))
    bpy.context.view_layer.update()
    shoot("pose")

# 가로로 잇기
imgs = [bpy.data.images.load(p) for p in shots]
w, h = imgs[0].size
out = bpy.data.images.new("strip", w * len(imgs), h)
px = [0.0] * (w * len(imgs) * h * 4)
for i, im in enumerate(imgs):
    src = list(im.pixels)
    for y in range(h):
        row = src[y * w * 4:(y + 1) * w * 4]
        start = (y * w * len(imgs) + i * w) * 4
        px[start:start + w * 4] = row
out.pixels = px
out.filepath_raw = DST
out.file_format = "PNG"
out.save()
print(f"[pose] 저장 {DST} ({len(shots)} 칸, 애니메이션 {'있음' if has_anim else '없음 — 시험 자세'})")
