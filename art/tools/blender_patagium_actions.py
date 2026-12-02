"""비막 네발(볼퍼팅어 — 날다람쥐 막) 막 동작: 펴기 · 접기 · 활공 · 막 가만히 — docs/art/rigging-guide.md 「볼퍼팅어 비막」.

    "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" -b --factory-startup -P art/tools/blender_patagium_actions.py -- <세트.glb> <결과.glb>
        [--spread 40] [--fold 25] [--glide-lift 1.0] [--fps 24] [--stance 0] [--spread-add 0,0]

입력은 공용 네발 세트(blender_rigify_quadruped.py --splay 1 → blender_rig_weights.py → blender_quadruped_actions.py — 걷기 · 뛰기 · 가만히 · 죽기).
막은 앞발목 ↔ 뒷발목 사이 판이라 다리를 옆으로 벌리면 펴지고 모으면 접힌다(뼈 따로 없음 — 무게가 앞 · 뒷다리와 척추를 섞음).
쉼 자세(메시)는 다리를 옆 아래로 40 ~ 50° 벌린 반쯤 편 막(요구서) — 펴기는 그 위로 --spread 도(수평까지), 접기는 --fold 도 몸 밑으로.
- spread(한 번 0.5 s): 쉼 → 다 편 막. 발은 땅에서 들림(뛰어오르기 앞 — 몸을 조금 낮췄다 폄).
- fold(한 번 0.5 s): 다 편 막 → 접은 막(다리를 몸 밑으로) — 땅에 내린 뒤.
- glide(되풀이 1.5 s): 다 편 막으로 떠서 몸 수평, 꼬리 방향타 흔들림 · 몸 굴림 조금. 뿌리가 엉덩이 높이 × --glide-lift 만큼 떠 있다.
- membrane_idle(되풀이 3 s): 쉼 자세 막을 숨 쉬듯 조금 폈다 모음(±6°) — 발은 땅.
- --stance K 또는 "K,동작=K2"(12-03 — blender_quadruped_actions.py 와 같은 값, 여기선 idle 값을 씀): 땅 자세를 다리 모은 자리로(rig_legs.gather_stance). 펴기는 그 자리에서 시작,
  접기는 그 자리로 끝(몸 밑 --fold 대신 — 막 걷음은 옆구리 뼈 blender_membrane_bones.py 몫), 막 가만히는 그 자리에 디딤. 활공은 쉼 자리 그대로 벌림.
"""
import math
import os
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rig_legs  # noqa: E402

argv = sys.argv[sys.argv.index("--") + 1:]
SRC, DST = argv[0], argv[1]


def opt(n, d):
    return argv[argv.index(n) + 1] if n in argv else d


SPREAD = float(opt("--spread", "40"))
FOLD = float(opt("--fold", "25"))
LIFT = float(opt("--glide-lift", "1.0"))
FPS = int(opt("--fps", "24"))
STANCE = rig_legs.stance_spec(opt("--stance", "0"))("idle")  # 동작마다 값("1.0,run=1.2")을 받아도 막 동작의 땅 자세는 가만히 값 — 펴기는 가만히에서 시작, 접기는 가만히로 끝
SPREAD_ADD = [float(x) for x in opt("--spread-add", "0,0").split(",")]  # 펴기 · 활공에서 앞 · 뒷다리에 더하는 벌림(도) — 쉼 메시가 다리를 모은 판일 때
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=SRC)
scene = bpy.context.scene
scene.render.fps, scene.render.fps_base = FPS, 1
arm = next(o for o in scene.objects if o.type == "ARMATURE")
pb = arm.pose.bones
arm.animation_data_create()
keep = [a for a in bpy.data.actions]
for a in keep:
    a.use_fake_user = True
arm.animation_data.action = None
LG = rig_legs.Legs(arm)
prof = LG.prof
ROOT = pb[prof["root"]]
ALL = [b.name for b in arm.pose.bones]
HIP = float(sum(L["hip0"].z - L["toe0"].z for L in LG.legs.values() if not L["front"]) / 2)
FWD = Vector((0, -1, 0))
MESH0 = max((o for o in scene.objects if o.type == "MESH"), key=lambda o: len(o.data.vertices))
if STANCE > 0:
    for _line in rig_legs.gather_stance(LG, MESH0, STANCE):
        print(f"[patagium_actions] {_line}")
TAIL = prof["tail"]


def smooth(x):
    x = min(1.0, max(0.0, x))
    return x * x * (3 - 2 * x)


def legs_out(a):
    """다리를 몸 옆으로(+) · 몸 밑으로(−) a 도 — 위다리(어깨 · 허벅지 아래 마디)를 몸 앞뒤 축 둘레로. 왼쪽 다리는 +X 로 벌어진다."""
    for leg, L in LG.legs.items():
        sg = 1 if leg[1] == "L" else -1
        up = L["chain"][L["up"]]
        aa = a * (1 + SPREAD_ADD[0 if L["front"] else 1] / SPREAD) if a > 0 and SPREAD else a  # 다리마다 더 벌림(모은 쉼 메시 — 시험)
        LG.turn(up, FWD, sg * aa)  # 앞(−Y) 축 둘레 — 왼 다리를 +X(바깥)로(부호를 거꾸로 하면 펴기가 다리를 몸 밑으로 모았다)
        # 아랫다리는 펴서 막을 판판하게(벌릴 때) · 접을 때 굽힘
        LG.flex(leg, "mid", -0.25 * aa)


