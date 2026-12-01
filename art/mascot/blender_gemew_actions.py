"""젬냥 기본 동작(오픈 베타 계약 전 동행용) — 스크립트 키, 크레딧 0(docs/art/mascot-3d.md 「기본 동작」).

    "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" -b <SK_Gemew_rig.blend> -P art/mascot/blender_gemew_actions.py -- <결과 폴더> [--only Idle,Walk]

결과: <결과 폴더>/SK_Gemew.glb(메시 · 뼈대 · 동작 모두) · SK_Gemew.blend.
- 뼈 이름은 네발 공용 뼈대(blender_rigify_quadruped.py) + 날개 묶음 + 젬냥 덧뼈(blender_gemew_rig.py).
- 돌림은 공용 동작 스크립트(art/tools/blender_quadruped_actions.py)처럼 **월드 축**(옆 X · 위 Z · 앞뒤 Y) 둘레로 준다 — 뼈마다 축이 달라도 같은 뜻.
  pitch < 0 = 다리를 앞으로 · 머리를 든다, yaw > 0 = 왼쪽(+X)으로, roll < 0 = 왼쪽 날개를 위로.
- 24 fps. 되풀이(loop) 동작은 첫 · 끝 프레임이 같다. 한 번(one-shot) 동작은 끝 자세에 멈춘다.
"""
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Quaternion, Vector

argv = sys.argv[sys.argv.index("--") + 1:]
OUT = argv[0]
ONLY = argv[argv.index("--only") + 1].split(",") if "--only" in argv else None
os.makedirs(OUT, exist_ok=True)
FPS = 24

scene = bpy.context.scene
scene.render.fps, scene.render.fps_base = FPS, 1
arm = next(o for o in scene.objects if o.type == "ARMATURE")
mesh = next(o for o in scene.objects if o.type == "MESH")
pb = arm.pose.bones
TAIL = ["spine.003", "spine.002", "spine.001", "spine", "tail_tip", "tail_tip.001", "tail_tip.002"]
BACK = ["spine.005", "spine.006", "spine.007"]
NECK = ["spine.009", "spine.010"]
HEAD = "spine.011"
LEGS = {"FL": ["front_thigh.L", "front_shin.L", "front_foot.L", "front_toe.L"], "FR": ["front_thigh.R", "front_shin.R", "front_foot.R", "front_toe.R"],
        "BL": ["thigh.L", "shin.L", "foot.L", "toe.L"], "BR": ["thigh.R", "shin.R", "foot.R", "toe.R"]}
SIDES = (("L", 1), ("R", -1))
ROOT = pb["root"]


def local_axis(b, axis):
    m = (arm.matrix_world.to_3x3() @ b.bone.matrix_local.to_3x3()).inverted()
    return (m @ Vector(axis)).normalized()


AX = {}


def rot(name, pitch=0.0, yaw=0.0, roll=0.0):
    """월드 옆축(X) · 위축(Z) · 앞뒤축(Y) 둘레 각(도)을 뼈 로컬 돌림에 곱한다(먼저 준 것 위에 쌓임)."""
    b = pb[name]
    if name not in AX:
        AX[name] = [local_axis(b, a) for a in ((1, 0, 0), (0, 0, 1), (0, 1, 0))]
    q = Quaternion()
    for ax, deg in zip(AX[name], (pitch, yaw, roll)):
        if deg:
            q = Quaternion(ax, math.radians(deg)) @ q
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


def ease(x):
    x = min(1.0, max(0.0, x))
    return x * x * (3 - 2 * x)


def seg(t, a, b):
    """t 가 a → b 동안 0 → 1(부드럽게)."""
    return ease((t - a) / (b - a)) if b > a else float(t >= a)


def wave(t, k=1.0, ph=0.0):
    return math.sin(2 * math.pi * (k * t + ph))


