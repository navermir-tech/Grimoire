"""두 발 새 공용 동작(+ 날개 세트) — 가만히 · 걷기 · 날갯짓 · 활공 · 날개 접기(docs/art/rigging-guide.md 「두 발 새 · 페리톤」 · 「날개」).

    "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" -b --factory-startup -P art/tools/blender_bird_actions.py -- <리깅.glb> <결과.glb>
        [--actions idle,walk,flap,glide] [--walk-speed 60] [--fps 24]

뼈대는 art/tools/blender_rig_bird.py(프로필 "bird" — art/tools/rig_legs.py). 기준은 네발 공용 동작과 같다: 뼈는 돌리기만(뿌리만 자리 이동),
다리는 늘이지 않는 IK 로 발 고정(무릎 꼭지 앞 · 발목 꼭지 뒤), 디딘 발은 땅 속도로 곧게 뒤로.
- 날개 접기: 팔꿈치 · 손목이 **함께** 접힌다(새 날개는 한 연결로 접힘 — Stowers 2017). fold 0 = 편 날개(맞춘 자세), 1 = 몸 옆에 Z 로 접음.
- 걷기: 한 발씩(두 발 디딤 ↔ 한 발 디딤), 머리를 앞으로 내밀었다 멈추는 까딱(목 뼈 돌림 — 늘이지 않음), 날개 접음.
- 날갯짓: 내리칠 때 펴고 올릴 때 접어 들어 올림(손목 먼저 접힘), 다리는 몸 밑으로 접어 붙임, 몸이 박자마다 조금 오르내림.
- 활공: 날개를 펴 조금 위로(이면각), 아주 느린 흔들림.
"""
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Quaternion, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rig_legs  # noqa: E402

argv = sys.argv[sys.argv.index("--") + 1:]
SRC, DST = argv[0], argv[1]


def opt(name, default):
    return argv[argv.index(name) + 1] if name in argv else default


ACTIONS = opt("--actions", "idle,walk,flap,glide").split(",")
FPS = int(opt("--fps", "24"))
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=SRC)
scene = bpy.context.scene
scene.render.fps, scene.render.fps_base = FPS, 1
arm = next(o for o in scene.objects if o.type == "ARMATURE")
meshes = [o for o in scene.objects if o.type == "MESH" and len(o.data.polygons) > 200]
for o in list(scene.objects):
    if o.type == "MESH" and o not in meshes:
        bpy.data.objects.remove(o, do_unlink=True)
mesh = max(meshes, key=lambda o: len(o.data.vertices))
for a in list(bpy.data.actions):
    bpy.data.actions.remove(a)
arm.animation_data_create()
arm.animation_data.action = None
prof = rig_legs.profile(arm)
if prof["kind"] != "bird":
    raise SystemExit(f"두 발 새 뼈대가 아님({prof['kind']}) — art/tools/blender_rig_bird.py 로 만든 뼈대를 쓴다")
LG = rig_legs.Legs(arm, prof)
pb = arm.pose.bones
ROOT = pb[prof["root"]]
ALL = [b.name for b in pb]
REST = rig_legs.mesh_points(mesh)
H = float(np.ptp(REST[:, 2]))
HIP = float(np.mean([L["hip0"].z for L in LG.legs.values()]) - REST[:, 2].min())
FOOTV, FOOT_LOW0 = rig_legs.foot_vertices(mesh, LG)
X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))
SIDES = (("L", 1), ("R", -1))
print(f"[bird_actions] 키 {H:.2f} m · 엉덩이 {HIP:.2f} m · 날개 {list(prof['wings'])}")


def root_up(dz):
    R0 = (arm.matrix_world @ arm.data.bones[prof["root"]].matrix_local).to_3x3().normalized()
    ROOT.location = ROOT.location + R0.inverted() @ Vector((0, 0, dz))


def wings(fold=0.0, up=0.0, sweep=0.0, lag=0.0):
    """fold 0 ~ 1: 팔꿈치 · 손목 함께 접기 · up: 위팔을 위로(도, + 위) · sweep: 뒤로 젖힘(도) · lag: 손이 늦게 따라옴(도 — 올릴 때 손목이 먼저 접혀 내려가 있음)."""
    for s, sg in SIDES:
        if s not in prof["wings"]:
            continue
        up_b, fore, hand = prof["wings"][s]
        # 위팔: 뒤로(위축 Z 둘레) · 위아래(앞뒤축 Y 둘레 — 왼쪽은 - 가 위)
        LG.turn(up_b, Z, sg * (70.0 * fold + sweep))
        LG.turn(up_b, Y, -sg * (up - 15.0 * fold))
        # 팔꿈치 · 손목이 한 값으로: 아래팔은 앞으로, 손은 뒤로 접힌다(Z 접기)
        LG.turn(fore, Z, -sg * 125.0 * fold)
        LG.turn(hand, Z, sg * 115.0 * fold)
        if lag:
            LG.turn(hand, Y, sg * lag)


def legs_planted():
    for leg, L in LG.legs.items():
        LG.plant(leg, L["toe0"])


def legs_tucked(a=1.0):
    for leg in LG.legs:
        LG.flex(leg, "up", -35.0 * a)    # 허벅지 앞으로(몸 밑)
        LG.flex(leg, "mid", 40.0 * a)    # 무릎 굽힘(정강이 뒤로)
        LG.flex(leg, "ank", 90.0 * a)    # 발목 굽힘(부척골 앞 · 위로 — 몸에 붙임)
        LG.flex(leg, "toe", 40.0 * a)


