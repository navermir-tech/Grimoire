"""젬냥 리깅 확인 — 시험 자세(또는 동작 프레임)를 여러 각도에서 찍어 접촉 시트로(찢어짐 · 가중치 확인).

    "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" -b <SK_Gemew_rig.blend> -P art/mascot/gemew_rig_check.py -- <결과.jpg> [poses|action:<이름>:<프레임,…>] [--views side,q34,front,back,top] [--zoom face|low|air]

- poses: 쉼 · 다리 앞뒤 + 고개 돌림 + 꼬리 말기 · 날개 접기 · 날개 올림 · 얼굴(턱 열기 · 눈 감기 · 귀 젖힘 · 입꼬리 올림).
- action:<이름>:<프레임들>: 그 동작의 프레임들(동작 스크립트 결과 확인).
"""
import math
import os
import sys

import bpy
from mathutils import Euler, Quaternion, Vector

argv = sys.argv[sys.argv.index("--") + 1:]
DST = argv[0]
MODE = argv[1] if len(argv) > 1 and not argv[1].startswith("--") else "poses"


def opt(name, default):
    return argv[argv.index(name) + 1] if name in argv else default


VIEWS = opt("--views", "q34,side,back").split(",")
ZOOM = opt("--zoom", "")
SIZE = int(opt("--size", "420"))
scene = bpy.context.scene
arm = next(o for o in scene.objects if o.type == "ARMATURE")
mesh = next(o for o in scene.objects if o.type == "MESH")
pb = arm.pose.bones


def local_axis(b, axis):
    m = (arm.matrix_world.to_3x3() @ b.bone.matrix_local.to_3x3()).inverted()
    return (m @ Vector(axis)).normalized()


def rot(name, pitch=0.0, yaw=0.0, roll=0.0):
    b = pb[name]
    b.rotation_mode = "QUATERNION"
    q = Quaternion()
    for axis, deg in (((1, 0, 0), pitch), ((0, 0, 1), yaw), ((0, 1, 0), roll)):
        if deg:
            q = Quaternion(local_axis(b, axis), math.radians(deg)) @ q
    b.rotation_quaternion = q @ b.rotation_quaternion


def move(name, dx=0.0, dy=0.0, dz=0.0):
    b = pb[name]
    m = (arm.matrix_world.to_3x3() @ b.bone.matrix_local.to_3x3()).inverted()
    b.location = b.location + m @ Vector((dx, dy, dz))


def reset():
    for b in pb:
        b.rotation_mode = "QUATERNION"
        b.rotation_quaternion = Quaternion()
        b.location = Vector()
        b.scale = Vector((1, 1, 1))


def wing_fold(amt):
    for s, sg in (("L", 1), ("R", -1)):
        for k in (1, 2, 3):
            rot(f"wing{k}.{s}", yaw=sg * 55 * amt, pitch=-10 * amt * (k - 1))
            rot(f"wing{k}.{s}.001", yaw=sg * 20 * amt)
            rot(f"wing{k}_fan.{s}", yaw=sg * 45 * amt)


def pose_legs():
    rot("front_thigh.L", pitch=-30); rot("front_shin.L", pitch=25)
    rot("front_thigh.R", pitch=20)
    rot("thigh.R", pitch=30); rot("shin.R", pitch=-25); rot("foot.R", pitch=30)
    rot("thigh.L", pitch=-25)
    for nm in ("spine.009", "spine.010", "spine.011"):
        rot(nm, yaw=12)
    for i, nm in enumerate(("spine.003", "spine.002", "spine.001", "spine", "tail_tip", "tail_tip.001", "tail_tip.002")):
        rot(nm, yaw=12, pitch=-6)


def pose_wing_up():
    for s, sg in (("L", 1), ("R", -1)):
        for k in (1, 2, 3):
            rot(f"wing{k}.{s}", roll=-sg * 35)
            rot(f"wing{k}.{s}.001", roll=-sg * 15)