# ── 부위 자세 ──────────────────────────────────────
def wings(fold=0.0, lift=0.0, spread=0.0, delay=None):
    """fold 1 = 등 뒤로 접음(날개 접은 자세), lift > 0 = 위로 올림(도), spread = 부챗살 더 폄.
    delay: 날개 번호별 lift 함수(날갯짓 위상 지연) — 주면 lift 대신."""
    for s, sg in SIDES:
        for k in (1, 2, 3):
            lf = delay(k) if delay else lift
            f = fold
            drop = (50, 22, 6)[k - 1]  # 접을 때 등 위로 눕히는 각(위 날개일수록 많이 — 쉰 자세에서 위로 서 있다)
            # 먼저 눕히고(앞뒤축 둘레) 그다음 뒤로 젖힌다(위축 둘레) — 거꾸로 하면 뒤로 간 날개가 제 길이 둘레로만 돈다
            rot(f"wing{k}.{s}", roll=-sg * (lf - drop * f))
            rot(f"wing{k}.{s}", yaw=sg * 46 * f, pitch=-6 * f * (k - 1))
            rot(f"wing{k}.{s}.001", roll=-sg * 0.35 * lf)
            rot(f"wing{k}.{s}.001", yaw=sg * 18 * f)
            rot(f"wing{k}.{s}.002", roll=-sg * 0.25 * lf)
            rot(f"wing{k}.{s}.002", yaw=sg * 8 * f)
            rot(f"wing{k}_fan.{s}", roll=-sg * (0.8 * lf - 0.8 * drop * f))
            rot(f"wing{k}_fan.{s}", yaw=sg * (40 * f - 10 * spread))


SWEEP_YAW = (52, 44, 36)    # 위 · 가운데 · 아래 날개를 뒤로 젖히는 각
SWEEP_ROLL = (-4, 6, 14)    # 높이를 벌려 옆에서 부채처럼(콘셉트 옆모습 — 위 날개가 가장 높고 아래가 낮다)


def wings_sweep(amt=1.0, lift=0.0, delay=None):
    """쉬는 날개(가만히 · 걷기 · 앉기 · 말하기): 접어 눕히지 않고 뒤로 젖혀 셋을 높이별로 벌린다 — 콘셉트 옆모습과 같게
    (메인 12-01 「가만히 동작에서 날개를 접어 뒤로 쓸리게」). 납작하게 접기는 wings(fold=1) — 뛰기 · 삐침 · 잠."""
    for s, sg in SIDES:
        for k in (1, 2, 3):
            lf = delay(k) if delay else lift
            rot(f"wing{k}.{s}", roll=-sg * (lf - SWEEP_ROLL[k - 1] * amt))
            rot(f"wing{k}.{s}", yaw=sg * SWEEP_YAW[k - 1] * amt)
            rot(f"wing{k}.{s}.001", roll=-sg * 0.35 * lf)
            rot(f"wing{k}.{s}.001", yaw=sg * 10 * amt)
            rot(f"wing{k}_fan.{s}", roll=-sg * (0.8 * lf - SWEEP_ROLL[k - 1] * amt))
            rot(f"wing{k}_fan.{s}", yaw=sg * (SWEEP_YAW[k - 1] - 6) * amt)


def ears(perk=0.0, back=0.0, droop=0.0, turn_l=0.0, turn_r=0.0):
    """perk 1 = 쫑긋(앞 · 안으로), back 1 = 뒤로 납작(삐침 · 겁), droop 1 = 처짐(잠)."""
    for s, sg in SIDES:
        turn = turn_l if s == "L" else turn_r
        # 처짐은 귀 밑동보다 귀 끝 마디에 더 — 밑동을 크게 돌리면 귀 뒤 머리 털이 3 cm 늘어났다(gemew_rig_stretch.py)
        rot(f"ear.{s}", pitch=-12 * perk + 35 * back + 6 * droop, roll=sg * (-8 * perk + 30 * back + 16 * droop), yaw=sg * turn)
        rot(f"ear.{s}.001", pitch=8 * back + 12 * droop, roll=sg * (8 * back + 16 * droop))
        rot(f"ear.{s}.002", roll=sg * 6 * droop)
        rot(f"ear_membrane.{s}", yaw=sg * (12 * back + 10 * droop - 8 * perk))


