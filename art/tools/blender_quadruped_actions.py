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
- 보스 동작(선택 — 유니콘 12-04, --actions 에 이름을 줄 때만): sleep(선 채 잠듦) · wake(깨어남) · tired(지침) · beam(뿔 빛줄기) · chargeup(돌진 채비) ·
  charge(뿔을 낮춘 갤럽, --charge-speed) · stomp(앞발 들어 찍기). 큰 몸 쓰러짐은 --death-style fall. 고개 각은 --boss "sleep_neck=38,…".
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
# 든 뼈(선택 — 볼퍼팅어 12-04): --hold "patagium_=walk" 면 이름이 그 앞머리로 시작하는 뼈는 새로 만드는 동작에서도 기준 동작(walk) 0 프레임의
# 자리 · 돌림 · 크기를 그대로 든다 — 막 뼈 걷음 자세(blender_membrane_bones.py 가 땅 동작에 넣은 변하지 않는 키)를 지킨 채 세트에서 몇 동작만 다시 굽는다. 기본 = 끔
HOLD = {}
if opt("--hold", ""):
    _pre, _ref = opt("--hold", "").split("=")
    _act = bpy.data.actions.get(_ref)
    if _act is None:
        raise SystemExit(f"--hold 기준 동작 {_ref} 없음")
    arm.animation_data_create()
    arm.animation_data.action = _act
    if getattr(arm.animation_data, "action_slot", None) is None and getattr(_act, "slots", None):
        arm.animation_data.action_slot = _act.slots[0]
    scene.frame_set(0)
    bpy.context.view_layer.update()
    for _b in arm.pose.bones:
        if _b.name.startswith(_pre):
            HOLD[_b.name] = (_b.location.copy(), _b.rotation_quaternion.copy(), _b.scale.copy())
    arm.animation_data.action = None
    print(f"[actions] 든 뼈 {len(HOLD)} 개({_pre}* ← {_ref} 0 프레임)")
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
# 동작 이름 ↔ 걸음(선택 — 12-04): --gait run=bound 면 「run」 동작을 GAITS["bound"](다람쥐 뜀)로 만든다. 속도는 동작 이름(--run-speed) 그대로.
# --gait-frames run=10 = 그 동작 주기 프레임 수를 못 박음(보폭은 속도에서)
GAIT_OF = dict(kv.split("=") for kv in opt("--gait", "").split(",") if kv)
GAIT_FRAMES = {k: int(v) for k, v in (kv.split("=") for kv in opt("--gait-frames", "").split(",") if kv)}
# 죽기 꼴(선택 — 12-04): limp = 처음부터 바로 주저앉고 → 옆으로 넘어가 다 눕고(90°) → 다리 · 머리 · 꼬리가 힘이 빠져 땅에 내려앉는다(death_limp). 기본 = 예전(roll)
DEATH_STYLE = opt("--death-style", "roll")
DEATH_FRAMES = int(opt("--death-frames", {"limp": "30", "fall": "66"}.get(DEATH_STYLE, "24")))
# 뿌리 높이를 자식 뼈로(선택 — 12-04): --lift-bone spine.004 면 새로 만드는 동작의 뿌리 뼈 위아래 이동을 그 자식 뼈 자리 이동으로 옮긴다(보이는 자세는 같다).
# 게임의 땅 붙이기는 뿌리 뼈 이동만큼 몸 상자를 옮겨 재므로(docs/art/rigging-guide.md #wolp-root-lift) 뿌리를 올린 동작 가운데 상태가 바뀌면 몸이 그만큼 묻히거나 뜬다
LIFT_BONE = opt("--lift-bone", "")
BOUND_AMP = float(opt("--bound-amp", "1.0"))  # 다람쥐 뜀 등 굽힘 · 몸 기울기 배율
BOUND_AIR = float(opt("--bound-air", "1.0"))  # 다람쥐 뜀 몸 높이 배율
BOUND_LIFT = float(opt("--bound-lift", "1.0"))  # 다람쥐 뜀 발 들기 배율(뜬 동안 땅과의 틈 — 한가할 때 뜀 hop 은 1.6). 1 = 달리기 그대로
if BOUND_LIFT != 1.0:
    rig_legs.GAITS["bound"]["lift_leg"] = {k: v * BOUND_LIFT for k, v in rig_legs.GAITS["bound"]["lift_leg"].items()}


def gait_frames(name, action=None):
    action = action or name
    g = rig_legs.plan_gait(LG, name, speed(action, rig_legs.GAITS[name]["v"] * H), FPS, HIP, frames=GAIT_FRAMES.get(action),
                           hind_fwd=HIND_FWD.get(name, 0.0), front_fwd=FRONT_FWD.get(name, 0.0))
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
    elif name == "bound":
        bound_body(t)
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