def root_up(dz):
    R0 = (arm.matrix_world @ arm.data.bones[prof["root"]].matrix_local).to_3x3().normalized()
    ROOT.location = ROOT.location + R0.inverted() @ Vector((0, 0, dz))


def tail_sway(t, amp):
    for i, n in enumerate(TAIL):
        LG.turn(n, Vector((0, 0, 1)), amp * math.sin(2 * math.pi * (t - 0.08 * i)))


MESH = max((o for o in scene.objects if o.type == "MESH"), key=lambda o: len(o.data.vertices))
GROUND = float(rig_legs.mesh_points(MESH)[:, 2].min())


def keep_above_ground():
    """다리를 벌리거나 모으면 발끝이 땅 밑으로 돈다(접기 파고듦 34 mm) — 가장 낮은 정점이 땅 위에 오게 몸을 올림."""
    LG.update()
    z = float(rig_legs.mesh_points(MESH)[:, 2].min())
    if z < GROUND:
        root_up(GROUND - z)


def stance_pose():
    """땅 자세(모은 다리 — --stance) 뼈 돌림: 네 발을 디딤 자리에."""
    LG.reset()
    for leg, L in LG.legs.items():
        LG.plant(leg, L["toe0"])
    LG.update()
    return {n: pb[n].rotation_quaternion.copy() for n in ALL}


LEGB = [n for L in LG.legs.values() for n in L["chain"]]
STANCE_Q = stance_pose() if STANCE > 0 else None
LG.reset()


def toward(q_from, w):
    """다리 뼈를 지금 돌림 → q_from(땅 자세) 쪽으로 w 만큼(0 = 지금 그대로, 1 = 땅 자세)."""
    for n in LEGB:
        pb[n].rotation_quaternion = pb[n].rotation_quaternion.slerp(q_from[n], w)


def spread(t):
    c = smooth(t)
    if STANCE_Q:
        # 모은 땅 자세에서 뛰어올라(발이 바로 땅을 떠남 — 웅크리면 모은 발이 벌어지며 땅을 9 cm 끌었다) 활공 높이에서 다 편 막
        root_up(LIFT * HIP * c)
        legs_out(SPREAD * c)
        toward(STANCE_Q, 1 - c)
    else:
        root_up(-0.08 * HIP * math.sin(math.pi * c))  # 펴며 몸을 조금 낮췄다 올림(뛰기 앞 웅크림)
        legs_out(SPREAD * c)
    keep_above_ground()


def fold(t):
    c = smooth(t)
    if STANCE_Q:
        # 활공 높이 · 다 편 막에서 내려앉아 모은 땅 자세로 끝(가만히 첫 프레임과 같음) — 발은 끝에서 땅에 닿음
        root_up(LIFT * HIP * (1 - c))
        legs_out(SPREAD * (1 - c))
        toward(STANCE_Q, c)
    else:
        legs_out(SPREAD * (1 - c) - FOLD * c)
    keep_above_ground()


def glide(t):
    root_up(LIFT * HIP)
    legs_out(SPREAD + 3.0 * math.sin(2 * math.pi * t))
    LG.turn(prof["root"], FWD, 4.0 * math.sin(2 * math.pi * t))  # 몸 굴림(방향 잡기)
    tail_sway(t, 8.0)


def membrane_idle(t):
    a = 6.0 * math.sin(2 * math.pi * t)
    for leg, L in LG.legs.items():  # 발은 땅에 두고 위다리만 — 몸이 숨 쉬듯 오르내림
        pass
    root_up(0.01 * HIP * math.sin(2 * math.pi * t))
    tail_sway(t, 3.0)
    for n in prof["spine"]:
        LG.turn(n, Vector((1, 0, 0)), 0.3 * a)
    for leg, L in LG.legs.items():  # 척추를 돌린 뒤 디딤(예전엔 먼저 디뎌 척추 숨이 발을 끌었다 — 파고듦 11 mm · 미끄러짐 2.5 cm, 12-03)
        LG.plant(leg, L["toe0"])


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
    print(f"[patagium_actions] {name}: {frames} 프레임 = {frames / FPS:.2f} s")


for a in ("spread", "fold", "glide", "membrane_idle"):
    if bpy.data.actions.get(a):
        bpy.data.actions.remove(bpy.data.actions[a])
make("spread", int(0.5 * FPS), spread, loop=False)
make("fold", int(0.5 * FPS), fold, loop=False)
make("glide", int(1.5 * FPS), glide)
make("membrane_idle", int(3 * FPS), membrane_idle)
LG.reset()
bpy.ops.export_scene.gltf(filepath=DST, export_format="GLB", export_animations=True, export_animation_mode="ACTIONS",
                          export_skins=True)
print("[patagium_actions] 저장", DST)
