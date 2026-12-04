"""두 발 사람 꼴 공용 동작 — 가만히 · 종종걸음 · 달아나기 · 죽기(맨드레이크 — docs/art/rigging-guide.md 「맨드레이크」 #mandrake).

    "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" -b --factory-startup -P art/tools/blender_biped_actions.py -- <리깅.glb> <결과.glb>
        [--actions idle,walk,run,death] [--walk-speed 160] [--run-speed <cm/s>] [--run-stance 0.9] [--run-beta 0.17] [--fps 24]

뼈대는 art/tools/blender_rig_biped.py(프로필 "biped" — art/tools/rig_legs.py). 기준은 네발 · 두 발 새 공용 동작과 같다: 뼈는 돌리기만(뿌리만 자리 이동),
다리는 늘이지 않는 IK 로 발 고정(무릎 꼭지 앞 · 발목 꼭지 뒤), 디딘 발은 땅 속도로 곧게 뒤로(제자리 이동).
- idle: 숨쉬기 · 몸 좌우 흔들 · 고개 돌려 살핌 · 팔 조금 흔들 · 잎 살랑. 묻혀 있을 때(게임 Buried)도 이 동작이라 땅 위로 나온 잎이 살랑인다.
- walk(종종걸음 — 게임 걷기 칸): 두 발 번갈아(rig_legs "run2" — 디딤 비율 0.25 ~ 0.4), 팔은 반대쪽 다리와 함께 앞뒤로, 몸이 좌우로 뒤뚱.
  다리가 짧은 몸(맨드레이크 엉덩이 높이 0.1 m)은 종 걷기 속도가 이미 달리기 영역(Fr > 0.5)이라 걷는 걸음이 아니라 종종 뛴다.
- run(달아나기 — 게임 달리기 칸): 한 발씩 길게 뛰는 걸음(디딤 비율 --run-beta 0.17 = 여섯 프레임 가운데 한 프레임만 땅), 몸 앞으로 숙임 · 두 팔 번쩍 들고 허우적 · 잎이 뒤로 쏠림.
  땅 속도 = 디딤 거리(엉덩이 높이 × --run-stance) ÷ (디딤 비율 × 주기) — 24 fps 여섯 프레임(0.25 s)으로 굽고 게임이 재생 배율로 종 달리기 속도에 맞춘다
  (작은 몸의 자연 주기 0.1 s 는 24 fps 에 담기지 않는다 — 로그 「자연 주기」 줄).
- death(한 번): 휘청(앞으로 숙임 · 팔 듦) → 뒤로 벌렁 넘어감(뿌리 뼈 = 발 사이 땅 점을 축으로) → 팔 · 잎이 땅에 늘어짐. 프레임마다 몸(잎 빼고) 가장 낮은 정점을 땅에 맞춘다.
"""
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rig_legs  # noqa: E402

argv = sys.argv[sys.argv.index("--") + 1:]
SRC, DST = argv[0], argv[1]


def opt(name, default):
    return argv[argv.index(name) + 1] if name in argv else default


ACTIONS = opt("--actions", "idle,walk,run,death").split(",")
FPS = int(opt("--fps", "24"))
RUN_STANCE = float(opt("--run-stance", "0.9"))  # 달아나기 디딤 거리(엉덩이 높이 배수)
RUN_BETA = float(opt("--run-beta", "0.17"))     # 달아나기 디딤 비율(주기에서 한 발이 땅에 있는 몫)
RUN_FRAMES = int(opt("--run-frames", "6"))
ARM_LIFT = float(opt("--run-arm-lift", "55"))   # 달아날 때 팔을 옆 · 위로 드는 각(도)
DEATH_FRAMES = int(opt("--death-frames", "30"))
LEAF_FLOOR = float(opt("--leaf-floor", "0.005"))     # 죽어 누운 뒤 잎 가장 낮은 점을 땅 위 이 높이(키 배수)까지 들어 눕힘
DEATH_DROOP = float(opt("--death-droop", "0"))   # 죽어 누운 뒤 잎 끝 마디가 땅 쪽으로 처지는 각(도)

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
if prof["kind"] != "biped":
    raise SystemExit(f"두 발 사람 꼴 뼈대가 아님({prof['kind']}) — art/tools/blender_rig_biped.py 로 만든 뼈대를 쓴다")