def neck(pitch=0.0, yaw=0.0):
    for n in prof["head"]:
        if pitch:
            LG.turn(n, X, pitch / len(prof["head"]))
        if yaw:
            LG.turn(n, Z, yaw / len(prof["head"]))


def tail(pitch=0.0, yaw=0.0):
    for n in prof["tail"]:
        if pitch:
            LG.turn(n, X, pitch / max(1, len(prof["tail"])))
        if yaw:
            LG.turn(n, Z, yaw / max(1, len(prof["tail"])))


def idle(t):
    s = math.sin(2 * math.pi * t)
    for n in prof["spine"]:
        LG.turn(n, X, 0.8 * s / len(prof["spine"]))
    neck(pitch=-2.0 * s, yaw=25.0 * math.sin(2 * math.pi * t) * math.sin(math.pi * t))
    tail(pitch=-3.0 * max(0.0, math.sin(4 * math.pi * t)))
    wings(fold=1.0, up=1.0 * s)
    root_up(0.003 * H * s)
    legs_planted()


PLAN = {}


def walk(t):
    g = PLAN["walk2"]
    root_up(-0.012 * HIP * (1 + math.cos(4 * math.pi * t)) / 2 - (g["drop"] - 0.006) * HIP)
    # 머리 까딱: 디딤마다 앞으로 내밀었다(0 ~ 0.3) 제자리에 멈춤 — 목 뼈를 숙여 내밀기(돌림만)
    b = (2 * t) % 1.0
    push = math.sin(math.pi * min(1.0, b / 0.35)) if b < 0.35 else 0.0
    neck(pitch=8.0 * push)
    tail(yaw=4.0 * math.sin(2 * math.pi * t))
    wings(fold=1.0)
    for leg, (target, fp, tp, sw, z) in rig_legs.gait_targets(LG, g, t, HIP, H).items():
        if sw:
            rig_legs.plant_clear(LG, leg, target, fp, tp, z, mesh, FOOTV[leg], FOOT_LOW0[leg])
        else:
            LG.plant(leg, target, foot_pitch=fp, toe_pitch=tp)


def flap(t):
    beats = 2
    ph = (t * beats) % 1.0
    down = ph < 0.45  # 내리침 45 % · 올림 55 %
    a = math.cos(math.pi * ph / 0.45) if down else -math.cos(math.pi * (ph - 0.45) / 0.55)  # 1 위 → -1 아래 → 1 위
    fold = 0.0 if down else 0.35 * math.sin(math.pi * (ph - 0.45) / 0.55)  # 올릴 때 반쯤 접어 끌어올림
    wings(fold=fold, up=40.0 * a, lag=-12.0 * a)
    root_up(0.30 * H + 0.02 * H * math.sin(2 * math.pi * (t * beats - 0.15)))
    neck(pitch=-6.0)
    tail(pitch=4.0 * a)
    legs_tucked(1.0)


def glide(t):
    s = math.sin(2 * math.pi * t)
    wings(fold=0.0, up=8.0 + 2.0 * s, sweep=-4.0)
    root_up(0.30 * H + 0.01 * H * s)
    LG.turn(prof["root"], Y, 5.0 * s)
    neck(pitch=-4.0)
    legs_tucked(1.0)


def make(name, frames, fn, loop=True):
    arm.animation_data.action = None
    poses = []
    for f in range(frames + 1):
        LG.reset()
        fn((f % frames) / frames if loop else f / frames)
        LG.update()
        poses.append(({n: pb[n].rotation_quaternion.copy() for n in ALL}, ROOT.location.copy()))
    act = bpy.data.actions.new(name)
    arm.animation_data.action = act
    for f, (qs, loc) in enumerate(poses):
        for n in ALL:
            pb[n].rotation_quaternion = qs[n]
            pb[n].keyframe_insert("rotation_quaternion", frame=f)
        ROOT.location = loc
        ROOT.keyframe_insert("location", frame=f)
    act.use_fake_user = True
    arm.animation_data.action = None
    print(f"[bird_actions] {name}: {frames} 프레임 = {frames / FPS:.2f} s")
    return act


made = []
for a in ACTIONS:
    if a == "walk":
        g = rig_legs.plan_gait(LG, "walk2", float(opt("--walk-speed", str(60.0 * H))) / 100.0, FPS, HIP)
        PLAN["walk2"] = g
        made.append(make("walk", g["frames"], walk))
        print(f"[bird_actions] walk: 땅 속도 {g['v'] * 100:.0f} cm/s · 디딤 {g['stance'] * 100:.1f} cm(닿는 폭 {g['width'] * 100:.1f}) — 종 데이터 이 속도에서 1 배")
    elif a == "idle":
        made.append(make("idle", 48, idle))
    elif a == "flap":
        made.append(make("flap", 24, flap))
    elif a == "glide":
        made.append(make("glide", 48, glide))
    else:
        raise SystemExit(f"모르는 동작 {a}")
for tr in list(arm.animation_data.nla_tracks):
    arm.animation_data.nla_tracks.remove(tr)
for act in made:
    tr = arm.animation_data.nla_tracks.new()
    tr.name = act.name
    tr.strips.new(act.name, 0, act)
LG.reset()
bpy.ops.export_scene.gltf(filepath=DST, export_format="GLB", export_animations=True, export_animation_mode="ACTIONS")
print(f"[bird_actions] 저장 {DST} — 동작 {[a.name for a in made]}")