def pose_face():
    rot("jaw", pitch=22)
    for s, sg in (("L", 1), ("R", -1)):
        move(f"lid.T.{s}", dz=-0.012)
        move(f"lid.B.{s}", dz=0.006)
        rot(f"ear.{s}", roll=sg * 35, pitch=25)
        rot(f"ear.{s}.001", roll=sg * 10)
        move(f"lips.{s}", dz=0.004, dy=0.003)
        rot(f"whisker.{s}", roll=sg * 15)
    rot("spine.011", pitch=-8)


POSES = [("쉼", lambda: None), ("다리 · 고개 · 꼬리", pose_legs), ("날개 접기", lambda: wing_fold(1.0)),
         ("날개 올림", pose_wing_up), ("얼굴", pose_face)]

# 카메라 · 빛
scene.render.engine = "BLENDER_EEVEE"
scene.view_settings.view_transform = "Standard"
scene.render.resolution_x = scene.render.resolution_y = SIZE
world = scene.world or bpy.data.worlds.new("W")
scene.world = world
world.use_nodes = True
world.node_tree.nodes["Background"].inputs[0].default_value = (0.42, 0.44, 0.47, 1)
world.node_tree.nodes["Background"].inputs[1].default_value = 0.8
sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
sun.data.energy = 3.5
sun.rotation_euler = Euler((math.radians(50), 0, math.radians(-30)))
scene.collection.objects.link(sun)
cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
cam.data.type = "ORTHO"
scene.collection.objects.link(cam)
scene.camera = cam
C = Vector((0, -0.05, 0.38))
SC = 1.15
if ZOOM == "face":
    C, SC = Vector((0, -0.42, 0.56)), 0.30
elif ZOOM == "low":  # 누운 자세
    C, SC = Vector((0, -0.08, 0.2)), 0.95
elif ZOOM == "air":  # 떠 있기 · 날기
    C, SC = Vector((0, -0.02, 0.78)), 1.3
VIEWDIR = {"side": (90, 0), "q34": (-50, 10), "front": (0, 0), "back": (180, 0), "top": (0, 80), "q34b": (140, 15)}


def place(view):
    az, el = VIEWDIR[view]
    a, e = math.radians(az), math.radians(el)
    d = Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)))
    cam.location = C + d * 4
    cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
    cam.data.ortho_scale = SC


shots = []
tmp = os.path.splitext(DST)[0] + "_tmp"
os.makedirs(tmp, exist_ok=True)
if MODE.startswith("action:"):  # action:<이름>:<프레임,…>[;<이름>:<프레임,…>]
    arm.animation_data_create()
    for tr in list(arm.animation_data.nla_tracks):
        arm.animation_data.nla_tracks.remove(tr)
    items = []
    for part in MODE[len("action:"):].split(";"):
        an, fr = part.split(":")
        act = bpy.data.actions.get(an) or bpy.data.actions[f"Gemew_{an}"]
        items += [(f"{an.replace('Gemew_', '')} {f}", (act, int(f))) for f in fr.split(",")]
else:
    items = POSES
for label, what in items:
    if MODE.startswith("action:"):
        arm.animation_data.action = what[0]
        scene.frame_set(what[1])
    else:
        reset()
        what()
    bpy.context.view_layer.update()
    for v in VIEWS:
        place(v)
        path = os.path.join(tmp, f"{len(shots):02d}.png")
        scene.render.filepath = path
        bpy.ops.render.render(write_still=True)
        shots.append((label, v, path))
# 접촉 시트(행 = 자세, 열 = 각도) — 블렌더 파이썬에 PIL 이 없어 목록만 쓰고 art/mascot/contact_sheet.py 가 잇는다
import json
with open(os.path.join(tmp, "shots.json"), "w", encoding="utf-8") as f:
    json.dump({"dst": DST, "cols": len(VIEWS), "size": SIZE, "shots": shots}, f, ensure_ascii=False)
print("[check] 낱장", len(shots), "→", tmp)