LG = rig_legs.Legs(arm, prof)
pb = arm.pose.bones
ROOT = pb[prof["root"]]
ALL = [b.name for b in pb]
REST = rig_legs.mesh_points(mesh)
H = float(np.ptp(REST[:, 2]))
GROUND = float(REST[:, 2].min())
HIP = float(np.mean([L["hip0"].z for L in LG.legs.values()]) - GROUND)
FOOTV, FOOT_LOW0 = rig_legs.foot_vertices(mesh, LG)
BODYV = rig_legs.body_vertices(mesh, ("leaf",))  # 땅 맞춤에 쓰는 정점 — 잎은 뺀다(얇은 잎이 땅에 조금 묻히는 것은 두고 몸이 뜨지 않게)
X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))
SIDES = (("L", 1), ("R", -1))
ARMS, LEAVES = prof["arms"], prof["leaves"]
# 잎 뼈의 「끝」: 사슬 다음 마디 머리, 끝 마디는 그 뼈 무게가 가장 큰 정점 가운데 뼈 머리에서 가장 먼 5 % 의 가운데(쉰 자세) — 뼈 로컬 자리로 둔다.
# glTF 가져오기가 어림해 붙인 뼈 꼬리는 잎 끝과 상관없어, 꼬리로 재면 땅 밑으로 늘어진 잎을 못 잡았다(12-04 맨드레이크 죽기 — 잎 62 mm 묻힘)
_gi = {g.index: g.name for g in mesh.vertex_groups}
_top = {}
for _v in mesh.data.vertices:
    _e = max(_v.groups, key=lambda e: e.weight, default=None)
    if _e is not None:
        _top.setdefault(_gi.get(_e.group), []).append(_v.index)
LEAF_END = {}
for _ch in prof["leaves"]:
    for _j, _n in enumerate(_ch):
        _h = arm.matrix_world @ arm.data.bones[_n].head_local
        if _j + 1 < len(_ch):
            _tip = arm.matrix_world @ arm.data.bones[_ch[_j + 1]].head_local
        else:
            _P = REST[_top.get(_n, [])]
            if len(_P) >= 5:
                _d = np.linalg.norm(_P - np.array(_h), axis=1)
                _tip = Vector(_P[_d >= np.percentile(_d, 95)].mean(0).tolist())
            else:
                _tip = arm.matrix_world @ arm.data.bones[_n].tail_local
        LEAF_END[_n] = (arm.matrix_world @ arm.data.bones[_n].matrix_local).inverted() @ _tip


LEAFV = [np.array(sorted(i for n in ch for i in _top.get(n, [])), np.int64) for ch in prof["leaves"]]  # 사슬마다 잎 정점


def leaf_end(n):
    return arm.matrix_world @ pb[n].matrix @ LEAF_END[n]


print(f"[biped_actions] 키 {H:.2f} m · 엉덩이 {HIP:.3f} m · 팔 {list(ARMS)} · 잎 사슬 {len(LEAVES)}")
# 걸음(이 스크립트 안에서만 — rig_legs.GAITS 파일은 그대로): 달아나기 = 한 발씩 길게 뛰기
rig_legs.GAITS["flee2"] = dict(beta=RUN_BETA, beta_min=RUN_BETA, phase={"BL": 0.0, "BR": 0.5}, stride=RUN_STANCE, lift=0.30, v=200.0, drop=0.03)


def root_up(dz):
    R0 = (arm.matrix_world @ arm.data.bones[prof["root"]].matrix_local).to_3x3().normalized()
    ROOT.location = ROOT.location + R0.inverted() @ Vector((0, 0, dz))


def spine(axis, deg, names=None):
    names = names or prof["spine"]
    for n in names:
        LG.turn(n, axis, deg / len(names))


def head(pitch=0.0, yaw=0.0, roll=0.0):
    for n in prof["head"]:
        for axis, deg in ((X, pitch), (Z, yaw), (Y, roll)):
            if deg:
                LG.turn(n, axis, deg / len(prof["head"]))


def arms(swing=None, lift=0.0, bend=0.0, hand=0.0):
    """팔: swing = {L: 도, R: 도}(+ = 뒤로 — 옆축 둘레), lift = 옆 · 위로 듦(앞뒤 축 둘레), bend = 팔꿈치 굽힘(앞으로), hand = 손 늘어뜨림."""
    for s, sg in SIDES:
        if s not in ARMS:
            continue
        up, fore, hd = ARMS[s]
        lf = lift[s] if isinstance(lift, dict) else lift
        if lf:
            LG.turn(up, Y, -sg * lf)
        sw = (swing or {}).get(s, 0.0)
        if sw:
            LG.turn(up, X, sw)
        bd = bend[s] if isinstance(bend, dict) else bend
        if bd:
            LG.turn(fore, X, -bd)
        if hand:
            LG.turn(hd, X, -hand)


