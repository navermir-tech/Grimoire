"""네발 공용 동작 — 걷기 · 달리기(갤럽) · 뛰기(바운드) · 가만히 · 죽기를 스크립트 키로 만든다(Q340 — docs/art/creature-3d.md 「공용 동작」,
기준 docs/art/rigging-guide.md, 크레딧 0).

    "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" -b --factory-startup -P art/tools/blender_quadruped_actions.py -- <리깅.glb> <결과.glb>
        [--actions walk,run,idle,death] [--stride 1] [--lift 1] [--walk-speed 73] [--run-speed 530] [--hop-speed 85] [--fps 24] [--keep-old 1]

- 뼈대는 이름으로 알아낸다(art/tools/rig_legs.py profile — Tripo 4 · 5 마디 다리, Rigify 네발 공용, 젬냥). --rig 는 옛 인자(무시).
- **기준(2026-12-02 rigging-guide)**: 뼈는 돌리기만(뿌리만 자리 이동 — 늘이기 없음), 다리는 늘이지 않는 IK 로 발을 땅에 고정하고
  무릎 · 팔꿈치 · 발목은 해부 방향으로만 굽는다, 몸은 땅을 파고들지 않는다. 결과는 art/tools/rig_check.py 로 잰다.
- 제자리 이동(걷기 · 달리기 · 뛰기): 디딘 발이 땅 속도(--…-speed cm/s = 종 데이터 RigBody.WalkAnimSpeed · RunAnimSpeed)로 곧게 뒤로 간다.
  주기는 보폭(엉덩이 높이 비율)과 속도로 정한다 — 게임이 그 속도에서 1 배로 재생하면 발이 미끄러지지 않는다.
  걷기 = 옆 순서(뒷왼 → 앞왼 → 뒷오 → 앞오), 달리기 = 회전 갤럽(뒷왼 · 뒷오 → 앞오 · 앞왼, 한 번 뜸), 뛰기 = 바운드(뒷다리 둘이 함께 밂 · 앞발 먼저).
- 가만히: 네 발 고정, 숨 · 한 번 옆을 봄 · 꼬리 흔들기. 죽기: 발을 디딘 채 주저앉고(0 ~ 0.4) 한쪽 발 선을 축으로 옆으로 굴러 눕는다(0.4 ~ 0.85),
  프레임마다 몸이 땅에 닿게 뿌리 높이를 맞춘다. 끝 프레임에 멈춘다.
- 있던 동작(Tripo 걷기 프리셋 · hop)은 --keep-old 1(기본)이면 그대로 두고 더해 내보낸다.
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


ACTIONS = opt("--actions", "walk,run,idle,death").split(",")
FPS = int(opt("--fps", "24"))
KEEP_OLD = opt("--keep-old", "1") == "1"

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
if KEEP_OLD:  # 다시 만드는 동작은 옛것을 지운다(같은 이름이 .001 로 남지 않게 — 5 판: 세트에서 걷기만 다시 굽기)
    for a in list(bpy.data.actions):
        if a.name in ACTIONS:
            bpy.data.actions.remove(a)
old = [a for a in bpy.data.actions] if KEEP_OLD else []
if not KEEP_OLD:
    for a in list(bpy.data.actions):
        bpy.data.actions.remove(a)
arm.animation_data_create()
arm.animation_data.action = None
for tr in list(arm.animation_data.nla_tracks):
    arm.animation_data.nla_tracks.remove(tr)

# 보폭 · 발 들기 배수(기본 1) — 육중한 짐승(아팡크 · 오초)은 느리고 짧은 걸음: 웅크린 메시는 큰 보폭 · 높은 발 들기에 다리가 몸 · 땅을 판다
# 걸음 디딤 비율 덮어쓰기(5 판): --beta walk=0.82 — 느린 무거운 몸(거북)은 걷기 β 0.8 ~ 0.85(eLife 29495)
for _kv in [x for x in opt("--beta", "").split(",") if x]:
    _k, _v = _kv.split("=")
    rig_legs.GAITS[_k]["beta"] = float(_v)
    rig_legs.GAITS[_k]["beta_min"] = min(rig_legs.GAITS[_k]["beta_min"], float(_v))
if opt("--natural", "1") == "0":  # 자연 보폭 · 주기 끔(예전처럼 보폭 = stride × 엉덩이 높이, 속도 그대로)
    for _g in rig_legs.GAITS.values():
        _g["natural"] = False
for _kv in [x for x in opt("--drop", "").split(",") if x]:  # 걸을 때 몸 낮춤(엉덩이 높이 비) 덮어쓰기 — 다리를 더 굽혀 닿는 폭을 넓힘
    _k, _v = _kv.split("=")
    rig_legs.GAITS[_k]["drop"] = float(_v)
for _g in rig_legs.GAITS.values():  # 휘두르는 발 접기 배율(5 판) — 긴 주기는 휘두름 가운데 접힘까지 프레임에 잡혀 다리 늘음이 드러났다(라이쥬 걷기 2.05)
    _g["swing_fold"] = float(opt("--swing-fold", "1.0"))
BODY = float(opt("--body", "1.0"))  # 몸 움직임(골반 · 어깨 돌림 · 척추 옆 굽힘 · 머리 끄덕임) 배율 — 0 = 예전(5 판 전)
for _g in rig_legs.GAITS.values():
    _g["stride"] *= float(opt("--stride", "1.0"))
    _g["lift"] *= float(opt("--lift", "1.0"))
    _g["lift_min"] = 0.07 * float(opt("--lift", "1.0"))  # 작은 몸 발 들기 바닥(rig_legs.gait_targets)도 같이
prof = rig_legs.profile(arm)
LG = rig_legs.Legs(arm, prof)
if opt("--foot", "") == "plant":  # 발바닥 보행 몸(거북 · 곰 · 아팡크 — blender_rigify_quadruped.py --foot plant 와 같게): 휘두르는 발을 덜 접고 보폭을 닿는 범위 0.9 로
    for _L in LG.legs.values():
        _L["plantigrade"] = True
pb = arm.pose.bones
ROOT = pb[prof["root"]]
SPINE, HEAD, TAIL = prof["spine"], prof["head"], prof["tail"]
LEGS = LG.legs
# 땅 동작 발 옆 자리 모음(볼퍼팅어 — 쉼 메시는 막을 펴려고 다리를 옆으로 벌렸지만 시트는 발이 몸 옆선 바로 밑):
# --stance K 면 발 볼 디딤 자리를 몸통 반폭(어깨 · 엉덩이 띠)의 K 배 안으로 당기고 다리 판을 안으로 돌린다(rig_legs.gather_stance).
# 막 동작(blender_patagium_actions.py --stance 같은 값)은 활공만 쉼 자리 그대로 벌리고 펴기 시작 · 접기 끝 · 막 가만히는 이 자리. 기본 0 = 끔
# 동작마다 다른 값도 받는다: --stance "1.0,run=1.2" · "idle=1.0,walk=1.1"(rig_legs.stance_spec) — 동작을 만들기 직전에 쉼 자리에서 다시 모은다
STANCE = rig_legs.stance_spec(opt("--stance", "0"))
STANCE_ON = any(STANCE(a) > 0 for a in ACTIONS)
if STANCE_ON:
    LG._stance_hw = rig_legs.torso_halfwidth(mesh, LG)  # 쉼 자세에서 한 번 — 동작 사이 남은 자세로 재지 않게
REST = rig_legs.mesh_points(mesh)
H = float(REST[:, 2].max() - REST[:, 2].min())
GROUND = float(REST[:, 2].min())
HIP = float(np.mean([L["hip0"].z for n, L in LEGS.items() if not L["front"]]) - GROUND)  # 엉덩이 높이
BODYV = rig_legs.body_vertices(mesh, ["tripo::Tail", "spine.003", "spine.002", "spine.001", "spine"] if prof["kind"] != "tripo4" and prof["kind"] != "tripo5"
                               else ["tripo::Tail"])
if prof["kind"] in ("rigify", "gemew"):  # 「spine」 앞부분이 척추 전체와 겹치므로 꼬리 이름만 정확히
    g = {v.index: v.name for v in mesh.vertex_groups}
    tailset = set(TAIL)
    keep = []
    for v in mesh.data.vertices:
        best = max(v.groups, key=lambda e: e.weight, default=None)
        if best is None or g.get(best.group) not in tailset:
            keep.append(v.index)
    BODYV = np.array(keep, np.int64)
ALL = [b.name for b in pb]
# 다리마다 발(발허리 · 발가락) 정점 — 휘두르는 발의 땅 틈을 메시로 잰다
FOOTV, FOOT_LOW0 = rig_legs.foot_vertices(mesh, LG)
# 엉덩이 보조 뼈: 뿌리에 바로 붙은 이름 없는 변형 뼈 중 뒷다리 엉덩이 둘레(엉덩이 높이 0.6 배 안)에 있는 것 —
# Tripo 가 엉덩이 · 꼬리 밑 털에 주는 뼈다. 가만히 있으면 허벅지를 흔들 때 그 사이 털이 늘어난다 → 두 허벅지 돌림의 반을 따라 돈다.
_named = set(prof["spine"] + prof["head"] + prof["tail"] + [n for L in LEGS.values() for n in L["chain"]] + [prof["root"], "spine.004"])  # spine.004 = Rigify 골반
_hipc = sum((L["hip0"] for L in LEGS.values() if not L["front"]), Vector()) / 2
HIP_HELPERS = [b.name for b in arm.data.bones if b.use_deform and b.parent and b.parent.name == prof["root"] and b.name not in _named
               and ((arm.matrix_world @ b.head_local) - _hipc).length < 0.6 * HIP]
print(f"[actions] 엉덩이 보조 뼈 {HIP_HELPERS}")


def follow_hips(k=0.5, k_mid=0.25):
    """옆 보조 뼈(엉덩이 바깥)는 같은 쪽 허벅지 돌림의 k 만큼, 가운데 보조 뼈(꼬리 밑)는 두 허벅지 평균의 k_mid 만큼."""
    if not HIP_HELPERS:
        return
    LG.update()
    qs = {}
    for leg, L in LEGS.items():
        if L["front"]:
            continue
        n = L["chain"][L["up"]]
        Mr = (arm.matrix_world @ arm.data.bones[n].matrix_local).to_quaternion()
        Mp = (arm.matrix_world @ pb[n].matrix).to_quaternion()
        qs[leg[1]] = Mp @ Mr.inverted()  # 쉰 자세에서 월드 돌림
    mid = qs["L"].slerp(qs["R"], 0.5)
    halfw = max(abs(L["hip0"].x) for L in LEGS.values() if not L["front"])
    for n in HIP_HELPERS:
        x = (arm.matrix_world @ arm.data.bones[n].head_local).x
        if abs(x) < 0.4 * halfw:
            qk = Quaternion().slerp(mid, k_mid)
        else:
            qk = Quaternion().slerp(qs["L" if x > 0 else "R"], k)
        b = pb[n]
        Mq = (arm.matrix_world @ b.matrix).to_quaternion()
        b.rotation_quaternion = b.rotation_quaternion @ (Mq.inverted() @ qk @ Mq)


def speed(name, default_cm):
    return float(opt(f"--{name}-speed", str(default_cm))) / 100.0


def root_world_offset(delta):
    """뿌리 뼈를 월드 delta 만큼(뿌리 뼈 쉰 자세 로컬로 바꿔)."""
    R0 = (arm.matrix_world @ arm.data.bones[prof["root"]].matrix_local).to_3x3().normalized()
    ROOT.location = ROOT.location + R0.inverted() @ delta


def root_world_rot(q, pivot=None):
    """뿌리 뼈를 월드 돌림 q 만큼(pivot 점 둘레 — 없으면 뿌리 머리 둘레)."""
    LG.update()
    Mq = (arm.matrix_world @ ROOT.matrix).to_quaternion()
    ROOT.rotation_quaternion = ROOT.rotation_quaternion @ (Mq.inverted() @ q @ Mq)
    if pivot is not None:
        p0 = arm.matrix_world @ arm.data.bones[prof["root"]].head_local
        LG.update()
        cur = arm.matrix_world @ ROOT.head
        want = pivot + q @ (cur - pivot)
        root_world_offset(want - cur)


def ground_body(allow_up_only=True):
    """몸 정점 가장 낮은 점이 땅에 닿게 뿌리를 올린다(파고들면). allow_up_only=False 면 떠 있어도 내린다."""
    co = rig_legs.mesh_points(mesh, BODYV)
    z = float(np.percentile(co[:, 2], 0.02))
    dz = GROUND - z
    if dz > 0 or not allow_up_only:
        root_world_offset(Vector((0, 0, dz)))


# 몸 땅 틈 지킴(4 판): 다리 · 꼬리가 아닌 몸 정점(배 털 · 등딱지 · 털 치마)이 땅 밑으로 가면 다리를 디디기 **전에** 뿌리를 올린다 —
# 땅에 가까운 몸(거북 · 아팡크 · 오초)은 숨쉬기 · 걸음 내려앉음만으로 18 ~ 70 mm 파고들었다(생물 3D 12-02). 발은 그 뒤 IK 로 디딘다.
_legset = {n for L in LEGS.values() for n in L["chain"]}
_g = {v.index: v.name for v in mesh.vertex_groups}
CLEARV = np.array([v.index for v in mesh.data.vertices
                   if (lambda b: b is not None and b not in _legset and b not in set(TAIL))(
                       _g.get(max(v.groups, key=lambda e: e.weight).group) if v.groups else None)], np.int64)
CLEAR0 = float(REST[CLEARV, 2].min()) - GROUND if len(CLEARV) else 1.0
print(f"[actions] 몸 땅 틈 {CLEAR0 * 100:.1f} cm(정점 {len(CLEARV)})")


KEEP_CLEAR = opt("--keep-clear", "1") == "1"


def keep_clear():
    if not KEEP_CLEAR or not len(CLEARV):
        return
    LG.update()
    z = float(np.percentile(rig_legs.mesh_points(mesh, CLEARV)[:, 2], 0.05)) - GROUND
    allowed = min(0.0, CLEAR0) - 0.002 * H
    if z < allowed:
        root_world_offset(Vector((0, 0, allowed - z)))


def spine_pitch(total):
    for n in SPINE:
        LG.turn(n, Vector((1, 0, 0)), total / max(1, len(SPINE)))


def head_turn(pitch=0.0, yaw=0.0):
    for n in HEAD:
        if pitch:
            LG.turn(n, Vector((1, 0, 0)), pitch / len(HEAD))
        if yaw:
            LG.turn(n, Vector((0, 0, 1)), yaw / len(HEAD))


def tail_wave(t, sway=5.0, lift=0.0, k=1.0):
    for i, n in enumerate(TAIL):
        LG.turn(n, Vector((0, 0, 1)), sway * math.sin(2 * math.pi * (k * t) - 0.6 * i) * (0.6 + 0.2 * i))
        if lift:
            LG.turn(n, Vector((1, 0, 0)), lift / len(TAIL))


def key_all(frame):
    for n in ALL:
        pb[n].keyframe_insert("rotation_quaternion", frame=frame)
    ROOT.keyframe_insert("location", frame=frame)


# ── 걸음(rig_legs.GAITS · plan_gait · gait_targets) ───────────────────────────
PLANS = {}


# 빠른 걸음 손질(3 판): --hind-fwd run=0.15,hopfast=0.15 = 그 걸음의 뒷다리 디딤을 디딤 거리의 그만큼 앞으로
HIND_FWD = {k: float(v) for k, v in (kv.split("=") for kv in opt("--hind-fwd", "").split(",") if kv)}
FRONT_FWD = {k: float(v) for k, v in (kv.split("=") for kv in opt("--front-fwd", "").split(",") if kv)}  # 앞다리 디딤 옮김(- = 뒤로)
# 죽기 접힘 배율(3 판): 주저앉는 깊이 · 누운 뒤 다리 접힘 각에 곱한다(1 = 예전)
DEATH_FOLD = float(opt("--death-fold", "1.0"))
# 빠른 걸음 등 굽힘(모음 ↔ 폄) 배율(3 판): 1 = 예전 10° · 8°
GATHER = float(opt("--gather", "1.0"))


def gait_frames(name):
    g = rig_legs.plan_gait(LG, name, speed(name, rig_legs.GAITS[name]["v"] * H), FPS, HIP, hind_fwd=HIND_FWD.get(name, 0.0),
                           front_fwd=FRONT_FWD.get(name, 0.0))
    PLANS[name] = g
    print(f"[actions] {name}: 바라는 디딤 {g['want'] * 100:.1f} cm · 닿는 폭 {g['width'] * 100:.1f} cm · 가운데 옮김 "
          f"{ {k: round(v * 100, 1) for k, v in g['center'].items()} } cm · β {g['beta']:.2f}")
    if g.get("natural_note"):
        print(f"[actions] {name}: {g['natural_note']}")
    return g, g["v"], g["stance"], g["frames"]


# 걷기 · 트롯 몸 움직임(5 판 — docs/art/rigging-guide.md 「네발 걸음」): 엉덩이 · 가슴은 엇갈린 두 공(Feraday Miller), 머리는 따라오는 셋째.
#   골반 옆 돌림(roll): 디딘 뒷다리 반대쪽(휘두르는 쪽)이 내려감 — 그 뒷다리 디딤 가운데에서 가장. 어깨도 같은 꼴로 앞다리 차례에.
#   골반 · 어깨 수평 돌림(yaw): 뒷다리가 디딜 때 그 쪽 엉덩이가 앞으로. 어깨는 앞다리 차례 — 둘의 차이가 척추 옆 굽힘이 된다.
#   머리 끄덕임: 걸음 한 주기에 두 번, 앞다리를 휘두르는 가운데에서 가장 낮다(개 — UMN vanat Walk, 말 걷기 머리 위아래 12 cm · Dunbar 2008).
#   각(도): 걷기 roll 2.5 · yaw 4 · 머리 4, 트롯 1.5 · 2.5 · 2. --body 로 곱한다.
BODY_AMP = {"walk": (2.5, 4.0, 4.0), "walkslow": (2.0, 3.0, 3.0), "trot": (1.5, 2.5, 2.0)}
YAW_SIDE = 0.08  # 수평 돌림으로 어깨가 옆으로 가는 거리 한도(엉덩이 높이 비)
BODY_LEN = ((sum((L["hip0"] for L in LEGS.values() if L["front"]), Vector()) - sum((L["hip0"] for L in LEGS.values() if not L["front"]), Vector())) / 2).length


def body_sway(name, t, g):
    if BODY <= 0 or name not in BODY_AMP:
        return
    A, B, N = (x * BODY for x in BODY_AMP[name])
    # 긴 몸은 같은 각이라도 어깨가 옆으로 많이 간다(아팡크 6 m — 4° 에 어깨 ±17 cm, 디딘 앞발이 끌려 미끄러짐 13 cm) →
    # 어깨 옆 흔들림을 엉덩이 높이의 8 % 까지로(개 · 여우는 4° 그대로)
    B = min(B, math.degrees(math.asin(min(1.0, YAW_SIDE * HIP / max(1e-3, BODY_LEN)))))
    ph, beta = g["phase"], g["beta"]
    hb, fr = ph.get("BL", 0.0), ph.get("FL", 0.5)
    roll_p = -A * math.cos(2 * math.pi * (t - hb - beta / 2))
    roll_s = -A * math.cos(2 * math.pi * (t - fr - beta / 2))
    yaw_p = -B * math.cos(2 * math.pi * (t - hb))
    yaw_s = -B * math.cos(2 * math.pi * (t - fr))
    hipc = sum((L["hip0"] for L in LEGS.values() if not L["front"]), Vector()) / 2
    q = Quaternion(Vector((0, 0, 1)), math.radians(yaw_p)) @ Quaternion(Vector((0, 1, 0)), math.radians(roll_p))
    root_world_rot(q, pivot=hipc)  # 몸 전체를 골반 둘레로 — 앞쪽은 아래에서 어깨 몫만큼 되돌림
    n = max(1, len(SPINE))
    for b_ in SPINE:
        LG.turn(b_, Vector((0, 0, 1)), (yaw_s - yaw_p) / n)
        LG.turn(b_, Vector((0, 1, 0)), (roll_s - roll_p) / n)
    mid_fs = fr + beta + (1 - beta) / 2
    head_turn(pitch=-N * math.cos(4 * math.pi * (t - mid_fs)), yaw=-0.7 * yaw_s)


def gait_pose(name, t, g, stance):
    # 몸: 걷기 = 디딤마다 살짝 내려앉음, 달리기 · 뛰기 = 모음(등 굽힘) ↔ 폄 · 뜸
    drop = g["drop"]
    if name in ("walk", "walkslow", "trot"):
        root_world_offset(Vector((0, 0, -0.012 * HIP * (1 + math.cos(4 * math.pi * t)) / 2 - (drop - 0.006) * HIP)))
        if BODY > 0:
            body_sway(name, t, g)
        else:
            head_turn(pitch=2.0 * math.sin(4 * math.pi * t))
        tail_wave(t - g["phase"].get("BL", 0.0) - 0.1, sway=6.0)
    else:
        gather = math.cos(2 * math.pi * (t - 0.9))  # 뒷발이 앞으로 오기 직전(0.9) 가장 굽음
        spine_pitch(-(10.0 if name == "run" else 8.0) * GATHER * gather)  # - = 등을 위로 굽힘(척추 앞이 아래로)
        air = 0.5 + 0.5 * math.cos(2 * math.pi * (t - 0.75))  # 앞발을 떼고 뒷발이 닿기 전(0.75) 가장 높음
        root_world_offset(Vector((0, 0, (0.05 * air - 0.025 - drop) * HIP)))
        head_turn(pitch=4.0 * gather)
        tail_wave(t, sway=3.0, lift=-6.0 * gather)
    keep_clear()
    for leg, (target, fp, tp, sw, z) in rig_legs.gait_targets(LG, g, t, HIP, H).items():
        if sw:
            rig_legs.plant_clear(LG, leg, target, fp, tp, z, mesh, FOOTV[leg], FOOT_LOW0[leg])
        else:
            LG.plant(leg, target, foot_pitch=fp, toe_pitch=tp)


def idle_pose(t):
    s = math.sin(2 * math.pi * t)
    spine_pitch(1.2 * s)
    head_turn(pitch=-1.0 * s, yaw=12.0 * math.sin(2 * math.pi * t) * math.sin(math.pi * t))
    tail_wave(t, sway=5.0, k=2.0)
    # 숨쉬기는 쉰 자세 **아래로만**(4 판): 기둥 다리(거북 · 아팡크 · 오초)는 쉰 자세가 거의 곧아 몸이 올라가면 닿지 않아 뒤꿈치가 들리고
    # 발 · 발가락 사이 정점이 땅을 146 mm 팠다. 내려가는 쪽은 무릎이 조금 굽을 뿐이고, 땅 가까운 몸은 keep_clear 가 막는다.
    root_world_offset(Vector((0, 0, -0.004 * H * (1 + s) / 2)))
    keep_clear()
    for leg, L in LEGS.items():
        LG.plant(leg, L["toe0"])


LEFT_X = float(np.mean([L["toe0"].x for n, L in LEGS.items() if n.endswith("L")]))


def death_pose(t):
    e = rig_legs.smoothstep
    buckle = e(t / 0.4)
    fall = e((t - 0.4) / 0.45)
    # 주저앉음: 발 고정 IK 로 몸을 내린다(다리가 해부 방향으로 접힌다)
    root_world_offset(Vector((0, 0, -0.30 * DEATH_FOLD * HIP * buckle)))
    head_turn(pitch=10.0 * buckle + 20.0 * fall)
    for n in TAIL:
        LG.turn(n, Vector((1, 0, 0)), -8.0 * buckle / max(1, len(TAIL)))
    # 옆으로 구름: 왼발 선(땅) 둘레 +Y 축으로(위가 +X 쪽으로 눕는다)
    roll = 80.0 * fall
    if roll > 0:
        root_world_rot(Quaternion(Vector((0, 1, 0)), math.radians(roll)), pivot=Vector((LEFT_X, 0.0, GROUND)))
    # 다리: 구르기 앞은 네 발 고정, 구르는 동안 왼발은 디딘 채 · 오른발은 들려 접힘, 다 누우면 모두 느슨하게 접힘(FK)
    w_fk = e((roll - 30.0) / 30.0)  # 30° 넘게 기운 뒤에야 디딘 발을 놓는다(그 전엔 발 고정)
    fk_q = {}
    if w_fk > 0:
        for leg, L in LEGS.items():
            LG.reset(L["chain"])
            LG.flex(leg, "up", (-15.0 if L["front"] else 10.0) * DEATH_FOLD)
            LG.flex(leg, "mid", 35.0 * DEATH_FOLD)
            LG.flex(leg, "ank", 30.0 * DEATH_FOLD)
        LG.update()
        fk_q = {n: pb[n].rotation_quaternion.copy() for L in LEGS.values() for n in L["chain"]}
    ik_q = {}
    if w_fk < 1:
        for leg, L in LEGS.items():
            LG.reset(L["chain"])
            if leg.endswith("L") or roll < 1e-3:
                LG.plant(leg, L["toe0"])
            else:  # 오른발은 몸과 함께 왼발 선 둘레로 들려 올라간다(땅을 끌지 않게) · 조금 접힘
                q = Quaternion(Vector((0, 1, 0)), math.radians(roll))
                piv = Vector((LEFT_X, 0.0, GROUND))
                LG.plant(leg, piv + q @ (L["toe0"] - piv) + Vector((0, 0, 0.02 * HIP * fall)), foot_pitch=30.0 * fall, toe_pitch=20.0 * fall)
        LG.update()
        ik_q = {n: pb[n].rotation_quaternion.copy() for L in LEGS.values() for n in L["chain"]}
    for n in set(fk_q) | set(ik_q):
        a = ik_q.get(n, fk_q.get(n))
        b = fk_q.get(n, a)
        pb[n].rotation_quaternion = a.slerp(b, w_fk)
    ground_body(allow_up_only=fall < 0.5)


def make(name, frames, fn, loop=True):
    """프레임마다 자세를 **동작 없이** 계산해 모아 둔 뒤 한꺼번에 키를 넣는다 — 동작이 붙은 채 view_layer.update() 를 부르면
    이미 넣은 키가 손으로 준 돌림을 덮어써 계산한 자세와 키가 어긋났다(2026-12-02 여우 척추 — 내보낸 뒤 어깨가 7 cm 높았다)."""
    arm.animation_data.action = None
    poses = []
    for f in range(frames + 1):
        LG.reset()
        t = (f % frames) / frames if loop else f / frames
        fn(t)
        follow_hips()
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
    print(f"[actions] {name}: {frames} 프레임 = {frames / FPS:.2f} s")
    return act


made = []
for a in ACTIONS:
    if STANCE_ON:
        for _line in rig_legs.gather_stance(LG, mesh, STANCE(a)):
            print(f"[actions] {a} {_line}")
    if a in rig_legs.GAITS:
        g, v, stance, n = gait_frames(a)
        made.append(make(a, n, lambda t, a=a, g=g, stance=stance: gait_pose(a, t, g, stance)))
        print(f"[actions] {a}: 땅 속도 {v * 100:.0f} cm/s · 디딤 거리 {stance * 100:.1f} cm · 주기 {n / FPS:.2f} s — 종 데이터 이 속도에서 1 배")
    elif a == "idle":
        made.append(make("idle", 48, idle_pose))
    elif a == "death":
        made.append(make("death", 24, death_pose, loop=False))
    else:
        raise SystemExit(f"모르는 동작 {a}")
for a in old:
    a.use_fake_user = True
arm.animation_data.action = None
for act in old + made:
    tr = arm.animation_data.nla_tracks.new()
    tr.name = act.name
    tr.strips.new(act.name, 0, act)
scene.frame_start, scene.frame_end = 0, max(int(a.frame_range[1]) for a in old + made)
LG.reset()
has_col = any(o.data.color_attributes for o in meshes)
bpy.ops.export_scene.gltf(filepath=DST, export_format="GLB", export_animations=True, export_animation_mode="ACTIONS",
                          export_vertex_color="ACTIVE" if has_col else "MATERIAL", export_all_influences=False)
if opt("--blend", ""):
    bpy.ops.wm.save_as_mainfile(filepath=opt("--blend", ""))
print(f"[actions] 저장 {DST} — 동작 {[a.name for a in old + made]} · 뼈대 {prof['kind']}")