def eyes(close=0.0, l=None, r=None):
    for s, _ in SIDES:
        c = close if (l is None) else (l if s == "L" else r)
        # 위 · 아래 눈꺼풀이 눈 가운데에서 만난다(눈 둘레를 위아래로 모아 선으로 — 눈꺼풀 형상이 따로 없는 메시)
        cc = max(c, 0.0)
        move(f"lid.T.{s}", dz=-0.019 * cc + 0.003 * min(c, 0.0) * -1)
        move(f"lid.B.{s}", dz=0.012 * cc)
        move(f"eye.{s}", dy=0.012 * cc)


def mouth(jaw=0.0, smile=0.0, rnd=0.0):
    """jaw 도 · smile 0 ~ 1(입꼬리 올림 · 볼) · rnd 0 ~ 1(둥근 입 — 입꼬리 모음)."""
    rot("jaw", pitch=jaw)
    for s, sg in SIDES:
        move(f"lips.{s}", dz=0.004 * smile - 0.001 * rnd, dy=0.002 * smile, dx=-sg * 0.004 * rnd)
        move(f"cheek.{s}", dz=0.002 * smile, dx=sg * 0.0015 * smile)
        rot(f"whisker.{s}", roll=sg * (6 * smile - 4 * rnd))


def tail(t, curl=0.0, sway=6.0, up=0.0, wrap=0.0, k=1.0):
    """curl: 끝을 위로 말기(도/마디), up: 뿌리를 들기, wrap: 옆으로 감기(도/마디), sway: 흔들기(도) · k: 빠르기.
    꼬리 뼈는 뒤(+Y)를 향해 월드 옆축 둘레 + 각이 위로 든다(머리 · 다리와 반대)."""
    for i, nm in enumerate(TAIL):
        w = sway * wave(t, k, -0.08 * i) * (0.4 + 0.15 * i)
        rot(nm, pitch=(up if i == 0 else 0) + curl * (i / len(TAIL)), yaw=w + wrap)
    for s, sg in SIDES:
        rot(f"tail_fin.{s}", yaw=sg * 6 * wave(t, k, -0.6), roll=-sg * 4 * wave(t, k, -0.7))


def whisk(t, amt=3.0):
    for s, sg in SIDES:
        rot(f"whisker.{s}", roll=sg * amt * wave(t, 1, 0.1))
        rot(f"brow_whisker.{s}", roll=sg * amt * 0.6 * wave(t, 1, 0.3))


def breathe(t, amt=1.0, k=1.0):
    s = wave(t, k)
    for nm in BACK:
        rot(nm, pitch=0.6 * amt * s)
    rot("spine.008", pitch=-0.8 * amt * s)


def look(yaw=0.0, pitch=0.0, tilt=0.0):
    rot(NECK[0], yaw=yaw * 0.3, pitch=pitch * 0.3)
    rot(NECK[1], yaw=yaw * 0.35, pitch=pitch * 0.35)
    rot(HEAD, yaw=yaw * 0.35, pitch=pitch * 0.35, roll=tilt)


UP = local_axis(ROOT, (0, 0, 1))
FWD = local_axis(ROOT, (0, -1, 0))
SIDE = local_axis(ROOT, (1, 0, 0))


def root(dz=0.0, dy=0.0, dx=0.0, yaw=0.0, roll=0.0, pitch=0.0):
    ROOT.location = ROOT.location + UP * dz + FWD * dy + SIDE * dx
    rot("root", yaw=yaw, roll=roll, pitch=pitch)


