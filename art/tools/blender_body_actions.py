"""다리 없는 몸 공용 동작 — 세이렌 · 달팽이 · 해파리(art/tools/blender_rig_body.py 뼈대) — docs/art/rigging-guide.md 「다리 없는 몸」(#chain-bodies).

    "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" -b --factory-startup -P art/tools/blender_body_actions.py -- <리깅.glb> <결과.glb>
        [--actions …] [--hover 0.3] [--fps 24]

동작(종류마다, 기본 전부):
  siren: idle(떠서 꼬리 물결) · swim(돌고래 차기 — 제자리) · swimfast(빨리 — 게임 달리기 자리) · attack(앞으로 숙여 두 팔 뻗기) · death(앞으로 고꾸라지며 땅에 내려앉음)
  snail: idle(더듬이 흔들기) · walk(제자리 기기 — 목 늘었다 줄었다 · 발 물결) · attack(목을 뻗어 아래 더듬이로 낚아챔) · death(목 · 더듬이 늘어뜨림)
  jelly: idle(우산 맥박 · 촉수 흔들림) · swim(센 맥박 · 촉수 끌림) · attack(촉수 앞으로 채찍) · death(우산 늘어짐 · 촉수 처짐)
규칙: 뼈 길이는 그대로(돌림 · 뿌리 옮김만). 크기는 해파리 우산(bell, 자식 없음)만 — rig_legs.profile 의 scale_ok.
  사슬 물결은 마디마다 같은 각을 늦은 위상으로 나눈다(한 마디에 몰면 꺾여 찢어진다 — 관절 지도 「꼬리 · 어인 · 껍데기 · 해파리」).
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


FPS = int(opt("--fps", "24"))
# 떠 있는 높이(m, 기본 0) — 게임의 세이렌은 종 데이터 hover 가 캡슐을 띄우고 메시 경계 바닥을 캡슐 바닥에 붙이므로 굽지 않는다(0).
# 떠 있는 종 행동이 없는 몸을 띄워 보일 때만(죽기는 이 높이에서 땅으로 내려앉음)
HOVER = float(opt("--hover", "0"))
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
KIND = prof["kind"]
if KIND not in ("siren", "snail", "jelly"):
    raise SystemExit(f"다리 없는 몸 뼈대가 아님({KIND}) — art/tools/blender_rig_body.py 로 만든 뼈대를 쓴다")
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
e = rig_legs.smoothstep
TAU = 2 * math.pi
print(f"[body_actions] {KIND} 키 {H:.2f} m · 뼈 {len(ALL)}")


def turn(n, axis, deg):
    if abs(deg) > 1e-6:
        LG.turn(n, axis, deg)


def root_off(v):
    R0 = (MW @ arm.data.bones["root"].matrix_local).to_3x3().normalized()
    ROOT.location = ROOT.location + R0.inverted() @ v


def wave(chain, axis, amp, t, lag=0.6, grow=0.0, cycles=1.0, phase=0.0):
    """사슬 물결: 마디 j 가 amp × (1 + grow · j) 도를 위상 j · lag 늦게."""
    for j, n in enumerate(chain):
        turn(n, axis, amp * (1 + grow * j) * math.sin(TAU * cycles * t - j * lag + phase))


def low_z():
    co = rig_legs.mesh_points(mesh)
    return float(co[:, 2].min())


def land(keep=False):
    """몸 가장 낮은 점이 땅 밑이면 올림(keep = 땅 위로 떠 있으면 땅까지 내림)."""
    lz = low_z() - GROUND
    if lz < 0 or keep:
        root_off(Vector((0, 0, -lz)))


# ── 세이렌 ──────────────────────────────────────────────────────────
TAIL = [n for n in prof["tail"] if n.startswith("tail.")]


def siren_arms(swing=0.0, back=0.0, reach=0.0, drop=0.0):
    for s, sg in (("L", 1), ("R", -1)):
        turn(f"upper_arm.{s}", Y, sg * (swing + drop))      # + = 팔을 몸 쪽(아래)으로
        turn(f"upper_arm.{s}", X, back - reach)             # + = 뒤로, reach = 앞으로
        turn(f"forearm.{s}", X, -0.4 * reach + 0.3 * back)


def siren_idle(t):
    root_off(Vector((0, 0, HOVER + 0.008 * H * math.sin(TAU * t))))
    wave(TAIL, X, 2.0, t, lag=0.7, grow=0.15)
    for s in ("L", "R"):
        turn(f"fin.{s}", X, 4.0 * math.sin(TAU * t - 6 * 0.7))
    turn("spine", X, 1.0 * math.sin(TAU * t + 0.5))
    turn("head", Z, 4.0 * math.sin(TAU * t * 0.5))
    siren_arms(swing=3.0 * math.sin(TAU * t), back=2.0 * math.sin(TAU * t + 1.0))


def siren_swim(t):
    turn("hips", X, 6.0)  # 몸을 앞으로 조금 눕힘
    wave(TAIL, X, 5.0, t, lag=0.7, grow=0.15)
    for s in ("L", "R"):
        turn(f"fin.{s}", X, 9.0 * math.sin(TAU * t - 6 * 0.7))
    turn("chest", X, -2.0 * math.sin(TAU * t))
    siren_arms(swing=12.0, back=18.0)
    root_off(Vector((0, 0, HOVER + 0.01 * H * math.sin(TAU * t))))


def siren_swimfast(t):
    """빨리 헤엄(게임 달리기 자리): 더 눕히고 꼬리를 크고 빠르게 — 주기 0.67 s."""
    turn("hips", X, 10.0)
    wave(TAIL, X, 7.0, t, lag=0.7, grow=0.15)
    for s in ("L", "R"):
        turn(f"fin.{s}", X, 12.0 * math.sin(TAU * t - 6 * 0.7))
    turn("chest", X, -3.0 * math.sin(TAU * t))
    siren_arms(swing=16.0, back=26.0)
    root_off(Vector((0, 0, HOVER + 0.012 * H * math.sin(TAU * t))))


def siren_attack(t):
    a = e(t / 0.35) * (1 - e((t - 0.75) / 0.25))           # 숙이기
    r = e((t - 0.3) / 0.2) * (1 - e((t - 0.7) / 0.3))       # 팔 뻗기
    turn("spine", X, 10.0 * a)
    turn("chest", X, 8.0 * a)
    turn("neck", X, -6.0 * a)
    siren_arms(reach=40.0 * r, swing=-10.0 * r)
    wave(TAIL, X, -4.0 * a, 0.25, lag=0.0)                   # 꼬리를 앞으로 말아 힘 모음
    root_off(Vector((0, -0.04 * H * r, HOVER)))


def siren_death(t):
    d = e(t / 0.8)
    turn("spine", X, 18.0 * d)
    turn("chest", X, 14.0 * d)
    turn("neck", X, 18.0 * d)
    siren_arms(drop=20.0 * d, back=10.0 * d)
    for j, n in enumerate(TAIL):
        turn(n, X, -5.0 * d)
    root_off(Vector((0, 0, HOVER * (1 - d) - 0.03 * H * d)))
    land()


# ── 달팽이 ──────────────────────────────────────────────────────────
def stalks(sway, t, droop=0.0):
    for s, sg in (("L", 1), ("R", -1)):
        turn(f"eye.{s}.001", X, sway * math.sin(TAU * t + (0 if s == "L" else 1.3)) + droop)
        turn(f"eye.{s}.002", Y, sg * 0.6 * sway * math.sin(TAU * t + 0.8))
        turn(f"tentacle.{s}", Z, sg * 0.8 * sway * math.sin(TAU * t + 2.0))


def snail_idle(t):
    stalks(6.0, t)
    turn("neck.001", X, 1.5 * math.sin(TAU * t))


def snail_walk(t):
    s = math.sin(TAU * t)
    turn("neck.001", X, 3.0 * s)          # 목 늘었다 줄었다(숙임 ↔ 듦)
    turn("neck.002", X, -2.0 * s)
    turn("foot_front", X, -1.5 * s)
    turn("foot_back.001", X, 1.2 * math.sin(TAU * t - 1.5))
    turn("foot_back.002", X, 1.2 * math.sin(TAU * t - 3.0))
    stalks(4.0, 2 * t)
    land()


def snail_attack(t):
    a = e(t / 0.3) * (1 - e((t - 0.7) / 0.3))
    k = e((t - 0.25) / 0.15) * (1 - e((t - 0.55) / 0.25))
    turn("neck.001", X, -14.0 * a)    # 목을 앞 · 위로 뻗음
    turn("neck.002", X, -10.0 * a)
    turn("head", X, 18.0 * k)         # 머리를 내려 낚아챔
    for s, sg in (("L", 1), ("R", -1)):
        turn(f"tentacle.{s}", X, -40.0 * k)
        turn(f"tentacle.{s}", Z, -sg * 15.0 * k)
    stalks(3.0, t, droop=8.0 * a)
    land()


def snail_death(t):
    d = e(t / 0.8)
    turn("neck.001", X, 10.0 * d)
    turn("neck.002", X, 8.0 * d)
    turn("head", X, 8.0 * d)
    for s in ("L", "R"):
        turn(f"eye.{s}.001", X, 35.0 * d)
        turn(f"eye.{s}.002", X, 25.0 * d)
        turn(f"tentacle.{s}", X, 20.0 * d)
    land()


# ── 해파리 ──────────────────────────────────────────────────────────
CHAINS = prof["chains"]


def pulse(t, amt):
    """우산 맥박: 빨리 오므리고(0 ~ 0.3) 천천히 폄. 촉수 밑동은 옮기지 않는다(뼈 사이 거리가 바뀌면 rig_check 뼈 길이 실패 —
    촉수 머리는 우산 치마 안쪽이라 몇 % 오므림에 드러나지 않는다)."""
    p = e(t / 0.3) * (1 - e((t - 0.3) / 0.7))
    sxy, sz = 1 - amt * p, 1 + 0.6 * amt * p
    pb["bell"].scale = Vector((sxy, sz, sxy))
    return p


def tentacles(t, amp, lag=0.7, grow=0.25, bias=0.0, cycles=1.0):
    for i, ch in enumerate(CHAINS):
        ax = X if i % 2 == 0 else Y
        ph = i * 1.7
        for j, n in enumerate(ch):
            turn(n, ax, amp * (1 + grow * j) * math.sin(TAU * cycles * t - j * lag + ph))
            if bias:
                turn(n, X, bias * (1 + 0.5 * j) / len(ch))


def jelly_idle(t):
    p = pulse(t, 0.04)
    root_off(Vector((0, 0, 0.012 * H * p)))
    tentacles(t, 2.5)


def jelly_swim(t):
    p = pulse(t, 0.07)
    root_off(Vector((0, 0, 0.03 * H * p)))
    tentacles(t, 3.0, bias=4.0 * p)


def jelly_attack(t):
    w = e(t / 0.35) * (1 - e((t - 0.6) / 0.4))
    pulse(min(t * 2, 1.0), 0.06)
    for i, ch in enumerate(CHAINS):
        for j, n in enumerate(ch):
            lagw = e((t - 0.05 * j) / 0.35) * (1 - e((t - 0.6 - 0.05 * j) / 0.4))
            turn(n, X, -6.0 * lagw * (1 + 0.3 * j))  # 끝으로 갈수록 늦게 · 크게 — 앞(-Y)으로 채찍
    root_off(Vector((0, -0.02 * H * w, 0)))


def jelly_death(t):
    d = e(t / 0.8)
    pb["bell"].scale = Vector((1 + 0.04 * d, 1 - 0.15 * d, 1 + 0.04 * d))
    for i, ch in enumerate(CHAINS):
        sg = 1 if i % 2 == 0 else -1
        for j, n in enumerate(ch):
            turn(n, X if i % 2 == 0 else Y, sg * 4.0 * d)
    root_off(Vector((0, 0, -0.08 * H * d)))


SETS = {
    "siren": [("idle", 48, siren_idle, True), ("swim", 24, siren_swim, True), ("swimfast", 16, siren_swimfast, True), ("attack", 24, siren_attack, False),
              ("death", 24, siren_death, False)],
    "snail": [("idle", 48, snail_idle, True), ("walk", 48, snail_walk, True), ("attack", 24, snail_attack, False), ("death", 24, snail_death, False)],
    "jelly": [("idle", 48, jelly_idle, True), ("swim", 36, jelly_swim, True), ("attack", 24, jelly_attack, False), ("death", 24, jelly_death, False)],
}[KIND]
WANT = opt("--actions", ",".join(a for a, *_ in SETS)).split(",")


def make(name, frames, fn, loop=True):
    arm.animation_data.action = None
    poses = []
    for f in range(frames + 1):
        LG.reset()
        fn((f % frames) / frames if loop else f / frames)
        LG.update()
        poses.append({n: (pb[n].rotation_quaternion.copy(), pb[n].location.copy(), pb[n].scale.copy()) for n in ALL})
    act = bpy.data.actions.new(name)
    arm.animation_data.action = act
    for f, ps in enumerate(poses):
        for n in ALL:
            q, l, s = ps[n]
            pb[n].rotation_quaternion, pb[n].location, pb[n].scale = q, l, s
            pb[n].keyframe_insert("rotation_quaternion", frame=f)
            pb[n].keyframe_insert("location", frame=f)
            pb[n].keyframe_insert("scale", frame=f)
    act.use_fake_user = True
    arm.animation_data.action = None
    print(f"[body_actions] {name}: {frames} 프레임 = {frames / FPS:.2f} s")
    return act


made = [make(a, fr, fn, lp) for a, fr, fn, lp in SETS if a in WANT]
for tr in list(arm.animation_data.nla_tracks):
    arm.animation_data.nla_tracks.remove(tr)
for act in made:
    tr = arm.animation_data.nla_tracks.new()
    tr.name = act.name
    tr.strips.new(act.name, 0, act)
LG.reset()
bpy.ops.export_scene.gltf(filepath=DST, export_format="GLB", export_animations=True, export_animation_mode="ACTIONS")
print(f"[body_actions] 저장 {DST} — 동작 {[a.name for a in made]}")
