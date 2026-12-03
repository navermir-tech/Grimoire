"""새 동작을 정한 카메라로 모든 프레임 렌더 + 어깨 · 팔꿈치 · 손목 · 날개 끝의 화면 자리(json) — 실제 영상과 나란히 놓는 판의 재료.

    "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" -b --factory-startup -P art/tools/blender_wing_compare.py -- <세트.glb> <out 폴더> \
        [--action wingflap] [--views "front:0:0,side:90:0,q34:40:10,back:180:0"] [--size 480] [--frames 0-36]

- 보기 = 이름:방위각:올려봄각(도). 방위각 0 = 새 정면, 90 = 새 왼쪽 옆(오른쪽을 봄 → 화면에서 머리가 왼쪽), 180 = 뒤. 영상 카메라에 맞춰 고른다.
- 정사영, 한 보기의 모든 프레임이 같은 틀(동작 전체가 담기는 크기). 판 짓기: wing_compare_board.py(블렌더 없이).
"""
import json
import math
import os
import sys
import bpy
import numpy as np
from mathutils import Vector

a = sys.argv[sys.argv.index("--") + 1:]
SRC, OUT = a[0], a[1]


def opt(n, d):
    return a[a.index(n) + 1] if n in a else d


ACT, SIZE = opt("--action", "wingflap"), int(opt("--size", "480"))
VIEWS = [(v.split(":")[0], float(v.split(":")[1]), float(v.split(":")[2])) for v in opt("--views", "front:0:0,side:90:0,q34:40:10,back:180:0").split(",")]
os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=SRC)
sc = bpy.context.scene
arm = next(o for o in sc.objects if o.type == "ARMATURE")
me = max((o for o in sc.objects if o.type == "MESH"), key=lambda o: len(o.data.vertices))
for o in sc.objects:
    if o.type == "MESH" and o is not me:
        o.hide_render = True  # 뼈 모양 공
bones = arm.data.bones
gi = {g.index: g.name for g in me.vertex_groups}


def wing_bone(n):
    b = bones.get(n)
    while b and b.name.split(".")[0] not in ("wing_upper", "wing_fore", "wing_hand"):
        b = b.parent
    return b.name if b else ""


def points():
    dg = bpy.context.evaluated_depsgraph_get()
    oe = me.evaluated_get(dg)
    m = oe.to_mesh()
    co = np.empty(len(m.vertices) * 3)
    m.vertices.foreach_get("co", co)
    M = np.array(oe.matrix_world)
    co = co.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
    oe.to_mesh_clear()
    return co


arm.data.pose_position = "REST"
bpy.context.view_layer.update()
R = points()
own = np.array([wing_bone(gi.get(max(v.groups, key=lambda e: e.weight).group, "")) if v.groups else "" for v in me.data.vertices])
TIP = {}
for s in ("L", "R"):
    sh = np.array(arm.matrix_world @ bones[f"wing_upper.{s}"].head_local)
    h = np.nonzero(own == f"wing_hand.{s}")[0]
    TIP[s] = int(h[np.argmax(np.linalg.norm(R[h] - sh, axis=1))])
arm.data.pose_position = "POSE"
act = next(x for x in bpy.data.actions if x.name.split("|")[-1].lower() == ACT)
arm.animation_data_create()
arm.animation_data.action = act
if act.slots:
    arm.animation_data.action_slot = act.slots[0]
f0, f1 = (int(round(x)) for x in act.frame_range)
FR = list(range(f0, f1 + 1))
if "--frames" in a:
    x, y = opt("--frames", "").split("-")
    FR = [f for f in FR if int(x) <= f - f0 <= int(y)]
lo, hi = np.full(3, 9e9), np.full(3, -9e9)
for f in FR:
    sc.frame_set(f)
    P = points()
    lo, hi = np.minimum(lo, P.min(0)), np.maximum(hi, P.max(0))
CEN = Vector((lo + hi) / 2)
CORN = [Vector((x, y, z)) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]
sc.render.engine = "BLENDER_WORKBENCH"
sh = sc.display.shading
sh.light, sh.color_type = "STUDIO", "TEXTURE"
sh.show_cavity = True
sc.world = bpy.data.worlds.new("w")
sc.world.color = (0.75, 0.8, 0.86)
sc.view_settings.view_transform = "Standard"
sc.render.resolution_x = sc.render.resolution_y = SIZE
sc.render.film_transparent = False
cam = bpy.data.objects.new("c", bpy.data.cameras.new("c"))
sc.collection.objects.link(cam)
sc.camera = cam
cam.data.type = "ORTHO"
INFO = dict(action=ACT, fps=sc.render.fps / sc.render.fps_base, first=f0, frames=[f - f0 for f in FR], size=SIZE, views={})
for name, az, el in VIEWS:
    A, E = math.radians(az), math.radians(el)
    d = Vector((math.sin(A) * math.cos(E), -math.cos(A) * math.cos(E), math.sin(E)))  # 새에서 카메라 쪽(정면 = -Y, 90 = 새 왼쪽 +X)
    cam.location = CEN + d * 20
    cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
    bpy.context.view_layer.update()
    Rt, Up = cam.matrix_world.to_3x3().col[0], cam.matrix_world.to_3x3().col[1]
    sx = [(c - CEN).dot(Rt) for c in CORN]
    sy = [(c - CEN).dot(Up) for c in CORN]
    cam.data.ortho_scale = 2.06 * max(max(map(abs, sx)), max(map(abs, sy)))
    sc_ = SIZE / cam.data.ortho_scale

    def px(p):
        v = Vector(p) - CEN
        return [round(SIZE / 2 + v.dot(Rt) * sc_, 1), round(SIZE / 2 - v.dot(Up) * sc_, 1)]
    rows = []
    for f in FR:
        sc.frame_set(f)
        bpy.context.view_layer.update()
        P = points()
        row = {}
        for s in ("L", "R"):
            row[s] = [px(arm.matrix_world @ arm.pose.bones[f"{b}.{s}"].head) for b in ("wing_upper", "wing_fore", "wing_hand")] + [px(P[TIP[s]])]
        rows.append(row)
        sc.render.filepath = os.path.join(OUT, f"{ACT}_{name}_{f - f0:03d}.png")
        bpy.ops.render.render(write_still=True)
    INFO["views"][name] = dict(az=az, el=el, joints=rows, px_per_m=sc_)
    print(f"[wing_compare] {name}: {len(FR)} 장")
json.dump(INFO, open(os.path.join(OUT, f"{ACT}.json"), "w", encoding="utf-8"), ensure_ascii=False)