def leg_pose(name, swing, lift, amp_f=34.0, amp_b=40.0):
    """공용 동작 스크립트와 같은 뜻: swing 1 = 발이 가장 앞, -1 = 가장 뒤 · lift 0 ~ 1."""
    up, low, foot, toe = LEGS[name]
    if name.startswith("F"):
        rot(up, pitch=-amp_f * swing)
        rot(low, pitch=55.0 * lift)
        rot(foot, pitch=35.0 * lift)
    else:
        rot(up, pitch=-amp_b * swing)
        rot(low, pitch=-35.0 * lift)
        rot(foot, pitch=45.0 * lift)
    rot(toe, pitch=20.0 * lift)


# ── 접은 다리(앉기 · 눕기) ─────────────────────────────
def aim(name, direction, amt=1.0):
    """뼈를 월드 방향 direction 으로 향하게(부모 자세를 따른 지금 방향에서 amt 만큼) — 접은 다리처럼 각을 어림하기 어려운 자세용."""
    bpy.context.view_layer.update()
    b = pb[name]
    M = (arm.matrix_world.to_3x3() @ b.matrix.to_3x3())
    cur = (M @ Vector((0, 1, 0))).normalized()
    qw = cur.rotation_difference(Vector(direction).normalized())
    qw = Quaternion().slerp(qw, amt)
    Mq = M.to_quaternion()
    b.rotation_quaternion = b.rotation_quaternion @ (Mq.inverted() @ qw @ Mq)


def legs_tucked(front=1.0, hind=1.0):
    for s, sg in SIDES:
        # 앞다리(스핑크스): 위팔은 아래로 조금 뒤 · 아래팔과 앞발은 앞으로 땅에 눕힘
        aim(f"front_thigh.{s}", (sg * 0.05, 0.8, -1), front)
        aim(f"front_shin.{s}", (sg * 0.03, -1, -0.12), front)
        aim(f"front_foot.{s}", (0, -1, -0.05), front)
        aim(f"front_toe.{s}", (0, -1, 0), front)
        # 뒷다리(식빵): 허벅지 앞으로 · 정강이 뒤로 접고 · 발허리는 몸 밑 땅에서 앞으로
        aim(f"thigh.{s}", (sg * 0.15, -1, -0.45), hind)
        aim(f"shin.{s}", (sg * 0.05, 1, -0.35), hind)
        aim(f"foot.{s}", (sg * 0.05, -1, -0.08), hind)
        aim(f"toe.{s}", (0, -1, 0), hind)


def legs_sit(a=1.0):
    for s, sg in SIDES:
        rot(f"thigh.{s}", pitch=-60 * a, yaw=sg * 5 * a)
        rot(f"shin.{s}", pitch=100 * a)
        rot(f"foot.{s}", pitch=-62 * a)
        rot(f"front_thigh.{s}", pitch=(SIT_TILT + 6 + 4) * a)   # 몸 기울기를 되돌려 앞다리를 곧게 세움
        rot(f"front_shin.{s}", pitch=-6 * a)
        rot(f"front_foot.{s}", pitch=-4 * a)


# ── 땅 맞추기 ─────────────────────────────────────
def posed_points():
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    ev = mesh.evaluated_get(dg)
    m = ev.to_mesh()
    n = len(m.vertices)
    co = np.empty(n * 3, np.float32)
    m.vertices.foreach_get("co", co)
    ev.to_mesh_clear()
    return co.reshape(-1, 3)


def lowest_z():
    co = posed_points()
    return float(np.percentile(co[GROUNDV, 2], 0.05))  # 꼬리 빼고(땅에 끌리는 꼬리가 몸을 띄우지 않게)


mmat = np.zeros(len(mesh.data.vertices), np.int32)
for p in mesh.data.polygons:
    for vi in p.vertices:
        mmat[vi] = p.material_index
_rest = np.array([v.co[:] for v in mesh.data.vertices])
BODYV = np.where((mmat == 0) & (_rest[:, 1] < arm.data.bones["spine.003"].head_local.y + 0.04))[0]
TORSOV = np.intersect1d(BODYV, np.where(_rest[:, 2] > 0.12)[0])
GROUNDV = BODYV


