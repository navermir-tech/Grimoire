"""네발 공용 동작 — 달리기(갤럽) · 가만히 · 죽기를 스크립트 키로 만든다(Q340 — docs/art/creature-3d.md 「공용 동작」, 크레딧 0).

    "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" -b --factory-startup -P art/tools/blender_quadruped_actions.py -- <리깅.glb> <결과.glb> --rig tripo|rigify [--actions run,idle,death]

- 같은 스크립트가 뼈 이름 표만 바꿔 Tripo 자동 리깅 뼈대(tripo::Root · Spine_n · Head_n · Tail_n · 0_/1_<Left|Right>_Limb_n)와
  Rigify 네발 공용 뼈대(root · spine.00n · front_thigh/shin/foot/toe · thigh/shin/foot/toe)에 같은 동작을 넣는다.
  Rigify 공용 뼈대 종끼리는 이 세트 한 벌을 언리얼 리타깃(Scripts/Creatures/retarget_creature_anim.py)으로 나눠 쓴다.
- 다리는 뼈마다 축이 달라도 같은 뜻이 되게 **월드 옆축(X)** 둘레로 돌린다(머리가 -Y — 앞으로 휘두르기 = X 둘레 음의 각).
- 있던 동작(걷기 · hop)은 그대로 두고 더해 모두 내보낸다(언리얼에서 애님 여럿).
- 달리기: 회전 갤럽(뒷다리 왼 · 오 → 앞다리 왼 · 오, 한 번 뜸), 12 프레임 0.5 s 되풀이.
  가만히: 숨(척추 ±1.5°) · 고개 돌림 · 꼬리 흔들기, 48 프레임 2 s 되풀이.
  죽기: 다리가 꺾이고 주저앉아 옆으로 쓰러짐, 24 프레임 1 s — 마지막 프레임에 멈춘다(되풀이 안 함).
"""
import math
import sys

import bpy
from mathutils import Quaternion, Vector

argv = sys.argv[sys.argv.index("--") + 1:]
SRC, DST = argv[0], argv[1]


def opt(name, default):
    return argv[argv.index(name) + 1] if name in argv else default


RIG = opt("--rig", "tripo")
ACTIONS = opt("--actions", "run,idle,death").split(",")


def tripo_leg(i, side):
    return [f"tripo::{i}_{side}_Limb_{k}" for k in range(4)]


ROLES = {
    "tripo": dict(
        root="tripo::Root", spine=["tripo::Spine_0", "tripo::Spine_1", "tripo::Spine_2"], head=["tripo::Head_0", "tripo::Head_1"],
        tail=["tripo::Tail_0", "tripo::Tail_1", "tripo::Tail_2"],
        legs={"FL": tripo_leg(0, "Left"), "FR": tripo_leg(0, "Right"), "BL": tripo_leg(1, "Left"), "BR": tripo_leg(1, "Right")}),
    "rigify": dict(
        root="root", spine=["spine.005", "spine.006", "spine.007", "spine.008"], head=["spine.009", "spine.010", "spine.011"],
        tail=["spine.003", "spine.002", "spine.001"],
        legs={"FL": ["front_thigh.L", "front_shin.L", "front_foot.L", "front_toe.L"], "FR": ["front_thigh.R", "front_shin.R", "front_foot.R", "front_toe.R"],
              "BL": ["thigh.L", "shin.L", "foot.L", "toe.L"], "BR": ["thigh.R", "shin.R", "foot.R", "toe.R"]}),
}[RIG]

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=SRC)
scene = bpy.context.scene
arm = next(o for o in scene.objects if o.type == "ARMATURE")
meshes = [o for o in scene.objects if o.type == "MESH" and len(o.data.polygons) > 200]
for o in list(scene.objects):
    if o.type == "MESH" and o not in meshes:
        bpy.data.objects.remove(o, do_unlink=True)
bpy.context.view_layer.update()
zs = [(o.matrix_world @ v.co).z for o in meshes for v in o.data.vertices]
HEIGHT = max(zs) - min(zs)
pb = arm.pose.bones