# ── 힘 빠져 눕는 죽기(--death-style limp, 12-04 볼퍼팅어) ────────────────────────
# 예전 죽기(death_pose)는 ① 앞 절반이 거의 멈춰 있다가 ② 0.17 s 에 80° 를 넘어가고 ③ 다리를 쉼 자세(옆으로 벌린 메시는 별 꼴)로 되돌려
# 왼발 끝에 몸이 걸쳐 뜬 채 끝났다(볼퍼팅어 — 몸통이 땅에서 18 cm). 이 꼴은 처음부터 바로 주저앉고, 중력처럼 점점 빨리 넘어가 옆으로 다 눕고(90°),
# 몸통을 땅에 맞춘 뒤 다리는 배 쪽으로 느슨하게(아래쪽 다리는 땅에, 위쪽 다리는 처져서), 머리 · 꼬리는 땅에 닿을 때까지 내려앉는다.
def _verts_of(bones):
    bones = set(bones)
    return np.array([v.index for v in mesh.data.vertices
                     if v.groups and _g.get(max(v.groups, key=lambda e: e.weight).group) in bones], np.int64)


def _low(idx, pct=0.5):
    """idx 정점 가장 낮은 높이 − 땅(m)."""
    LG.update()
    return float(np.percentile(rig_legs.mesh_points(mesh, idx)[:, 2], pct)) - GROUND if len(idx) else 1.0


def _fit_turn(bones, axis, idx, lo, hi, w=1.0):
    """bones 를 월드 axis 둘레로 함께 돌려 idx 정점 가장 낮은 점이 땅에 닿는 각(lo ~ hi 도, 이분법)을 찾는다. 땅을 파는 쪽이면 다, 떠 있으면 w 몫만큼 준다."""
    if not len(idx) or not bones:
        return 0.0
    base = {n: pb[n].rotation_quaternion.copy() for n in bones}

    def apply(a):
        for n in bones:
            pb[n].rotation_quaternion = base[n]
        for n in bones:
            LG.turn(n, axis, a / len(bones))
        return _low(idx)

    f0 = apply(0.0)
    flo, fhi = apply(lo), apply(hi)
    if flo * fhi > 0:
        a = lo if abs(flo) < abs(fhi) else hi
    else:
        a0, a1 = lo, hi
        for _ in range(12):
            m = (a0 + a1) / 2
            fm = apply(m)
            if fm * flo > 0:
                a0, flo = m, fm
            else:
                a1 = m
        a = (a0 + a1) / 2
    apply(a if f0 < 0 else a * w)
    return a


def limp_leg(leg, droop_max, lean, ext=0.78, pad=0.012, mix=1.0):
    """다리 하나를 힘 빠진 꼴로(FK): 엉덩이 · 어깨에서 배 쪽으로(머리 쪽으로 lean 도) 뻗되 땅에 닿을 때까지(많아야 droop_max 도) 처진다.
    무릎 · 팔꿈치는 해부 방향으로 조금 굽고(ext = 편 길이 몫), 발은 정강이를 따라 늘어진다. 메시가 땅을 파면 그만큼 올린다.
    mix < 1 = 디딘 자리(쉼 발목 · 발 볼)에서 힘 빠진 자리로 가는 길의 몫 — 관절 돌림을 섞지 않고 발목 · 발 볼 과녁을 섞는다
    (돌림을 섞으면 넘어가는 가운데에 위쪽 뒷다리가 하늘로 솟았다 — 2 차 시험)."""
    L = LEGS[leg]
    c = L["chain"]
    l1, l2, lf = L["l1"], L["l2"], L["lf"]
    for _ in range(3):
        LG.reset(c)
        LG.update()
        fwd, side, up = LG.body_axes()
        H = LG.world_head(c[L["up"]])
        d = (-up * math.cos(math.radians(lean)) + fwd * math.sin(math.radians(lean))).normalized()
        floor = GROUND + pad
        reach = ext * (l1 + l2)
        need = math.degrees(math.asin(max(-1.0, min(1.0, (H.z - floor - reach * (-d.z)) / max(reach, 1e-6)))))
        phi = math.radians(max(-droop_max, min(droop_max, need)))
        dh = Vector((d.x, d.y, 0.0))
        dh = dh.normalized() if dh.length > 1e-6 else Vector((-1, 0, 0))
        d2 = (d * math.cos(phi) + Vector((0, 0, -1)) * math.sin(phi)).normalized()
        A = H + d2 * reach
        A.z = max(A.z, floor)
        if mix < 1:
            # 엉덩이 둘레로 방향은 돌려 가고 길이는 곧게 섞는다 — 두 점을 곧게 이으면 길이 엉덩이 곁을 지나 무릎이 뒤집혔다(3 차: 왼 무릎 −173°)
            v0, v1 = (L["toe0"] - L["foot_dir0"] * lf) - H, A - H
            qd = v0.normalized().rotation_difference(v1.normalized())
            A = H + (Quaternion().slerp(qd, mix) @ v0.normalized()) * (v0.length + (v1.length - v0.length) * mix)
        u = A - H
        dist = min(max(u.length, abs(l1 - l2) + 1e-4), (l1 + l2) * 0.995)
        u.normalize()
        w = fwd * L["mid"]
        w = w - u * w.dot(u)
        w = w.normalized() if w.length > 1e-6 else dh
        ca = max(-1.0, min(1.0, (l1 * l1 + dist * dist - l2 * l2) / (2 * l1 * dist)))
        sa = math.sqrt(max(0.0, 1 - ca * ca))
        K = H + u * (l1 * ca) + w * (l1 * sa)
        K.z = max(K.z, floor)
        At = H + u * dist
        LG.aim(c[L["up"]], K)
        LG.aim(c[L["low"]], At)
        LG.update()
        Kw, Aw = LG.world_head(c[L["low"]]), LG.world_head(c[L["foot"]])
        fd = ((Aw - Kw).normalized() * 0.65 + d2 * 0.35).normalized()
        T = Aw + fd * lf
        T.z = max(T.z, floor)
        if mix < 1:
            T = (Aw + (L["toe0"] - Aw).normalized() * lf).lerp(T, mix)
        LG.aim(c[L["foot"]], T)
        for n in c[L["toe"]:]:
            LG.update()
            Th = LG.world_head(n)
            P = Th + (Th - Aw).normalized() * 0.03
            P.z = max(P.z, floor)
            LG.aim(n, P)
        low = _low(LEGV[leg], 0.5)
        if low >= -0.002 or mix < 0.5:
            break
        pad += -low


