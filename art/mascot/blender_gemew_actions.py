"""젬냥 기본 동작(오픈 베타 계약 전 동행용) — 스크립트 키, 크레딧 0(docs/art/mascot-3d.md 「기본 동작」).

    "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" -b <SK_Gemew_rig.blend> -P art/mascot/blender_gemew_actions.py -- <결과 폴더> [--only Idle,Walk]

결과: <결과 폴더>/SK_Gemew.glb(메시 · 뼈대 · 동작 모두) · SK_Gemew.blend.
- 뼈 이름은 네발 공용 뼈대(blender_rigify_quadruped.py) + 날개 묶음 + 젬냥 덧뼈(blender_gemew_rig.py).
- 돌림은 공용 동작 스크립트(art/tools/blender_quadruped_actions.py)처럼 **월드 축**(옆 X · 위 Z · 앞뒤 Y) 둘레로 준다 — 뼈마다 축이 달라도 같은 뜻.
  pitch < 0 = 다리를 앞으로 · 머리를 든다, yaw > 0 = 왼쪽(+X)으로, roll < 0 = 왼쪽 날개를 위로.
- 24 fps. 되풀이(loop) 동작은 첫 · 끝 프레임이 같다. 한 번(one-shot) 동작은 끝 자세에 멈춘다.
"""
import json
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Quaternion, Vector

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools"))
import rig_legs  # noqa: E402 — 공용 다리(해부 굽힘 · 늘이기 없는 IK · 발 고정 · 걸음) art/tools/rig_legs.py
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gemew_root_motion  # noqa: E402 — 제자리 동작의 액터 움직임(루트 곡선) 표 — rig_check · 언리얼 곡선과 같은 숫자
ROOT_SPEC = {k.replace("Gemew_", ""): v for k, v in gemew_root_motion.ROOT_BY.items()}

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
TAIL = ["spine.003", "spine.002", "spine.001", "spine", "tail_tip"] + [f"tail_tip.{k:03d}" for k in range(1, 8)]  # 12 마디(리깅 TAIL_BONES)
TK = 7.0 / len(TAIL)  # 처음 7 마디로 잡은 꼬리 각을 마디 수에 맞게 나눔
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


# 누운 몸에 덮는 날개(웅크려 잠 · 식빵 잠): 서로 · 몸 · 귀를 안 뚫는 뼈 돌림을 gemew_wing_drape.py 가 찾아 둔 표. 각도로 접으면(wings fold=1)
# 말린 몸 위에서 네 장이 X 자로 엇갈려 뚫었다(메인 12-03 불합격)
DRAPE_FILE = os.environ.get("GEMEW_DRAPE", os.path.join(os.path.dirname(os.path.abspath(__file__)), "gemew_wing_drape.json"))
DRAPE = json.load(open(DRAPE_FILE, encoding="utf-8")) if os.path.exists(DRAPE_FILE) else {}


def wings_drape(act):
    """표에 이 동작의 날개가 있으면 그 자세로 놓고 True."""
    for nm, q in DRAPE.get(act, {}).items():
        pb[nm].rotation_quaternion = Quaternion(q)
    return act in DRAPE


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


def tail(t, curl=0.0, sway=6.0, up=0.0, wrap=0.0, k=1.0, bounce=0.0, kb=2.0, phb=0.0, ramp=None, lag=0.035, puff=0.0, tip=0.0, sway_lag=0.08, sway_ph=0.0):
    """고양이 꼬리(12 마디). 꼬리 뼈는 뒤(+Y)를 향해 월드 옆축 둘레 + 각이 위로 든다(머리 · 다리와 반대).
    curl: 끝을 위로 말기(꼬리 전체 합 ≈ 3 × curl 도, 끝으로 갈수록 더), up: 뿌리를 들기, wrap: 옆으로 감기(합 ≈ 7 × wrap 도),
    sway: 흔들기(도, 뿌리 → 끝으로 늦게 퍼지는 물결) · k: 빠르기,
    bounce: 몸 오르내림을 마디마다 늦게 따라 출렁(도) · kb 빠르기 · phb 위상 — 걸을 때 출렁 · 멈추면 늦게 따라옴(뒤따름),
    ramp: 0 → 1 함수(t) — curl · up · wrap 이 마디마다 lag 만큼 늦게 따라온다(한 번 동작의 뒤따름),
    puff: 꼬리 굵기 더(0.4 = 40 % — 놀람), tip: 끝 세 마디 살랑(도).
    휘는 마디는 굵기를 조금 키운다(안쪽 털이 눌려 줄어 보이지 않게 — 털찐 꼬리)."""
    n = len(TAIL)
    for i, nm in enumerate(TAIL):
        x = i * TK
        r = ramp(t - lag * x) if ramp else 1.0
        w = sway * wave(t, k, sway_ph - sway_lag * x) * (0.4 + 0.15 * x) * TK
        bo = bounce * wave(t, kb, phb - 0.06 * x) * (0.3 + 0.12 * x) * TK
        tp = tip * wave(t, 2 * k, -0.12 * x) * 2.0 * TK if i >= n - 3 else 0.0
        pitch = (up * r if i == 0 else 0.0) + curl * r * i * 6.0 / (n * (n - 1)) + bo
        rot(nm, pitch=pitch, yaw=w + wrap * r * TK + tp)
    tail_volume(puff)
    for s, sg in SIDES:
        rot(f"tail_fin.{s}", yaw=sg * 6 * wave(t, k, -0.6), roll=-sg * 4 * wave(t, k, -0.7))


def tail_volume(puff=0.0):
    """마디 굵기(뼈 X · Z 크기): 1 + puff + 휜 각에 비례(40° 에서 +12 %). 자식이 부모 크기를 물려받아 곱해지므로
    마디마다 「바라는 굵기 ÷ 부모 굵기」로 넣는다. 끝 마디는 1(지느러미가 그 자식이라 같이 부풀지 않게)."""
    n = len(TAIL)
    prev = 1.0
    for i, nm in enumerate(TAIL):
        b = pb[nm]
        bend = math.degrees(b.rotation_quaternion.angle) if i > 0 else 0.0
        # 둘째 마디(spine.002)는 휜 굵기를 더하지 않음 — 그 자식 옷 자리 뼈 outfit_tail 이 굵기를 물려받아 「뼈 크기」에 걸렸다(든 꼬리를 앞 마디에 나눠 줄 때)
        want = 1.0 if i == n - 1 else 1.0 + puff * (0.6 + 0.4 * math.sin(math.pi * i / (n - 1))) + (0.0 if i == 1 else 0.003 * min(bend, 40.0))
        f = want / prev
        b.scale = Vector((f, 1.0, f))
        prev = want


def whisk(t, amt=3.0):
    for s, sg in SIDES:
        rot(f"whisker.{s}", roll=sg * amt * wave(t, 1, 0.1))
        rot(f"brow_whisker.{s}", roll=sg * amt * 0.6 * wave(t, 1, 0.3))


def breathe(t, amt=1.0, k=1.0, lift=False):
    """숨 — 등 마디를 둥글렸다 폈다. lift: 엎드린 잠(식빵 · 웅크림)은 쉰 자세(t=0)에서 가슴을 들어 올리는 쪽으로만 쉰다
    (가운데가 0 인 사인은 반 주기 동안 가슴을 8 mm 더 눌러 앞다리 털이 땅을 팠다)."""
    s = -SLEEP_BREATH * 0.5 * (1 - math.cos(2 * math.pi * k * t)) if lift else wave(t, k)
    for nm in BACK:
        rot(nm, pitch=0.6 * amt * s)
    rot("spine.008", pitch=-0.8 * amt * s)


SLEEP_BREATH = float(os.environ.get("GEMEW_SLEEP_BREATH", "1.4"))  # 엎드린 잠 숨 깊이(사인 진폭 몫)


def look(yaw=0.0, pitch=0.0, tilt=0.0):
    rot(NECK[0], yaw=yaw * 0.3, pitch=pitch * 0.3)
    rot(NECK[1], yaw=yaw * 0.35, pitch=pitch * 0.35)
    rot(HEAD, yaw=yaw * 0.35, pitch=pitch * 0.35, roll=tilt)


def head_world(yaw, pitch, tilt, nape):
    """고개를 세상 기준 방향으로(쉰 자세에서 위축 yaw → 옆축 pitch → 앞뒤축 tilt). 몸이 크게 말리거나 숙인 자세에서 look 은
    기운 축 둘레로 돌아 머리가 옆으로 굴렀다. nape = 목 밑동 마디의 세상 숙임(+ = 아래로) — 머리를 낮추되 얼굴은 바로 둔다."""
    def w(y, p_, r_):
        return (Quaternion((0, 0, 1), math.radians(y)) @ Quaternion((1, 0, 0), math.radians(p_)) @ Quaternion((0, 1, 0), math.radians(r_)))
    bpy.context.view_layer.update()
    W = arm.matrix_world.to_quaternion()
    par = pb[NECK[0]].parent
    D = (W @ par.matrix.to_quaternion()) @ (W @ par.bone.matrix_local.to_quaternion()).inverted()
    fwd = D @ Vector((0, -1, 0))
    y0 = math.degrees(math.atan2(fwd.x, -fwd.y))  # 목 밑동이 지금 보는 쪽
    while y0 - yaw > 180.0:
        y0 -= 360.0
    while yaw - y0 > 180.0:
        y0 += 360.0
    goal = w(yaw, pitch, tilt)
    first = w(y0 + (yaw - y0) * 0.35, nape, tilt * 0.3)
    for nm, q in ((NECK[0], first), (NECK[1], first.slerp(goal, 0.5)), (HEAD, goal)):
        R = W @ pb[nm].bone.matrix_local.to_quaternion()
        pb[nm].rotation_quaternion = R.inverted() @ D.inverted() @ q @ R
        D = q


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


# ── 공용 다리(2026-12-02 리깅 기준 — docs/art/rigging-guide.md) ───────────────────
LG = rig_legs.Legs(arm)
HIPG = float(np.mean([L["hip0"].z for L in LG.legs.values() if not L["front"]]) - _rest[:, 2].min())
HG = float(np.ptp(_rest[:, 2]))
FOOTV, FOOT_LOW0 = rig_legs.foot_vertices(mesh, LG)
# 걷기 · 뛰기 주기는 그대로(24 · 12 프레임) — 보폭은 다리가 닿는 범위 안에서 정하고 땅 속도를 알린다(동행 코드 WalkAnimSpeed).
# 걷기 땅 속도는 β 0.62 때 값 그대로(0.5 · 엉덩이 높이 ÷ 0.62 / s) — β 가 0.75 로 바뀌어(리깅 품질 5 판) 디딤이 0.6 · 엉덩이 높이로 길어진다
V_WALK = 0.5 * HIPG / (0.62 * 1.0)
# 디딤 거리(0.5 · 엉덩이 높이) · 땅 속도는 예전(β 0.62, 24 프레임) 그대로 두고 디딤 비율만 0.78 로 — 주기 = 0.62 ÷ 0.78 × 24 ≈ 19 프레임.
# 디딤을 닿는 폭 끝까지 늘이면(21 프레임 · 11.8 cm) 다리 늘음이 2.70 → 3.10 으로 나빠졌다(리깅 품질 5 판)
WALK_FRAMES = max(12, int(round(0.62 / rig_legs.GAITS["walk"]["beta"] * 24)))
# Q360 1 단계(사용자 「고양이 관련 리깅 학습하고 다시해」 · 메인 승인): AS_Gemew_Walk = 한 발씩 걷기(walkslow — 같은 쪽 위상 0.25 · β 0.78,
# 자연 보폭 · 주기로 — 닿는 폭이 모자라면 속도를 줄임), 대각 짝(walk 0.38 · 0.68)은 물어 오기(FetchCarry) 같은 빠른 걸음에만.
# 빠른 걷기의 측대보(고양이 실측 0.06 ~ 0.19)는 쓰지 않는다 — 사용자 결정
RUN_FRAMES = 8
TROT_FRAMES = int(os.environ.get("GEMEW_TROT_FRAMES", "8"))
RUN_FLEX = float(os.environ.get("GEMEW_RUN_FLEX", "5.0"))
RUN_MODE = os.environ.get("GEMEW_RUN_MODE", "lumbar")
RUN_LEVEL = float(os.environ.get("GEMEW_RUN_LEVEL", "1.0"))  # 요추 굽힘을 가슴 마디에서 되돌리는 몫
RUN_COMP = float(os.environ.get("GEMEW_RUN_COMP", "0.2"))  # 척추 굽힘 합 중 뿌리를 반대로 기울이는 몫(머리 출렁임 줄이기)
RUN_DZ = float(os.environ.get("GEMEW_RUN_DZ", "0.002"))  # 갤럽 몸 오르내림 폭(m) — 예전 0.012(머리 높이 폭 20 cm → 9.6 cm: 요추 굽힘 + 가슴 되돌림 1.0 + 뿌리 반대 기울임 0.2 + 오르내림 0.002)
LG.base_follow = 0.75  # 어깨뼈가 위팔을 따라 도는 몫(공용 0.5 — 견갑 구름 10° → 12 ~ 15°, 고양이 걷기는 앞다리 보폭의 절반 넘게가 견갑 몫)
# ══ 걷기 값 한곳(메인 12-02 — 사용자 지적이 오면 걷기부터 다시 보므로 걷기 값 · 환경 변수를 여기에 모은다) ══
# 환경 변수 GEMEW_WALK_* · GEMEW_TW_* 로 바꿔 시험. 굽기 로그 첫머리에 지금 값을 모두 찍는다(「[act] 걷기 값」).
# 걸음 다시(사용자 12-02 「젬냥 걷는거 개어색함… 고양이 걷는거 자료 찾아서 그거랑 똑같이」 — 조사 기준서 cat-gait-spec): 고양이 보통 걷기
# 발 차례(왼뒤 0 · 왼앞 0.18 · 오른뒤 0.53 · 오른앞 0.68, 디딤 앞 0.75 · 뒤 0.63), 주기 ≥ 0.9 s(WALK_F), 닿는 폭이 모자라면 몸을 낮춰(WALK_DROP)
# 보폭을 넓히고 그래도 모자라면 속도를 줄인다(박자를 올리지 않는다 — 예전 13 f 는 고양이의 두 배 박자 종종걸음)
WALK_F = int(os.environ.get("GEMEW_WALK_F", "26"))
# 2 차(메인 12-02 판정 「웅크린 자세 — 앉은 채 밀고 가는 것처럼 읽힘」): 몸을 낮추지 않는다(DROP 0). 고양이는 곧은 다리로 높이 서서 걷는다 —
# 젬냥 앞다리는 쉰 자세가 이미 거의 곧아(엉덩이 ↔ 발목 0.97) 공용 한도(0.95 까지 굽힘)로는 몸을 8 % 낮춰야 디딤 16 cm 가 나왔다.
# 대신 ① 앞다리 디딤을 곧은 기둥(닿음 0.995 — WALK_REACH_F), ② 어깨뼈 미끄러짐(어깨 관절이 디딤 처음 · 끝에 앞 · 뒤로 — WALK_SLIDE),
# ③ 어깨만 조금 낮춤(엉덩이 높이의 2 % — 0.4 cm, WALK_SH_DZ)으로 폭을 보태고, 그래도 모자라면 박자는 두고 속도를 낮춘다
WALK_REACH_F = float(os.environ.get("GEMEW_WALK_REACH_F", "0.995"))
WALK_SLIDE_SPAN = float(os.environ.get("GEMEW_WALK_SLIDE_SPAN", "0.13"))  # 어깨뼈 미끄러짐으로 보태는 닿는 범위(앞뒤로 각각, 엉덩이 높이 비)
WALK_SH_DZ = float(os.environ.get("GEMEW_WALK_SH_DZ", "0.02"))
_cw = rig_legs.GAITS["catwalk"]
_cw["drop"] = float(os.environ.get("GEMEW_WALK_DROP", "0.0"))
_cw["reach_leg"] = {"F": WALK_REACH_F, "B": float(os.environ.get("GEMEW_WALK_REACH_B", "0.99"))}
_cw["span_extra"] = {"F": WALK_SLIDE_SPAN, "B": 0.0}  # 뒷다리(Z)는 덧붙임 없이 바로 잰 닿는 범위(옛 원 식은 앞쪽을 좁게 잡아 뒷발을 앞으로 못 옮겼다)
_cw["hip_dz"] = {"F": -WALK_SH_DZ}
# 발 줄(기준서 1-3 — 좌우 간격 앞 0.10 ~ 0.15 다리): 앞발 볼을 몸 가운데에서 0.07 엉덩이 높이(간격 2.3 cm = 0.10 다리)로, 뒷발은 0.14(3.6 cm · 쉰 자세 0.27)
_cw["mid_x"] = {"F": float(os.environ.get("GEMEW_WALK_MIDX_F", "0.07")), "B": float(os.environ.get("GEMEW_WALK_MIDX_B", "0.14"))}
_cw["swing_out"] = {"F": float(os.environ.get("GEMEW_WALK_OUT_F", "0.06")), "B": 0.03}
WALK_REACH = {"F": WALK_REACH_F, "B": max(0.985, _cw["reach_leg"]["B"])}
# 트롯 · 갤럽(2 단계): 공용 trot · run 꼴에 걷기와 같은 종별 닿음 · 어깨뼈 미끄러짐 · 발 줄을 얹은 젬냥 몫(공용 값은 그대로)
rig_legs.GAITS["gemtrot"] = dict(rig_legs.GAITS["trot"], drop=float(os.environ.get("GEMEW_TROT_DROP", "0.0")), reach_leg=dict(_cw["reach_leg"]),
                                 span_extra=dict(_cw["span_extra"]), hip_dz=dict(_cw["hip_dz"]), mid_x={"F": 0.08, "B": 0.14}, swing_out={"F": 0.05, "B": 0.03})
# 갤럽 발 차례(2 단계 — 고양이 실측 cat-gait/trot-gallop.md: Muybridge dcTn · 100 fps XVO9 두 영상이 거의 같음): 뒷발 둘 0 · 0.08 → 뒷발 뗌 →
# 네 발 다 뜬 펼친 공중 0.32 → 앞발 둘 0.76 · 0.86 → 앞발이 뜨기 전에 뒷발이 다시 디딤(웅크린 공중 없음). 디딤 비율 뒤 0.3 · 앞 0.2.
# 1 단계(공용 run: 앞발 0.42 · 0.52, 웅크린 공중 0.8 ~ 1.0)는 고양이와 반대였다
rig_legs.GAITS["gemrun"] = dict(rig_legs.GAITS["run"], drop=float(os.environ.get("GEMEW_RUN_DROP", "0.02")), reach_leg=dict(_cw["reach_leg"]),
                                span_extra=dict(_cw["span_extra"]), hip_dz=dict(_cw["hip_dz"]), mid_x={"F": 0.09, "B": 0.15}, swing_out={"F": 0.04, "B": 0.03},
                                phase={"BL": 0.0, "BR": 0.08, "FR": 0.76, "FL": 0.86}, beta=0.3,
                                beta_leg={"BL": 0.3, "BR": 0.3, "FR": 0.26, "FL": 0.26},  # 앞 0.26 — 8 f 에서 두 프레임(0.2 는 한 프레임으로 잘림)
                                # 휘두름 뻗기(고양이 펼친 공중 — 앞다리 앞으로 · 뒷다리 뒤로 쭉): 0.35 · 0.4 엉덩이 높이로 시험하니 다리 늘음 3.72 · 몸통 3.54 — 젬냥 짧은 다리 ·
                                # 두꺼운 털이 받지 못해 껐다가, 무게 손질 1 차 뒤 메인 12-03 「켠다」로 앞 0.1 · 0.35 · 뒤 0.3 · 0.1(뒤 0.4 는 꼬리 95° 와 함께 찢어짐 —
                                # 뒤 0.3 · 꼬리 80° 에서 찢어짐 0, 보이는 모습 검사 통과). (휘두름 처음 뒤로, 끝 앞으로) 엉덩이 높이 몫 — 앞다리는 앞으로 · 뒷다리는 뒤로 크게
                                swing_ext={"F": tuple(float(x) for x in os.environ.get("GEMEW_RUN_EXT_F", "0.1,0.35").split(",")),
                                           "B": tuple(float(x) for x in os.environ.get("GEMEW_RUN_EXT_B", "0.3,0.1").split(","))})