def grounded(fn, t_probe=0.0, torso=False, center=False):
    """fn 자세의 가장 낮은 몸 정점이 땅(0)에 닿게 뿌리를 올리고 내리는 값 — 한 번 재서 모든 프레임에.
    torso: 몸통(쉰 자세 높이 12 cm 위)만 잰다 — 누운 자세는 배가 땅에 닿고 접은 다리 털은 조금 묻혀도 된다.
    center: 몸통 가운데를 쉰 자세 가운데(앞뒤 · 좌우)로 되돌리는 옮김도 — 몸을 크게 만 자세가 한쪽으로 쏠리지 않게."""
    global GROUNDV
    GROUNDV = TORSOV if torso else BODYV
    reset()
    fn(t_probe)
    co = posed_points()
    z = float(np.percentile(co[GROUNDV, 2], 0.05))
    d = _rest[TORSOV].mean(0) - co[TORSOV].mean(0) if center else np.zeros(3)
    reset()
    return (-z, float(d[0]), float(d[1])) if center else -z


# ── 동작 ────────────────────────────────────────
def base_idle(t, wf=1.0):
    wings_sweep(wf, lift=2 * wave(t, 1, 0.2))


def Idle(t):
    breathe(t, 1.0, 2)
    look(yaw=10 * math.sin(math.pi * t) * wave(t, 0.5) , pitch=-2 * wave(t, 1, 0.1))
    tw = seg(t, 0.30, 0.34) - seg(t, 0.36, 0.42)  # 왼귀 까딱
    ears(perk=0.1, turn_l=-18 * tw)
    tail(t, curl=12, sway=7, up=4)
    blink = seg(t, 0.70, 0.73) - seg(t, 0.75, 0.79)
    eyes(blink)
    whisk(t, 2)
    base_idle(t)
    root(dz=0.0015 * wave(t, 2))


def walk_core(t, amp_f=22.0, amp_b=26.0):
    # 고양이 걸음(옆 순서): 뒷왼 0 · 앞왼 0.25 · 뒷오 0.5 · 앞오 0.75. 디딤 60 % · 휘두름 40 %
    for name, ph in (("BL", 0.0), ("FL", 0.25), ("BR", 0.5), ("FR", 0.75)):
        p = (t - ph) % 1.0
        if p < 0.6:   # 디딤: 앞 → 뒤
            swing, lift = 1 - 2 * (p / 0.6), 0.0
        else:         # 휘두름: 뒤 → 앞
            q = (p - 0.6) / 0.4
            swing, lift = -math.cos(math.pi * q), math.sin(math.pi * q)
        leg_pose(name, swing, lift, amp_f, amp_b)
    for i, nm in enumerate(BACK):
        rot(nm, yaw=2.5 * wave(t, 1, 0.1 * i), roll=1.5 * wave(t, 1))
    root(dz=0.004 * wave(t, 2, 0.15) - 0.003)


def Walk(t):
    walk_core(t)
    look(yaw=-2.5 * wave(t, 1, 0.1), pitch=-3 + 1.5 * wave(t, 2, 0.2))
    ears(perk=0.2)
    tail(t, curl=22, sway=5, up=14)
    wings_sweep(1.0, lift=3 * wave(t, 2, 0.3))
    whisk(t, 1.5)


def Run(t):
    for name, phase in (("BL", 0.0), ("BR", 0.08), ("FL", 0.45), ("FR", 0.53)):
        p = (t - phase) % 1.0
        swing = math.cos(2 * math.pi * p)
        lift = math.sin(math.pi * (2 * p - 1)) if p > 0.5 else 0.0
        leg_pose(name, swing, lift)
    flex = math.cos(2 * math.pi * (t - 0.2))
    for nm in BACK + ["spine.004"]:
        rot(nm, pitch=3.0 * flex)
    look(pitch=-5.0 * flex - 4)
    ears(back=0.35)
    tail(t, curl=-6, sway=3, up=-4, k=1)
    for i, nm in enumerate(TAIL):
        rot(nm, pitch=6.0 * flex)
    wings(fold=1.0, lift=4 * flex)
    root(dz=0.035 * (0.5 + 0.5 * math.cos(2 * math.pi * (t - 0.7))) - 0.01)