def leaves(back=0.0, flutter=0.0, t=0.0, droop=0.0):
    """잎 다발: back = 통째로 뒤로 쏠림(도), flutter = 사슬마다 다른 위상으로 살랑(도), droop = 끝 마디가 아래로 처짐(도)."""
    for i, ch in enumerate(LEAVES):
        ph = 2 * math.pi * (t + 0.37 * i)
        for j, n in enumerate(ch):
            k = 1.0 if j == 0 else 1.5
            if back:
                LG.turn(n, X, -back * (0.6 if j == 0 else 0.4))
            if flutter:
                LG.turn(n, X, flutter * k * math.sin(ph - 0.6 * j))
                LG.turn(n, Y, 0.6 * flutter * k * math.cos(ph - 0.6 * j))
            if droop and j > 0:
                LG.update()
                d = leaf_end(n) - LG.world_head(n)
                ax = d.cross(Z)
                if ax.length > 1e-6:
                    LG.turn(n, ax, -droop)  # 끝이 아래로


def leaves_to_ground(margin):
    """땅 밑으로 내려간 잎을 땅 위로 눕힌다 — 사슬마다 그 잎 정점(그 사슬 뼈 무게가 가장 큰 정점)의 가장 낮은 점이 땅 + margin 아래면
    사슬 밑동을 수평 축 둘레로 그만큼 들어 올린다(몇 번 되풀이). 뼈 끝만 올리면 넓은 잎몸이 뼈보다 6 cm 아래에 남았다(12-04)."""
    floor = GROUND + margin
    for ci, ch in enumerate(LEAVES):
        idx = LEAFV[ci]
        if not len(idx):
            continue
        for _ in range(5):
            LG.update()
            P = rig_legs.mesh_points(mesh, idx)
            k = int(np.argmin(P[:, 2]))
            if P[k, 2] >= floor - 1e-4:
                break
            d = Vector(P[k].tolist()) - LG.world_head(ch[0])
            r = math.hypot(d.x, d.y)
            ax = d.cross(Z)
            if r < 1e-4 or ax.length < 1e-6:
                break
            LG.turn(ch[0], ax, min(60.0, math.degrees(math.atan2(floor - P[k, 2], r)) * 1.05))


def legs_planted():
    for leg, L in LG.legs.items():
        LG.plant(leg, L["toe0"])


def idle(t):
    s = math.sin(2 * math.pi * t)
    c = math.sin(4 * math.pi * t)
    spine(Y, 1.5 * s)                      # 좌우로 조금 기울었다 돌아옴
    spine(X, 0.8 * c)
    head(yaw=10.0 * math.sin(2 * math.pi * t) * math.sin(math.pi * t), pitch=1.5 * c)
    arms(swing={"L": 4.0 * s, "R": -4.0 * s}, lift=2.0 * c)
    leaves(flutter=3.0, t=t)
    root_up(0.006 * H * (0.5 + 0.5 * c) - 0.004 * H)
    legs_planted()


PLAN = {}


def step_legs(g, t):
    for leg, (target, fp, tp, sw, z) in rig_legs.gait_targets(LG, g, t, HIP, H).items():
        if sw:
            rig_legs.plant_clear(LG, leg, target, fp, tp, z, mesh, FOOTV[leg], FOOT_LOW0[leg])
        else:
            LG.plant(leg, target, foot_pitch=fp, toe_pitch=tp)


def walk(t):
    g = PLAN["walk"]
    b = g["beta"]
    # 두 발 걸음: 디딤 가운데(t = β/2 · 0.5 + β/2)에서 몸이 가장 낮고 뜬 가운데에서 가장 높다
    bob = 0.5 - 0.5 * math.cos(4 * math.pi * (t - b / 2))
    root_up((0.05 * bob - g["drop"]) * HIP)
    sway = math.sin(2 * math.pi * (t - b / 2))   # + = 왼발 디딤 쪽으로 기움
    spine(Y, -4.0 * sway)
    spine(X, 5.0)                                  # 앞으로 조금 숙임
    head(pitch=-3.0, roll=2.0 * sway)
    a = 22.0 * math.cos(2 * math.pi * (t - b / 2))
    arms(swing={"L": a, "R": -a}, bend=12.0)       # 왼발이 뒤로 갈 때 왼팔은 앞으로
    leaves(back=5.0, flutter=4.0, t=2 * t)
    step_legs(g, t)


def run(t):
    g = PLAN["run"]
    b = g["beta"]
    bob = 0.5 - 0.5 * math.cos(4 * math.pi * (t - b / 2))
    root_up((0.16 * bob - g["drop"]) * HIP)
    sway = math.sin(2 * math.pi * (t - b / 2))
    spine(X, 14.0 + 3.0 * bob)                     # 앞으로 숙이고 달아남
    spine(Y, -5.0 * sway)
    head(pitch=-10.0, roll=3.0 * sway)             # 고개는 들어 앞을 봄
    w = 18.0 * math.sin(4 * math.pi * t)
    arms(lift={"L": ARM_LIFT + w, "R": ARM_LIFT - w}, swing={"L": -15.0 + 10.0 * sway, "R": -15.0 - 10.0 * sway}, bend=25.0, hand=10.0)
    leaves(back=16.0, flutter=6.0, t=2 * t)
    step_legs(g, t)