# 뒷발 자리(기준서 6 절 — 같은 쪽 앞발 자국에서 ≤ 0.3 다리 뒤): 뒷다리 디딤 가운데를 디딤 거리 × WALK_HIND_FWD 만큼 앞으로(뒷다리는 Z 라 닿는 폭이 남는다)
WALK_HIND_FWD = float(os.environ.get("GEMEW_WALK_HIND_FWD", "0.25"))
WALK_FRONT_FWD = float(os.environ.get("GEMEW_WALK_FRONT_FWD", "-0.1"))  # 앞다리 디딤 가운데를 뒤(−)로 — 앞발 자국이 뒷발 쪽으로
# 휘두르는 앞발목 접기 45° × 2.1 = 94°(메인 2 차 — 90° 넘게 접어 발바닥이 뒤를 봄), 뒷발은 30° × 1.2
WALK_FOLD_F = float(os.environ.get("GEMEW_WALK_FOLD", "2.1"))
WALK_FOLD_B = float(os.environ.get("GEMEW_WALK_FOLD_B", "1.2"))
WALK_LEVEL = float(os.environ.get("GEMEW_WALK_LEVEL", "0.0"))  # 가슴 숙임(도) — 2 차 0: 등은 가만히 자세 그대로(엉덩이 · 어깨 높이를 가만히와 같게)
WALK_NECK = float(os.environ.get("GEMEW_WALK_NECK", "0.0"))  # 목 눕힘(도) — 2 차 0: 머리를 억지로 눕히지 않는다(메인 — 목 가죽을 늘리지 않음)
WALK_NOSE = float(os.environ.get("GEMEW_WALK_NOSE", "0.0"))  # 코 숙임(도)
WALK_HIP_BOB = 0.0065   # 엉덩이 오르내림 반폭(m) — 0.06 다리(기준서 1-5) = 1.3 cm 폭, 꼭대기 = 뒷다리 디딤 가운데 0.35 · 0.85
WALK_SH_BOB = 0.0038    # 어깨 오르내림 반폭 — 0.034 다리 = 0.76 cm 폭, 꼭대기 = 앞다리 디딤 가운데(곧은 기둥 위로 넘어감) 0.03 · 0.53
# 어깨 꼭대기 위상(목표) — 어깨뼈 미끄러짐 · 가슴 숙임(머리 맞춤)이 늦춰 굽은 결과가 고양이 실측 0.55 안팎이 되게 앞당긴 값
WALK_SH_PH = float(os.environ.get("GEMEW_WALK_SH_PH", "0.5"))
WALK_HEAD_BOB = float(os.environ.get("GEMEW_WALK_HEAD_BOB", "0.0075"))  # 머리 오르내림 반폭 — 1.5 cm 폭, 한 주기 두 번, 어깨를 1 프레임 늦게
# 머리 가장 높음 위상(목표) — 굽은 결과 어깨 꼭대기는 f2 · f15(0.08 · 0.58 — 다리 · 어깨뼈 미끄러짐이 늦춤), 머리는 그보다 1 ~ 2 프레임 늦게 ·
# 가장 낮음은 앞발 디딤 뒤 0.15 주기 안팎(고양이 실측 0.34 · 0.81 = 디딤 뒤 0.13 ~ 0.16)
WALK_HEAD_KEEP = float(os.environ.get("GEMEW_WALK_HEAD_KEEP", "0.0"))  # 0: 머리를 가슴과 함께 끄덕임 — 1(코 방향 고정)은 머리 · 귀 밑 털이 늘었다(몸통 2.24 · 귀 1.88 → 2.06 · 1.58)
WALK_SH_KEEP = float(os.environ.get("GEMEW_WALK_SH_KEEP", "0.5"))  # 어깨뼈 되돌림 몫(0.5 — 1 은 다리 늘음 2.36, 0.5 는 2.32 · 어깨 박자 같음)
WALK_HEAD_PH = float(os.environ.get("GEMEW_WALK_HEAD_PH", "0.62"))
WALK_SLIDE = float(os.environ.get("GEMEW_WALK_SLIDE", "0.3"))  # 어깨뼈 미끄러짐: 앞발 볼 앞뒤 자리(디딤 가운데 기준) × 이 몫만큼 어깨뼈를 몸 앞뒤로 옮김
WALK_BASE_FOLLOW = float(os.environ.get("GEMEW_WALK_BASE_FOLLOW", "0.75"))  # 걷기 동안 어깨뼈가 위팔을 따라 도는 몫(공용 0.5 · 젬냥 기본 0.75)
# 꼬리 좌우(얹는 층): 마디 쌓인 각의 밑동 · 끝 폭(도)과 오른쪽 최대 위상 — 끝의 옆 자리(밑동에서 본 각)가 끝 ±24° · 0.83 이 되게 맞춘 값
TW_AMP = [float(x) for x in os.environ.get("GEMEW_TW_AMP", "8,45").split(",")]
TW_PH = [float(x) for x in os.environ.get("GEMEW_TW_PH", "0.74,0.92").split(",")]
# 꼬리 바탕 층(메인 2 차 — 「보통 걷기는 꼬리를 낮게 늘어뜨린다」는 거둠): 시트 · 가만히 자세의 든 꼬리(S 로 들려 지느러미가 위) =
# Idle 의 tail(curl 12 · up 4)과 같은 모양. 기분별 바탕(세운 꼬리 · 낮은 꼬리)은 이 층만 바꾼다
TAIL_BASE = {"idle": dict(curl=12.0, up=4.0),
             "trot": dict(curl=12.0, up=4.0 + float(os.environ.get("GEMEW_TROT_TAIL_UP", "36")), spread=int(os.environ.get("GEMEW_TAIL_UP_SPREAD", "5"))),
             "run": dict(curl=float(os.environ.get("GEMEW_RUN_TAIL_CURL", "-35")), up=4.0 + float(os.environ.get("GEMEW_RUN_TAIL_UP", "80")), spread=int(os.environ.get("GEMEW_TAIL_UP_SPREAD", "5"))),
             # 날기(기준서 4-2 ①): 보이는 꼬리 선(뿌리 → 가운데)이 등 선을 이어 뒤로 — 든 각을 앞 7 마디에 나눔(메인 「밑동은 앞 여러 마디에」),
             # 쉰 꼬리의 S 자 끝(마지막 마디가 수직 위)은 curl −30 으로 펴 끝 1/4 만 위로(+43°). 더 들면(밑동 100° · 끝 −90) 꼬리가 물음표처럼 서고
             # 꼬리 늘음 3.24 — 시험 값은 리깅 가이드 #gemew-cat 날기 꼬리
             "fly": dict(curl=float(os.environ.get("GEMEW_FLY_TAIL_CURL", "-30")), up=4.0 + float(os.environ.get("GEMEW_FLY_TAIL_UP", "55")),
                         spread=int(os.environ.get("GEMEW_FLY_TAIL_SPREAD", "7")), tip=float(os.environ.get("GEMEW_FLY_TAIL_TIP", "0"))),
             # 떠 있기(기준서 4-2 ④): 몸을 세운 채(HOVER_PITCH) 꼬리는 아래 뒤로 늘어뜨림 — 날갯짓마다 크게 앞뒤(HOVER_TP), 좌우 느린 균형(HOVER_TW)
             "hover": dict(curl=float(os.environ.get("GEMEW_HOVER_TAIL_CURL", "-20")), up=4.0 + float(os.environ.get("GEMEW_HOVER_TAIL_UP", "20")),
                           spread=int(os.environ.get("GEMEW_HOVER_TAIL_SPREAD", "6"))),
             # 웅크려 겨눔(3-2 ⑧ · 4-2 ⑤ — 뛰어오르기 준비): 꼬리를 위 · 뒤로 둥글게
             "aim": dict(curl=float(os.environ.get("GEMEW_AIM_TAIL_CURL", "20")), up=4.0 + float(os.environ.get("GEMEW_AIM_TAIL_UP", "24")), spread=5),
             # 제동(4-2 ⑥ — 메인 12-03 고침 「제동 때 꼬리는 내리되 곧게 펴지 않는다 — 중심 잡는 꼬리로 읽혀야 한다」): 밑동은 떠 있기만큼만
             # 내리고(보이는 꼬리 선 − 등 선 ≥ −25°) 끝 1/3 은 뒤 · 위로 말아 S 자(끝 1/4 − 꼬리 선 ≥ 30°). 예전 값(curl −30 · up 4)은 줄처럼 곧게 늘어져
             # 「죽은 무게」로 읽혔다
             "brake": dict(curl=float(os.environ.get("GEMEW_BRAKE_TAIL_CURL", "0")), up=4.0 + float(os.environ.get("GEMEW_BRAKE_TAIL_UP", "16")), spread=6,
                           tip=float(os.environ.get("GEMEW_BRAKE_TAIL_TIP", "40")), tip_n=5)}
WALK_FIN_FOLLOW = float(os.environ.get("GEMEW_WALK_FIN_FOLLOW", "0.25"))
# ══ 걷기 값 끝 ══
# ══ 트롯 · 갤럽 값(2 단계 — 걷기와 같은 원칙: 가만히 높이 · 곧은 앞다리 · 꼬리 바탕 + 흔들림 층) ══
TROT_V = float(os.environ.get("GEMEW_TROT_V", "1.0"))  # m/s — 고양이 걷기 → 트롯 1 m/s(Froude 0.5, Bishop 2008) · 젬냥 같은 Froude 1.05
TROT_DROP = float(os.environ.get("GEMEW_TROT_DROP", "0.0"))  # 몸 낮춤(엉덩이 높이 비) — 1 단계 0.07 은 웅크린 트롯(엉덩이 비 0.93)
TROT_BOB = float(os.environ.get("GEMEW_TROT_BOB", "0.005"))  # 몸 오르내림 반폭(m) — 두 번(대각 짝 디딤 가운데 0.225 · 0.725 에 가장 낮고 공중에 가장 높음)
TROT_HEAD_BOB = float(os.environ.get("GEMEW_TROT_HEAD_BOB", "0.004"))
TROT_FOLD = [float(x) for x in os.environ.get("GEMEW_TROT_FOLD", "1.2,1.0").split(",")]  # 휘두르는 발목 접기 앞 · 뒤 배수(45° · 30° 의)
TROT_TAIL_UP = float(os.environ.get("GEMEW_TROT_TAIL_UP", "36"))  # 꼬리 밑동을 가만히보다 더 듦(도) — 「꼬리가 속도와 함께 들림」
TROT_TW = [float(x) for x in os.environ.get("GEMEW_TROT_TW", "6,30,0.06,0.24").split(",")]  # 좌우 쌓인 각 밑동 · 끝, 오른쪽 최대 위상 밑동 · 끝
TROT_TP = [float(x) for x in os.environ.get("GEMEW_TROT_TP", "5,10,0.225").split(",")]  # 위아래 밑동 · 끝 · 가장 들림 위상(몸이 가장 낮을 때) — 두 번
RUN_V = float(os.environ.get("GEMEW_RUN_V", "3.0"))
RUN_DROP = float(os.environ.get("GEMEW_RUN_DROP", "0.02"))
RUN_TAIL_UP = float(os.environ.get("GEMEW_RUN_TAIL_UP", "80"))  # 갤럽 꼬리는 뒤 45° 이상으로 들림(VBCX — 빨라질수록 수직 쪽)
RUN_TW = [float(x) for x in os.environ.get("GEMEW_RUN_TW", "3,12,0.1,0.25").split(",")]
RUN_NOSE = float(os.environ.get("GEMEW_RUN_NOSE", "18"))  # 앞발 디딤 가운데에 몸 앞 숙임(도) — 고양이 앞발 디딤 0.72 ~ 0.95 에 몸이 앞으로 숙음. 없으면 몸을 모을 때 가슴이 들려 앞발이 2.7 cm 떠 있었다
RUN_NOSE_PH = float(os.environ.get("GEMEW_RUN_NOSE_PH", "0.97"))
RUN_FLEX_PH = float(os.environ.get("GEMEW_RUN_FLEX_PH", "0.06"))  # 척추가 가장 둥근(모음) 위상 — 고양이: 뒷발 디딤(0 · 0.08) 무렵, 가장 곧음 = +0.5(펼친 공중)
RUN_TP = [float(x) for x in os.environ.get("GEMEW_RUN_TP", "10,24,0.0").split(",")]  # 위아래 한 번 — 등이 둥글 때 밑동이 섬(고양이 XVO9: 밑동 꼭대기 0 ~ 0.14), 끝 폭 크게(끝 높이 폭 ≈ 몸 높이 0.5)
RUN_TP_LAG = float(os.environ.get("GEMEW_RUN_TP_LAG", "0.25"))  # 끝이 밑동보다 늦는 주기(고양이 XVO9 약 0.25 — 끝 꼭대기 0.40 · 바닥 0.90)
# ══ 트롯 · 갤럽 값 끝 ══
print("[act] 트롯 · 갤럽 값 " + " · ".join(f"{k}={v}" for k, v in sorted(globals().items()) if k.startswith(("TROT_", "RUN_")) and not callable(v)))
print("[act] 걷기 값 " + " · ".join(f"{k[5:] if k.startswith('WALK_') else k}={v}" for k, v in sorted(globals().items()) if k.startswith(("WALK_", "TW_")) and not callable(v) and k != "WALK_FRAMES"))
PLAN = {"walk": rig_legs.plan_gait(LG, "catwalk", float(os.environ.get("GEMEW_WALK_V", "0.28")), FPS, HIPG, frames=WALK_F, hind_fwd=WALK_HIND_FWD, front_fwd=WALK_FRONT_FWD),
        "carry": rig_legs.plan_gait(LG, "walk", V_WALK, FPS, HIPG, frames=WALK_FRAMES),
        # 트롯(메인 승인 AS_Gemew_Trot — 속도 사다리 86 ~ 140 cm/s 를 메움): 대각 짝 β 0.45, 7 f · 120 cm/s(박자 ≥ 자연 0.75)
        "trot": rig_legs.plan_gait(LG, "gemtrot", TROT_V, FPS, HIPG, frames=TROT_FRAMES, front_fwd=float(os.environ.get("GEMEW_TROT_FRONT_FWD", "-0.15"))),
        # 뛰기(Q360 1 단계): 회전 갤럽 8 f(고양이 갤럽 6 ~ 8 f) — 디딤은 닿는 폭 끝까지, 속도는 거기서 나옴
        "run": rig_legs.plan_gait(LG, "gemrun", RUN_V, FPS, HIPG, frames=RUN_FRAMES, front_fwd=float(os.environ.get("GEMEW_RUN_FRONT_FWD", "0.0")))}
# 휘두르는 발목 접기(걷기 값 한곳의 WALK_FOLD_F · _B)
PLAN["walk"]["swing_fold_leg"] = {"F": WALK_FOLD_F, "B": WALK_FOLD_B}
PLAN["trot"]["lift"] *= float(os.environ.get("GEMEW_TROT_LIFT", "1.0"))  # 트롯 발 들기 배수(다리 늘음 — 무릎 · 팔꿈치를 크게 접을수록 늘어남)
PLAN["trot"]["swing_fold_leg"] = {"F": TROT_FOLD[0], "B": TROT_FOLD[1]}  # 1 단계 0.5(가슴 털이 앞다리 무게를 받아 몸통 2.70) — 2 단계는 가만히 높이라 다시 잼
for _k, _g in PLAN.items():
    print(f"[act] 걸음 {_k}: 땅 속도 {_g['v'] * 100:.0f} cm/s · 디딤 {_g['stance'] * 100:.1f} cm(닿는 폭 {_g['width'] * 100:.1f}) · {_g['frames']} f"
          + (f" — {_g['natural_note']}" if _g.get("natural_note") else ""))
# 루트 곡선 표(gemew_root_motion)의 걷기 속도 · 주기가 걸음과 같아야 출발 끝 · 멈춤 처음이 걷기와 이어지고 디딘 발이 서 있다
print(f"[act] 루트 곡선 표 걷기 {gemew_root_motion.WALK_V * 100:.3f} cm/s · {gemew_root_motion.WALK_F} f ↔ 걸음 {PLAN['walk']['v'] * 100:.3f} cm/s · {PLAN['walk']['frames']} f"
      + (" ✅" if abs(gemew_root_motion.WALK_V - PLAN["walk"]["v"]) < 2e-4 and gemew_root_motion.WALK_F == PLAN["walk"]["frames"] else " ❌ 표를 고칠 것"))


WALK_PRE = None  # 걷기에서 몸 높이를 잡은 뒤 · 다리를 딛기 전에 부르는 것(출발 · 멈춤의 숙임)
GAIT_S = 1.0  # 걸음 세기(출발 · 멈춤 — 0 이면 쉰 자리에 디딤, 1 이면 걸음 그대로)
WALK_AMP = 1.0  # 걷기 몸 흔들림 세기(출발 · 멈춤)


ANCHOR = None  # 출발 · 멈춤: 디딘 발을 세상에 붙임(anchored_targets) — dict(act, tw0, tw1, pre, settle)
# 이만큼(걷기 디딤 길이 몫) 넘게 옮기는 걸음은 걷기만큼 든다 — 출발 첫 걸음(보폭 0.65)을 보폭만큼 낮게 들면 발이 1.4 cm 로 끌리듯 떴다.
# 그보다 작은 걸음(멈춤에서 발 모으기)만 옮기는 길이에 비례해 낮게
ANCHOR_FULL_LIFT = float(os.environ.get("GEMEW_ANCHOR_FULL_LIFT", "0.15"))
ANCHOR_FIRST_STEP = 0.4  # 출발 첫 프레임에 남은 휘두름 몫이 이보다 작으면 서 있던 것으로(anchored_targets)


def anchored_targets(tw):
    """출발 · 멈춤 다리(메인 12-03 ② — 「액터 움직임을 넣고 잰다」): 걸음 시각 tw(주기, ANCHOR tw0 ~ tw1)에서 다리마다 (목표, 발 각, 발가락 각, 휘두름?, 높이).
    게임이 액터를 루트 곡선 표(gemew_root_motion)대로 미는 동안 디딘 발은 세상에 서 있다 — 몸 기준으로 디딘 자리에서 간 거리만큼 뒤로.
    디딜 자리: 그 디딤 동안 몸이 갈 거리의 반만큼 디딤 가운데(걷기 디딤 가운데 × s) 앞 — 디딤이 걷기처럼 가운데를 사이에 두고 앞뒤 같게
    (s = 1 이면 걷기 디딜 자리 그대로). 쉰 자리에서 걷기 자리로 단순히 섞으면 빨라지는 동안 발이 걷기보다 뒤까지 끌려 허벅지가 늘었다(2.42).
    멈춤의 마지막 디딤은 남은 거리만큼 앞에(끝에 쉰 자리). 출발 때 쉰 자리에 서 있던 발은 걷기 뗄 자리까지 끌리면 일찍 뗀다(첫 걸음).
    휘두름은 뗀 자리 → 디딜 자리, 들기 · 발 접기는 걸음 그대로(옮기는 길이가 걷기 디딤의 ANCHOR_FULL_LIFT 아래면 그 비만큼 — 작은 걸음은 조금 든다).
    pre: tw0 전 — "rest"(출발: 쉰 자리에 서 있었음) · "walk"(멈춤: 걷던 그대로)."""
    A = ANCHOR
    g = PLAN["walk"]
    back = Vector((0.0, 1.0, 0.0))
    tw0, tw1 = A["tw0"], A["tw1"]
    cyc = tw1 - tw0
    s_t = ROOT_SPEC[A["act"]]["s"]
    t_of = lambda tau: min(1.0, max(0.0, (tau - tw0) / cyc))
    s_of = lambda tau: s_t(t_of(tau))
    VT = ROOT_SPEC[A["act"]]["speed"] * g["frames"] / FPS  # 한 주기에 가는 거리(s = 1)
    D1 = gemew_root_motion.dist(A["act"], 1.0)

    def d_of(tau):  # 액터가 간 거리 — 끝 뒤는 끝 s 로 이어 감(출발 끝에 디딘 발의 디딤 길이를 걷기와 같게)
        if tau > tw1:
            return D1 + (tau - tw1) * VT * s_t(1.0)
        return gemew_root_motion.dist(A["act"], t_of(tau))

    W = lambda tau: rig_legs.gait_targets(LG, g, tau % 1.0, HIPG, HG)
    out = {}
    for leg, L in LG.legs.items():
        toe0, ph = L["toe0"], g["phase"][leg]
        b_ = g.get("beta_leg", {}).get(leg, g["beta"])
        st_ = g["stance"] * b_ / g["beta"]
        cen = g["center"][leg]
        td_last = ph + math.floor(tw1 - ph + 1e-6)  # tw1 까지 마지막 디딤

        def place(td):
            w = W(td)[leg][0]
            if A["pre"] == "walk" and td - (1.0 - b_) < tw0 - 1e-6:  # 첫 프레임에 이미 휘두르던 발은 걷던 대로 디딤(이음 0) — 마지막 디딤보다 먼저
                return w
            if A["settle"] and abs(td - td_last) < 1e-6:
                return toe0 - back * (d_of(tw1) - d_of(td))
            s = s_of(td)
            half = 0.5 * (d_of(td + b_) - d_of(td))
            return Vector((toe0.x + (w.x - toe0.x) * s, toe0.y, toe0.z)) - back * (cen * s + half)

        # 출발 첫 프레임에 휘두르던 발: 남은 휘두름이 ANCHOR_FIRST_STEP 넘으면 쉰 자리에서 떼는 첫 걸음, 아니면 서 있던 것으로 다음 디딤과 합침
        # (남은 0.03 주기에 5 cm 를 옮기면 한 프레임에 땅을 끌었다 — 출발 미끄러짐 5.7 cm)
        p0 = (tw0 - ph) % 1.0
        merged = tw0 - p0 + 1.0 if A["pre"] == "rest" and p0 >= b_ and (1.0 - p0) / (1.0 - b_) < ANCHOR_FIRST_STEP else None

        def init(td):  # 출발: 쉰 자리에 처음부터 서 있던 디딤
            return A["pre"] == "rest" and (td < tw0 - 1e-6 or (merged is not None and abs(td - merged) < 1e-6))

        def stance_pos(td, tau):
            if init(td):
                return toe0 + back * (d_of(max(tau, tw0)) - d_of(tw0))
            if td < tw0 - 1e-6:  # 멈춤: tw0 전에 디딘 발은 걷던 그대로(tw0 전에 뗐으면 걷기 자리)
                return W(min(tau, tw0))[leg][0] + back * (d_of(max(tau, tw0)) - d_of(tw0))
            return place(td) + back * (d_of(tau) - d_of(td))

        def lift_at(td, lo):  # 출발 때 쉰 자리에 서 있던 발: 걷기 뗄 자리(디딤 가운데 − 반 디딤)까지 끌리면 뗀다
            if not init(td):
                return lo
            lim = max(0.25 * st_, 0.5 * st_ - cen)
            for i in range(1, 201):
                tau = tw0 + (lo - tw0) * i / 200
                if d_of(tau) - d_of(tw0) >= lim:
                    return tau
            return lo

        p = (tw - ph) % 1.0
        td = tw - p  # 지금(또는 방금 끝난) 디딤의 시작
        if merged is not None and p >= b_ and abs(td + 1.0 - merged) < 1e-6:
            td = merged  # 서 있던 것으로 합친 휘두름
        lo_s = td + b_
        lo = lift_at(td, lo_s)
        if tw < lo:
            out[leg] = (stance_pos(td, tw), 0.0, 0.0, False, 0.0)
            continue
        td_next = td + 1.0  # (일찍 뗀 발도) 정한 디딤까지 휘두름
        if A["pre"] == "rest" and lo_s < tw0 - 1e-6:  # 첫 걸음: tw0 에 쉰 자리에서 떼어 남은 시간에
            a_, lo = toe0, tw0
        else:
            a_ = stance_pos(td, lo)
        q = (tw - lo) / max(1e-6, td_next - lo)
        tw_w = lo_s + q * (1.0 - b_)  # 걷기 모양(옆 둥글게 · 들기 · 접기)을 같은 몫에서
        b2 = place(td_next)
        ss = rig_legs.smoothstep(q)
        wt = W(tw_w)[leg]
        off = wt[0] - W(lo_s)[leg][0].lerp(W(td_next)[leg][0], ss)
        k = min(1.0, (b2 - a_).length / (ANCHOR_FULL_LIFT * st_))
        out[leg] = (a_.lerp(b2, ss) + off * k, wt[1] * k, wt[2] * k, k > 1e-3, wt[4] * k)
    return out


