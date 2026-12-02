"""리깅 뼈 자리 그림 — 메시를 반투명으로 두고 뼈(빨간 관) · 관절(노란 공 — 다리 관절은 크게)을 옆 · 앞에서(docs/art/rigging-guide.md 「뼈」).

    "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" -b --factory-startup -P art/tools/rig_joint_view.py -- <리깅.glb|.blend> <결과.png> [--title 이름]

결과: <결과>_side.png · <결과>_front.png 를 옆으로 이은 <결과>.png. 관절(무릎 · 팔꿈치 · 발목)이 다리 단면 가운데 · 꺾이는 자리에 있는지 눈으로 본다.
"""
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Euler, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rig_legs  # noqa: E402

argv = sys.argv[sys.argv.index("--") + 1:]
SRC, DST = argv[0], argv[1]
if SRC.endswith(".glb"):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=SRC)
else:
    bpy.ops.wm.open_mainfile(filepath=SRC)
sc = bpy.context.scene
arm = next(o for o in sc.objects if o.type == "ARMATURE")
if arm.animation_data:
    arm.animation_data.action = None
    for tr in list(arm.animation_data.nla_tracks):
        arm.animation_data.nla_tracks.remove(tr)
for b in arm.pose.bones:
    b.rotation_mode = "QUATERNION"
    b.rotation_quaternion = (1, 0, 0, 0)
    b.location = (0, 0, 0)
    b.scale = (1, 1, 1)
meshes = [o for o in sc.objects if o.type == "MESH" and len(o.data.polygons) > 200]
for o in list(sc.objects):
    if o.type == "MESH" and o not in meshes:
        bpy.data.objects.remove(o, do_unlink=True)
bpy.context.view_layer.update()
V = np.array([o.matrix_world @ v.co for o in meshes for v in o.data.vertices])
HM = float(np.ptp(V[:, 2]))
prof = rig_legs.profile(arm)
joint_bones = {n for L in prof["legs"].values() for n in L["chain"]}
W = arm.matrix_world
heads = {b.name: W @ b.head_local for b in arm.data.bones}
for o in meshes:
    o.color = (0.75, 0.75, 0.78, 1)
for b in arm.data.bones:
    if not b.use_deform:
        continue
    h = heads[b.name]
    kids = [c for c in b.children if c.use_deform]
    # 뼈 선 = 자식 관절까지(glTF 가져오기는 꼬리를 어림하므로 자식이 없는 뼈는 선을 그리지 않는다 — 다리 끝 발가락만 꼬리까지)
    ends = [] if b.name == prof["root"] else ([heads[c.name] for c in kids] if kids else ([W @ b.tail_local] if b.name in joint_bones else []))  # 뿌리(땅 가운데)는 선 없음
    for t in ends:
        if (t - h).length < 1e-4:
            continue
        bpy.ops.mesh.primitive_cylinder_add(radius=0.005 * HM, depth=(t - h).length, location=(h + t) / 2)
        cyl = bpy.context.object
        cyl.rotation_mode = "QUATERNION"
        cyl.rotation_quaternion = (t - h).to_track_quat("Z", "Y")
        cyl.color = (0.9, 0.1, 0.1, 1)
    big = b.name in joint_bones
    bpy.ops.mesh.primitive_uv_sphere_add(radius=(0.014 if big else 0.007) * HM, location=h)
    bpy.context.object.color = (1.0, 0.85, 0.1, 1) if big else (1.0, 0.6, 0.2, 1)
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
sc.collection.objects.link(cam)
cam.data.type = "ORTHO"
cam.data.ortho_scale = max(np.ptp(V[:, 1]), np.ptp(V[:, 0]), HM * 700 / 520) * 1.1  # 가로 기준 — 세로가 잘리지 않게
sc.camera = cam
sc.render.engine = "BLENDER_WORKBENCH"
sh = sc.display.shading
sh.color_type = "OBJECT"
sh.show_xray = True
sh.xray_alpha = 0.55
sc.render.resolution_x, sc.render.resolution_y = 700, 520
ctr = Vector(((V.min(0) + V.max(0)) / 2).tolist())
shots = []
for tag, loc, rot in (("side", ctr + Vector((5, 0, 0)), Euler((math.radians(90), 0, math.radians(90)))),
                      ("front", ctr + Vector((0, -5, 0)), Euler((math.radians(90), 0, 0)))):
    cam.location, cam.rotation_euler = loc, rot
    p = DST.replace(".png", f"_{tag}.png")
    sc.render.filepath = p
    bpy.ops.render.render(write_still=True)
    shots.append(p)
imgs = [bpy.data.images.load(p) for p in shots]
w, h = imgs[0].size
out = bpy.data.images.new("strip", w * 2, h)
px = [0.0] * (w * 2 * h * 4)
for i, im in enumerate(imgs):
    src = list(im.pixels)
    for y in range(h):
        px[(y * w * 2 + i * w) * 4:(y * w * 2 + i * w + w) * 4] = src[y * w * 4:(y + 1) * w * 4]
out.pixels = px
out.filepath_raw = DST
out.file_format = "PNG"
out.save()
print(f"[joints] {DST} — 뼈대 {prof['kind']} · 다리 관절 {len(joint_bones)}")