SIT_DZ = None


SIT_TILT = 26.0


def sit_pose(t, a=1.0):
    rot("spine.004", pitch=-SIT_TILT * a)
    for nm in BACK:
        rot(nm, pitch=-2 * a)
    legs_sit(a)
    look(pitch=(SIT_TILT + 2) * a)


def Sit(t):
    sit_pose(t)
    breathe(t, 1.0, 2)
    look(yaw=8 * wave(t, 0.5), pitch=-1.5 * wave(t, 1))
    ears(perk=0.1)
    tail(t, curl=0, sway=3, up=-16, wrap=16)
    wings_sweep(1.0, lift=2 * wave(t, 1))
    eyes(seg(t, 0.55, 0.58) - seg(t, 0.60, 0.64))
    whisk(t, 1.5)
    root(dz=SIT_DZ or 0.0)


SLEEP_DZ = {}


def curl_pose(t):
    legs_tucked(1.0, 1.0)
    for i, nm in enumerate(["spine.004"] + BACK + ["spine.008"]):
        rot(nm, yaw=-28)
    rot("spine.008", pitch=22)
    look(yaw=-85, pitch=48, tilt=-35)
    tail(t, curl=0, sway=0, up=-14, wrap=-36)
    ears(droop=1.0)
    eyes(1.0)
    wings(fold=1.0, lift=-30)
    mouth(smile=0.3)
    rot("root", roll=-28)


def SleepCurl(t):
    curl_pose(t)
    breathe(t, 2.2, 1)
    dz, dx, dy = SLEEP_DZ.get("curl", (0.0, 0.0, 0.0))
    move("root", dx=dx, dy=dy, dz=dz)


def belly_pose(t):
    legs_tucked(1.0, 1.0)
    rot("spine.008", pitch=26)
    look(pitch=62, yaw=10, tilt=8)
    tail(t, curl=-6, sway=0, up=-22, wrap=-14)
    ears(droop=0.8)
    eyes(1.0)
    wings(fold=1.0, lift=-30)
    mouth(smile=0.35)


def SleepBelly(t):
    belly_pose(t)
    breathe(t, 2.2, 1)
    whisk(t, 0.8)
    root(dz=SLEEP_DZ.get("belly", 0.0))


def carry_head(a=1.0):
    look(pitch=-8 * a)
    mouth(jaw=4 * a)
    ears(perk=0.3 * a)


def head_down(a):
    """입이 앞발 앞 땅에 닿게: 앞다리를 굽혀 가슴을 낮추고 목을 앞 · 아래로 뻗는다(목을 숙이기만 하면 턱이 가슴에 묻힌다)."""
    rot("spine.004", pitch=10 * a)
    rot("spine.008", pitch=30 * a)
    aim("spine.009", (0, -1, -0.45), a)
    aim("spine.010", (0, -1, -0.6), a)
    aim("spine.011", (0, -1, -0.25), a)
    for s, sg in SIDES:
        rot(f"front_thigh.{s}", pitch=42 * a)
        rot(f"front_shin.{s}", pitch=-62 * a)
        rot(f"front_foot.{s}", pitch=18 * a)
        rot(f"thigh.{s}", pitch=-12 * a)
        rot(f"shin.{s}", pitch=10 * a)
    root(dz=-0.06 * a)


def FetchPick(t):
    # 0 ~ 0.35 고개 숙임 · 0.2 ~ 0.4 입 벌림 · 0.5 ~ 0.6 물기 · 0.6 ~ 1 들어 나르는 자세(끝 = FetchCarry 첫 자세)
    down = seg(t, 0.0, 0.35) * (1 - seg(t, 0.6, 0.95))
    head_down(down)
    jaw = 28 * seg(t, 0.2, 0.4) * (1 - seg(t, 0.5, 0.6)) + 4 * seg(t, 0.5, 0.6)
    mouth(jaw=jaw)
    up = seg(t, 0.6, 0.95)
    look(pitch=-8 * up)
    ears(perk=0.3 + 0.2 * down)
    tail(t, curl=12, sway=4, up=6)
    base_idle(t)