def gait_legs(name, t):
    if ANCHOR is not None and name == "walk":
        for leg, (target, fp, tp, sw, z) in anchored_targets(ANCHOR["tw"]).items():
            if sw:
                rig_legs.plant_clear(LG, leg, target, fp, tp, z, mesh, FOOTV[leg], FOOT_LOW0[leg])
            else:
                LG.plant(leg, target, foot_pitch=fp, toe_pitch=tp)
        return
    for leg, (target, fp, tp, sw, z) in rig_legs.gait_targets(LG, PLAN[name], t, HIPG, HG).items():
        if GAIT_S < 1.0:
            target = LG.legs[leg]["toe0"].lerp(target, GAIT_S)
            fp, tp, z = fp * GAIT_S, tp * GAIT_S, z * GAIT_S
        if sw:
            rig_legs.plant_clear(LG, leg, target, fp, tp, z, mesh, FOOTV[leg], FOOT_LOW0[leg])
        else:
            LG.plant(leg, target, foot_pitch=fp, toe_pitch=tp)


LEG_BONES = [n for L in LG.legs.values() for n in L["chain"]]


def plant_all(w=1.0):
    """네 발을 쉰 자세 자리에 고정(IK) — 몸 · 척추를 움직이는 서 있는 동작에서 발이 끌리지 않게. w < 1 이면 지금(FK) 자세와 섞는다."""
    if w <= 0:
        return
    fk = {n: pb[n].rotation_quaternion.copy() for n in LEG_BONES}
    for leg, L in LG.legs.items():
        LG.plant(leg, L["toe0"])
    if w < 1:
        for n in LEG_BONES:
            pb[n].rotation_quaternion = fk[n].slerp(pb[n].rotation_quaternion, w)


# ── 동작 ────────────────────────────────────────
def base_idle(t, wf=1.0):
    wings_sweep(wf, lift=2 * wave(t, 1, 0.2))


def Idle(t):
    breathe(t, 1.0, 2)
    look(yaw=10 * math.sin(math.pi * t) * wave(t, 0.5) , pitch=-2 * wave(t, 1, 0.1))
    tw = seg(t, 0.30, 0.34) - seg(t, 0.36, 0.42)  # 왼귀 까딱
    ears(perk=0.1, turn_l=-18 * tw)
    tail(t, curl=12, sway=7, up=4, tip=6)
    blink = seg(t, 0.70, 0.73) - seg(t, 0.75, 0.79)
    eyes(blink)
    whisk(t, 2)
    base_idle(t)
    root(dz=0.0015 * wave(t, 2))


def walk_core(t, gait="walk"):
    # 고양이 걸음(옆 순서): 뒷왼 0 · 앞왼 0.25 · 뒷오 0.5 · 앞오 0.75 — 몸을 먼저 잡고 다리는 공용 걸음(발 고정 IK · 해부 굽힘).
    # 척추 옆 굽힘 합 ±4°(뒷다리가 앞으로 나오는 쪽으로 허리가 휨 — 조사 ±3 ~ 5°), 골반은 디딘 뒷다리 쪽으로 · 어깨는 반대로 조금 구름
    for i, nm in enumerate(BACK):
        rot(nm, yaw=1.35 * wave(t, 1, 0.05 * i), roll=1.2 * wave(t, 1, 0.5 if i == len(BACK) - 1 else 0.0))
    root(dz=0.003 * wave(t, 2, 0.15) - 0.003 - PLAN[gait]["drop"] * HIPG, roll=1.5 * wave(t, 1))
    gait_legs(gait, t)


def steady_head(z0, w=1.0, cap=25.0):
    """머리 높이를 쉰 자세 높이 z0 쪽으로 — 고양이 걷기는 몸이 출렁여도 머리는 수평으로 미끄러진다(±1 cm). 목 뿌리(spine.009)를 들고 머리로 되돌림."""
    bpy.context.view_layer.update()
    dz = z0 - (arm.matrix_world @ pb[HEAD].head).z
    a = max(-cap, min(cap, w * math.degrees(math.atan2(dz, 0.09))))
    rot(NECK[0], pitch=-a)
    rot(HEAD, pitch=a)


HEAD_Z0 = None
SWAY_PH = float(os.environ.get("GEMEW_SWAY_PH", "0.3"))  # 꼬리 흔들림을 골반 흔들림보다 늦게(끝이 4 f 안팎 늦게 — 고양이 「몸을 따라오는 꼬리」)


TAIL_RSIGN = None
HEAD_IDLE = None


def _tail_right_sign():
    """꼬리 yaw + 가 끝을 오른쪽(−X — 몸 왼쪽이 +X)으로 보내면 +1."""
    reset()
    bpy.context.view_layer.update()
    x0 = (arm.matrix_world @ pb[TAIL[-1]].tail).x
    rot(TAIL[0], yaw=10)
    bpy.context.view_layer.update()
    x1 = (arm.matrix_world @ pb[TAIL[-1]].tail).x
    reset()
    return 1.0 if x1 < x0 else -1.0


def tail_base_layer(curl=12.0, up=4.0, spread=1, tip=0.0, tip_n=5):
    """꼬리 바탕 층: 마디마다 위아래 각(도) — tail() 의 말기 · 들기와 같은 식(가만히 꼬리 = curl 12 · up 4).
    spread > 1 이면 가만히 들기(4°)를 넘는 몫을 앞 spread 마디에 고르게 나눈다 — 첫 마디에 몰면 트롯 · 갤럽의 든 꼬리 밑동 털이 늘고 찢어졌다
    (트롯 꼬리 늘음 2.92 · 찢어짐 4, 갤럽 3.63 · 22).
    tip: 끝 tip_n 마디에 고르게 나눠 더하는 각(도) — 쉰 꼬리의 S 자 끝 말림만 펴기(curl 을 음수로 하면 밑동까지 처졌다 — 날기)."""
    n = len(TAIL)
    extra = (up - 4.0) if spread > 1 else 0.0  # 아래로 내리는 몫(제동)도 나눈다
    first = up - extra
    return [(first if i == 0 else 0.0) + (extra / spread if i < spread else 0.0) + curl * i * 6.0 / (n * (n - 1))
            + (tip / tip_n if i >= n - tip_n else 0.0) for i in range(n)]


def tail_walk_layer(t, tip_amp=TW_AMP[1], base_amp=TW_AMP[0], ph_base=TW_PH[0], ph_tip=TW_PH[1], pitch_b=4.0, pitch_t=8.0, pitch_k=2, pitch_ph=0.13, pitch_lag=0.1):
    """꼬리 흔들림 층(기준서 3-2 ② ~ ⑤): 마디마다 (위아래, 좌우) 더하는 각(도).
    좌우 한 주기 한 번 — 끝 ±24° · 밑동 ±6°, 끝은 방금 디딘 앞발 쪽으로(0 = 왼뒷발 디딤: 끝 오른쪽 최대 0.83 · 왼쪽 0.33, 밑동 0.70 · 0.20 —
    밑동이 0.13 주기 먼저 = 물결), 위아래는 엉덩이 오르내림을 받아 한 주기 두 번(엉덩이가 가장 낮은 0.13 · 0.63 에 밑동 +4°, 끝 +8° 를 0.1 주기 늦게).
    각은 마디마다의 「쌓인 각」 차이로 준다."""
    n = len(TAIL)
    out = []
    prev_y, prev_p = 0.0, 0.0
    for i in range(n):
        u = i / (n - 1)
        amp = base_amp + (tip_amp - base_amp) * u ** 1.4
        ph = ph_base + (ph_tip - ph_base) * u
        yw = TAIL_RSIGN * amp * math.cos(2 * math.pi * (t - ph))  # 오른쪽 최대가 ph 에
        pa = (pitch_b + (pitch_t - pitch_b) * u) * math.cos(2 * math.pi * pitch_k * (t - pitch_ph - pitch_lag * u))
        out.append((pa - prev_p, yw - prev_y))
        prev_y, prev_p = yw, pa
    return out


def _tip_heading():
    """꼬리 끝 마디(TAIL[-1])의 옆축(뼈 X)이 세상 위에서 본 방향(도) — 끝이 거의 서 있어도 흔들리지 않는 자."""
    bpy.context.view_layer.update()
    x = (arm.matrix_world.to_3x3() @ pb[TAIL[-1]].matrix.to_3x3()) @ Vector((1, 0, 0))
    return math.degrees(math.atan2(x.y, x.x))


def _fin_turn(n, deg):
    """지느러미 뼈 n 을 세상 위축(Z) 둘레로 deg — 부모(꼬리 끝)를 따른 지금 자세 위에."""
    b = pb[n]
    Mq = (arm.matrix_world @ b.matrix).to_quaternion()
    qw = Quaternion(Vector((0, 0, 1)), math.radians(deg))
    b.rotation_quaternion = b.rotation_quaternion @ (Mq.inverted() @ qw @ Mq)


def _body_q():
    return (arm.matrix_world @ pb["root"].matrix).to_quaternion()


def _bone_q(n):
    bpy.context.view_layer.update()
    return (arm.matrix_world @ pb[n].matrix).to_quaternion()


TIP_HEADING0, FIN_REL = {}, {}
for _mood, _kw in TAIL_BASE.items():  # 바탕 꼬리마다: 끝 방향(지느러미가 따르는 몫의 기준) · 지느러미 방향(몸 기준)
    reset()
    for _nm, _b in zip(TAIL, tail_base_layer(**_kw)):
        rot(_nm, pitch=_b)
    TIP_HEADING0[_mood] = _tip_heading()
    FIN_REL[_mood] = {s_: _body_q().inverted() @ _bone_q(f"tail_fin.{s_}") for s_, _ in SIDES}
reset()
# 지느러미(메인 12-02 2 차 검토 — f6 ~ f9 먼 쪽 지느러미가 털 뒤로 가려지고 가장자리만 투명한 조각으로 솟음): 꼬리 끝은 좌우 · 위아래로 돌아
# 좌우만 되받으면 두 판이 겹쳐 먼 판 아래쪽이 덩이로 비어져 나왔다 → 두 지느러미를 가만히(바탕 꼬리) 때의 몸 기준 방향으로 통째 맞추고(벌어진 사이 각
# 그대로 — 옆에서 두 부채), 꼬리 끝 좌우 돎은 WALK_FIN_FOLLOW 몫만 함께 따른다(살아 있게)


def tail_walk(t, mood="idle"):
    """걷기 꼬리 = 바탕 층(기분별 자세) + 흔들림 층(걸음 박자)."""
    tail_gait(t, mood, tail_walk_layer(t))


def tail_gait(t, mood, layer, mood2=None, w2=0.0):
    """걸음 꼬리 = 바탕 층 TAIL_BASE[mood] + 흔들림 층 layer(마디마다 (위아래, 좌우) 더하는 각). 지느러미 둘은 바탕 꼬리 때의 몸 기준 방향
    + 꼬리 끝 좌우 돎의 WALK_FIN_FOLLOW 몫. mood2 · w2: 두 바탕 사이(이음 동작 — 뛰어오르기 · 내려앉기), 지느러미 방향도 함께 섞는다."""
    base = tail_base_layer(**TAIL_BASE[mood])
    if isinstance(w2, (list, tuple)):  # 마디마다 섞는 몫(밑동이 먼저 · 끝이 늦게 — 「밑동이 끝을 이끈다」), 지느러미는 끝 마디 몫
        b2 = tail_base_layer(**TAIL_BASE[mood2])
        base = [a + (b - a) * w for a, b, w in zip(base, b2, w2)]
        w2 = w2[-1]
        if w2 <= 0.0:
            mood2, w2 = mood, 0.0
    elif mood2 is not None and w2 > 0.0:
        b2 = tail_base_layer(**TAIL_BASE[mood2])
        base = [a + (b - a) * w2 for a, b in zip(base, b2)]
    else:
        mood2, w2 = mood, 0.0
    for nm, b, (dp, dy) in zip(TAIL, base, layer):
        rot(nm, pitch=b + dp, yaw=dy)
    tail_volume(0.0)
    h0 = TIP_HEADING0[mood] + ((TIP_HEADING0[mood2] - TIP_HEADING0[mood] + 180.0) % 360.0 - 180.0) * w2
    d = (_tip_heading() - h0 + 180.0) % 360.0 - 180.0
    # 꼬리 끝 마디(지느러미 둘이 ±3.6 cm 에 붙은 대)의 좌우 방향을 바탕 꼬리 때로 되돌림 — 돌면 먼 쪽 지느러미 밑동이 뒤로 밀려
    # 가까운 판 옆으로 덩이처럼 비어져 나왔다. 끝 마디 자리(흔들림)는 그대로, 방향만(깃발대)
    _fin_turn(TAIL[-1], -(1.0 - WALK_FIN_FOLLOW) * d)
    for s_, sg in SIDES:
        n_ = f"tail_fin.{s_}"
        cur = _bone_q(n_)
        want = _body_q() @ FIN_REL[mood][s_].slerp(FIN_REL[mood2][s_], w2)
        b_ = pb[n_]
        b_.rotation_quaternion = b_.rotation_quaternion @ (cur.inverted() @ (want @ cur.inverted()) @ cur)
        _fin_turn(n_, WALK_FIN_FOLLOW * d)  # 꼬리 끝 좌우 돎을 이 몫만 함께
        rot(n_, yaw=sg * 3 * wave(t, 1, -0.6))  # 두 판이 살짝 엇갈려 펄럭(사이 각 ±3°)


def head_height(z_t, cap=8.0):
    """머리(spine.011 머리) 높이를 z_t 로 — 목 뿌리(spine.009)를 숙이고 / 들고 머리에서 되받는다(코 방향 그대로).
    젬냥 목은 거의 수직(약 75°)이라 steady_head 의 수평 지렛대(9 cm) 어림으로는 높이가 거의 안 바뀌었다 → 1° 당 높이 변화를 재어 두 번 맞춤."""
    for _ in range(2):
        bpy.context.view_layer.update()
        z0 = (arm.matrix_world @ pb[HEAD].head).z
        rot(NECK[0], pitch=1.0)
        rot(HEAD, pitch=-1.0)
        bpy.context.view_layer.update()
        k = (arm.matrix_world @ pb[HEAD].head).z - z0
        rot(NECK[0], pitch=-1.0)
        rot(HEAD, pitch=1.0)
        if abs(k) < 1e-6:
            return
        a = max(-cap, min(cap, (z_t - z0) / k))
        rot(NECK[0], pitch=a)
        rot(HEAD, pitch=-a)
        if os.environ.get("GEMEW_DEBUG_HEAD"):
            bpy.context.view_layer.update()
            print(f"[head] 목표 {z_t * 100:.2f} · 전 {z0 * 100:.2f} · 1° 당 {k * 1000:.3f} mm · 각 {a:.2f} · 뒤 {(arm.matrix_world @ pb[HEAD].head).z * 100:.2f}")


def _head_chest_k():
    """가슴 마디(spine.008) 숙임 1° 당 머리 높이 변화(m, 쉰 자세에서 잼 — 음수면 숙임이 머리를 내림)."""
    reset()
    bpy.context.view_layer.update()
    z0 = (arm.matrix_world @ pb[HEAD].head).z
    rot("spine.008", pitch=1.0)
    bpy.context.view_layer.update()
    k = (arm.matrix_world @ pb[HEAD].head).z - z0
    reset()
    return k


HEAD_CHEST_K = _head_chest_k()
print(f"[act] 가슴 마디 1° 당 머리 높이 {HEAD_CHEST_K * 1000:.2f} mm")


def _rest_y(names):
    return float(np.mean([(arm.matrix_world @ arm.data.bones[n].head_local).y for n in names]))


Y_ROOT = (arm.matrix_world @ arm.data.bones["root"].head_local).y
Y_HIP = _rest_y(["thigh.L", "thigh.R"])
Y_SH = _rest_y(["front_thigh.L", "front_thigh.R"])


def body_heights(hip_dz, sh_dz, roll=0.0):
    """엉덩이 관절을 hip_dz, 어깨 관절을 sh_dz(m) 만큼 올리는 뿌리 높이 · 숙임(뿌리 머리 = 땅 위 몸 가운데 아래가 돌림 중심)."""
    a = (sh_dz - hip_dz) / (Y_HIP - Y_SH)  # 앞이 들리는 각(라디안)
    root(dz=hip_dz + a * (Y_HIP - Y_ROOT), roll=roll, pitch=-math.degrees(a))


def head_chest(head_t, head_keep=None, sh_keep=None):
    """머리 높이를 head_t 쪽으로 — 가슴 마디(spine.008)를 들고 숙여 대부분을 맞춘다(다리를 딛기 전에 부를 것 — 앞발이 끌리지 않게).
    머리 방향은 head_keep 몫만 되받고, 어깨뼈는 sh_keep 몫 되돌려 어깨 관절 높이를 지킨다(걷기 값 WALK_HEAD_KEEP · WALK_SH_KEEP 가 기본)."""
    head_keep = WALK_HEAD_KEEP if head_keep is None else head_keep
    sh_keep = WALK_SH_KEEP if sh_keep is None else sh_keep
    bpy.context.view_layer.update()
    zc = (arm.matrix_world @ pb[HEAD].head).z
    ch = max(-6.0, min(6.0, (head_t - zc) / HEAD_CHEST_K))
    rot("spine.008", pitch=ch)
    rot(HEAD, pitch=-head_keep * ch)
    for s_, _sg in SIDES:
        rot(f"shoulder.{s_}", pitch=-sh_keep * ch)


def legs_reach(name, t):
    """걸음 다리를 곧은 기둥 앞다리 닿음 · 걷기 어깨뼈 따라 돎으로 딛는다."""
    LG.reach_by, _bf = WALK_REACH, LG.base_follow
    LG.base_follow = WALK_BASE_FOLLOW
    gait_legs(name, t)
    LG.reach_by, LG.base_follow = {}, _bf