def death_limp(t):
    e = rig_legs.smoothstep
    sag = 1.0 - (1.0 - min(1.0, t / 0.32)) ** 2       # 주저앉음 — 첫 프레임부터 바로(멈칫 없음), 0.32 에 다
    u = min(1.0, max(0.0, (t - 0.10) / 0.50))
    roll = 90.0 * u ** 1.8                              # 넘어감 — 점점 빨리(중력), 0.60 에 땅
    if 0.60 < t < 0.80:
        roll -= 2.5 * math.sin(math.pi * (t - 0.60) / 0.20)  # 닿은 뒤 한 번 살짝 되튐
    fall = roll / 90.0
    settle = e((t - 0.55) / 0.33)                       # 닿은 뒤 다리 · 머리 · 꼬리가 내려앉음(0.88 에 끝)
    root_world_offset(Vector((0, 0, -0.45 * DEATH_FOLD * HIP * sag)))
    spine_pitch(5.0 * sag * (1 - fall))
    head_turn(pitch=16.0 * sag * (1 - 0.5 * fall))
    for n in TAIL:
        LG.turn(n, Vector((1, 0, 0)), -10.0 * sag / max(1, len(TAIL)))
    # 넘어감: 몸통 가운데 축 둘레로 통나무처럼 구르며 옆으로 간다 — 왼발 끝 선을 축으로 넘기면 낮고 넓은 몸은 가운데가 5 cm 들렸다 떨어졌다(1 차 시험)
    if roll > 0:
        root_world_rot(Quaternion(Vector((0, 1, 0)), math.radians(roll)), pivot=Vector((0.0, 0.0, TORSO_CZ - 0.45 * DEATH_FOLD * HIP * sag)))
        root_world_offset(Vector((0.8 * TORSO_R * math.radians(roll), 0, 0)))
    # 몸통을 땅에: 파고들면 올리고, 기울기 시작하면 떠 있는 만큼 내린다(다리 · 뿔 · 머리는 빼고 잰다 — 뿔이나 발끝에 걸쳐 뜨지 않게)
    dz = -_low(TORSOV, 0.3)
    root_world_offset(Vector((0, 0, dz if dz > 0 else dz * e(fall / 0.25))))
    w_lp = e((roll - 8.0) / 50.0)     # 디딘 자리 → 힘 빠진 자리(과녁을 섞음)
    w_fk = e(w_lp / 0.15)             # 디딤 IK 풀이 → 힘 빠진 풀이(처음 조금만 돌림을 섞어 넘어감 — 두 풀이가 거의 같은 자세일 때)
    fk_q, ik_q = {}, {}
    if w_fk > 0:
        for leg, L in LEGS.items():
            upper = not leg.endswith("L")
            limp_leg(leg, droop_max=(25.0 + 30.0 * settle) if upper else 60.0,
                     lean=(22.0 if L["front"] else 30.0) + (10.0 if upper else 0.0), ext=0.80 if upper else 0.74, mix=w_lp)
        LG.update()
        fk_q = {n: pb[n].rotation_quaternion.copy() for L in LEGS.values() for n in L["chain"]}
    if w_fk < 1:
        for leg, L in LEGS.items():
            LG.reset(L["chain"])
            LG.plant(leg, L["toe0"])
        LG.update()
        ik_q = {n: pb[n].rotation_quaternion.copy() for L in LEGS.values() for n in L["chain"]}
    for n in set(fk_q) | set(ik_q):
        a = ik_q.get(n, fk_q.get(n))
        b = fk_q.get(n, a)
        pb[n].rotation_quaternion = a.slerp(b, w_fk)
    w = e((fall - 0.3) / 0.5) * (0.35 + 0.65 * settle)
    if fall > 0.3:
        _fit_turn(HEAD, Vector((0, 1, 0)), HEADV, -50.0, 50.0, w)   # 머리(뿔 · 귀 포함)가 땅에 닿게 — 넘어간 쪽으로 더 눕거나, 뿔이 땅을 파면 되돌림
    _fit_turn(TAIL, Vector((1, 0, 0)), TAILV, -60.0, 30.0, max(w, 0.6 * sag))   # 꼬리가 땅에 닿게 처짐(주저앉을 때 땅을 파면 그만큼 든다)