def bone(name):
    b = pb.get(name)
    if b is None:
        raise RuntimeError(f"뼈 없음 {name} — 있는 뼈 {[x.name for x in pb]}")
    return b


ROOT = bone(ROLES["root"])
SPINE = [bone(n) for n in ROLES["spine"]]
HEAD = [bone(n) for n in ROLES["head"]]
TAIL = [bone(n) for n in ROLES["tail"] if pb.get(n)]
LEGS = {k: [bone(n) for n in v] for k, v in ROLES["legs"].items()}
FRONT = ("FL", "FR")


def local_axis(b, axis):
    m = (arm.matrix_world.to_3x3() @ b.bone.matrix_local.to_3x3()).inverted()
    return (m @ Vector(axis)).normalized()


def rot(b, pitch=0.0, yaw=0.0, roll=0.0):
    """월드 옆축(X) · 위축(Z) · 앞뒤축(Y) 둘레 각(도) — 뼈 로컬로."""
    q = Quaternion()
    for axis, deg in (((1, 0, 0), pitch), ((0, 0, 1), yaw), ((0, 1, 0), roll)):
        if deg:
            q = Quaternion(local_axis(b, axis), math.radians(deg)) @ q
    return q


UP = local_axis(ROOT, (0, 0, 1))
SIDE = local_axis(ROOT, (1, 0, 0))
ALL = [ROOT] + SPINE + HEAD + TAIL + [b for v in LEGS.values() for b in v]


def reset():
    for b in ALL:
        b.rotation_mode = "QUATERNION"
        b.rotation_quaternion = Quaternion()
        b.location = Vector()


def key(frame):
    for b in ALL:
        b.keyframe_insert("rotation_quaternion", frame=frame)
    ROOT.keyframe_insert("location", frame=frame)


def leg_pose(name, swing, lift):
    """swing: 1 = 발이 가장 앞, -1 = 가장 뒤. lift: 0 ~ 1 들어 올림(휘두르는 동안)."""
    up, low, foot, toe = LEGS[name]
    front = name in FRONT
    amp = 34.0 if front else 40.0
    up.rotation_quaternion = rot(up, pitch=-amp * swing)
    if front:  # 앞다리: 팔꿈치 · 앞발목이 뒤로 접힌다
        low.rotation_quaternion = rot(low, pitch=55.0 * lift)
        foot.rotation_quaternion = rot(foot, pitch=35.0 * lift)
    else:  # 뒷다리: 무릎이 앞 · 뒷발목이 뒤로
        low.rotation_quaternion = rot(low, pitch=-35.0 * lift)
        foot.rotation_quaternion = rot(foot, pitch=45.0 * lift)
    toe.rotation_quaternion = rot(toe, pitch=20.0 * lift)


def make(name, frames, fn):
    act = bpy.data.actions.new(name)
    arm.animation_data_create() if not arm.animation_data else None
    arm.animation_data.action = act
    for f in range(frames + 1):
        reset()
        fn(f / frames)
        key(f)
    act.use_fake_user = True
    print(f"[actions] {name}: {frames} 프레임 = {frames / (scene.render.fps / scene.render.fps_base):.2f} s")
    return act


def run(t):
    # 회전 갤럽: 뒷왼 0 · 뒷오 0.08 · 앞왼 0.45 · 앞오 0.53. 발 앞쪽 = cos, 앞 → 뒤(디딤) 절반 · 뒤 → 앞(휘두름) 절반
    for name, phase in (("BL", 0.0), ("BR", 0.08), ("FL", 0.45), ("FR", 0.53)):
        p = (t - phase) % 1.0
        swing = math.cos(2 * math.pi * p)
        lift = math.sin(math.pi * (2 * p - 1)) if p > 0.5 else 0.0
        leg_pose(name, swing, lift)
    flex = math.cos(2 * math.pi * (t - 0.2))  # 뒷다리가 앞으로 올 때 등을 굽힘(모음) — 펼 때 뜬다
    for b in SPINE:
        b.rotation_quaternion = rot(b, pitch=6.0 * flex / len(SPINE) * 2)
    for b in HEAD:
        b.rotation_quaternion = rot(b, pitch=-5.0 * flex)
    for i, b in enumerate(TAIL):
        b.rotation_quaternion = rot(b, pitch=-8.0 * flex - 6.0, yaw=4.0 * math.sin(2 * math.pi * t) * (i + 1))
    ROOT.location = UP * (HEIGHT * 0.05 * (0.5 + 0.5 * math.cos(2 * math.pi * (t - 0.7))))