def scapula_slide(g, t):
    """어깨뼈 미끄러짐(고양이 — 앞다리 보폭의 큰 몫이 견갑골이 가슴 옆을 미끄러지는 것): 앞발 볼이 디딤 가운데에서 앞(+)·뒤(−)로 간 만큼
    × WALK_SLIDE 를 어깨뼈(shoulder.L · R)에 몸 앞뒤로 옮긴다 — 곧은 기둥 앞다리가 몸을 낮추지 않고 닿게."""
    fwd = Vector((0, -1, 0))
    anch = ANCHOR is not None and g is PLAN["walk"]
    tg = anchored_targets(ANCHOR["tw"]) if anch else rig_legs.gait_targets(LG, g, t, HIPG, HG)
    for leg, (target, _fp, _tp, _sw, _z) in tg.items():
        L = LG.legs[leg]
        if not L["front"]:
            continue
        if anch:  # 세상에 붙인 발(출발 · 멈춤): 실제 발 자리에서 — s 배 디딤 가운데를 뺌(예전 식 x × s 와 같은 뜻)
            move(L["chain"][0], dy=-WALK_SLIDE * ((target - L["toe0"]).dot(fwd) - GAIT_S * g["center"][leg]))
            continue
        x = (target - L["toe0"]).dot(fwd) - g["center"][leg]
        move(L["chain"][0], dy=-WALK_SLIDE * x * GAIT_S)


def Walk(t):
    """고양이 보통 걷기(사용자 12-02 「고양이 걷는거 자료 찾아서 그거랑 똑같이」 — 조사 기준서 cat-gait-spec 1 · 3 · 6 절, 메인 2 차 판정).
    0 = 왼뒷발 디딤. 몸은 가만히 자세 높이 그대로(엉덩이 · 어깨 높이 = 가만히, 오르내림만 엉덩이 0.06 다리 · 어깨 0.034 다리, 등 시소 ±1° 안),
    앞다리 디딤 = 곧은 기둥 · 뒷다리 = Z, 폭은 어깨뼈 미끄러짐 · 골반 굴림 · 등뼈 옆 휨으로. 머리는 가만히 높이에서 1.5 cm 한 주기 두 번
    (어깨를 1 프레임 늦게 — 가장 낮음 = 앞발 디딤 직후 0.32 · 0.82). 꼬리 = 가만히의 든 꼬리 + 걸음 흔들림."""
    global TAIL_RSIGN, HEAD_IDLE
    if TAIL_RSIGN is None:
        TAIL_RSIGN = _tail_right_sign()
    _head_idle()
    g = PLAN["walk"]
    hip_h = WALK_AMP * WALK_HIP_BOB * math.cos(4 * math.pi * (t - 0.35))
    sh_h = WALK_AMP * (-WALK_SH_DZ * HIPG + WALK_SH_BOB * math.cos(4 * math.pi * (t - WALK_SH_PH)))
    for nm, k in (("spine.005", 0.3), ("spine.006", 0.35), ("spine.007", 0.35)):
        rot(nm, pitch=WALK_LEVEL * k)
    for i, nm in enumerate(BACK):  # 등뼈 옆 휨 · 굴림(뒷다리가 앞으로 나오는 쪽으로 허리가 휨)
        rot(nm, yaw=WALK_AMP * 1.2 * wave(t, 1, 0.05 * i), roll=WALK_AMP * 1.0 * wave(t, 1, 0.5 if i == len(BACK) - 1 else 0.0))
    body_heights(hip_h, sh_h, roll=WALK_AMP * 1.2 * wave(t, 1))
    if WALK_PRE is not None:
        WALK_PRE()
    # 머리 높이(가만히 높이 + 오르내림): 목은 거의 수직이라 목 숙임으로는 1° 에 0.3 ~ 0.6 mm 밖에 안 움직인다 → 가슴 마디(spine.008)를 들고 숙여
    # 대부분을 맞추고(다리를 딛기 전에 — 앞발이 끌리지 않게), 남는 것만 목(head_height)으로. 머리 방향은 머리 뼈에서 되받음
    head_t = HEAD_IDLE + WALK_AMP * WALK_HEAD_BOB * math.cos(4 * math.pi * (t - WALK_HEAD_PH))
    head_chest(head_t)  # 머리 방향 되받기 WALK_HEAD_KEEP(0 — 가슴을 따라 끄덕임), 어깨뼈 되돌림 WALK_SH_KEEP(어깨 박자 지킴)
    scapula_slide(g, t)
    legs_reach("walk", t)
    rot(NECK[0], pitch=WALK_NECK * 0.55)
    rot(NECK[1], pitch=WALK_NECK * 0.45)
    rot(HEAD, pitch=WALK_NOSE - WALK_NECK - WALK_LEVEL)
    look(yaw=WALK_AMP * -1.5 * wave(t, 1, 0.1), tilt=WALK_AMP * 2.0 * wave(t, 1, 0.3))
    head_height(head_t, cap=4.0)
    ears(perk=0.2)
    tail_gait(t, "idle", [(dp * WALK_AMP, dy * WALK_AMP) for dp, dy in tail_walk_layer(t)])
    wings_sweep(1.0, lift=WALK_AMP * 2 * wave(t, 2, 0.3))
    whisk(t, 1.5)


def Trot(t):
    """트롯(2 단계 — 대각 짝: 뒷왼 · 앞오 0 / 뒷오 · 앞왼 0.5, β 0.45 → 공중 두 번). 걷기와 같은 원칙: 몸은 가만히 높이(낮춤 0),
    앞다리 디딤 = 곧은 기둥 + 어깨뼈 미끄러짐, 몸은 대각 짝 디딤 가운데(0.225 · 0.725)에 가장 낮고 공중에 가장 높게 두 번 오르내림,
    척추는 한 주기 한 번 옆으로 휨(대칭 걸음 — 문헌), 머리는 가만히 높이 ± 0.4 cm. 꼬리 = 가만히보다 든 바탕(TROT_TAIL_UP — 속도와 함께 들림)
    + 흔들림 층(좌우 한 번 · 끝이 방금 디딘 앞발 쪽, 위아래 두 번 · 몸이 가장 낮을 때 들림, 끝 늦음)."""
    global TAIL_RSIGN
    if TAIL_RSIGN is None:
        TAIL_RSIGN = _tail_right_sign()
    _head_idle()
    g = PLAN["trot"]
    bob = TROT_BOB * math.cos(4 * math.pi * (t - 0.475))
    for i, nm in enumerate(BACK):
        rot(nm, yaw=1.0 * wave(t, 1, 0.05 * i))
    body_heights(bob, bob - WALK_SH_DZ * HIPG, roll=0.8 * wave(t, 1))
    head_chest(HEAD_IDLE + TROT_HEAD_BOB * math.cos(4 * math.pi * (t - 0.52)))
    scapula_slide(g, t)
    legs_reach("trot", t)
    look(yaw=-1.0 * wave(t, 1, 0.1))
    head_height(HEAD_IDLE + TROT_HEAD_BOB * math.cos(4 * math.pi * (t - 0.52)), cap=4.0)
    ears(perk=0.3)
    tail_gait(t, "trot", tail_walk_layer(t, tip_amp=TROT_TW[1], base_amp=TROT_TW[0], ph_base=TROT_TW[2], ph_tip=TROT_TW[3],
                                         pitch_b=TROT_TP[0], pitch_t=TROT_TP[1], pitch_k=2, pitch_ph=TROT_TP[2], pitch_lag=0.1))
    wings_sweep(1.0, lift=2 * wave(t, 2, 0.3))
    whisk(t, 1.0)


def _head_idle():
    """가만히 첫 자세의 머리 높이(걸음 머리 맞춤의 바탕) — 한 번 재어 둔다(포즈를 지우므로 걸음 함수 맨 앞에서)."""
    global HEAD_IDLE
    if HEAD_IDLE is None:
        reset()
        Idle(0.0)
        bpy.context.view_layer.update()
        HEAD_IDLE = (arm.matrix_world @ pb[HEAD].head).z
        print(f"[act] 걸음 머리 바탕 높이(가만히 첫 자세) {HEAD_IDLE * 100:.2f} cm")
        reset()


def Run(t):
    """회전 갤럽(2 단계 — 공용 run: 뒷왼 0 · 뒷오 0.1 · 앞오 0.42 · 앞왼 0.52, β 0.28). 척추가 뒷다리 디딤 끝에 펴지고(뻗음)
    앞다리 디딤 끝 ~ 공중에서 접힌다(모음) — 합 40°, 굽힘은 요추 둘에 모으고 가슴에서 되돌림(1 단계 그대로). 몸 낮춤 0.02(1 단계 0.07 — 웅크림),
    앞다리 곧은 기둥 닿음 · 어깨뼈 미끄러짐 · 발 줄은 걷기와 같은 원칙. 꼬리 = 크게 든 바탕(RUN_TAIL_UP — 뒤 45° 넘게) + 흔들림 층
    (위아래 한 주기 한 번: 척추 모음을 따라 밑동이 들고 끝이 RUN_TP_LAG 늦게 출렁, 좌우 작게)."""
    global TAIL_RSIGN
    if TAIL_RSIGN is None:
        TAIL_RSIGN = _tail_right_sign()
    # 척추(고양이 실측): 뒷발이 배 밑 앞쪽에 디딜 때(0.0 ~ 0.14) 등이 가장 둥글고(모음), 네 발 다 뜬 펼친 공중(0.40 ~ 0.72)에 가장 곧게 폄
    flex = math.cos(2 * math.pi * (t - RUN_FLEX_PH))  # +1 = 모음, −1 = 뻗음
    if RUN_MODE == "lumbar":
        for nm in ("spine.004", "spine.005"):
            rot(nm, pitch=-2.0 * RUN_FLEX * flex)
        rot("spine.007", pitch=RUN_LEVEL * 4.0 * RUN_FLEX * flex)
    else:
        for nm in BACK + ["spine.004"]:
            rot(nm, pitch=-RUN_FLEX * flex)
    root(dz=RUN_DZ * (0.5 + 0.5 * math.cos(2 * math.pi * (t - RUN_FLEX_PH - 0.5))) - 0.5 * RUN_DZ - PLAN["run"]["drop"] * HIPG,
         pitch=RUN_COMP * 4 * RUN_FLEX * flex + RUN_NOSE * max(0.0, math.cos(2 * math.pi * (t - RUN_NOSE_PH))) ** 2)  # 앞발 디딤에 몸이 앞으로 숙음(고양이 0.72 ~ 0.95)
    scapula_slide(PLAN["run"], t)
    legs_reach("run", t)
    look(pitch=4.0 * flex - 4)  # 머리는 척추 굽힘을 되받아 앞을 봄
    ears(back=0.35)
    tail_gait(t, "run", tail_walk_layer(t, tip_amp=RUN_TW[1], base_amp=RUN_TW[0], ph_base=RUN_TW[2], ph_tip=RUN_TW[3],
                                        pitch_b=RUN_TP[0], pitch_t=RUN_TP[1], pitch_k=1, pitch_ph=RUN_FLEX_PH + RUN_TP[2], pitch_lag=RUN_TP_LAG))
    wings(fold=1.0, lift=4 * flex)


# ── 쉼 자세: 앉기 · 식빵 · 잠(2026-12-03 다시 — 고양이 쉼 자세, 조사 노트 cat-gait/rest-poses.md · 리깅 가이드 「쉼 자세」) ──────────
# 예전 판은 다리를 FK 각으로 접고 몸통만 땅에 맞춰 접은 다리 털이 땅에 5 ~ 7 cm 묻혔고(Q360), 고개를 크게 숙여 귀 · 목 털이 찢어졌다.
# 이제 몸(골반 · 등 · 목)을 먼저 놓고 다리 아닌 몸 정점으로 땅 높이를 잰 뒤, 다리는 공용 IK(rig_legs.plant · aim)로 땅 위 정한 자리에 디딘다.
# 꼬리는 땅 위 길(엉덩이 뒤로 내려와 몸 옆을 도는 원호)을 마디 길이대로 따라 눕힌다 — 마디마다 고르게 휘어 털이 찢어지지 않게.
_RS = {}


def rest_sets():
    """다리 아닌 몸 정점(가장 무거운 무게가 다리 뼈 · 다리 도움 뼈가 아닌 몸 정점 — 어깨뼈는 몸), 꼬리 마디 길이 · 털 반지름. 한 번 잰다."""
    if not _RS:
        vg = [g.name for g in mesh.vertex_groups]
        legs = {n for n in LEG_BONES if not n.startswith("shoulder.")}
        legs |= {h for h, e in HELP.items() if e in legs}
        dom = np.full(len(mesh.data.vertices), -1, np.int32)
        for v in mesh.data.vertices:
            if len(v.groups):
                dom[v.index] = max(v.groups, key=lambda g: g.weight).group
        legi = [i for i, n in enumerate(vg) if n in legs]
        tailg = [i for i, n in enumerate(vg) if n in TAIL[1:]]  # 꼬리(밑동 spine.003 빼고)는 땅 위 길을 따로 따른다 — 몸 높이에서 뺌
        body = BODYV[~np.isin(dom[BODYV], tailg)]
        isleg = np.isin(dom[body], legi)
        _RS["nonleg"], _RS["leg"] = body[~isleg], body[isleg]
        # 앉는 자리 · 배: 아랫다리(정강이 · 발 · 발가락, 앞은 아래팔부터) 정점만 뺀 몸 — 엉덩이 털은 허벅지 무게가 커서(허벅지 정점 4.8 천) 넣어야 한다
        lowi = [i for i, n in enumerate(vg) if n.split(".")[0] in ("shin", "foot", "toe", "front_shin", "front_foot", "front_toe")]
        _RS["seat"] = body[~np.isin(dom[body], lowi)]
        _RS["all"] = body
        W = arm.matrix_world
        heads = [W @ arm.data.bones[n].head_local for n in TAIL] + [W @ arm.data.bones[TAIL[-1]].tail_local]
        _RS["tail_len"] = [(heads[i + 1] - heads[i]).length for i in range(len(TAIL))]
        rr = []
        for i, nm in enumerate(TAIL):
            idx = np.where(dom == vg.index(nm))[0] if nm in vg else np.array([], int)
            idx = idx[mmat[idx] == 0] if len(idx) else idx
            if len(idx) < 8:
                rr.append(rr[-1] if rr else 0.03)
                continue
            h, e = np.array(heads[i]), np.array(heads[i + 1])
            ax = (e - h) / max(np.linalg.norm(e - h), 1e-6)
            d = _rest[idx] - h
            rr.append(float(np.percentile(np.linalg.norm(d - np.outer(d @ ax, ax), axis=1), 80)))
        _RS["tail_r"] = rr
        print(f"[act] 쉼 자세 몸 정점 {len(_RS['nonleg'])} · 다리 {len(_RS['leg'])} · 꼬리 길이 {sum(_RS['tail_len']) * 100:.1f} cm · "
              f"털 반지름 {' '.join(f'{r * 100:.1f}' for r in rr)} cm")
    return _RS


def low_z(idx):
    return float(np.percentile(posed_points()[idx, 2], 0.05))


def place_dz(body, legs, key="seat", sink=0.0, dz0=0.0):
    """몸(body) → 뿌리 높이 → 다리(legs, IK)를 되풀이해 key 정점 가장 낮은 점이 −sink(배 털 눌림)에 오게 하는 뿌리 높이. 자세를 지운다."""
    idx = rest_sets()[key]
    dz = dz0
    for _ in range(6):
        reset()
        body()
        move("root", dz=dz)
        legs()
        z = low_z(idx) + sink
        dz -= z
        if abs(z) < 0.0005:
            break
    reset()
    return dz


def bez(p0, p1, p2, p3, n=24):
    return [p0 * (1 - u) ** 3 + p1 * 3 * (1 - u) ** 2 * u + p2 * 3 * (1 - u) * u * u + p3 * u ** 3 for u in (k / n for k in range(n + 1))]


FIN_REST = {}


def fins_flat(spread=42.0, drop=16.0):
    """누운 꼬리 끝 지느러미 둘을 땅에 펴 눕힌다 — 꼬리 끝 방향에서 양옆 spread 도, 끝이 drop 도 내려와 땅에 걸침. 날 면은 땅과 나란히.
    안 하면 하나가 서고 하나가 땅을 뚫었다. 꼬리 마디를 비틀어 맞추면 끝 털이 찢어졌다(마디당 5° 에 3.5 배)."""
    bpy.context.view_layer.update()
    W = arm.matrix_world.to_3x3()
    d = W @ pb[TAIL[-1]].matrix.to_3x3() @ Vector((0, 1, 0))
    d.z = 0.0
    d.normalize()
    lat = Vector((0, 0, 1)).cross(d)  # 꼬리 끝에서 본 왼쪽
    dr = math.radians(drop)
    for s, sg in SIDES:
        nm = f"tail_fin.{s}"
        b = pb[nm]
        if nm not in FIN_REST:  # 날 면 법선(쉰 자세 정점의 가장 얇은 축)을 뼈 좌표로
            gi = mesh.vertex_groups[nm].index
            P = np.array([_rest[v.index] for v in mesh.data.vertices if any(g.group == gi and g.weight > 0.5 for g in v.groups)])
            n = np.linalg.svd(P - P.mean(0), full_matrices=False)[2][2]
            FIN_REST[nm] = local_axis(b, tuple(float(x) for x in n))
        a = math.radians(spread)
        h = d * math.cos(a) + lat * (FIN_SIDE * sg * math.sin(a))
        aim(nm, tuple(h * math.cos(dr) + Vector((0, 0, -math.sin(dr)))))
        bpy.context.view_layer.update()
        M = (W @ b.matrix.to_3x3()).normalized()
        y = (M @ Vector((0, 1, 0))).normalized()
        cur = M @ FIN_REST[nm]
        cur = (cur - y * cur.dot(y)).normalized()
        up = Vector((0, 0, 1))
        up = (up - y * up.dot(y)).normalized()
        if up.dot(cur) < 0:
            up = -up
        b.rotation_quaternion = b.rotation_quaternion @ Quaternion((0, 1, 0), math.atan2(y.dot(cur.cross(up)), cur.dot(up)))


FIN_SIDE = float(os.environ.get("GEMEW_FIN_SIDE", "-1"))


def tail_follow(path):
    """꼬리 마디를 밑동부터 차례로 겨눠 마디 끝이 길(path — 월드 점 목록, 촘촘히) 위에 오게 한다."""
    L = rest_sets()["tail_len"]
    j = 1
    for i, nm in enumerate(TAIL):
        bpy.context.view_layer.update()
        h = arm.matrix_world @ pb[nm].head
        while j < len(path) - 1 and (path[j] - h).length < L[i]:
            j += 1
        aim(nm, tuple(path[j] - h))


def tail_ground_path(Q0, C, side, phi_end=320.0, drop_k=0.45, h_k=0.9, tip_up=0.0):
    """엉덩이 뒤 땅(Q0)으로 내려와 가운데 C 둘레 원호로 몸 옆(side +1 = 왼쪽 +X)을 돌아 앞으로 가는 꼬리 길.
    밑동 → Q0 는 지금 밑동 방향에서 원호 첫 방향(옆)으로 휘는 베지어. 땅 높이는 마디 털 반지름 × h_k(털이 눌림)."""
    rs = rest_sets()
    bpy.context.view_layer.update()
    P0 = arm.matrix_world @ pb[TAIL[0]].head
    d0 = ((arm.matrix_world @ pb[TAIL[0]].tail) - P0).normalized()
    R = (Q0 - C).length
    zr = float(np.median(rs["tail_r"][2:8])) * h_k
    Q0 = Vector((Q0.x, Q0.y, zr))
    k = drop_k * (Q0 - P0).length
    a0 = math.atan2(Q0.x - C.x, Q0.y - C.y)
    t1 = Vector((side * math.cos(a0), -side * math.sin(a0), 0.0))  # 원호 첫 방향
    path = bez(P0, P0 + d0 * k, Q0 - t1 * k, Q0)
    n = 90
    for m in range(1, n + 1):
        ph = a0 + side * math.radians(phi_end) * m / n
        u = m / n
        path.append(Vector((C.x + R * math.sin(ph), C.y + R * math.cos(ph), zr + tip_up * max(0.0, u - 0.7) / 0.3)))
    return path


# 앉기(고양이 실측 — rest-poses.md): 골반을 크게 세워 엉덩이(궁둥뼈)로 땅을 딛고 허리를 둥글게 해 가슴은 덜 세운다.
# 앞다리는 어깨 바로 밑에 곧은 기둥, 뒷다리는 허벅지가 앞 · 위로 접히고 발허리를 땅에 눕혀 발끝이 앞발 곁까지 온다(뒤꿈치가 땅).
# 꼬리는 엉덩이 뒤로 내려와 몸 옆을 돌아 앞발 앞을 감는다. 골반 각은 앞다리가 닿는 만큼(닿음 SIT_FRONT_REACH)으로 풀어 구한다.
SIT_PELVIS_MAX = float(os.environ.get("GEMEW_SIT_PELVIS_MAX", "70"))
SIT_ROUND = [float(x) for x in os.environ.get("GEMEW_SIT_ROUND", "9,9,7").split(",")]  # 등 세 마디 둥글게(+ = 앞 마디를 숙임)
SIT_NECK = float(os.environ.get("GEMEW_SIT_NECK", "-16"))  # 목 밑동(spine.008) 세상 기울기 — 쉰 자세에서 −(듦)
SIT_HEAD = float(os.environ.get("GEMEW_SIT_HEAD", "-2"))  # 머리 세상 기울기 — 앞을 봄
SIT_FRONT_REACH = float(os.environ.get("GEMEW_SIT_FRONT_REACH", "0.965"))
SIT_SH_BACK = float(os.environ.get("GEMEW_SIT_SH_BACK", "0.01"))  # 어깨 관절을 앞발 볼보다 뒤로(m)
SIT_HIND_FWD = float(os.environ.get("GEMEW_SIT_HIND_FWD", "0.11"))  # 뒷발 볼을 엉덩이 관절보다 앞으로(m)
SIT_HIND_OUT = float(os.environ.get("GEMEW_SIT_HIND_OUT", "0.012"))  # 뒷발을 쉰 자리보다 바깥으로(m)
SIT_FOOT = float(os.environ.get("GEMEW_SIT_FOOT", "0"))  # 뒷발허리 기울기(도, 쉰 방향에서) — 발허리 털 반지름이 5 cm 넘어 쉰 기울기 그대로(−40 은 21 mm · −24 는 16 · −8 은 9 mm 파고듦)
SIT_TAIL_SIDE = 1.0
SIT = None