HEADV, TAILV = _verts_of(HEAD), _verts_of(TAIL)
TORSOV = _verts_of(set(SPINE) | {prof["root"], "spine.004"} | {L["chain"][L["base"]] for L in LEGS.values() if L.get("base") is not None})
LEGV = {leg: _verts_of(L["chain"][L["up"]:]) for leg, L in LEGS.items()}
TORSO_CZ = float((REST[TORSOV, 2].max() + REST[TORSOV, 2].min()) / 2) if len(TORSOV) else GROUND + HIP
TORSO_R = float((REST[TORSOV, 2].max() - REST[TORSOV, 2].min()) / 2) if len(TORSOV) else 0.5 * HIP


# ── 다람쥐 뜀(GAITS["bound"], 12-04 볼퍼팅어 달리기) ────────────────────────────
# 주기 몫(0 = 뒷발 닿음 · 뒷발 디딤 0 ~ 0.28 · 길게 뜸 0.28 ~ 0.6 · 앞발 디딤 0.6 ~ 0.88 · 짧게 모음 0.88 ~ 1) → 값. 주기 곡선(cyc)으로 잇는다.
#   flex  = 등 굽힘(도, + = 등이 위로 둥글게 — 골반은 말리고 가슴은 숙임). 뒷발이 앞발 자리로 들어오는 0.9 에 가장 굽고 뜬 가운데(0.42)에 편다
#   pitch = 몸 기울기(도, + = 머리 쪽이 위). 뒷발로 찰 때 머리 쪽이 들리고 앞발로 디딜 때 엉덩이가 들린다(흔들목마)
#   hip   = 엉덩이 높이(엉덩이 높이 비, 쉼에서). 뒷발 디딤에 웅크렸다가 뜬 가운데 · 앞발 디딤(엉덩이 듦)에 높다
#   tail  = 꼬리 들림(도, 수평에서). 닿을 때 세워지고 뜬 동안 뒤로 눕는다
BOUND = dict(
    flex=[(0.0, 38.0), (0.14, 24.0), (0.28, 0.0), (0.42, -10.0), (0.6, 0.0), (0.74, 30.0), (0.9, 46.0)],
    pitch=[(0.0, -2.0), (0.14, 9.0), (0.28, 18.0), (0.42, 6.0), (0.6, -10.0), (0.74, -18.0), (0.9, -12.0)],
    hip=[(0.0, -0.12), (0.14, -0.18), (0.28, 0.02), (0.44, 0.34), (0.6, 0.22), (0.74, 0.32), (0.88, 0.14)],
    tail=[(0.0, 70.0), (0.2, 45.0), (0.42, 8.0), (0.6, 20.0), (0.8, 55.0), (0.92, 72.0)])
TAIL_SHARE = (0.55, 0.2, 0.15, 0.1)  # 꼬리 들림을 뿌리 쪽 뼈가 더 많이(끝만 말리지 않게)