def FetchCarry(t):
    walk_core(t)
    carry_head(1.0)
    tail(t, curl=26, sway=5, up=16)
    wings_sweep(1.0, lift=3 * wave(t, 2, 0.3))


def FetchDrop(t):
    # 나르는 자세 → 고개 숙임(0 ~ 0.35) · 입 벌려 놓음(0.35 ~ 0.5) · 고개 듦(0.55 ~ 0.9) · 입 닫음 · 뿌듯(입꼬리)
    down = seg(t, 0.0, 0.35) * (1 - seg(t, 0.55, 0.9))
    head_down(down)
    look(pitch=-8 * (1 - seg(t, 0.0, 0.2)))
    jaw = 4 + 24 * seg(t, 0.35, 0.45) * (1 - seg(t, 0.6, 0.8)) - 4 * seg(t, 0.6, 0.8)
    mouth(jaw=jaw, smile=0.6 * seg(t, 0.8, 1.0))
    ears(perk=0.3 + 0.4 * seg(t, 0.8, 1.0))
    tail(t, curl=12 + 14 * seg(t, 0.7, 1.0), sway=4, up=6 + 10 * seg(t, 0.7, 1.0))
    base_idle(t)


def Alert(t):
    a = seg(t, 0.0, 0.25)
    ears(perk=1.0 * a, turn_l=-10 * a, turn_r=10 * a)
    look(yaw=28 * seg(t, 0.05, 0.35), pitch=-12 * a)
    rot("spine.008", pitch=-5 * a)
    for nm in BACK:
        rot(nm, yaw=4 * seg(t, 0.1, 0.4))
    tail(t, curl=30 * a, sway=2, up=18 * a, k=2)
    wings_sweep(1.0 - 0.8 * a, lift=10 * a)
    eyes(-0.25 * a)  # 눈 크게
    whisk(t, 1)
    breathe(t, 0.6, 2)


def talk_core(t, k=4.0):
    o = 0.5 + 0.5 * wave(t, k) * (0.6 + 0.4 * wave(t, 1.5, 0.3))
    mouth(jaw=24 * max(0.0, o) ** 1.3, smile=0.35 + 0.25 * wave(t, 1, 0.2), rnd=0.4 * max(0.0, wave(t, 2, 0.6)))
    look(tilt=5 * wave(t, 1, 0.1), pitch=-3 * wave(t, 2))
    ears(perk=0.3 + 0.2 * wave(t, 1, 0.4))


def Talk(t):
    talk_core(t)
    breathe(t, 1.0, 2)
    tail(t, curl=16, sway=6, up=8)
    base_idle(t)
    whisk(t, 2)


def MouthOpen(t):
    mouth(jaw=28)
    base_idle(0)


def MouthO(t):
    mouth(jaw=18, rnd=1.0)
    base_idle(0)


def MouthSmile(t):
    mouth(jaw=3, smile=1.0)
    eyes(0.3)
    base_idle(0)


def Sulk(t):
    a = seg(t, 0.0, 0.3)
    look(yaw=-55 * a, pitch=-14 * a, tilt=-8 * a)
    for nm in BACK:
        rot(nm, yaw=-6 * a)
    ears(back=0.9 * a)
    eyes(0.45 * a)
    mouth(jaw=0, smile=-0.6 * a)
    flick = seg(t, 0.3, 0.45) - seg(t, 0.45, 0.6)
    tail(t, curl=-10 * a, sway=0, up=-8 * a, wrap=-12 * a + 14 * flick)
    wings_sweep(1.0 - a)
    wings(fold=a)
    breathe(t, 1.0, 2)