def sit_body(pel):
    rot("spine.004", pitch=-pel)
    for nm, r in zip(BACK, SIT_ROUND):
        rot(nm, pitch=r)
    chest = -pel + sum(SIT_ROUND)
    rot("spine.008", pitch=SIT_NECK - chest)
    look(pitch=SIT_HEAD - SIT_NECK)


def _sit_place(pel):
    reset()
    sit_body(pel)
    W = arm.matrix_world
    bpy.context.view_layer.update()
    sh = W @ pb["front_thigh.L"].head
    L = LG.legs["FL"]
    dy = L["toe0"].y + SIT_SH_BACK - sh.y
    dz = place_dz(lambda: (sit_body(pel), move("root", dy=dy)), sit_legs)
    A = L["toe0"] - L["foot_dir0"] * L["lf"]
    reach = (A - (sh + Vector((0, dy, dz)))).length / (L["l1"] + L["l2"])
    return dict(pel=pel, dy=dy, dz=dz, reach=reach)


def sit_solve():
    """앞다리 닿음이 SIT_FRONT_REACH 가 되는 골반 각(이분법). 몸 높이는 다리 아닌 몸 정점(엉덩이)이 땅에 닿게."""
    lo, hi = 10.0, SIT_PELVIS_MAX
    best = _sit_place(hi)
    if best["reach"] > SIT_FRONT_REACH:
        for _ in range(14):
            m = (lo + hi) / 2
            r = _sit_place(m)
            if r["reach"] > SIT_FRONT_REACH:
                hi = m
            else:
                lo, best = m, r
    reset()
    sit_body(best["pel"])
    move("root", dy=best["dy"], dz=best["dz"])
    sit_legs()
    hip = arm.matrix_world @ pb["thigh.L"].head
    knee = arm.matrix_world @ pb["shin.L"].head
    print(f"[act] 앉기 골반 {best['pel']:.1f}° · 가슴 {best['pel'] - sum(SIT_ROUND):.1f}° · 앞다리 닿음 {best['reach']:.3f} · "
          f"몸 옮김 앞 {best['dy'] * 100:.1f} · 위 {best['dz'] * 100:.1f} cm · 엉덩이 관절 높이 {hip.z * 100:.1f} · 무릎 {knee.z * 100:.1f} cm")
    reset()
    return best


def sit_legs():
    W = arm.matrix_world
    for s, sg in SIDES:
        LG.plant("F" + s, LG.legs["F" + s]["toe0"])
        bpy.context.view_layer.update()
        hip = W @ pb[f"thigh.{s}"].head
        t0 = LG.legs["B" + s]["toe0"]
        LG.plant("B" + s, Vector((t0.x + sg * SIT_HIND_OUT, hip.y - SIT_HIND_FWD, t0.z)), foot_pitch=SIT_FOOT)


def sit_pose(t):
    global SIT
    if SIT is None:
        SIT = sit_solve()
    sit_body(SIT["pel"])
    breathe(t, 1.0, 2)
    look(yaw=8 * wave(t, 0.5), pitch=-1.5 * wave(t, 1))
    move("root", dy=SIT["dy"], dz=SIT["dz"])
    sit_legs()
    sit_tail(t)


def sit_tail(t):
    """엉덩이 뒤 땅으로 내려와 몸 옆을 돌아 앞발 앞까지 — 원은 엉덩이 뒤 ↔ 앞발 앞을 지름으로."""
    W = arm.matrix_world
    bpy.context.view_layer.update()
    P0 = W @ pb[TAIL[0]].head
    fy = LG.legs["FL"]["toe0"].y - 0.05
    Q0 = Vector((0.0, P0.y + 0.03, 0.0))
    C = Vector((0.0, (Q0.y + fy) / 2, 0.0))
    tail_follow(tail_ground_path(Q0, C, SIT_TAIL_SIDE, phi_end=330))
    for i, nm in enumerate(TAIL[-3:]):  # 끝만 살랑
        rot(nm, yaw=3.0 * wave(t, 1, -0.15 * i))
    tail_volume(0.0)
    fins_flat()


def Sit(t):
    sit_pose(t)
    ears(perk=0.1)
    wings_sweep(1.0, lift=2 * wave(t, 1))
    eyes(seg(t, 0.55, 0.58) - seg(t, 0.60, 0.64))
    whisk(t, 1.5)


# 식빵(배 깔고 자기 — 침대 · 주인 가슴 위, 스핑크스 꼴): 몸통은 수평으로 접은 다리 위에 얹고, 뒷다리는 앉기와 같이 발허리를 땅에 눕혀 배 밑 앞으로,
# 앞다리는 팔꿈치를 어깨 뒤 아래 · 아래팔을 땅에 앞으로 눕히고 앞발을 가지런히 앞으로. 잘 때 고개는 목 밑동부터 앞 · 아래로 숙여 턱이 앞발 위에 —
# 머리만 크게 숙이면 귀 · 목 털이 찢어졌다. 앞발을 가슴 밑으로 말아 넣는 식빵(첫 시험)은 아래팔 털이 땅을 21 mm 파고 앞발이 서 있는 것처럼 보였다.
LOAF_PITCH = float(os.environ.get("GEMEW_LOAF_PITCH", "-2"))  # 몸 기울기(− = 앞 듦)
LOAF_NECK = float(os.environ.get("GEMEW_LOAF_NECK", "62"))  # 목 밑동 세상 기울기(+ = 앞으로 숙임)
LOAF_HEAD = float(os.environ.get("GEMEW_LOAF_HEAD", "35"))  # 머리 세상 기울기(+ = 코를 아래로)
LOAF_ELBOW_Z = float(os.environ.get("GEMEW_LOAF_ELBOW_Z", "0.055"))  # 팔꿈치 · 손목 뼈 높이 — 아래팔 털 반지름(약 5.5 cm, 0.042 는 12 mm 파고듦)
LOAF_HIND_FWD = float(os.environ.get("GEMEW_LOAF_HIND_FWD", "0.15"))
LOAF_HIND_LIFT = float(os.environ.get("GEMEW_LOAF_HIND_LIFT", "0.034"))  # 접은 뒷발 볼을 쉰 높이보다 올림(m) — 발등을 눕힌 만큼 발 털 반지름(0.02 는 19 mm 파고듦)
LOAF_FOOT = float(os.environ.get("GEMEW_LOAF_FOOT", "-70"))  # 접은 뒷발 발등 기울기(− = 발꿈치를 땅으로 눕힘) — 0 은 발등이 서서 뒷다리가 기둥처럼 보였다
LOAF_SQUASH = float(os.environ.get("GEMEW_LOAF_SQUASH", "0.002"))  # 배 털이 눌리는 깊이(m)
LOAF_TAIL_SIDE = float(os.environ.get("GEMEW_LOAF_TAIL_SIDE", "-1"))  # 꼬리를 감는 쪽(+1 = 왼쪽 · +X)
LOAF_TAIL = [float(x) for x in os.environ.get("GEMEW_LOAF_TAIL", "0.12,0.19,200,0.8").split(",")]  # 땅 닿는 자리(밑동 뒤 m) · 원 반지름(m) · 감는 각(도) · 내림 곡선
LOAF_WING = float(os.environ.get("GEMEW_LOAF_WING", "-62"))  # 날개 눕힘(목을 숙이면 같이 서므로 더 눕힌다)
LOAF = None


def loaf_body(t):
    rot("spine.004", pitch=LOAF_PITCH)
    breathe(t, 2.2, 1, lift=True)
    rot("spine.008", pitch=LOAF_NECK - LOAF_PITCH)
    look(pitch=LOAF_HEAD - LOAF_NECK, yaw=4, tilt=4)


def heading(a, b):
    """뼈 a 머리 → b 머리의 땅 위 방향(단위)."""
    bpy.context.view_layer.update()
    v = (arm.matrix_world @ pb[b].head) - (arm.matrix_world @ pb[a].head)
    v.z = 0.0
    return v.normalized()


def loaf_legs(fh=None):
    """식빵 다리. fh: 앞다리가 누울 땅 위 앞 방향(웅크림은 가슴이 돌아 있어 가슴 방향) — 없으면 −Y."""
    W = arm.matrix_world
    fh = fh or Vector((0.0, -1.0, 0.0))
    lat = Vector((-fh.y, fh.x, 0.0))  # 왼쪽(+X 쪽)
    for s, sg in SIDES:
        L = LG.legs["F" + s]
        bpy.context.view_layer.update()
        sh = W @ pb[f"front_thigh.{s}"].head
        dzv = sh.z - LOAF_ELBOW_Z
        back = math.sqrt(max(0.0, L["l1"] ** 2 - dzv ** 2))
        E = sh + lat * (sg * 0.004) - fh * back
        E.z = max(LOAF_ELBOW_Z, sh.z - L["l1"])
        LG.aim(f"front_thigh.{s}", E)
        bpy.context.view_layer.update()
        E = W @ pb[f"front_shin.{s}"].head
        Wr = E - lat * (sg * 0.006) + fh * L["l2"]
        Wr.z = LOAF_ELBOW_Z
        LG.aim(f"front_shin.{s}", Wr)
        bpy.context.view_layer.update()
        Wr = W @ pb[f"front_foot.{s}"].head
        LG.aim(f"front_foot.{s}", Wr + (fh + Vector((0, 0, -0.2))).normalized() * L["lf"])
        aim(f"front_toe.{s}", tuple(fh + Vector((0, 0, -0.04))))
        bpy.context.view_layer.update()
        hip = W @ pb[f"thigh.{s}"].head
        t0 = LG.legs["B" + s]["toe0"]
        x = hip.x + (t0.x - LG.legs["B" + s]["hip0"].x) + sg * 0.02  # 엉덩이 관절 기준(웅크림은 몸이 옆으로 옮겨짐)
        LG.plant("B" + s, Vector((x, hip.y - LOAF_HIND_FWD, t0.z + LOAF_HIND_LIFT)), foot_pitch=LOAF_FOOT)


def _loaf_place():
    """배 · 접은 다리 털(아랫다리 뺀 몸)이 땅에 — 털은 LOAF_SQUASH 만큼 눌림. 아랫다리는 IK 로 땅 위 정한 높이에 놓여 몸 높이와 상관없다
    (아랫다리까지 넣으면 되풀이마다 몸만 올라가 배가 9.5 cm 떴다) — 아랫다리 높이는 LOAF_ELBOW_Z · SIT_FOOT 로 맞춘다."""
    rs = rest_sets()
    dz = place_dz(lambda: loaf_body(0.0), loaf_legs, sink=LOAF_SQUASH)
    loaf_body(0.0)
    move("root", dz=dz)
    loaf_legs()
    print(f"[act] 식빵 몸 내림 {dz * 100:.1f} cm · 배 {low_z(rs['nonleg']) * 1000:.0f} mm · 다리 가장 낮은 {low_z(rs['leg']) * 1000:.0f} mm · "
          f"아랫다리 {low_z(np.setdiff1d(rs['leg'], rs['seat'])) * 1000:.0f} mm")
    reset()
    return dict(dz=dz)


def belly_pose(t):
    global LOAF
    if LOAF is None:
        LOAF = _loaf_place()
    loaf_body(t)
    move("root", dz=LOAF["dz"])
    loaf_legs()
    W = arm.matrix_world
    bpy.context.view_layer.update()
    P0 = W @ pb[TAIL[0]].head
    Q0 = Vector((0.0, P0.y + LOAF_TAIL[0], 0.0))
    C = Vector((0.0, Q0.y - LOAF_TAIL[1], 0.0))  # 엉덩이 뒤에서 몸 옆으로 — 몸통 옆을 따라 앞으로(밑동 → 땅을 10 cm 뒤로 길게: 5 cm 는 꼬리 털이 찢어졌다)
    tail_follow(tail_ground_path(Q0, C, LOAF_TAIL_SIDE, phi_end=LOAF_TAIL[2], drop_k=LOAF_TAIL[3]))
    tail_volume(0.0)
    fins_flat()
    ears(droop=0.8)
    eyes(1.0)
    if not wings_drape("SleepBelly"):
        wings(fold=1.0, lift=LOAF_WING)
    mouth(smile=0.35)


def SleepBelly(t):
    belly_pose(t)
    whisk(t, 0.8)


# 웅크려 자기(고양이 말아 자기 — rest-poses.md 「잠」 nQ-N · x2BW): 식빵처럼 배를 깔고 네 다리를 몸 밑에 접은 채 등을 옆으로 둥글게 말아(CURL_SIDE)
# 머리가 뒷다리 · 꼬리 쪽으로 돌아와 땅에 얹히고, 꼬리는 땅 위로 몸 바깥을 돌아 코 앞을 감싼다(끝이 턱 밑). 몸 가운데는 쉰 자세 자리로 되돌린다.
# 첫 시험(옆으로 85° 눕혀 등을 앞뒤로 말기)은 몸이 서거나 날개가 들려 공이 읽히지 않았고, 다리를 각도로 접으니 앞발이 땅에 5 cm 묻히고 뒷발은 13 cm 떴다.
# 예전 판(배를 깔고 옆으로만 140° 휨 · 고개 85° 돌림 · 다리 각도 접기)은 다리 털이 7 cm 땅에 묻히고 귀 · 목 털이 찢어졌다.
CURL_ROLL = float(os.environ.get("GEMEW_CURL_ROLL", "-8"))  # 몸 굴림(− = 왼옆구리가 조금 위 — 말린 안쪽(오른쪽)으로 기댐)
CURL_SIDE = float(os.environ.get("GEMEW_CURL_SIDE", "-34"))  # 등 옆 휨 바탕(도, − = 오른쪽으로 말림) — −13 은 찢어짐 0 이지만 앞에서 보면 말린 자세가 아니었다
CURL_DIST = [float(x) for x in os.environ.get("GEMEW_CURL_DIST", "1.6,0.95,0.55,0.55").split(",")]  # 휨 나눔(spine.005 · 006 · 007 · 008)
CURL_SH = [float(x) for x in os.environ.get("GEMEW_CURL_SH", "25,0").split(",")]  # 바깥(왼) 어깨뼈 되돌림: 옆 · 앞뒤(도)
CURL_NECK = float(os.environ.get("GEMEW_CURL_NECK", "45"))  # 목 밑동 숙임
CURL_HEAD = [float(x) for x in os.environ.get("GEMEW_CURL_HEAD", "20,-62,-10").split(",")]  # 고개 숙임 · 돌림 · 기울임
CURL_FACE = [float(x) for x in os.environ.get("GEMEW_CURL_FACE", "-172,22,14,78").split(",") if x]  # 머리 세상 방향 · 숙임 · 기울임 · 목덜미 숙임(비면 CURL_HEAD)
CURL_SQUASH = float(os.environ.get("GEMEW_CURL_SQUASH", "0.002"))
CURL_WING = [float(x) for x in os.environ.get("GEMEW_CURL_WING", "-65,0").split(",")]  # 접은 날개 눌러 내림 · 왼(위) 날개 더 내림(도) — 가슴이 숙여(CURL_NECK) 날개가 같이 들려 −30 은 부채처럼 섰다
CURL_TAIL = [float(x) for x in os.environ.get("GEMEW_CURL_TAIL", "0.05,290").split(",")]  # 꼬리 고리: 밑동에서 바깥으로(m) · 끝 각
CURL_BREATH_K = 1.0  # 72 f(3 s) 에 한 번 = 20 회/분(잠 중앙값 21 회/분 — 되풀이 길이 안에 정수 번)
CURL = None


def curl_body(t):
    rot("root", roll=CURL_ROLL)
    rot("spine.004", pitch=LOAF_PITCH)
    for nm, k in zip(BACK, CURL_DIST):
        rot(nm, yaw=CURL_SIDE * k)
    breathe(t, 2.2, CURL_BREATH_K, lift=True)
    rot("spine.008", pitch=CURL_NECK, yaw=CURL_SIDE * CURL_DIST[3])
    rot("shoulder.L", yaw=CURL_SH[0], pitch=CURL_SH[1])
    if CURL_FACE:
        head_world(*CURL_FACE)
    else:
        look(pitch=CURL_HEAD[0], yaw=CURL_HEAD[1], tilt=CURL_HEAD[2])


def curl_legs():
    loaf_legs(heading("spine.006", "spine.008"))


def _curl_place():
    """몸 가운데(몸통 정점 평균)를 쉰 자세 앞뒤 · 좌우 자리로, 높이는 다리까지 모든 몸 정점이 땅에(털 눌림 CURL_SQUASH)."""
    reset()
    curl_body(0.0)
    co = posed_points()
    d = _rest[TORSOV].mean(0) - co[TORSOV].mean(0)
    dz = place_dz(lambda: (curl_body(0.0), move("root", dx=float(d[0]), dy=float(d[1]))), curl_legs, key="all", sink=CURL_SQUASH, dz0=-0.12)
    print(f"[act] 웅크림 몸 옮김 옆 {d[0] * 100:.1f} · 앞뒤 {d[1] * 100:.1f} · 높이 {dz * 100:.1f} cm")
    return dict(dx=float(d[0]), dy=float(d[1]), dz=dz)


def curl_pose(t):
    global CURL
    if CURL is None:
        CURL = _curl_place()
    curl_body(t)
    move("root", dx=CURL["dx"], dy=CURL["dy"], dz=CURL["dz"])
    curl_legs()
    W = arm.matrix_world
    bpy.context.view_layer.update()
    co_c = W @ pb["spine.006"].head  # 고리 가운데 어림
    P0 = W @ pb[TAIL[0]].head
    nose = W @ pb[HEAD].tail
    C = Vector((co_c.x, co_c.y, 0.0))
    Q0 = Vector((P0.x, P0.y, 0.0)) + (Vector((P0.x, P0.y, 0.0)) - C).normalized() * CURL_TAIL[0]
    v0, v1 = Q0 - C, Vector((nose.x, nose.y, 0.0)) - C
    side = 1.0 if v0.x * v1.y - v0.y * v1.x < 0 else -1.0  # 꼬리는 머리 쪽으로 도는 방향
    tail_follow(tail_ground_path(Q0, C, side, phi_end=CURL_TAIL[1]))
    tail_volume(0.0)
    fins_flat()
    ears(droop=1.0)
    eyes(1.0)
    if not wings_drape("SleepCurl"):
        wings(fold=1.0, lift=CURL_WING[0])
        for k in (1, 2, 3):
            rot(f"wing{k}.L", roll=CURL_WING[1])
    mouth(smile=0.3)


def SleepCurl(t):
    curl_pose(t)


def carry_head(a=1.0):
    look(pitch=-8 * a)
    mouth(jaw=4 * a)
    ears(perk=0.3 * a)


HEAD_DOWN = [float(x) for x in os.environ.get("GEMEW_HEAD_DOWN", "47,0.08,-0.18,-0.35,-0.03,7").split(",")]  # 가슴 숙임(도) · 목 세 마디 아래 기울기 · 몸 내림(m) · 허리 숙임
STARTLE_TAIL = [float(x) for x in os.environ.get("GEMEW_STARTLE_TAIL", "0.1,0.4,0.5,0.0").split(",")]  # 밑동 들기 · 가운데 더 들기 · 부풀림 · 마디 늦음


def head_down(a):
    """입이 앞발 앞 땅에 닿게: 앞다리를 굽혀 가슴을 낮추고 목을 앞 · 아래로 뻗는다(목을 숙이기만 하면 턱이 가슴에 묻힌다)."""
    rot("spine.004", pitch=HEAD_DOWN[5] * a)
    rot("spine.008", pitch=HEAD_DOWN[0] * a)
    for nm, z in zip(("spine.009", "spine.010", "spine.011"), HEAD_DOWN[1:4]):
        aim(nm, (0, -1, z), a)
    for s, sg in SIDES:
        rot(f"front_thigh.{s}", pitch=42 * a)
        rot(f"front_shin.{s}", pitch=-62 * a)
        rot(f"front_foot.{s}", pitch=18 * a)
        rot(f"thigh.{s}", pitch=-12 * a)
        rot(f"shin.{s}", pitch=10 * a)
    root(dz=HEAD_DOWN[4] * a)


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
    walk_core(t, "carry")
    carry_head(1.0)
    tail(t, curl=26, sway=5, up=16, bounce=5, kb=2, phb=0.15)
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
    tail(t, curl=30, sway=2, up=18, k=2, ramp=lambda x: seg(x, 0.0, 0.25))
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