def death(t):
    """휘청(0 ~ 0.25) → 뒤로 넘어감(0.2 ~ 0.62, 점점 빠르게) → 땅에 닿아 한 번 들썩 · 팔 · 잎 늘어짐(~ 0.8) → 가만히."""
    st = math.sin(math.pi * min(1.0, t / 0.25))                         # 휘청
    f = min(1.0, max(0.0, (t - 0.2) / 0.42))
    fall = f * f                                                         # 느리게 시작해 점점 빨리 넘어가 닿음
    bounce = math.sin(math.pi * min(1.0, max(0.0, (t - 0.62) / 0.16))) if t > 0.62 else 0.0
    settle = rig_legs.smoothstep((t - 0.62) / 0.25)
    # 몸 기준 자세를 먼저(팔 · 고개 · 다리 · 잎 쏠림) — 뿌리를 눕힌 뒤에 돌리면 축이 월드라 뜻이 달라진다
    spine(X, 7.0 * st * (1 - fall))
    head(pitch=8.0 * st * (1 - fall) - 12.0 * settle)                    # 넘어간 뒤 고개가 뒤로 젖혀짐
    arms(lift=30.0 * st * (1 - settle) + 35.0 * fall * (1 - settle) + 12.0 * settle,
         swing={"L": -20.0 * fall * (1 - settle) + 16.0 * settle, "R": -20.0 * fall * (1 - settle) + 12.0 * settle}, bend=18.0 * settle, hand=12.0 * settle)
    leaves(flutter=5.0 * (1 - settle), t=3 * t, back=-10.0 * fall * (1 - settle))
    for leg in LG.legs:
        LG.flex(leg, "mid", 14.0 * st * (1 - fall) + 10.0 * settle)
        LG.flex(leg, "up", 10.0 * settle * (1.0 if leg.endswith("L") else 0.4))
        LG.flex(leg, "ank", -12.0 * settle)
    LG.turn(prof["root"], X, -(88.0 * fall - 5.0 * bounce))             # 뒤로(머리가 +Y 쪽으로) 넘어감 — 축 = 뿌리 뼈(발 사이 땅 점)
    LG.update()
    root_up(GROUND - float(rig_legs.mesh_points(mesh, BODYV)[:, 2].min()))  # 몸(잎 빼고) 가장 낮은 정점을 땅에
    leaves(droop=DEATH_DROOP * settle)                                   # 누운 뒤 잎 끝이 땅 쪽으로 처짐(월드 아래)
    leaves_to_ground(LEAF_FLOOR * H)                                     # 머리 뒤에 깔린 잎은 땅 위로 눕힌다(땅 밑으로 뚫지 않게)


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
    print(f"[biped_actions] {name}: {frames} 프레임 = {frames / FPS:.2f} s")
    return act


def report(name, g):
    lam, fr = rig_legs.natural_stride(g["v"], HIP)
    print(f"[biped_actions] {name}: 땅 속도 {g['v'] * 100:.0f} cm/s(바란 {g['v_ask'] * 100:.0f}) · 디딤 {g['stance'] * 100:.1f} cm(닿는 폭 {g['width'] * 100:.1f}) · 디딤 비율 {g['beta']:.2f} · "
          f"주기 {g['frames'] / FPS:.2f} s · 한 주기 {g['v'] * g['frames'] / FPS * 100:.0f} cm — 이 속도의 자연 보폭 {lam * 100:.0f} cm · 자연 주기 {lam / g['v']:.2f} s(Fr {fr:.1f})")


made = []
for a in ACTIONS:
    if a == "idle":
        made.append(make("idle", 48, idle))
    elif a == "walk":
        g = rig_legs.plan_gait(LG, "run2", float(opt("--walk-speed", "160")) / 100.0, FPS, HIP)
        PLAN["walk"] = g
        made.append(make("walk", g["frames"], walk))
        report("walk", g)
    elif a == "run":
        v = float(opt("--run-speed", "0")) / 100.0 or RUN_STANCE * HIP / (RUN_BETA * RUN_FRAMES / FPS)
        g = rig_legs.plan_gait(LG, "flee2", v, FPS, HIP, frames=RUN_FRAMES)
        PLAN["run"] = g
        made.append(make("run", g["frames"], run))
        report("run", g)
    elif a == "death":
        made.append(make("death", DEATH_FRAMES, death, loop=False))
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
print(f"[biped_actions] 저장 {DST} — 동작 {[a.name for a in made]}")
