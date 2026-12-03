"""젬냥 늘음 지도 렌더 — 한 동작 · 프레임에서 정점마다 붙은 모서리의 가장 큰 늘음 비를 색으로(1 회색 → 2 노랑 → 3 이상 빨강), 워크벤치.

    "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" -b <SK_Gemew.blend> -P art/mascot/gemew_stretch_heat.py -- <out.png>
        <동작> <프레임> [--views side,under,front,back] [--size 0.9] [--at 0,-0.05,0.2] [--res 500]

막(날개 · 귀 막 · 꼬리 지느러미)은 숨긴다. 보기마다 <out 앞머리>_<보기>.png(블렌더 파이썬엔 PIL 이 없어 붙이기는 밖에서).
"""
import os
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector

argv = sys.argv[sys.argv.index("--") + 1:]
OUT, ACT, FR = argv[0], argv[1], int(argv[2])


def opt(n, d):
    return argv[argv.index(n) + 1] if n in argv else d


VIEWS = opt("--views", "side,under,front,back").split(",")
SIZE = float(opt("--size", "0.9"))
AT = Vector(tuple(float(x) for x in opt("--at", "0,-0.05,0.2").split(",")))
RES = int(opt("--res", "500"))
DIRS = {"side": (-1, 0, 0), "rside": (1, 0, 0), "front": (0, -1, 0), "back": (0, 1, 0), "under": (0, 0, -1), "top": (0, 0, 1)}
sc = bpy.context.scene
arm = next(o for o in sc.objects if o.type == "ARMATURE")
mesh = next(o for o in sc.objects if o.type == "MESH")
me = mesh.data
n = len(me.vertices)
rest = np.empty(n * 3, np.float32)
me.vertices.foreach_get("co", rest)
rest = rest.reshape(-1, 3)
ed = np.empty(len(me.edges) * 2, np.int64)
me.edges.foreach_get("vertices", ed)
ed = ed.reshape(-1, 2)
L0 = np.linalg.norm(rest[ed[:, 0]] - rest[ed[:, 1]], axis=1)
act = bpy.data.actions["Gemew_" + ACT if not ACT.startswith("Gemew_") else ACT]
arm.animation_data_create()
for tr in arm.animation_data.nla_tracks:
    tr.mute = True
arm.animation_data.action = act
if act.slots:
    arm.animation_data.action_slot = act.slots[0]
sc.frame_set(FR)
ev = mesh.evaluated_get(bpy.context.evaluated_depsgraph_get())
m = ev.to_mesh()
co = np.empty(n * 3, np.float32)
m.vertices.foreach_get("co", co)
ev.to_mesh_clear()
co = co.reshape(-1, 3)
r = np.where(L0 > 1e-5, np.linalg.norm(co[ed[:, 0]] - co[ed[:, 1]], axis=1) / np.maximum(L0, 1e-9), 1.0)
vr = np.ones(n)
np.maximum.at(vr, ed[:, 0], r)
np.maximum.at(vr, ed[:, 1], r)
t = np.clip(vr - 1.0, 0, 2) / 2  # 1 → 0, 2 → 0.5, 3 → 1
col = np.stack([0.6 + 0.4 * np.clip(t * 2, 0, 1), 0.6 + 0.3 * np.clip(1 - (t - 0.5) * 2, 0, 1) - 0.6 * np.clip(t - 0.5, 0, 0.5) * 2, 0.6 - 0.6 * np.clip(t * 2, 0, 1), np.ones(n)], 1)
col[vr < 1.5] = (0.62, 0.62, 0.62, 1)
attr = me.color_attributes.new("heat", "FLOAT_COLOR", "POINT")
attr.data.foreach_set("color", col.astype(np.float32).ravel())
# 막 숨김
import bmesh
bm = bmesh.new()
bm.from_mesh(me)
bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index != 0], context="FACES")
bm.to_mesh(me)
bm.free()
sc.render.engine = "BLENDER_WORKBENCH"
sc.display.shading.light = "STUDIO"
sc.display.shading.color_type = "VERTEX"
sc.render.resolution_x = sc.render.resolution_y = RES
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
sc.collection.objects.link(cam)
sc.camera = cam
cam.data.type = "ORTHO"
cam.data.ortho_scale = SIZE
tmp = []
for vw in VIEWS:
    d = Vector(DIRS[vw]).normalized()
    cam.location = AT + d * 5
    fwd = (AT - cam.location).normalized()
    hint = Vector((0, -1, 0)) if vw in ("under", "top") else Vector((0, 0, 1))
    right = fwd.cross(hint).normalized()
    cam.rotation_euler = Matrix((right, right.cross(fwd).normalized(), -fwd)).transposed().to_euler()
    p = os.path.splitext(OUT)[0] + f"_{vw}.png"
    sc.render.filepath = p
    bpy.ops.render.render(write_still=True)
    tmp.append(p)
print("[heat]", " ".join(tmp), "가장 큰 비", round(float(vr.max()), 2), "· 2 넘는 정점", int((vr > 2).sum()))