GREET_LAG = float(os.environ.get("GEMEW_GREET_LAG", "0.012"))  # 마디마다 늦음(동작 몫)
GREET_TAIL = [float(x) for x in os.environ.get("GEMEW_GREET_TAIL", "105,-30,105").split(",")]  # 든 각 · 말기(음수 = S 자 펴기) · 끝 3 마디 앞 갈고리(도)


def Greet(t):
    """반가움(rest-poses.md 「반기기」 QpkS · ezWk · A9Tp): 꼬리를 세우고 끝 1/5 을 앞으로 갈고리(물음표), 귀 앞으로 →
    머리를 밀어 올림(턱 듦 · 눈 감음 0.35 ~ 0.65, 주인 손에 비비는 「머리 박치기」) → 천천히 눈 가늘게(0.75 ~ 1.0, 다 감지 않음).
    꼬리 끝 떨림은 0.1 ~ 0.3 s 덩어리로 끝 세 마디만. 마디마다 늦음은 작게(0.012 — 0.03 은 찢어짐이 늘었다)."""
    a = seg(t, 0.0, 0.3)
    n = len(TAIL)
    # 꼬리 = 바탕 층(tail_base_layer — 갤럽의 든 꼬리와 같은 식: 든 각을 앞 5 마디에 나눔) 을 가만히 → 세움으로 마디마다 늦게 섞고,
    # 끝 3 마디에 앞으로 갈고리를 세운 뒤에 더한다. aim 으로 겨누던 판은 자식이 부모가 돈 만큼 더 돌아 올라가는 도중 꼬리가 더 말리고
    # 굵은 털 마디(spine — 털 반지름 8.9 cm)가 찢어졌다(3.0 ~ 3.8 배)
    idle = tail_base_layer(curl=12.0, up=4.0)
    up = tail_base_layer(curl=GREET_TAIL[1], up=4.0 + GREET_TAIL[0], spread=5)
    for i, nm in enumerate(TAIL):
        ai = seg(t - GREET_LAG * i, 0.0, 0.3)
        ah = seg(t - GREET_LAG * i, 0.12, 0.38) if i >= n - 3 else 0.0
        rot(nm, pitch=idle[i] + (up[i] - idle[i]) * ai + GREET_TAIL[2] / 3 * ah)
    q = seg(t, 0.3, 0.38) * (1 - seg(t, 0.52, 0.6)) + seg(t, 0.8, 0.86) * (1 - seg(t, 0.95, 1.0))  # 떨림 덩어리 둘
    for i, nm in enumerate(TAIL[-3:]):
        rot(nm, yaw=a * (1.5 + 4.0 * q) * wave(t, 12, -0.08 * i))
    tail_volume(0.0)
    bunt = seg(t, 0.35, 0.45) * (1 - seg(t, 0.6, 0.72))
    rot("spine.008", pitch=-6 * bunt)
    look(pitch=-6 * a - 14 * bunt, tilt=6 * a * wave(t, 1) + 10 * bunt)
    ears(perk=0.8 * a * (1 - 0.6 * bunt), back=0.25 * bunt)
    mouth(smile=0.7 * a)
    blink = seg(t, 0.75, 0.82) * (1 - seg(t, 0.93, 1.0))  # 천천히 눈 가늘게 — 다 감지 않음(0.75)
    eyes(max(bunt, 0.75 * blink))
    wings_sweep(1.0, lift=4 * a)
    breathe(t, 1.0, 2)


def Startle(t):
    """놀람 — 꼬리를 크게 부풀리고(굵기 +45 %) 등을 조금 둥글게, 귀 뒤로 · 날개 펴짐 · 눈 크게."""
    a = seg(t, 0.0, 0.15)
    n = len(TAIL)
    for i, nm in enumerate(TAIL):  # 위로 둥글게 휜 「병솔」 꼬리
        u = i / (n - 1)
        aim(nm, (0.0, 0.85 - 1.3 * u, STARTLE_TAIL[0] + STARTLE_TAIL[1] * math.sin(math.pi * min(u * 1.2, 1.0))), seg(t - STARTLE_TAIL[3] * i * TK, 0.0, 0.2))
    tail_volume(STARTLE_TAIL[2] * a)
    for nm in BACK:
        rot(nm, pitch=-5 * a)
    rot("spine.004", pitch=4 * a)
    ears(back=0.7 * a)
    eyes(-0.3 * a)
    wings_sweep(1.0 - 0.9 * a, lift=18 * a)
    root(dz=0.01 * a)


# ── 날기 ────────────────────────────────────────
# 날개 박자: 위 · 가운데 · 아래 날개가 1/3 박씩 늦게 내리친다(앞에서 뒤로 흐르는 물결 — 잠자리처럼 셋이 엇갈려 떠 있기가 흔들리지 않음).
# 몸은 위 날개가 내리칠 때 조금 오른다. 날개 각은 wings_sweep 의 lift(+ 위로).
FLAP_PHASE = (0.0, 1.0 / 3.0, 2.0 / 3.0)


def flap(t, beats, amp, open_=0.1, bias=8.0):
    """t(0 ~ 1) 동안 beats 번 날갯짓. 내리치기가 빠르고(앞 40 %) 올리기가 느리게."""
    def lf(kk):
        p = (t * beats - FLAP_PHASE[kk - 1]) % 1.0
        down = p < 0.4
        v = math.cos(math.pi * p / 0.4) if down else -math.cos(math.pi * (p - 0.4) / 0.6)
        return bias + amp * v
    wings_sweep(open_, delay=lf)
    for s, sg in SIDES:  # 귀 막이 바람에
        rot(f"ear_membrane.{s}", yaw=sg * 5 * wave(t, beats, 0.2))


def body_air(t, beats, height, bob=0.012):
    root(dz=height + bob * math.sin(2 * math.pi * (t * beats - 0.1)))


def legs_hang(a=1.0):
    """떠 있을 때 다리: 앞다리는 조금 앞으로 늘어뜨리고 발목을 굽힘, 뒷다리는 뒤로 늘어뜨리고 발끝이 아래."""
    for s, sg in SIDES:
        rot(f"front_thigh.{s}", pitch=-12 * a)
        rot(f"front_shin.{s}", pitch=-12 * a)   # 팔꿈치 굽힘 = 아래팔이 앞으로(예전 +28 은 팔꿈치를 반대로 젖혔다)
        rot(f"front_foot.{s}", pitch=45 * a)
        rot(f"thigh.{s}", pitch=22 * a)
        rot(f"shin.{s}", pitch=-12 * a)
        rot(f"foot.{s}", pitch=40 * a)


# 날 때 뒷다리(기준서 4-2 ⑦ 「뒤로 뻗어 꼬리와 한 줄 — 수직에서 ≥ 45° 뒤」, 메인 12-03 「허벅지 30 ~ 35°」 → 찢어짐 0 이 먼저라 15°): 허벅지는 조금만 뒤로 돌리고 무릎 · 뒷발목을 펴서
# 발끝을 더 뒤로 보낸다. 허벅지를 다 뒤로(예전 HIND_BACK 1)는 늘어진 배 털이 허벅지에 통째로 끌려 늘음 4.33, 반만(47°)도 3.58 이었다 —
# 배 털을 끄는 것은 허벅지 돎이고 정강이 · 발은 털 밖이라 펴도 배가 덜 끌린다. 각은 수직 아래에서 뒤(+Y)로(도)
FLY_THIGH = float(os.environ.get("GEMEW_FLY_THIGH", "15"))  # 30 · 27 · 24 는 허벅지 털 찢어짐 2 ~ 4(앞으로 날기 · 활공), 20 은 활공만 2, 15 에서 둘 다 0
FLY_SHIN = float(os.environ.get("GEMEW_FLY_SHIN", "84"))
FLY_FOOT = float(os.environ.get("GEMEW_FLY_FOOT", "80"))  # 정강이보다 작게(뒷발목 꼭지는 뒤 — 발이 정강이보다 위로 가면 반대 꺾임)


def _back_dir(deg):
    """몸(root) 기준 수직 아래에서 뒤로 deg — 활공은 몸을 ±6° 굴려, 세상 기준으로 겨누면 다리가 몸에 대해 비틀려 허벅지 털이 찢어졌다."""
    r = math.radians(deg)
    bpy.context.view_layer.update()
    rb = pb["root"]
    R = (arm.matrix_world @ rb.matrix @ rb.bone.matrix_local.inverted()).to_3x3()
    return tuple(R @ Vector((0.0, math.sin(r), -math.cos(r))))


def legs_tuck_fly(a=1.0):
    """앞으로 날 때: 앞다리를 가슴 밑으로 접고, 뒷다리를 뒤로 뻗어 꼬리와 한 줄(허벅지 FLY_THIGH · 정강이 FLY_SHIN · 발 FLY_FOOT)."""
    for s, sg in SIDES:
        aim(f"front_thigh.{s}", (0, 0.45, -1), a)
        aim(f"front_shin.{s}", (0, -0.7, -0.5), a)   # 팔꿈치 꼭지는 뒤 — 아래팔은 앞 · 아래로 접는다(예전 뒤로 = 반대 꺾임 +29°)
        aim(f"front_foot.{s}", (0, 0.3, -1), a)      # 앞발목 굽힘 = 발이 뒤로
        aim(f"thigh.{s}", _back_dir(FLY_THIGH), a)
        aim(f"shin.{s}", _back_dir(FLY_SHIN), a)
        aim(f"foot.{s}", _back_dir(FLY_FOOT), a)
        aim(f"toe.{s}", _back_dir(FLY_FOOT + 10), a)  # 발바닥이 뒤 · 위를 봄(고양이 도약 공중의 뻗은 뒷발)


# 날기 꼬리(기준서 4-2 ① ② ⑧, 메인 12-03): 바탕 = 등 선을 이어 뒤로(밑동 −5 ~ +5°) · 끝 1/4 만 살짝 위, 든 각은 앞 여러 마디에 나눔(TAIL_BASE["fly"]).
# 흔들림 층 = 날갯짓마다 몸과 반대로 — 내리치기(위 날개 0 ~ 0.4 박, 가운데 0.2)에 밑동 위로, 올려치기에 아래로, 끝은 1/4 박 늦게(물결),
# 좌우는 한 바퀴에 한 번 작게(늘 같은 모양 아님 — ⑧). 사슬 흉내(TAIL_DYN)는 쓰지 않는다 — 예전 날기 꼬리는 사슬이 끝을 말아 꼬리 늘음 4.33
FLY_TP = [float(x) for x in os.environ.get("GEMEW_FLY_TP", "7,16,0.2,0.3").split(",")]  # 위아래 밑동 · 끝 쌓인 폭(도) · 밑동 가장 위(박) · 끝 늦음(박)
FLY_TW = [float(x) for x in os.environ.get("GEMEW_FLY_TW", "2,8,0.25").split(",")]  # 좌우 밑동 · 끝(도, 한 바퀴 한 번) · 끝 늦음(바퀴)
GLIDE_TP = [float(x) for x in os.environ.get("GEMEW_GLIDE_TP", "2,6,0.0,0.25").split(",")]  # 활공 — 1 초 한 번 느린 위아래(⑧)


def tail_fly_layer(t, beats, tp, tw, yaw_k=1):
    """날기 꼬리 흔들림 층: 마디마다 (위아래, 좌우) 더하는 각(도) — 쌓인 각의 차이로(걷기 층과 같은 꼴)."""
    n = len(TAIL)
    out = []
    prev_p, prev_y = 0.0, 0.0
    for i in range(n):
        u = i / (n - 1)
        pa = (tp[0] + (tp[1] - tp[0]) * u ** 1.2) * math.cos(2 * math.pi * (beats * t - tp[2] - tp[3] * u))
        yw = TAIL_RSIGN * (tw[0] + (tw[1] - tw[0]) * u ** 1.4) * math.cos(2 * math.pi * (yaw_k * t - tw[2] * u))
        out.append((pa - prev_p, yw - prev_y))
        prev_p, prev_y = pa, yw
    return out


FLY_H = float(os.environ.get("GEMEW_FLY_H", "0.6"))  # 날 때 몸 높이(m) — 떠 있기 · 앞으로 날기 · 활공 · 뛰어오르기 끝 · 내려앉기 처음이 같게(게임 섞기 0.2 s)
HOVER_PITCH = float(os.environ.get("GEMEW_HOVER_PITCH", "-22"))  # 떠 있기 몸 세움(뿌리 숙임 도, − = 코가 위) — 기준서 4-2 ④ +20 ~ 35°
HOVER_TP = [float(x) for x in os.environ.get("GEMEW_HOVER_TP", "10,22,0.2,0.45").split(",")]  # 앞뒤(위아래) 밑동 · 끝 쌓인 폭 · 밑동 가장 위(박) · 끝 늦음(박)
HOVER_TW = [float(x) for x in os.environ.get("GEMEW_HOVER_TW", "1.5,5,0.15").split(",")]  # 좌우 느린 균형 밑동 · 끝(도, 1 s 한 번) · 끝 늦음


def Hover(t):
    """떠 있기(1 s 되풀이 · 기준서 4-2 ④): 날개 여섯이 1/3 박씩 엇갈려 초당 4 번, 몸을 세우고(HOVER_PITCH) 머리는 앞을 봄,
    다리 늘어뜨림, 꼬리는 아래 뒤로 늘어뜨려 날갯짓마다 크게 앞뒤로(내리치기에 위) · 좌우로 느리게 균형."""
    _rs()
    beats = 4
    body_air(t, beats, FLY_H)
    root(pitch=HOVER_PITCH)
    look(pitch=-0.9 * HOVER_PITCH, yaw=6 * wave(t, 1))
    legs_hang()
    flap(t, beats, 34)
    tail_gait(t, "hover", tail_fly_layer(t, beats, HOVER_TP, HOVER_TW))
    ears(perk=0.3)
    whisk(t, 2)


FLY_BEATS = 3  # 2 단계: 16 f 에 세 번 = 초당 4.5 번(800 cm/s 기준 — 날개 끝 쓸림 0.53 m 로 Strouhal 0.3, 650 ~ 950 은 재생 배율 0.81 ~ 1.19)


def FlyForward(t):
    """앞으로 날기(16 f · 0.67 s 되풀이 · 초당 4.5 번 — 800 cm/s 기준): 몸은 거의 수평(코 조금 아래), 머리는 앞을 보고,
    앞다리는 가슴 밑으로 접어 발을 뒤로, 뒷다리는 뒤로 뻗음, 내리칠 때 몸이 오름, 꼬리는 뒤로 흐르는 방향타."""
    global TAIL_RSIGN
    if TAIL_RSIGN is None:
        TAIL_RSIGN = _tail_right_sign()
    beats = FLY_BEATS
    body_air(t, beats, FLY_H, bob=0.014)
    rot("spine.004", pitch=10)
    look(pitch=-6)
    legs_tuck_fly()
    ft = float(os.environ.get("GEMEW_FRONT_TUCK", "0.0"))  # 아래팔을 가슴 밑으로 더 접기 — 늘음 2.82 → 2.90(0.5) · 3.10(1.0)이라 끔
    for s, sg in SIDES:  # 앞발을 가슴 밑으로 — 아래팔을 위 · 뒤로 접어 발이 앞으로 늘어지지 않게(2 단계 — 예전 앞발이 앞 아래로 늘어짐)
        aim(f"front_shin.{s}", (0, -0.35, 0.55), ft)
        aim(f"front_foot.{s}", (0, 0.6, -0.2), ft)
    flap(t, beats, 36, open_=0.25, bias=0)  # 44 · bias 4 는 올려칠 때 위 날개가 머리 위에서 엇갈렸다
    tail_gait(t, "fly", tail_fly_layer(t, beats, FLY_TP, FLY_TW))
    ears(back=0.4)


def Glide(t):
    """활공(2 s 되풀이): 날개를 활짝 펴고 조금 위로(이면각), 아주 느린 흔들림 · 몸이 좌우로 살짝 기울음, 꼬리는 뒤로 곧게."""
    global TAIL_RSIGN
    if TAIL_RSIGN is None:
        TAIL_RSIGN = _tail_right_sign()
    body_air(t, 1, FLY_H, bob=0.01)
    rot("spine.004", pitch=8)
    look(pitch=-10, tilt=-4 * wave(t, 1))
    rot("root", roll=6 * wave(t, 1))
    legs_tuck_fly()
    wings_sweep(0.0, lift=10 + 3 * wave(t, 2))
    for s, sg in SIDES:
        rot(f"ear_membrane.{s}", yaw=sg * 3 * wave(t, 3, 0.1))
    tail_gait(t, "fly", tail_fly_layer(t, 2, GLIDE_TP, [FLY_TW[0], FLY_TW[1] * 0.6, FLY_TW[2]]))
    ears(back=0.5)


def leg_mix(w_tuck, w_hang):
    """다리 뼈만: 지금 자세(웅크려 디딤) → 날기 접음(legs_tuck_fly) 을 w_tuck, 그다음 떠 있기 늘어뜨림(legs_hang)을 w_hang 만큼 — 자세끼리 섞는다."""
    if w_tuck <= 0 and w_hang <= 0:
        return
    cur = {n: pb[n].rotation_quaternion.copy() for n in LEG_BONES}
    legs_tuck_fly(1.0)
    tk = {n: pb[n].rotation_quaternion.copy() for n in LEG_BONES}
    for n in LEG_BONES:
        pb[n].rotation_quaternion = Quaternion()
    legs_hang(1.0)
    hg = {n: pb[n].rotation_quaternion.copy() for n in LEG_BONES}
    for n in LEG_BONES:
        q = cur[n].slerp(tk[n], w_tuck) if cur[n].dot(tk[n]) >= 0 else cur[n].slerp(-tk[n], w_tuck)
        h = hg[n] if q.dot(hg[n]) >= 0 else -hg[n]
        pb[n].rotation_quaternion = q.slerp(h, w_hang)


def TakeOff(t):
    """뛰어오르기(1 s 한 번 · 기준서 3-2 ⑧ · 4-2 ⑤): 웅크려 겨눔(0 ~ 0.25 — 꼬리를 위 · 뒤로 둥글게) → 박참(뒷다리 뒤로 뻗고 꼬리는 등 선을 이어
    뒤로 곧게) → 첫 내리치기부터 날갯짓 · 꼬리 출렁 → 떠 있기(끝 = Hover 첫 자세). 처음 = 가만히 첫 자세."""
    _rs()
    I, H = pose_of("Idle"), pose_of("Hover")
    crouch = seg(t, 0.0, 0.22) * (1 - seg(t, 0.22, 0.32))
    up = seg(t, 0.25, 1.0)
    upright = seg(t, 0.3, 0.9)
    for s, sg in SIDES:
        rot(f"front_thigh.{s}", pitch=20 * crouch)
        rot(f"front_shin.{s}", pitch=-30 * crouch)
        rot(f"thigh.{s}", pitch=-25 * crouch)
        rot(f"shin.{s}", pitch=35 * crouch)
        rot(f"foot.{s}", pitch=-12 * crouch)
    x = min(1.0, max(0.0, (t - 0.30) / 0.62))
    rise = 1.0 - (1.0 - x) ** 2.5  # 박차는 순간 가장 빠르고 떠 있기 높이에서 멈춤
    root(dz=-0.03 * crouch + FLY_H * rise, pitch=4 * crouch + HOVER_PITCH * upright)
    # 공중 접음 동안 허리(spine.004)를 앞으로 날기처럼 10° — 뒷다리 겨눔은 몸(root) 기준이라 허리를 안 굽히면 허벅지가 골반에 대해 10° 더 뒤로(찢어짐 4)
    rot("spine.004", pitch=10 * seg(t, 0.38, 0.50) * (1 - seg(t, 0.58, 0.92)))
    look(pitch=-6 * crouch - 0.9 * HOVER_PITCH * upright)
    plant_all(1.0 - seg(t, 0.30, 0.36))  # 박찰 때까지 디딘 발 고정(다리가 펴지며 발끝으로 밂)
    leg_mix(seg(t, 0.38, 0.50), seg(t, 0.58, 0.92))  # 발을 다 뗀 뒤(몸 6 cm 위)부터 뒷다리 접음 — 땅 가까이 쓸면 발끝이 13 mm 팠다
    if t < 0.25:
        wings_sweep(1.0 - 0.9 * seg(t, 0.0, 0.25), lift=20 * seg(t, 0.1, 0.25))
    else:
        flap(t, 3, 44 - 10 * up)
    f = seg(t, 0.25, 0.6)  # 첫 내리치기부터 출렁
    layer = tail_fly_layer(t, 3, [HOVER_TP[0] * f, HOVER_TP[1] * f, HOVER_TP[2], HOVER_TP[3]], [HOVER_TW[0] * f, HOVER_TW[1] * f, HOVER_TW[2]])
    if t < 0.24:
        tail_gait(t, "idle", layer, "aim", seg(t, 0.02, 0.2))
    elif t < 0.5:
        tail_gait(t, "aim", layer, "fly", seg(t, 0.24, 0.34))
    else:
        tail_gait(t, "fly", layer, "hover", seg(t, 0.5, 0.95))
    ears(perk=0.5)
    put(I, 1.0 - seg(t, 0.0, 0.12))
    put(H, seg(t, 0.88, 1.0))


