"""게 공용 동작 — 가만히 · 옆걸음 · 집게 치기 · 죽기(docs/art/rigging-guide.md 「게(갑각류) 공용 뼈대」(#crab)).

    "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" -b --factory-startup -P art/tools/blender_crab_actions.py -- <리깅.glb> <결과.glb>
        [--actions idle,walk,attack,death] [--walk-speed <cm/s>] [--claw-raise 20] [--death-drop 0.12] [--fps 24]

뼈대는 art/tools/blender_rig_crab.py(프로필 "crab" — art/tools/rig_legs.py). 기준은 네발과 같다: 뼈는 돌리기만(뿌리만 자리), 다리는 늘이지 않는 IK.
- 다리 IK: 발끝 마디(leg<n>_tip)는 쉰 자세 방향(몸을 따라 돎)으로 두고, 밑마디 · 가운데 마디를 두 뼈 해석 IK 로 — 무릎 꼭지는 **위**(다리마다 세로 평면).
  닿지 않으면 발끝을 밑마디 쪽으로 세운다(늘이지 않음).
- 옆걸음: 게는 옆으로 걷는다 — 몸 오른쪽(-X)으로 가고 디딘 발끝은 땅 속도로 +X 로(rig_check.py --move-axis x). 네 다리씩 두 무리
  (왼 1 · 3 + 오 2 · 4 ↔ 왼 2 · 4 + 오 1 · 3)가 번갈아 — 실제 게의 번갈아 네 발 걸음. 보폭은 가장 짧은 다리가 닿는 범위 안.
- 집게 치기: 집게를 들어 벌렸다(움직이는 손가락) 앞으로 내리치며 닫는다. 가만히는 집게를 천천히 여닫고 몸을 조금 오르내림.
- 죽기: 몸이 내려앉으며 다리를 몸 아래로 오므림(마디마다 굽힘) · 집게 늘어뜨림, 프레임마다 몸이 땅을 파지 않게.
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


ACTIONS = opt("--actions", "idle,walk,attack,death").split(",")
FPS = int(opt("--fps", "24"))
CLAW_RAISE = float(opt("--claw-raise", "20"))  # 공격 때 집게 드는 각(도) — 큰 집게 밑동 가죽이 몸과 이어져 들수록 찢어진다(카르키노스 35° 찢어짐 17 → 20° 0)
DEATH_DROP = float(opt("--death-drop", "0.12"))  # 죽기 몸 내려앉음(키 배수) — 0.22 는 다리 늘음 2.05
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=SRC)
scene = bpy.context.scene
scene.render.fps, scene.render.fps_base = FPS, 1
arm = next(o for o in scene.objects if o.type == "ARMATURE")
mesh = max((o for o in scene.objects if o.type == "MESH"), key=lambda o: len(o.data.vertices))
for o in list(scene.objects):
    if o.type == "MESH" and o != mesh:
        bpy.data.objects.remove(o, do_unlink=True)
for a in list(bpy.data.actions):
    bpy.data.actions.remove(a)
arm.animation_data_create()
arm.animation_data.action = None
prof = rig_legs.profile(arm)
if prof["kind"] != "crab":
    raise SystemExit(f"게 뼈대가 아님({prof['kind']}) — art/tools/blender_rig_crab.py 로 만든 뼈대를 쓴다")
LG = rig_legs.Legs(arm, prof)
pb = arm.pose.bones
ROOT = pb["root"]
ALL = [b.name for b in pb]
MW = arm.matrix_world
REST = rig_legs.mesh_points(mesh)
H = float(np.ptp(REST[:, 2]))
GROUND = float(REST[:, 2].min())
X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))
rest = {b.name: (MW @ b.head_local).copy() for b in arm.data.bones}
rest_t = {b.name: (MW @ b.tail_local).copy() for b in arm.data.bones}
LEGS = {}
for k, L in prof["legs"].items():
    a, b, c = L["chain"]
    LEGS[k] = dict(chain=(a, b, c), l1=(rest[b] - rest[a]).length, l2=(rest[c] - rest[b]).length, l3=(rest_t[c] - rest[c]).length,
                   tip0=rest_t[c].copy(), d3=(rest_t[c] - rest[c]).normalized(), side=k[-1], n=int(k[:-1]))
print(f"[crab_actions] 키 {H:.2f} m · 다리 {len(LEGS)} · 집게 {list(prof.get('claws', {}))}")


def head(n):
    return MW @ pb[n].head


def aim(n, target, end):
    LG.update()
    b = pb[n]
    h = head(n)
    cur, want = end - h, target - h
    if cur.length < 1e-9 or want.length < 1e-9:
        return
    qw = cur.normalized().rotation_difference(want.normalized())
    Mq = (MW @ b.matrix).to_quaternion()
    b.rotation_quaternion = b.rotation_quaternion @ (Mq.inverted() @ qw @ Mq)


def body_q():
    R = (MW @ pb["root"].matrix).to_3x3().normalized()
    R0 = (MW @ arm.data.bones["root"].matrix_local).to_3x3().normalized()
    return (R @ R0.inverted()).to_quaternion()


def plant(k, tip):
    """다리 k 의 발끝을 tip 에: 발끝 마디는 쉰 방향(몸을 따라), 밑 · 가운데 마디는 두 뼈 IK(무릎 꼭지 위) — 늘이지 않음."""
    L = LEGS[k]
    a, b, c = L["chain"]
    LG.update()
    B = head(a)
    q = body_q()
    d3 = q @ L["d3"]
    A = tip - d3 * L["l3"]
    far = (L["l1"] + L["l2"]) * 0.995
    if (A - B).length > far:  # 닿지 않음 → 발끝 마디를 밑마디 쪽으로 세운다
        lo, hi = 0.0, 1.0
        aimd = (tip - B).normalized()
        mix = lambda m: (d3 * (1 - m) + aimd * m).normalized()
        for _ in range(24):
            m = (lo + hi) / 2
            if (tip - mix(m) * L["l3"] - B).length > far:
                lo = m
            else:
                hi = m
        A = tip - mix(hi) * L["l3"]
    u = A - B
    d = max(min(u.length, (L["l1"] + L["l2"]) * 0.9999), abs(L["l1"] - L["l2"]) + 1e-4)
    u = u.normalized()
    up = q @ Z
    w = up - u * up.dot(u)
    w = w.normalized() if w.length > 1e-6 else (q @ X).cross(u).normalized()
    ca = max(-1.0, min(1.0, (L["l1"] ** 2 + d * d - L["l2"] ** 2) / (2 * L["l1"] * d)))
    K = B + u * (L["l1"] * ca) + w * (L["l1"] * math.sqrt(max(0.0, 1 - ca * ca)))
    aim(a, K, head(b))
    LG.update()  # 다음 마디 끝은 앞 마디를 돌린 뒤에 읽는다 — 돌리기 전 자리를 넘기면 가운데 · 끝 마디가 옛 자리로 겨눠 발끝이 0.38 m 빗나갔다(옆걸음 미끄러짐 29 cm)
    aim(b, B + u * d, head(c))
    LG.update()
    aim(c, tip, MW @ pb[c].tail)


def curl(k, amt):
    """다리를 몸 아래로 오므림(FK) — 마디마다 다리 세로 평면에서 아래로."""
    L = LEGS[k]
    for i, n in enumerate(L["chain"]):
        LG.update()
        h = head(n)
        e = MW @ pb[n].tail
        d = (e - h)
        ax = Z.cross(d)
        if ax.length < 1e-6:
            continue
        LG.turn(n, ax.normalized(), (12.0, 35.0, 30.0)[i] * amt)


def root_off(v):
    R0 = (MW @ arm.data.bones["root"].matrix_local).to_3x3().normalized()
    ROOT.location = ROOT.location + R0.inverted() @ v


def claws(opn=0.0, raise_=0.0, strike=0.0):
    """opn: 움직이는 손가락 벌림(0 ~ 1) · raise_: 집게 들기(도) · strike: 앞으로 내리치기(도)."""
    for s, ch in prof.get("claws", {}).items():
        arm_b, fore, hand, finger = ch
        sg = 1 if s == "L" else -1
        if raise_:
            LG.turn(arm_b, Y, -sg * raise_ * 0.5)
            LG.turn(fore, X, -raise_)
        if strike:
            LG.turn(fore, X, strike)
        if opn:
            LG.update()
            hb = MW @ pb[hand].head
            ht = MW @ pb[hand].tail
            fb = MW @ pb[finger].head
            ft = MW @ pb[finger].tail
            ax = (ht - hb).cross(ft - fb)
            if ax.length > 1e-6:
                LG.turn(finger, ax.normalized(), -35.0 * opn)


def ground_fit():
    """몸 정점(다리 끝 빼고)이 땅 밑으로 가면 뿌리를 올린다."""
    co = rig_legs.mesh_points(mesh)
    low = float(co[:, 2].min()) - GROUND
    if low < 0:
        root_off(Vector((0, 0, -low)))


# ── 옆걸음 계획 ──
GROUP_A = {k for k, L in LEGS.items() if (L["n"] % 2 == 1) == (L["side"] == "L")}
BETA = 0.5


def plan_walk(v):
    """다리마다 발끝을 x 로 옮겨 닿는 범위(밑마디에서 3D 거리 ≤ (위 + 가운데 마디) × 0.97 + 끝 마디, ≥ 그 0.55 배)를 재어
    보폭 = 가장 좁은 범위, 다리마다 디딤 가운데 = 그 범위 안(네발 plan_gait 와 같은 생각 — 처음 판은 x 만 보아 오른 다리 2 가 닿지 않고 땅을 팠다)."""
    spans = {}
    for k, L in LEGS.items():
        B = rest[L["chain"][0]]
        reach = (L["l1"] + L["l2"]) * 0.93  # 몸 오르내림 · 기울임 몫을 남김. 발끝 마디는 쉰 방향 그대로이므로 발목(발끝 − 끝 마디)이 위 · 가운데 마디 닿는 범위 안
        ok = [x for x in np.arange(-1.5, 1.5, 0.005)
              if max(0.45 * reach, abs(L["l1"] - L["l2"]) * 1.2) <= (L["tip0"] + Vector((float(x), 0, 0)) - L["d3"] * L["l3"] - B).length <= reach]
        spans[k] = (min(ok), max(ok)) if ok else (0.0, 0.0)
    width = min(min(hi - lo for lo, hi in spans.values()) * 0.9, 0.12 * H)  # 보폭 한도 = 키 12 %(넘으면 걸음이 느릿해 보임)
    frames = max(rig_legs.MIN_FRAMES, int(math.floor(width / (v * BETA) * FPS)))
    stance = v * BETA * frames / FPS
    if stance > width:
        stance = width
        v = stance / (BETA * frames / FPS)
    center = {k: min(max(0.0, lo + stance / 2), hi - stance / 2) for k, (lo, hi) in spans.items()}
    return dict(v=v, stance=stance, frames=frames, lift=0.06 * H, center=center, width=width)


WALK = {}


def walk(t):
    g = WALK
    bob = 0.006 * H * (1 + math.cos(4 * math.pi * t)) / 2  # 위로만(땅에 놓인 큰 집게가 땅을 파지 않게)
    root_off(Vector((0, 0, bob)))
    LG.turn("body", Y, 1.0 * math.sin(4 * math.pi * t))
    claws(opn=0.15 + 0.1 * math.sin(2 * math.pi * t), raise_=10.0)  # 걸을 때 집게를 들고 다닌다
    for k, L in LEGS.items():
        p = (t - (0.0 if k in GROUP_A else 0.5)) % 1.0
        if p < BETA:
            s = p / BETA
            x, z = -g["stance"] / 2 + g["stance"] * s, 0.0  # 디딘 발은 +X 로(몸은 -X 로 감)
        else:
            s = (p - BETA) / (1 - BETA)
            x = g["stance"] / 2 - g["stance"] * rig_legs.smoothstep(s)
            z = g["lift"] * math.sin(math.pi * s) ** 0.7
        plant(k, L["tip0"] + Vector((x + g["center"][k], 0, z)))


def idle(t):
    s = math.sin(2 * math.pi * t)
    root_off(Vector((0, 0, 0.004 * H * s)))
    claws(opn=0.3 + 0.3 * math.sin(4 * math.pi * t), raise_=3.0 * (1 + s) / 2)  # 쉰 자세 아래로는 안 내림(큰 집게가 땅에 놓여 있다)
    for k, L in LEGS.items():
        plant(k, L["tip0"])


def attack(t):
    """들어 벌림(0 ~ 0.4) → 닫으며 내려침(0.5 ~ 0.62, 쉰 자세 위 5° 까지) → 제자리(0.8 ~ 1). 집게는 쉰 자세 아래로 안 간다(땅을 판다)."""
    e = rig_legs.smoothstep
    lift = e(t / 0.4) * (1 - 0.85 * e((t - 0.5) / 0.12)) * (1 - e((t - 0.8) / 0.2))
    opn = e(t / 0.35) * (1 - e((t - 0.5) / 0.1))
    lunge = e((t - 0.45) / 0.15) * (1 - e((t - 0.75) / 0.25))
    root_off(Vector((0, -0.02 * H * lunge, 0.01 * H * lift)))
    LG.turn("body", X, -4.0 * lift + 2.0 * lunge)  # 집게를 들 때 앞이 들림(-X 둘레 = 머리 -Y 쪽이 위 — 앞이 내려가면 뒷다리가 닿지 않아 끝이 땅을 판다)
    claws(opn=opn, raise_=CLAW_RAISE * lift)
    ground_fit()  # 내리칠 때 앞이 숙어 큰 집게 · 입이 땅을 34 mm 팠다 — 다리를 딛기 전에 몸을 올린다
    for k, L in LEGS.items():
        plant(k, L["tip0"])


def death(t):
    """몸이 내려앉는 동안 발끝은 디딘 자리(늘이지 않는 IK — 무릎이 솟음), 다 앉은 뒤 다리 끝 마디를 들어 늘어뜨림 · 집게 내려놓음."""
    e = rig_legs.smoothstep
    drop = e(t / 0.7)
    lift = e((t - 0.7) / 0.3)
    root_off(Vector((0, 0, -DEATH_DROP * H * drop)))
    LG.turn("body", Y, 6.0 * drop)
    claws(opn=0.6 * drop)
    for k, L in LEGS.items():
        plant(k, L["tip0"])
        if lift > 0:
            n = L["chain"][2]
            LG.update()
            d = (MW @ pb[n].tail) - head(n)
            ax = d.cross(Z)
            if ax.length > 1e-6:
                LG.turn(n, ax.normalized(), -25.0 * lift)
    ground_fit()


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
    print(f"[crab_actions] {name}: {frames} 프레임 = {frames / FPS:.2f} s")
    return act


made = []
for a in ACTIONS:
    if a == "walk":
        WALK.update(plan_walk(float(opt("--walk-speed", str(25.0 * H))) / 100.0))
        made.append(make("walk", WALK["frames"], walk))
        print(f"[crab_actions] walk: 옆걸음 땅 속도 {WALK['v'] * 100:.0f} cm/s(-X 로) · 디딤 {WALK['stance'] * 100:.1f} cm(닿는 폭 {WALK['width'] * 100:.1f}) — rig_check --move-axis x --speed walk={WALK['v'] * 100:.0f}")
    elif a == "idle":
        made.append(make("idle", 48, idle))
    elif a == "attack":
        made.append(make("attack", 24, attack, loop=False))
    elif a == "death":
        made.append(make("death", 24, death, loop=False))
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
print(f"[crab_actions] 저장 {DST} — 동작 {[a.name for a in made]}")