def idle(t):
    s = math.sin(2 * math.pi * t)
    for b in SPINE:
        b.rotation_quaternion = rot(b, pitch=1.5 * s / len(SPINE) * 2)
    look = 12.0 * math.sin(2 * math.pi * t) * math.sin(math.pi * t)  # 한 번 옆을 보고 돌아옴
    for i, b in enumerate(HEAD):
        b.rotation_quaternion = rot(b, yaw=look / len(HEAD), pitch=-1.0 * s)
    for i, b in enumerate(TAIL):
        b.rotation_quaternion = rot(b, yaw=5.0 * math.sin(4 * math.pi * t + i * 0.6))
    ROOT.location = UP * (HEIGHT * 0.004 * s)


def death(t):
    buckle = min(1.0, t / 0.35)              # 0 ~ 0.35: 다리가 꺾이며 주저앉음
    fall = max(0.0, min(1.0, (t - 0.35) / 0.45))  # 0.35 ~ 0.8: 옆으로 쓰러짐
    ease = lambda x: x * x * (3 - 2 * x)
    b_, f_ = ease(buckle), ease(fall)
    for name in LEGS:
        up, low, foot, toe = LEGS[name]
        if name in FRONT:
            up.rotation_quaternion = rot(up, pitch=15.0 * b_)
            low.rotation_quaternion = rot(low, pitch=70.0 * b_)
            foot.rotation_quaternion = rot(foot, pitch=30.0 * b_)
        else:
            up.rotation_quaternion = rot(up, pitch=-35.0 * b_)
            low.rotation_quaternion = rot(low, pitch=-50.0 * b_)
            foot.rotation_quaternion = rot(foot, pitch=60.0 * b_)
    for b in HEAD:
        b.rotation_quaternion = rot(b, pitch=(12.0 * b_ + 25.0 * f_) / len(HEAD))
    for b in TAIL:
        b.rotation_quaternion = rot(b, pitch=10.0 * b_)
    # 뿌리(땅 높이): 주저앉음 → 앞뒤축 둘레로 옆으로 굴러 눕는다
    # 굴러 누우면 몸 옆구리(반 두께 약 0.17 × 키)가 땅 밑으로 가므로 쓰러지는 동안 그만큼 올린다(12-01 첫 판은 땅에 묻혔다)
    ROOT.location = UP * (-HEIGHT * 0.20 * b_ + HEIGHT * 0.17 * f_) + SIDE * (HEIGHT * 0.12 * f_)
    ROOT.rotation_quaternion = rot(ROOT, roll=82.0 * f_)


made = []
fns = {"run": (12, run), "idle": (48, idle), "death": (24, death)}
old = [a for a in bpy.data.actions]
for a in ACTIONS:
    frames, fn = fns[a]
    made.append(make(a, frames, fn))
for a in old:
    a.use_fake_user = True
arm.animation_data.action = None
for tr in list(arm.animation_data.nla_tracks):
    arm.animation_data.nla_tracks.remove(tr)
for act in old + made:
    tr = arm.animation_data.nla_tracks.new()
    tr.name = act.name
    tr.strips.new(act.name, 0, act)
scene.frame_start, scene.frame_end = 0, max(int(a.frame_range[1]) for a in old + made)
has_col = any(o.data.color_attributes for o in meshes)
bpy.ops.export_scene.gltf(filepath=DST, export_format="GLB", export_animations=True, export_animation_mode="ACTIONS",
                          export_vertex_color="ACTIVE" if has_col else "MATERIAL")
print(f"[actions] 저장 {DST} — 동작 {[a.name for a in old + made]} · 키 {HEIGHT:.2f} m · 뼈대 {RIG}")