# 제동 때 떠 있기보다 더 세움(도). 메인 12-03: 14(떠 있기 22 + 14 = 36 — 머리 ~ 꼬리 끝이 한 줄로 서 「공중에 막대처럼 선 고양이」) → 6.
# 검사(gemew_join_check [pose]): 보이는 등 선 ≤ 떠 있기 + 8° · 프레임당 기울기 변화 ≤ 10° · 머리 ~ 꼬리 끝 직선이 수직에서 ≥ 35°
BRAKE_PITCH = float(os.environ.get("GEMEW_BRAKE_PITCH", "6"))
LAND_KICK = [float(x) for x in os.environ.get("GEMEW_LAND_KICK", "10,24,2.0,0.4,0.1").split(",")]  # 닿은 뒤 꼬리 위 · 뒤로 한 번 출렁(밑동 · 끝 도 · Hz · 감쇠비 · 끝 늦음 s)
LAND_NOSE = float(os.environ.get("GEMEW_LAND_NOSE", "10"))  # 닿기 전 숙임(도, 코 아래) — 앞발이 먼저 닿게
LAND_HIND_UP = float(os.environ.get("GEMEW_LAND_HIND_UP", "0.06"))  # 앞발이 닿을 때 뒷발이 남는 높이(m)
LAND_TAIL_LAG = float(os.environ.get("GEMEW_LAND_TAIL_LAG", "0.08"))  # 꼬리 바탕을 바꿀 때 끝이 밑동보다 늦는 몫(동작 시간 몫) — 밑동이 끝을 이끈다


def lagged(t, a, b, lag):
    """마디마다 섞는 몫 — 밑동은 a ~ b, 끝 마디는 lag 만큼 늦게."""
    n = len(TAIL)
    return [seg(t, a + lag * i / (n - 1), b + lag * i / (n - 1)) for i in range(n)]


def plant_legs(front_w, hind_w, up=0.0, hind_up=0.0):
    """앞 · 뒷다리를 따로 쉰 자리(위로 up · 뒷다리는 hind_up 더)에 고정(내려앉기 — 앞발 먼저)."""
    for leg, L in LG.legs.items():
        w = front_w if L["front"] else hind_w
        if w <= 0:
            continue
        fk = {n: pb[n].rotation_quaternion.copy() for n in L["chain"]}
        LG.plant(leg, L["toe0"] + Vector((0.0, 0.0, up + (0.0 if L["front"] else hind_up))))
        if w < 1:
            for n in L["chain"]:
                pb[n].rotation_quaternion = fk[n].slerp(pb[n].rotation_quaternion, w)


def Land(t):
    """내려앉기(1.5 s 한 번 · 기준서 4-2 ⑥ · 3-2 ⑨): 떠 있기(처음 = Hover 첫 자세)로 날갯짓하며 내려와(0 ~ 0.66) 마지막에 몸을 더 세우고
    꼬리를 내리되 끝은 말아 둠(제동 0.08 ~ 0.40, 높이에서), 몸을 천천히 숙여(코 아래 — 프레임당 10° 안) 앞다리를 디딜 자리 위로 뻗고 앞발 먼저(0.58) ·
    뒷발 0.1 s 뒤(0.68) 닿음, 눌렸다가
    꼬리가 위 · 뒤로 한 번 출렁, 날개를 접고 가만히(끝 = 가만히 첫 자세)."""
    _rs()
    I, H = pose_of("Idle"), pose_of("Hover")
    T = ACTIONS["Land"][0] / FPS
    down = ease(seg(t, 0.0, 0.58))
    brake = seg(t, 0.08, 0.22) * (1 - seg(t, 0.26, 0.40))
    reach = seg(t, 0.40, 0.54)
    squash = seg(t, 0.62, 0.72) * (1 - seg(t, 0.72, 0.92))
    air = 1 - seg(t, 0.56, 0.68)
    pitch = HOVER_PITCH * (1 - seg(t, 0.24, 0.48)) - BRAKE_PITCH * brake + LAND_NOSE * seg(t, 0.34, 0.52) * (1 - seg(t, 0.64, 0.86))
    # 몸을 세우면(코 위) 뿌리(몸 가운데 아래) 뒤의 엉덩이 · 뒷발이 내려가 땅을 팠다(149 mm) — 세운 만큼 올림
    lift = (Y_HIP - Y_ROOT + 0.03) * math.sin(math.radians(max(0.0, -pitch))) * air
    hz = FLY_H * (1 - down) + lift
    root(dz=hz + 0.012 * air * math.sin(2 * math.pi * (t * 6 - 0.1)) - 0.02 * squash, pitch=pitch)
    look(pitch=-0.9 * pitch + 6 * squash)
    legs_hang(air * (1 - reach))
    for s, sg in SIDES:  # 닿으면 눌림
        rot(f"front_shin.{s}", pitch=-22 * squash)
        rot(f"thigh.{s}", pitch=-18 * squash)
        rot(f"shin.{s}", pitch=26 * squash)
    if t < 0.72:
        flap(t, 6, 34 + 14 * brake, open_=0.1)
    else:
        wings_sweep(seg(t, 0.72, 1.0), lift=8 * (1 - seg(t, 0.72, 1.0)))
    # 날갯짓 출렁은 제동에 들며 반으로(꼬리를 균형추로 잡고 있음), 숙일 때 사라짐
    f = (1 - 0.5 * seg(t, 0.0, 0.16)) * (1 - seg(t, 0.30, 0.46))
    layer = tail_fly_layer(t, 6, [HOVER_TP[0] * f, HOVER_TP[1] * f, HOVER_TP[2], HOVER_TP[3]], [HOVER_TW[0] * f, HOVER_TW[1] * f, HOVER_TW[2]], yaw_k=1)
    if t < 0.32:  # 제동: 밑동이 먼저 · 끝이 늦게(LAND_TAIL_LAG)
        tail_gait(t, "hover", layer, "brake", lagged(t, 0.06, 0.22, LAND_TAIL_LAG))
    else:  # 숙이며 꼬리를 들어 앞 쏠림을 받음(몸이 낮을 때 내린 꼬리는 땅을 판다)
        tail_gait(t, "brake", layer, "idle", lagged(t, 0.34, 0.56, LAND_TAIL_LAG))
    tail_kick((t - 0.60) * T, *LAND_KICK, k=1.0 - seg(t, 0.9, 1.0))
    ears(perk=0.3)
    # 닿기 전 다리를 디딜 자리 바로 위로 뻗어 몸과 함께 수직으로 내려옴(앞으로 내밀었다 끌어오면 앞발이 닿은 뒤 4.4 cm 미끄러졌다) —
    # 앞발 먼저 닿고(0.58) 뒷발은 LAND_HIND_UP 위에 남았다가 0.68
    extra = 0.0
    if t < 0.56:
        extra = max(0.0, 0.003 - float(np.percentile(posed_points()[BODYV, 2], 0.05)))  # 다리 포함(lowest_z 는 마지막 grounded 의 몸통만)
        if extra > 0:
            root(dz=extra)
    plant_legs(seg(t, 0.36, 0.50), seg(t, 0.36, 0.48), max(0.0, hz) + extra, LAND_HIND_UP * (1 - seg(t, 0.58, 0.68)))
    put(H, 1.0 - seg(t, 0.0, 0.08))
    put(I, seg(t, 0.86, 1.0))


def Blink(t):
    eyes(seg(t, 0.0, 0.4) - seg(t, 0.55, 1.0))
    base_idle(0)


# ── 꼬리 균형(사용자 12-02 「날아갈때나 걸을때 꼬리로 중심을 잡는거야」) ─────────────────
# 예전 꼬리는 제 박자의 사인 물결이라 몸과 따로 「덜렁」 움직였다. 이제 꼬리는 몸에 달린 무게 사슬이다:
# 1) 동작 함수가 주는 꼬리 자세(tail() 의 말기 · 들기 · 감기)는 「꼬리가 가려는 모양」(과녁)이고,
# 2) 꼬리 마디 끝점들을 질점 사슬로 흉내 내(마디마다 용수철 · 감쇠, 길이 고정) 엉덩이가 움직이고 돌고 흔들릴 때
#    밑동 → 끝으로 늦게 퍼지는 물결 · 멈출 때 넘쳐 되돌아옴 · 돌 때 바깥으로 남음이 몸의 움직임에서 나오게 하고,
# 3) 균형추: 몸(엉덩이 ↔ 가슴 가운데)이 옆으로 쏠리거나 기울면 꼬리 과녁을 반대쪽으로(TAIL_BAL) — 고양이가 꼬리로 무게 중심을 되받는 쓰임.
# 되풀이 동작은 세 바퀴 돌려 자리 잡은 넷째 바퀴를 쓴다(첫 · 끝 프레임이 이어짐). 땅에 감는 꼬리(앉기 · 잠)는 그대로.
TAIL_DYN = os.environ.get("GEMEW_TAIL_DYN", "1") != "0"
TAIL_STIFF0 = float(os.environ.get("GEMEW_TAIL_STIFF0", "0.6"))  # 밑동 마디가 과녁 쪽으로 가는 몫(잔 걸음마다) — 끝으로 갈수록 TAIL_STIFF_TIP
TAIL_STIFF_TIP = float(os.environ.get("GEMEW_TAIL_STIFF_TIP", "0.2"))
TAIL_DAMP = float(os.environ.get("GEMEW_TAIL_DAMP", "0.4"))  # 관성 감쇠(0 = 그대로 흔들림 · 1 = 관성 없음)
TAIL_BAL = float(os.environ.get("GEMEW_TAIL_BAL", "1.5"))  # 균형추 몫: 몸 가운데 옆 쏠림 1 cm 당 꼬리 과녁을 반대로 도는 각(도)
TAIL_BAL_ROLL = float(os.environ.get("GEMEW_TAIL_BAL_ROLL", "0.8"))  # 몸 옆 기울기(도) 당 꼬리를 반대로 도는 각(도)
TAIL_SUB = 4
TAIL_DYN_SKIP = {"Walk", "Trot", "Run", "FlyForward", "Glide", "Hover", "TakeOff", "Land", "WalkStart", "WalkStop", "WalkStopR", "TurnL", "TurnR", "TurnL60", "TurnR60", "TurnL30", "TurnR30", "SitDown", "SitUp", "Sit", "SleepCurl", "SleepBelly", "Greet", "Startle", "MouthOpen", "MouthO", "MouthSmile", "Blink"}
TAIL_LOG = {}


def tail_points():
    bpy.context.view_layer.update()
    mw = arm.matrix_world
    return np.array([(mw @ pb[n].head)[:] for n in TAIL] + [(mw @ pb[TAIL[-1]].tail)[:]])


def body_balance():
    """몸 가운데(엉덩이 spine.004 머리 ↔ 가슴 spine.008 머리)의 옆 자리(m)와 등 옆 기울기(도) — 균형추 입력."""
    mw = arm.matrix_world
    h = mw @ pb["spine.004"].head
    c = mw @ pb["spine.008"].head
    side = Vector((1, 0, 0))
    b = pb["spine.006"]
    up_ = (mw.to_3x3() @ b.matrix.to_3x3() @ b.bone.matrix_local.to_3x3().inverted() @ Vector((0, 0, 1))).normalized()
    roll = math.degrees(math.atan2(up_.x, up_.z))
    return 0.5 * (h + c).dot(side), roll


def _rotate_about_z(v, deg):
    r = math.radians(deg)
    c, s_ = math.cos(r), math.sin(r)
    return np.array([c * v[0] - s_ * v[1], s_ * v[0] + c * v[1], v[2]])


def _rot_between(a, b):
    """a 를 b 로 돌리는 3 × 3(로드리게스)."""
    a = a / (np.linalg.norm(a) + 1e-12)
    b = b / (np.linalg.norm(b) + 1e-12)
    v = np.cross(a, b)
    c = float(np.dot(a, b))
    if c < -0.9999:
        return -np.eye(3)
    vx = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]])
    return np.eye(3) + vx + vx @ vx / (1 + c)


def tail_simulate(name, frames, fn, loop):
    """동작의 프레임마다 꼬리 과녁 점(동작 함수가 준 꼬리 자세 + 균형추)을 모으고 질점 사슬로 흉내 낸 점을 돌려준다(프레임 → (n+1, 3))."""
    last = max(frames, 1)
    tgt = []
    bal = []
    reset()
    bpy.context.view_layer.update()  # 새 동작을 단 뒤 첫 갱신은 앞 동작의 끝 자세를 돌려줬다(첫 프레임 꼬리 과녁이 45 cm 위 — 날기 높이)
    bpy.context.view_layer.update()
    for f in range(last + 1):
        reset()
        t = (f % frames) / frames if loop else f / last
        fn(t)
        bpy.context.view_layer.update()
        tgt.append(tail_points())
        bal.append(body_balance())
    tgt = np.array(tgt)
    if os.environ.get("GEMEW_TAIL_DUMP"):
        np.save(os.path.join(os.environ["GEMEW_TAIL_DUMP"], f"tail_{name}.npy"), tgt)
    x0 = np.mean([b[0] for b in bal])
    r0 = np.mean([b[1] for b in bal])
    # 균형추: 꼬리 밑동 둘레로 과녁 점들을 위축 둘레로 돌림(몸이 +X 로 쏠리면 꼬리는 −X 쪽 = 과녁을 반대로)
    for f in range(len(tgt)):
        dx, rl = bal[f][0] - x0, bal[f][1] - r0
        ang = TAIL_BAL * dx * 100 + TAIL_BAL_ROLL * rl  # 꼬리는 몸 뒤(+Y)로 뻗음 — 위축 + 돌림이면 끝이 −X 로
        base = tgt[f][0].copy()
        tgt[f] = np.array([base + _rotate_about_z(pt - base, ang) for pt in tgt[f]])
    # Verlet 사슬(게임 「다이내믹 본」 꼴 — 밑동부터 차례로): 관성(직전 이동 × (1 − 감쇠)) → 「흉내 낸 부모 방향에 붙인 과녁」 쪽으로
    # 굳기 몫 → 길이 고정. 처음 판(마디마다 용수철 · 감쇠를 함께 적분)은 밑동 0.1 mm 흔들림에 끝이 7.5 cm 로 커져(불안정) 버렸다
    n = tgt.shape[1] - 1
    L = np.linalg.norm(tgt[0][1:] - tgt[0][:-1], axis=1)
    u = np.arange(n + 1) / n
    st = TAIL_STIFF0 + (TAIL_STIFF_TIP - TAIL_STIFF0) * u
    x = tgt[0].copy()
    xp = x.copy()
    out = {}
    nf = frames if loop else last + 1
    cycles = 4 if loop else 1
    for cy in range(cycles):
        for f in range(nf):
            fa = tgt[f % frames] if loop else tgt[f]
            fb = tgt[(f + 1) % frames] if loop else tgt[min(f + 1, last)]
            if cy == cycles - 1:
                xx = x.copy()
                xx[0] = fa[0]
                out[f] = xx
            for ss in range(TAIL_SUB):
                a_ = (ss + 1) / TAIL_SUB
                T = fa * (1 - a_) + fb * a_
                x[0] = T[0]
                for j in range(1, n + 1):
                    vel = x[j] - xp[j]
                    xp[j] = x[j].copy()
                    x[j] = x[j] + vel * (1 - TAIL_DAMP)
                    R = np.eye(3) if j == 1 else _rot_between(T[j - 1] - T[j - 2], x[j - 1] - x[j - 2])
                    goal = x[j - 1] + R @ (T[j] - T[j - 1])
                    x[j] = x[j] + (goal - x[j]) * st[j]
                    d = x[j] - x[j - 1]
                    x[j] = x[j - 1] + d / (np.linalg.norm(d) + 1e-12) * L[j - 1]
    if loop:
        out[frames] = out[0]
    dev = max(float(np.max(np.linalg.norm(out[f] - tgt[f % frames if loop else f], axis=1))) for f in out)
    tip = [out[f][-1] for f in sorted(out)]
    TAIL_LOG[name] = dev
    print(f"[act] {name} 꼬리 사슬: 과녁에서 가장 먼 끝 {dev * 100:.1f} cm · 끝 옆 폭 {np.ptp([p[0] for p in tip]) * 100:.1f} cm")
    return out


def tail_apply(pts):
    for j, nm in enumerate(TAIL):
        aim(nm, Vector(pts[j + 1] - pts[j]))


# 도움 뼈(리그 hlp_* — 2 단계 무게 손질 2 차): 따르는 끝 뼈가 부모 기준으로 쉰 자세에서 돈 만큼의 HELP_K 몫을 프레임마다 구워 넣는다
# (언리얼은 따로 계산하지 않음). 허벅지 · 위팔은 제 돎, 꼬리는 앞 세 마디(spine.003 → spine.001)를 합한 돎
HELP_K = float(os.environ.get("GEMEW_HELP_K", "0.5"))
HELP = {f"hlp_hip.{s_}": f"thigh.{s_}" for s_, _ in SIDES}
HELP.update({f"hlp_sho.{s_}": f"front_thigh.{s_}" for s_, _ in SIDES})
HELP["hlp_tail"] = TAIL[2]


def update_helpers():
    bpy.context.view_layer.update()
    for hn, end in HELP.items():
        if hn not in pb:
            continue
        hb = pb[hn]
        par = hb.parent
        Pc, Pr = par.matrix, par.bone.matrix_local
        D = (Pc.inverted() @ pb[end].matrix).to_quaternion() @ (Pr.inverted() @ arm.data.bones[end].matrix_local).to_quaternion().inverted()
        Hrel = (Pr.inverted() @ hb.bone.matrix_local).to_quaternion()
        hb.rotation_quaternion = Hrel.inverted() @ Quaternion().slerp(D, HELP_K) @ Hrel


# ══ 이음 동작(메인 12-03 — 출발 · 멈춤 · 제자리 돌기 · 뛰어오르기 · 내려앉기, 꼬리 규칙 3-2 ⑥ ⑦ ⑧ ⑨ · 4-2 ④ ⑤ ⑥) ══
def _rs():
    """꼬리 좌우 부호를 한 번 잰다(자세를 지우므로 동작 함수 맨 앞에서)."""
    global TAIL_RSIGN
    if TAIL_RSIGN is None:
        TAIL_RSIGN = _tail_right_sign()


def snap():
    return {b.name: (b.rotation_quaternion.copy(), b.location.copy(), b.scale.copy()) for b in pb}


def put(A, w, names=None):
    """지금 자세를 스냅샷 A 쪽으로 w 만큼(0 = 그대로, 1 = A) — 이음 동작의 처음 · 끝을 이웃 동작 첫 자세에 맞춘다."""
    if w <= 0.0:
        return
    for n in (names if names is not None else A.keys()):
        b = pb[n]
        qa, la, sa = A[n]
        q = b.rotation_quaternion.copy()
        if q.dot(qa) < 0:
            qa = -qa
        b.rotation_quaternion = q.slerp(qa, min(1.0, w))
        b.location = b.location.lerp(la, min(1.0, w))
        b.scale = b.scale.lerp(sa, min(1.0, w))


SNAP = {}


def pose_of(name):
    """동작 name 의 첫 프레임 자세(구운 것과 같게 — 꼬리 사슬 · 네 발 고정까지) 스냅샷. 처음 부르면 자세를 지우므로 동작 함수 맨 앞에서."""
    if name not in SNAP:
        frames, fn, loop = ACTIONS[name]
        sim = tail_simulate(name, frames, fn, loop) if TAIL_DYN and name not in TAIL_DYN_SKIP else None
        reset()
        fn(0.0)
        if sim is not None:
            tail_apply(sim[0])
        if name in STAND:
            plant_all()
        bpy.context.view_layer.update()
        SNAP[name] = snap()
        reset()
    return SNAP[name]


def tail_kick(tau, amp_b, amp_t, f_hz=2.2, zeta=0.35, lag=0.1, yaw=False, k=1.0):
    """한 번 받는 꼬리 출렁(3-2 ⑦ 멈춤 · 4-2 ⑥ 내려앉기): 받은 뒤 tau 초에 감쇠 진동 — 첫 꼭대기가 amp(밑동 → 끝), 끝은 lag 초 늦게.
    쌓인 각의 차이로 마디마다 위아래(yaw 면 좌우, + = 오른쪽)."""
    if k <= 0.0:
        return
    w = 2 * math.pi * f_hz
    wd = w * math.sqrt(1 - zeta * zeta)
    tpk = math.atan2(wd, zeta * w) / wd
    norm = math.exp(-zeta * w * tpk) * math.sin(wd * tpk)
    n = len(TAIL)
    prev = 0.0
    for i, nm in enumerate(TAIL):
        u = i / (n - 1)
        tt = tau - lag * u
        a = 0.0 if tt <= 0 else k * (amp_b + (amp_t - amp_b) * u) * math.exp(-zeta * w * tt) * math.sin(wd * tt) / norm
        if yaw:
            rot(nm, yaw=TAIL_RSIGN * (a - prev))
        else:
            rot(nm, pitch=a - prev)
        prev = a