def cyc(keys, t):
    """주기 곡선: (시각 0 ~ 1, 값) 점들을 지나는 매끄러운 곡선(Catmull-Rom, 끝이 처음으로 이어짐)."""
    n = len(keys)

    def T(j):
        return keys[j % n][0] + (j // n)

    def V(j):
        return keys[j % n][1]

    t = t % 1.0
    if t < keys[0][0]:
        t += 1.0
    i = max(j for j in range(n + 1) if T(j) <= t + 1e-12)
    t0, t1 = T(i), T(i + 1)
    m0 = (V(i + 1) - V(i - 1)) / (T(i + 1) - T(i - 1))
    m1 = (V(i + 2) - V(i)) / (T(i + 2) - T(i))
    h = t1 - t0
    s = (t - t0) / h
    return ((2 * s ** 3 - 3 * s ** 2 + 1) * V(i) + (s ** 3 - 2 * s ** 2 + s) * h * m0
            + (-2 * s ** 3 + 3 * s ** 2) * V(i + 1) + (s ** 3 - s ** 2) * h * m1)


def bound_body(t):
    fx = cyc(BOUND["flex"], t) * BOUND_AMP
    bp = cyc(BOUND["pitch"], t) * BOUND_AMP
    pel, chest = bp + 0.6 * fx, bp - 0.4 * fx     # 골반 · 가슴 기울기(+ = 머리 쪽 위)
    hipc = sum((L["hip0"] for L in LEGS.values() if not L["front"]), Vector()) / 2
    root_world_rot(Quaternion(Vector((1, 0, 0)), math.radians(-pel)), pivot=hipc)  # +X 돌림 = 머리 쪽이 아래 → 부호 반대
    root_world_offset(Vector((0, 0, cyc(BOUND["hip"], t) * BOUND_AIR * HIP)))
    for n in SPINE:
        LG.turn(n, Vector((1, 0, 0)), -(chest - pel) / max(1, len(SPINE)))
    # 머리(뿔 · 귀)는 가슴 기울기의 0.35 만 조금 늦게 따른다 — 눈높이를 지키되 닿을 때마다 살짝 끄덕임
    fx_l, bp_l = cyc(BOUND["flex"], t - 0.06) * BOUND_AMP, cyc(BOUND["pitch"], t - 0.06) * BOUND_AMP
    head_turn(pitch=-(0.35 * (bp_l - 0.4 * fx_l) - chest))
    # 꼬리: 뿌리에서 끝으로 갈수록 늦게(따라 흔들림) — 골반 기울기만큼 되돌려 월드에서 tail 각이 되게
    for i, n in enumerate(TAIL):
        want = cyc(BOUND["tail"], t - 0.05 * i)
        share = TAIL_SHARE[i] if len(TAIL) == len(TAIL_SHARE) else 1.0 / len(TAIL)
        LG.turn(n, Vector((1, 0, 0)), want * share + (pel if i == 0 else 0.0))


# ── 보스 동작(유니콘 12-04, 선택 — 기본 동작 목록에는 없다) ─────────────────────
# sleep(선 채 잠듦 · 되풀이) · wake(깨어남 · 한 번, 잠든 자세 → 선 자세) · tired(지침 · 되풀이, 뿔이 앞 아래로) · beam(멀리 — 고개를 들었다 뿔을 겨눠
# 부채꼴로 훑음 · 한 번) · chargeup(가까이 — 뿔을 낮추고 앞발로 땅을 두 번 긁음 · 한 번, 끝 = 돌진 자세) · charge(뿔을 낮춘 갤럽 · 되풀이) ·
# stomp(넓게 — 앞을 들었다 두 앞발로 찍음 · 한 번). 눕는 자세는 없다(말은 서서 잔다 — docs/systems/m6-plan.md #guardian-path).
# 한 번 도는 동작 안의 때(동작 길이의 몫 — 게임 쪽이 알림을 건다): beam 빛줄기 0.40 ~ 0.84 · stomp 찍음 0.68 · chargeup 끝 = 돌진 시작.
# 고개 각(도, + = 숙임)은 --boss "sleep_neck=38,tired_neck=58,…" 로 덮어쓴다.
BOSS = dict(sleep_neck=38.0, sleep_head=12.0, tired_neck=58.0, tired_head=-8.0, charge_neck=62.0, charge_head=-14.0,
            beam_neck=26.0, beam_head=20.0, beam_fan=28.0, rear=32.0)
for _kv in [x for x in opt("--boss", "").split(",") if x]:
    _k, _v = _kv.split("=")
    if _k not in BOSS:
        raise SystemExit(f"--boss 에 없는 이름 {_k} (있는 이름: {sorted(BOSS)})")
    BOSS[_k] = float(_v)
BOSS_FRAMES = dict(sleep=96, wake=48, tired=60, beam=60, chargeup=36, stomp=54)
X_, Z_ = Vector((1, 0, 0)), Vector((0, 0, 1))
HEADV_ALL = _verts_of(set(HEAD) | {"horn"})  # 머리에 붙은 더한 뼈(뿔)까지 — 누운 머리를 땅에 맞출 때 뿔이 땅을 파지 않게


def _bump(t, a, b):
    """a ~ b 사이에서 0 → 1 → 0(매끄럽게), 밖은 0."""
    return math.sin(math.pi * (t - a) / (b - a)) ** 2 if a < t < b else 0.0


def neck_pose(neck=0.0, head=0.0, yaw=0.0):
    """목 뼈들(머리뼈 앞)을 합쳐 neck 도, 머리뼈를 head 도 숙인다(+ = 아래). yaw = 목 · 머리를 합쳐 옆으로(세로축 둘레)."""
    necks = HEAD[:-1] or HEAD
    for n in necks:
        LG.turn(n, X_, neck / len(necks))
    LG.turn(HEAD[-1], X_, head)
    if yaw:
        for n in HEAD:
            LG.turn(n, Z_, yaw / len(HEAD))


def tail_lift(deg):
    for n in TAIL:
        LG.turn(n, X_, deg / max(1, len(TAIL)))


def plant_all():
    for leg, L in LEGS.items():
        LG.plant(leg, L["toe0"])


def sleep_pose(t):
    s = math.sin(2 * math.pi * t)  # 느린 숨 — 한 주기에 한 번
    root_world_offset(Vector((0, 0, -0.012 * HIP - 0.004 * H * (1 + s) / 2)))
    spine_pitch(0.8 * s)
    neck_pose(neck=BOSS["sleep_neck"] + 1.5 * s, head=BOSS["sleep_head"])
    tail_wave(t, sway=1.5, k=1.0)
    keep_clear()
    plant_all()


def tired_pose(t):
    s = math.sin(4 * math.pi * t)  # 거친 숨 — 한 주기에 두 번
    root_world_offset(Vector((0, 0, -0.035 * HIP - 0.012 * H * (1 + s) / 2)))
    spine_pitch(2.0 * s)
    neck_pose(neck=BOSS["tired_neck"] + 3.0 * s, head=BOSS["tired_head"] - 2.0 * s, yaw=3.0 * math.sin(2 * math.pi * t))
    tail_lift(-6.0)
    keep_clear()
    plant_all()


def wake_pose(t):
    e = rig_legs.smoothstep
    up = e(t / 0.40)                                   # 고개를 듦
    alert = _bump(t, 0.25, 0.75)                       # 한 번 높이 치켜듦
    shake = math.sin(2 * math.pi * 3 * (t - 0.42)) * _bump(t, 0.42, 0.80)  # 머리를 털음
    root_world_offset(Vector((0, 0, -0.012 * HIP * (1 - up) - 0.002 * H)))
    spine_pitch(-2.0 * alert)
    neck_pose(neck=BOSS["sleep_neck"] * (1 - up) - 8.0 * alert, head=BOSS["sleep_head"] * (1 - up) - 6.0 * alert, yaw=12.0 * shake)
    tail_wave(t, sway=6.0 * _bump(t, 0.30, 1.0), k=3.0)
    keep_clear()
    paw = _bump(t, 0.62, 0.88)                         # 앞발을 한 번 구름
    for leg, L in LEGS.items():
        if leg == "FL" and paw > 0:
            LG.plant(leg, L["toe0"] + Vector((0, 0, 0.10 * HIP * paw)), foot_pitch=25.0 * paw)
        else:
            LG.plant(leg, L["toe0"])


def beam_pose(t):
    e = rig_legs.smoothstep
    wind = e(t / 0.22) * (1 - e((t - 0.30) / 0.10))            # 고개를 치켜듦(채비)
    aim = e((t - 0.30) / 0.10) * (1 - e((t - 0.84) / 0.16))    # 뿔을 겨눔 — 0.40 ~ 0.84 가 빛줄기
    sweep = -1 + 2 * e((t - 0.42) / 0.40)                      # 부채꼴: 한쪽 끝 → 반대쪽 끝
    root_world_offset(Vector((0, (0.035 * wind - 0.03 * aim) * HIP, -(0.01 * wind + 0.035 * aim) * HIP - 0.002 * H)))
    spine_pitch(-3.0 * wind + 2.0 * aim)
    neck_pose(neck=-12.0 * wind + BOSS["beam_neck"] * aim, head=-10.0 * wind + BOSS["beam_head"] * aim, yaw=BOSS["beam_fan"] * sweep * aim)
    tail_lift(10.0 * wind + 6.0 * aim)
    keep_clear()
    plant_all()


def chargeup_pose(t):
    e = rig_legs.smoothstep
    low = e(t / 0.40)                                  # 뿔을 낮춤
    coil = e((t - 0.10) / 0.50)                        # 몸을 뒤로 당겨 웅크림
    root_world_offset(Vector((0, 0.05 * coil * HIP, -0.05 * coil * HIP - 0.002 * H * (1 - coil))))
    spine_pitch(2.0 * coil)
    neck_pose(neck=BOSS["charge_neck"] * low, head=BOSS["charge_head"] * low)
    tail_lift(12.0 * coil)
    keep_clear()
    for leg, L in LEGS.items():
        tgt, fp = L["toe0"], 0.0
        if leg == "FR":  # 오른 앞발로 땅을 두 번 긁는다: 들어 앞으로 뻗고(앞 절반) 디딘 채 뒤로 긁어 온다(뒤 절반)
            for a, b in ((0.22, 0.52), (0.56, 0.86)):
                if a <= t < b:
                    u = (t - a) / (b - a)
                    lift = math.sin(math.pi * u / 0.55) if u < 0.55 else 0.0
                    reach = e(u / 0.5) - e((u - 0.5) / 0.5)
                    tgt = L["toe0"] + Vector((0, -0.16 * HIP * reach, 0.10 * HIP * lift))
                    fp = 20.0 * lift
        LG.plant(leg, tgt, foot_pitch=fp)


def charge_pose(t, g, stance):
    gait_pose("run", t, g, stance)
    gather = math.cos(2 * math.pi * (t - 0.9))
    neck_pose(neck=BOSS["charge_neck"] - 4.0 * gather, head=BOSS["charge_head"])  # 갤럽의 머리 끄덕임 위에 — 뿔은 내내 앞을 본다


def stomp_pose(t):
    e = rig_legs.smoothstep
    crouch = _bump(t, 0.0, 0.16)                               # 들기 전 살짝 웅크림
    rise = e((t - 0.08) / 0.30)                                # 앞을 듦 — 0.38 에 다
    slam = min(1.0, max(0.0, (t - 0.58) / 0.10)) ** 2          # 내리찍음(점점 빨리) — 0.68 에 땅
    up = rise * (1 - slam)
    wob = 0.04 * math.sin(2 * math.pi * 2.5 * (t - 0.38)) if 0.38 < t < 0.58 else 0.0
    theta = BOSS["rear"] * up * (1 + wob)
    dip = _bump(t, 0.68, 0.92)                                 # 찍은 뒤 앞이 눌렸다 돌아옴
    hipc = sum((L["hip0"] for L in LEGS.values() if not L["front"]), Vector()) / 2
    off = Vector((0, 0.06 * up * HIP, -(0.03 * crouch + 0.10 * up + 0.03 * dip) * HIP - 0.002 * H))
    root_world_offset(off)
    root_world_rot(Quaternion(X_, math.radians(-theta + 3.5 * dip + 2.0 * crouch)), pivot=hipc + off)
    spine_pitch(-4.0 * up)
    neck_pose(neck=0.45 * theta + 14.0 * dip, head=0.25 * theta + 8.0 * dip)  # 든 동안 머리는 몸만큼 젖혀지지 않는다 · 찍으며 숙임
    tail_lift(14.0 * up)
    keep_clear()
    fronts = [leg for leg, L in LEGS.items() if L["front"]]
    for leg, L in LEGS.items():
        if not L["front"]:
            LG.plant(leg, L["toe0"])                           # 뒷발은 디딘 채 — 무릎이 굽어 몸을 받친다
    w = e(theta / 7.0)                                         # 앞발: 디딤 풀이 ↔ 접은 자세(FK)
    fk_q, ik_q = {}, {}
    if w > 0:
        for i, leg in enumerate(sorted(fronts)):
            LG.reset(LEGS[leg]["chain"])
            k = 1.0 if i == 0 else 0.8                         # 한쪽을 조금 더 높이
            LG.flex(leg, "up", -22.0 * k)
            LG.flex(leg, "mid", 30.0 * k)
            LG.flex(leg, "ank", 75.0 * k)
        LG.update()
        fk_q = {n: pb[n].rotation_quaternion.copy() for leg in fronts for n in LEGS[leg]["chain"]}
    if w < 1:
        for leg in fronts:
            LG.reset(LEGS[leg]["chain"])
            LG.plant(leg, LEGS[leg]["toe0"])
        LG.update()
        ik_q = {n: pb[n].rotation_quaternion.copy() for leg in fronts for n in LEGS[leg]["chain"]}
    for n in set(fk_q) | set(ik_q):
        a = ik_q.get(n, fk_q.get(n))
        b = fk_q.get(n, a)
        pb[n].rotation_quaternion = a.slerp(b, w)


BOSS_POSES = dict(sleep=(sleep_pose, True), wake=(wake_pose, False), tired=(tired_pose, True), beam=(beam_pose, False),
                  chargeup=(chargeup_pose, False), stomp=(stomp_pose, False))


# ── 큰 몸 쓰러짐(--death-style fall, 유니콘 12-04) ────────────────────────────
# 기본 죽기(death_pose)는 앞 절반이 거의 멈춰 있다가 0.2 초에 넘어간다(「멈칫 → 툭」) — 보스의 마지막 장면에는 가볍다. 이 꼴은 2.75 초에 걸쳐
# ① 앞무릎이 먼저 꺾여 앞이 내려앉고 고개가 떨어지고 ② 뒤가 따라 주저앉고 ③ 옆으로 점점 빨리 넘어가 ④ 닿은 뒤 목 · 머리 · 꼬리가 땅에 내려앉는다.
# 다리 처리는 기본 죽기와 같다(디딘 발 선을 축으로 넘어가고 30° 넘게 기운 뒤 느슨하게 접음) — 힘 빠진 꼴(limp)은 다리 긴 몸에서 다리가 땅 밑으로 갔다(켈피).
def death_fall(t):
    e = rig_legs.smoothstep
    knees = e(t / 0.28)
    sag = e((t - 0.16) / 0.30)
    u = min(1.0, max(0.0, (t - 0.40) / 0.30))
    roll = 82.0 * u ** 1.8                                     # 0.70 에 땅
    if 0.70 < t < 0.84:
        roll -= 2.0 * math.sin(math.pi * (t - 0.70) / 0.14)    # 닿고 한 번 되튐
    fall = roll / 82.0
    settle = e((t - 0.68) / 0.26)
    hipc = sum((L["hip0"] for L in LEGS.values() if not L["front"]), Vector()) / 2
    off = Vector((0, 0, -(0.10 * knees + 0.22 * sag) * DEATH_FOLD * HIP))
    root_world_offset(off)
    root_world_rot(Quaternion(X_, math.radians(8.0 * knees * (1 - 0.6 * sag) * (1 - fall))), pivot=hipc + off)  # 앞이 먼저 내려앉음
    spine_pitch(3.0 * knees * (1 - fall))
    neck_pose(neck=(34.0 * knees + 10.0 * sag) * (1 - 0.6 * fall), head=14.0 * knees * (1 - fall))
    tail_lift(-8.0 * sag)
    if roll > 0:
        root_world_rot(Quaternion(Vector((0, 1, 0)), math.radians(roll)), pivot=Vector((LEFT_X, 0.0, GROUND)))
    w_fk = e((roll - 30.0) / 30.0)
    fk_q, ik_q = {}, {}
    if w_fk > 0:
        for leg, L in LEGS.items():
            LG.reset(L["chain"])
            LG.flex(leg, "up", (-15.0 if L["front"] else 10.0) * DEATH_FOLD)
            LG.flex(leg, "mid", 35.0 * DEATH_FOLD)
            LG.flex(leg, "ank", 30.0 * DEATH_FOLD)
        LG.update()
        fk_q = {n: pb[n].rotation_quaternion.copy() for L in LEGS.values() for n in L["chain"]}
    if w_fk < 1:
        for leg, L in LEGS.items():
            LG.reset(L["chain"])
            if leg.endswith("L") or roll < 1e-3:
                LG.plant(leg, L["toe0"])
            else:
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
    if settle > 0:  # 누운 뒤: 목 · 꼬리를 땅 쪽으로(뻗은 방향에 수직인 누운 축 둘레) — 메시가 땅에 닿는 각까지
        for bones, idx in ((HEAD[:-1] or HEAD, HEADV_ALL), (TAIL, TAILV)):
            if not bones or not len(idx):
                continue
            LG.update()
            d = LG.end_of(bones[-1]) - LG.world_head(bones[0])
            d.z = 0.0
            if d.length > 1e-4:
                _fit_turn(bones, Z_.cross(d.normalized()), idx, -60.0, 60.0, settle)


def hold_pose():
    for n, (hl, hq, hs) in HOLD.items():
        pb[n].location, pb[n].rotation_quaternion, pb[n].scale = hl, hq, hs


ROOT_Z0 = float((arm.matrix_world @ arm.data.bones[prof["root"]].head_local).z)


def lift_to_child():
    """뿌리 뼈의 위아래 이동을 --lift-bone 자식 뼈로 옮긴다(보이는 자세 그대로)."""
    if not LIFT_BONE:
        return
    dz = float((arm.matrix_world @ ROOT.head).z) - ROOT_Z0
    if abs(dz) < 1e-7:
        return
    root_world_offset(Vector((0, 0, -dz)))
    LG.update()
    c = pb[LIFT_BONE]
    Rb = (arm.matrix_world @ c.parent.matrix @ c.parent.bone.matrix_local.inverted() @ c.bone.matrix_local).to_3x3().normalized()
    c.location = c.location + Rb.inverted() @ Vector((0, 0, dz))
    LG.update()


def make(name, frames, fn, loop=True):
    """프레임마다 자세를 **동작 없이** 계산해 모아 둔 뒤 한꺼번에 키를 넣는다 — 동작이 붙은 채 view_layer.update() 를 부르면
    이미 넣은 키가 손으로 준 돌림을 덮어써 계산한 자세와 키가 어긋났다(2026-12-02 여우 척추 — 내보낸 뒤 어깨가 7 cm 높았다)."""
    arm.animation_data.action = None
    poses = []
    for f in range(frames + 1):
        LG.reset()
        hold_pose()
        t = (f % frames) / frames if loop else f / frames
        fn(t)
        follow_hips()
        LG.update()
        lift_to_child()
        poses.append(({n: pb[n].rotation_quaternion.copy() for n in ALL}, ROOT.location.copy(),
                      pb[LIFT_BONE].location.copy() if LIFT_BONE else None))
    act = bpy.data.actions.new(name)
    arm.animation_data.action = act
    for f, (qs, loc, cloc) in enumerate(poses):
        for n in ALL:
            pb[n].rotation_quaternion = qs[n]
            pb[n].keyframe_insert("rotation_quaternion", frame=f)
        ROOT.location = loc
        ROOT.keyframe_insert("location", frame=f)
        if LIFT_BONE:
            pb[LIFT_BONE].location = cloc
            pb[LIFT_BONE].keyframe_insert("location", frame=f)
        for n, (hl, hq, hs) in HOLD.items():
            pb[n].location, pb[n].scale = hl, hs
            pb[n].keyframe_insert("location", frame=f)
            pb[n].keyframe_insert("scale", frame=f)
    act.use_fake_user = True
    arm.animation_data.action = None
    print(f"[actions] {name}: {frames} 프레임 = {frames / FPS:.2f} s")
    return act


made = []
for a in ACTIONS:
    if STANCE_ON:
        for _line in rig_legs.gather_stance(LG, mesh, STANCE(a)):
            print(f"[actions] {a} {_line}")
    if GAIT_OF.get(a, a) in rig_legs.GAITS:
        gn = GAIT_OF.get(a, a)
        g, v, stance, n = gait_frames(gn, a)
        made.append(make(a, n, lambda t, gn=gn, g=g, stance=stance: gait_pose(gn, t, g, stance)))
        print(f"[actions] {a}: 땅 속도 {v * 100:.0f} cm/s · 디딤 거리 {stance * 100:.1f} cm · 주기 {n / FPS:.2f} s — 종 데이터 이 속도에서 1 배")
    elif a == "idle":
        made.append(make("idle", 48, idle_pose))
    elif a == "death":
        made.append(make("death", DEATH_FRAMES, {"limp": death_limp, "fall": death_fall}.get(DEATH_STYLE, death_pose), loop=False))
    elif a == "charge":  # 뿔을 낮춘 갤럽 — 속도는 --charge-speed(없으면 갤럽 기본)
        g, v, stance, n = gait_frames("run", "charge")
        made.append(make("charge", n, lambda t, g=g, stance=stance: charge_pose(t, g, stance)))
        print(f"[actions] charge: 땅 속도 {v * 100:.0f} cm/s · 디딤 거리 {stance * 100:.1f} cm · 주기 {n / FPS:.2f} s")
    elif a in BOSS_POSES:
        fn, loop = BOSS_POSES[a]
        made.append(make(a, int(opt(f"--{a}-frames", str(BOSS_FRAMES[a]))), fn, loop=loop))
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