def WingFlap(t):
    # 0.15 ~ 0.85 동안 세 번 · 날개별 위상 지연 0 · 0.06 · 0.12 s(docs 기본 동작 「날갯짓」)
    env = seg(t, 0.0, 0.15) * (1 - seg(t, 0.85, 1.0))

    def lf(k):
        tt = t - 0.06 * (k - 1) / (DUR["WingFlap"] / FPS)  # 초 → 동작 길이 비율
        return env * 38 * wave(tt * 3 / 0.7)
    wings_sweep(1.0 - env, delay=lambda k: lf(k))
    ears(perk=0.4 * env)
    tail(t, curl=20 * env, sway=4, up=10 * env, k=2)
    root(dz=0.006 * env * max(0.0, wave(t * 3 / 0.7)))
    breathe(t, 1.0, 2)


def Blink(t):
    eyes(seg(t, 0.0, 0.4) - seg(t, 0.55, 1.0))
    base_idle(0)


# 이름 → (프레임 수, 함수, 되풀이)
ACTIONS = {
    "Idle": (72, Idle, True), "Walk": (24, Walk, True), "Run": (12, Run, True),
    "Sit": (72, Sit, True), "SleepCurl": (96, SleepCurl, True), "SleepBelly": (96, SleepBelly, True),
    "FetchPick": (36, FetchPick, False), "FetchCarry": (24, FetchCarry, True), "FetchDrop": (36, FetchDrop, False),
    "Alert": (36, Alert, False), "Talk": (48, Talk, True),
    "MouthOpen": (1, MouthOpen, False), "MouthO": (1, MouthO, False), "MouthSmile": (1, MouthSmile, False),
    "Sulk": (48, Sulk, False), "WingFlap": (24, WingFlap, False), "Blink": (6, Blink, False),
}
DUR = {k: v[0] for k, v in ACTIONS.items()}

# 땅 높이(가장 낮은 몸 정점 = 0)
SIT_DZ = grounded(lambda t: sit_pose(t))
SLEEP_DZ["curl"] = grounded(curl_pose, torso=True, center=True)
SLEEP_DZ["belly"] = grounded(belly_pose, torso=True)
reset()
FetchPick(0.4)
bpy.context.view_layer.update()
print(f"[act] 물어 오기 가장 낮은 입 자리 {tuple(round(x, 3) for x in (arm.matrix_world @ pb['mouth_socket'].head))}")
reset()
print(f"[act] 땅 맞춤 앉기 {SIT_DZ:.3f} · 웅크림 {SLEEP_DZ['curl']} · 배 위 {SLEEP_DZ['belly']:.3f} m")

arm.animation_data_create()
made = []
for name, (frames, fn, loop) in ACTIONS.items():
    if ONLY and name not in ONLY:
        continue
    act = bpy.data.actions.new(f"Gemew_{name}")
    act.use_fake_user = True
    arm.animation_data.action = act
    last = max(frames, 1)
    for f in range(last + 1):
        reset()
        t = (f % frames) / frames if loop else f / last
        fn(t)
        for b in pb:
            b.keyframe_insert("rotation_quaternion", frame=f)
            b.keyframe_insert("location", frame=f)
    made.append(act)
    print(f"[act] {act.name}: {last} 프레임 = {last / FPS:.2f} s{' 되풀이' if loop else ''}")
arm.animation_data.action = None
for tr in list(arm.animation_data.nla_tracks):
    arm.animation_data.nla_tracks.remove(tr)
for act in made:
    tr = arm.animation_data.nla_tracks.new()
    tr.name = act.name
    tr.strips.new(act.name, 0, act)
reset()
scene.frame_start, scene.frame_end = 0, max(int(a.frame_range[1]) for a in made)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "SK_Gemew.blend"))
bpy.ops.object.select_all(action="SELECT")
bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, "SK_Gemew.glb"), export_format="GLB", export_animations=True,
                          export_animation_mode="ACTIONS", export_image_format="AUTO", export_all_influences=True)  # 정점마다 8 뼈(리깅 스크립트 MAX_INFL)
print(f"[act] 저장 {OUT} — 동작 {len(made)}")