WALK_STOP_F = ROOT_SPEC["WalkStop"]["frames"]  # 멈춤 1.33 s(s 1 → 0 0.54 s + 발 모으기) — 루트 곡선 표
START_LEAN = float(os.environ.get("GEMEW_START_LEAN", "3"))  # 출발 앞 숙임(도) — 박차며 몸이 앞으로
STOP_LEAN = float(os.environ.get("GEMEW_STOP_LEAN", "4"))  # 멈춤 앞 쏠림(도)
START_KICK = [float(x) for x in os.environ.get("GEMEW_START_KICK", "-4,-8,2.0,0.4,0.1").split(",")]  # 가속 → 꼬리 조금 아래(밑동 · 끝 도 · Hz · 감쇠비 · 끝 늦음 s)
STOP_KICK = [float(x) for x in os.environ.get("GEMEW_STOP_KICK", "10,24,2.2,0.35,0.1").split(",")]  # 급정지 → 꼬리 위로 받음, 0.2 s 뒤 제자리 · 끝 1 ~ 2 번 출렁
DECOR = []


def walk_mix(tp, s):
    """걷기 시각 tp 를 세기 s 로: 발 보폭 · 들기 · 어깨뼈 미끄러짐 · 몸 흔들림 · 꼬리 흔들림을 s 배, 몸 밖 부위(꼬리 · 목 · 머리 · 귀 · 날개)는
    가만히 첫 자세와 s 로 섞는다(s = 0 이면 가만히, 1 이면 걷기)."""
    global GAIT_S, WALK_AMP
    if not DECOR:
        keep = set(LEG_BONES) | {"root", "spine.004", "spine.008"} | set(BACK)
        DECOR.extend(b.name for b in pb if b.name not in keep)
    GAIT_S, WALK_AMP = s, s
    try:
        Walk(tp)
    finally:
        GAIT_S, WALK_AMP = 1.0, 1.0
    put(pose_of("Idle"), 1.0 - s, DECOR)


def WalkStart(t):
    """출발(1.5 걸음 주기 · 기준서 2 절 · 3-2 ⑦): 처음 = 가만히 첫 자세, 끝 = 걷기 첫 자세. 걸음 시각 −0.5 → 1, 걸음 세기 s 는 루트 곡선 표
    (gemew_root_motion — 앞 0.54 s 에 0 → 1)대로 발 · 몸 · 꼬리 흔들림에, 디딘 발은 액터가 간 만큼 세상에 붙임(anchored_targets).
    반 주기 더 걷는 까닭: 끝에 디딘 발 넷이 모두 s = 1 에서 디뎌야 걷기 첫 자세와 이음이 0 이 된다.
    박차며 앞으로 조금 숙였다가 펴고, 꼬리는 가속에 조금 아래로 받는다."""
    global WALK_PRE, ANCHOR
    _rs()
    pose_of("Idle")
    sp = ROOT_SPEC["WalkStart"]
    s = sp["s"](t)
    tw = sp["tw0"] + (sp["tw1"] - sp["tw0"]) * t
    tsec = t * sp["frames"] / FPS
    lean = math.sin(math.pi * min(1.0, tsec / 0.7))
    WALK_PRE = lambda: root(pitch=START_LEAN * lean)
    ANCHOR = dict(act="WalkStart", tw=tw, tw0=sp["tw0"], tw1=sp["tw1"], pre="rest", settle=False)
    try:
        walk_mix(tw % 1.0, s)
    finally:
        WALK_PRE, ANCHOR = None, None
    tail_kick(t * ACTIONS["WalkStart"][0] / FPS - 0.05, *START_KICK, k=1.0 - seg(t, 0.8, 1.0))
    put(pose_of("Idle"), 1.0 - seg(t, 0.0, 0.06))


def WalkStop(t, which="WalkStop"):
    """멈춤(0.83 s · 기준서 3-2 ⑦): 처음 = 걷기 첫 자세, 끝 = 가만히 첫 자세. 걸음 세기 1 → 0(0 ~ 0.6), 몸이 앞으로 쏠렸다가 돌아오고,
    꼬리는 쏠림을 받아 위로 들었다가 0.2 s 뒤 제자리 · 끝이 늦게 1 ~ 2 번 출렁."""
    global WALK_PRE, ANCHOR
    _rs()
    pose_of("Idle")
    sp = ROOT_SPEC[which]
    T = sp["frames"] / FPS
    s = sp["s"](t)  # 루트 곡선 표 — 0.54 s 에 1 → 0
    tw = sp["tw0"] + (sp["tw1"] - sp["tw0"]) * t
    lean = math.sin(math.pi * min(1.0, max(0.0, (t * T - 0.08) / 0.38)))
    WALK_PRE = lambda: root(pitch=STOP_LEAN * lean)
    # 디딘 발을 세상에 붙이고, 마지막 디딤은 남은 거리만큼 앞에 — 멈춘 뒤 발을 한 번씩 모아 끝에 네 발이 쉰 자리(고양이가 서며 발을 고쳐 딛음)
    ANCHOR = dict(act=which, tw=tw, tw0=sp["tw0"], tw1=sp["tw1"], pre="walk", settle=True)
    try:
        walk_mix(tw % 1.0, s)
    finally:
        WALK_PRE, ANCHOR = None, None
    tail_kick(t * T - 0.12, *STOP_KICK, k=1.0 - seg(t, 0.85, 1.0))
    put(pose_of("Idle"), seg(t, 0.85, 1.0))


def WalkStopR(t):
    """멈춤 — 걷기 f14(뒷오른발 디딤)에서 나오는 판(메인 12-03: 멈춤은 정한 위상 둘 중 다음에 오는 쪽에서). 나머지는 WalkStop 과 같음."""
    WalkStop(t, "WalkStopR")


TURN_F = int(os.environ.get("GEMEW_TURN_F", "28"))  # 제자리 돌기 1.17 s
TURN_DEG = float(os.environ.get("GEMEW_TURN_DEG", "90"))  # 이 동작 동안 게임이 몸(액터)을 도는 각 — 다리는 제자리(몸 기준)에서 디딤
TURN_CYC = 2  # 발마다 두 걸음
TURN_BETA = 0.6
TURN_PH = {"F_in": 0.0, "F_out": 0.25, "B_out": 0.5, "B_in": 0.75}  # 머리 → 어깨 → 엉덩이(안쪽 앞발 먼저)
TURN_BEND = float(os.environ.get("GEMEW_TURN_BEND", "3"))  # 등뼈 마디마다 도는 쪽으로 휨(도)
TURN_LOOK = float(os.environ.get("GEMEW_TURN_LOOK", "30"))  # 머리가 먼저 도는 쪽을 봄(도)
TURN_TAIL = [float(x) for x in os.environ.get("GEMEW_TURN_TAIL", "35,25,0.08").split(",")]  # 꼬리 반대로 휘두름 · 안쪽 휨(끝 쌓인 각 도) · 끝 늦음(s)


def turn_legs(t, sg, s, name):
    """제자리 돌기 다리(메인 12-03 ② — 액터 회전을 넣고 잼): 게임이 액터를 루트 곡선 표(gemew_root_motion — 90° · 도는 빠르기 ∝ s)대로 도는 동안
    디딘 발은 세상에 서 있다 — 몸 기준으로 디딘 각에서 액터가 돈 각만큼 반대로. 디딜 각 = 그 디딤 동안 돌 각의 반(디딤 가운데가 몸 기준 0),
    마지막 디딤은 끝까지 남은 각(끝에 쉰 자리). 휘두르는 발은 뗀 각 → 디딜 각으로 몸 가운데(표의 pivot) 둘레를 돌고, 들기 · 접기는
    출발 · 멈춤과 같은 규칙(ANCHOR_FULL_LIFT — 작은 걸음만 조금 든다). 처음에 휘두르던 발은 0 에서 떼어 남은 시간에. s 는 쓰지 않음(표에 있음).
    예전 식(디딘 각 × s)은 s 가 바뀌는 동안 디딘 발이 몸 기준으로 따라 움직여 세상에서 6 cm 미끄러졌고, 돈 각이 ∫s × 90 = 76.5° 였다."""
    sp = ROOT_SPEC[name]
    c = Vector((0.0, _rest_y(list(sp["pivot"])), 0.0))
    Y = lambda u: gemew_root_motion.yaw(name, min(1.0, max(0.0, u)))  # 액터가 돈 각(도, 왼 +)
    A_step = abs(sp["yaw"]) * gemew_root_motion.yaw_rate_k(name) / TURN_CYC * TURN_BETA  # 다 걸을 때 한 디딤 동안 도는 각
    for leg, L in LG.legs.items():
        inner = (L["toe0"].x > 0) == (sg > 0)  # 몸 왼쪽(+X)이 안쪽 = 왼돌기
        key = ("F_" if L["front"] else "B_") + ("in" if inner else "out")
        ph = TURN_PH[key]
        u = TURN_CYC * t  # 걸음 시각(주기)
        u1 = float(TURN_CYC)
        td_last = ph + math.floor(u1 - ph + 1e-6)

        def place(td):  # 디딜 각(몸 기준, 도)
            if abs(td - td_last) < 1e-6:
                return Y(1.0) - Y(td / TURN_CYC)
            lo_ = td + TURN_BETA
            return 0.5 * (Y(lo_ / TURN_CYC) - Y(td / TURN_CYC))

        def stance_a(td, uu):
            if td < 1e-6:  # 처음부터 디딘 발: 0 에서
                return -(Y(uu / TURN_CYC) - Y(0.0))
            return place(td) - (Y(uu / TURN_CYC) - Y(td / TURN_CYC))

        p = (u - ph) % 1.0
        q = None
        if p < TURN_BETA:
            a, z, k = stance_a(u - p, u), 0.0, 0.0
        else:
            lo = u - (p - TURN_BETA)
            td_next = lo + (1.0 - TURN_BETA)
            q = (p - TURN_BETA) / (1.0 - TURN_BETA)
            if lo < 1e-6:  # 처음에 휘두르던 발: 0 에서 떼어 남은 시간에
                a0 = 0.0
                q = u / max(1e-6, td_next)
            else:
                a0 = stance_a(lo - TURN_BETA, lo)
            a1 = place(td_next) if td_next <= u1 + 1e-6 else 0.0  # 끝 뒤에 디딜 발 — 남은 각 0
            a = a0 + (a1 - a0) * rig_legs.smoothstep(q)
            k = min(1.0, abs(a1 - a0) / max(1e-6, ANCHOR_FULL_LIFT * A_step))  # 출발 · 멈춤과 같은 들기 규칙
            z = 0.06 * HG * math.sin(math.pi * q) ** 0.6 * k
        a = math.radians(a)
        v = L["toe0"] - c
        tgt = Vector((c.x + v.x * math.cos(a) - v.y * math.sin(a), c.y + v.x * math.sin(a) + v.y * math.cos(a), L["toe0"].z + z))
        if q is not None and z > 1e-4:
            fold = math.sin(math.pi * min(1.0, q * 1.3)) * k
            rig_legs.plant_clear(LG, leg, tgt, (45.0 if L["front"] else 30.0) * fold, 25.0 * fold, z, mesh, FOOTV[leg], FOOT_LOW0[leg])
        else:
            LG.plant(leg, tgt)


def turn_core(t, sg, name):
    """제자리 돌기(기준서 2 절 · 3-2 ⑥): 처음 · 끝 = 가만히 첫 자세. 머리가 먼저 도는 쪽을 보고, 등이 도는 쪽으로 휘고, 발이 머리 → 어깨 → 엉덩이
    차례로 디뎌 돈다. 꼬리는 돌기 시작 0.1 ~ 0.15 s 에 반대쪽으로 한 번 휘두르고, 도는 동안 안쪽으로 휜 채 따라온다. sg = +1 왼쪽 · −1 오른쪽."""
    _rs()
    I = pose_of("Idle")
    put(I, 1.0)
    LG.reset(LEG_BONES)
    s = seg(t, 0.0, 0.15) * (1.0 - seg(t, 0.85, 1.0))
    lead = seg(t, 0.0, 0.25) * (1.0 - seg(t, 0.75, 1.0))
    for nm in BACK:
        rot(nm, yaw=sg * TURN_BEND * lead)
    turn_legs(t, sg, s, name)
    look(yaw=sg * TURN_LOOK * abs(ROOT_SPEC[name]["yaw"]) / 90.0 * seg(t, 0.0, 0.2) * (1.0 - seg(t, 0.7, 1.0)))
    T = ROOT_SPEC[name]["frames"] / FPS
    n = len(TAIL)
    prev = 0.0
    for i, nm in enumerate(TAIL):
        u = i / (n - 1)
        tau = t * T - TURN_TAIL[2] * u
        sw = math.sin(math.pi * min(1.0, max(0.0, (tau - 0.02) / 0.24)))  # 0.02 ~ 0.26 s 에 한 번(꼭대기 0.14 s)
        inn = seg(tau / T, 0.2, 0.45) * (1.0 - seg(tau / T, 0.7, 0.9))
        y = TAIL_RSIGN * sg * (TURN_TAIL[0] * sw - TURN_TAIL[1] * inn) * (0.3 + 0.7 * u)  # + = 오른쪽(왼돌기의 바깥)
        rot(nm, yaw=y - prev)
        prev = y
    put(I, seg(t, 0.9, 1.0))


def TurnL(t):
    turn_core(t, 1.0, "TurnL")


def TurnR(t):
    turn_core(t, -1.0, "TurnR")


def TurnL60(t):
    turn_core(t, 1.0, "TurnL60")


def TurnR60(t):
    turn_core(t, -1.0, "TurnR60")


def TurnL30(t):
    turn_core(t, 1.0, "TurnL30")


def TurnR30(t):
    turn_core(t, -1.0, "TurnR30")


SIT_F = int(os.environ.get("GEMEW_SIT_F", "18"))  # 앉기 · 일어서기 0.75 s
SIT_TAIL = [float(x) for x in os.environ.get("GEMEW_SIT_TAIL", "0.0,0.3,0.1").split(",")]  # 꼬리를 푸는 때(처음 · 끝) · 몸을 일으키기 시작하는 때
SIT_STEP = [float(x) for x in os.environ.get("GEMEW_SIT_STEP", "0.9,0.35,0.65,0.63,0.93,0.03").split(",")]  # 몸이 다 일어서는 때 · 뒷왼발 떼고 딛는 때 · 뒷오른발 · 발 들기(m)


def sit_move(t):
    """앉은 자세(t 0) → 선 자세(t 1): 몸은 두 자세를 잇고 앞발은 제자리, 뒷발은 한 발씩 떼어 옮긴다 — 자세를 섞기만 하면 뒷발이 9 cm 쓸렸다."""
    _rs()
    I, A = pose_of("Idle"), pose_of("Sit")
    toe = {}
    for P, k in ((A, 0), (I, 1)):
        put(P, 1.0)
        bpy.context.view_layer.update()
        for s, _ in SIDES:
            toe[k, s] = arm.matrix_world @ pb[f"toe.{s}"].head
    put(A, 1.0)
    put(I, seg(t, SIT_TAIL[2], SIT_STEP[0]), [n for n in I if n not in TAIL])
    put(I, seg(t, SIT_TAIL[0], SIT_TAIL[1]), TAIL)
    if 0.0 < t < 1.0:
        for s, _ in SIDES:
            LG.plant("F" + s, LG.legs["F" + s]["toe0"])
            a, b = SIT_STEP[1:3] if s == "L" else SIT_STEP[3:5]
            q = min(1.0, max(0.0, (t - a) / (b - a)))
            tgt = toe[0, s].lerp(toe[1, s], rig_legs.smoothstep(q)) + Vector((0.0, 0.0, SIT_STEP[5] * math.sin(math.pi * q)))
            LG.plant("B" + s, tgt, foot_pitch=SIT_FOOT * (1.0 - seg(t, a, b)))


def SitUp(t):
    sit_move(t)


def SitDown(t):
    sit_move(1.0 - t)


# 이름 → (프레임 수, 함수, 되풀이)
ACTIONS = {
    "Idle": (72, Idle, True), "Walk": (PLAN["walk"]["frames"], Walk, True), "Run": (RUN_FRAMES, Run, True), "Trot": (TROT_FRAMES, Trot, True),
    "Sit": (72, Sit, True), "SleepCurl": (72, SleepCurl, True), "SleepBelly": (72, SleepBelly, True),
    "FetchPick": (36, FetchPick, False), "FetchCarry": (WALK_FRAMES, FetchCarry, True), "FetchDrop": (36, FetchDrop, False),
    "Alert": (36, Alert, False), "Talk": (48, Talk, True),
    "MouthOpen": (1, MouthOpen, False), "MouthO": (1, MouthO, False), "MouthSmile": (1, MouthSmile, False),
    "Sulk": (48, Sulk, False), "WingFlap": (24, WingFlap, False), "Blink": (6, Blink, False),
    "Greet": (36, Greet, False), "Startle": (24, Startle, False),
    "Hover": (24, Hover, True), "FlyForward": (16, FlyForward, True), "Glide": (48, Glide, True),
    "TakeOff": (24, TakeOff, False), "Land": (36, Land, False),
    "WalkStart": (ROOT_SPEC["WalkStart"]["frames"], WalkStart, False), "WalkStop": (WALK_STOP_F, WalkStop, False),
    "WalkStopR": (ROOT_SPEC["WalkStopR"]["frames"], WalkStopR, False),
    "TurnL": (TURN_F, TurnL, False), "TurnR": (TURN_F, TurnR, False),
    "TurnL60": (TURN_F, TurnL60, False), "TurnR60": (TURN_F, TurnR60, False),
    "TurnL30": (ROOT_SPEC["TurnL30"]["frames"], TurnL30, False), "TurnR30": (ROOT_SPEC["TurnR30"]["frames"], TurnR30, False),
    "SitDown": (SIT_F, SitDown, False), "SitUp": (SIT_F, SitUp, False),
}
DUR = {k: v[0] for k, v in ACTIONS.items()}
# 네 발로 서서 몸 · 척추 · 고개만 움직이는 동작 — 네 발을 고정(IK)해 발이 끌리거나 땅에 묻히지 않게
STAND = {"Idle", "Alert", "Talk", "Sulk", "WingFlap", "Greet", "Startle", "Blink", "MouthOpen", "MouthO", "MouthSmile", "FetchPick", "FetchDrop"}

# 땅 높이(가장 낮은 몸 정점 = 0)
reset()
FetchPick(0.4)
bpy.context.view_layer.update()
print(f"[act] 물어 오기 가장 낮은 입 자리 {tuple(round(x, 3) for x in (arm.matrix_world @ pb['mouth_socket'].head))}")
reset()

arm.animation_data_create()
# --only 로 다 구운 SK_Gemew.blend 에서 다시 구울 때: NLA 트랙(모든 동작)이 동작을 바꾼 뒤 첫 갱신에 자세를 덮어 첫 프레임이 날기 높이로 떴다(이음 검사 —
# 멈춤 · 돌기 첫 프레임 엉덩이 +60 cm, 출발의 머리 바탕 높이도 틀림) → 트랙을 끄고, 동작을 단 뒤 버리는 갱신을 한 번
for _tr in arm.animation_data.nla_tracks:
    _tr.mute = True
arm.animation_data.action = None
bpy.context.view_layer.update()
_head_idle()
pose_of("Idle")  # 이음 동작의 처음 · 끝 자세
pose_of("Hover")
reset()
made = []
for name, (frames, fn, loop) in ACTIONS.items():
    if ONLY and name not in ONLY:
        continue
    if bpy.data.actions.get(f"Gemew_{name}"):  # 다 만든 SK_Gemew.blend 에서 --only 로 몇 동작만 다시 만들 때(리깅 품질 5 판 — 걷기 β 0.75)
        bpy.data.actions.remove(bpy.data.actions[f"Gemew_{name}"])
    act = bpy.data.actions.new(f"Gemew_{name}")
    act.use_fake_user = True
    arm.animation_data.action = act
    reset()
    bpy.context.view_layer.update()  # 동작을 단 뒤 첫 갱신은 앞 자세를 돌려준다 — 버림
    last = max(frames, 1)
    SIM = tail_simulate(name, frames, fn, loop) if TAIL_DYN and name not in TAIL_DYN_SKIP else None
    for f in range(last + 1):
        reset()
        t = (f % frames) / frames if loop else f / last
        fn(t)
        if SIM is not None:
            tail_apply(SIM[f])
        if name in STAND:
            plant_all()
        update_helpers()
        for b in pb:
            b.keyframe_insert("rotation_quaternion", frame=f)
            b.keyframe_insert("location", frame=f)
            b.keyframe_insert("scale", frame=f)
    made.append(act)
    print(f"[act] {act.name}: {last} 프레임 = {last / FPS:.2f} s{' 되풀이' if loop else ''}")
arm.animation_data.action = None
for tr in list(arm.animation_data.nla_tracks):
    arm.animation_data.nla_tracks.remove(tr)
made_names = {a.name for a in made}
made = made + sorted((a for a in bpy.data.actions if a.name.startswith("Gemew_") and a.name not in made_names), key=lambda a: a.name)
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
