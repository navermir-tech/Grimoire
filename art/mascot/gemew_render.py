"""젬냥 동작 프레임 렌더(SK_Gemew.blend 를 바로 — glb 내보내기 없이): 직교 카메라 · 워크벤치, <out>/<tag>_<동작>_<f>_<보기>.png.

    "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" -b <SK_Gemew.blend> -P art/mascot/gemew_render.py -- <out> "<동작:f,f;동작:@26>"
        [--views side,front,back,top] [--tag g] [--size 1.2] [--at 0,-0.02,0.34] [--res 340] [--hide-mat 1] [--ground]
        [--cam-low] [--persp 50] [--eevee] [--one-sided] [--flat]

- 동작 이름은 Gemew_ 를 빼고 써도 된다. "@N" = 동작 전체를 N 장 고르게(되풀이 동작은 0 ~ N-1 프레임).
- --hide-mat k: 재질 k(0 몸 · 1 막 · 2 수염) 면을 지우고 찍는다(무엇이 보이는지 가르기).
- --ground: 땅에 가는 격자(5 cm)를 깐다 — 높이 견줌.
- --world: SPEC 을 "동작:되풀이;…" 이어 보기로 — 몸을 루트 곡선(걷기는 고른 빠르기)대로 세상에서 옮기고 카메라가 따라감(사용자 GIF).
- --root(--ground 와): 제자리 동작은 루트 곡선 표(gemew_root_motion)만큼 땅을 거꾸로 옮겨 찍는다 — 디딘 발이 땅에 붙어 보이면 게임에서도 안 미끄러진다.
- --cam-low: 옆 · 앞 · 뒤 카메라를 다리 높이(at.z 대신 0.12 m)에 두고 수평으로 본다(고양이 영상과 같은 눈높이 — 메인 2 차).
"""
import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

argv = sys.argv[sys.argv.index("--") + 1:]
OUT, SPEC = argv[0], argv[1]


def opt(n, d):
    return argv[argv.index(n) + 1] if n in argv else d


VIEWS = opt("--views", "side").split(",")
TAG = opt("--tag", "g")
SIZE = float(opt("--size", "1.2"))
_r = opt("--res", "340").lower().split("x")
RES_X, RES_Y = int(_r[0]), int(_r[-1])  # "820x700" — 가로 · 세로(크기 SIZE 는 긴 쪽 폭)
AT = Vector(tuple(float(x) for x in opt("--at", "0,-0.02,0.34").split(",")))
DIRS = {"side": Vector((-1, 0, 0)), "front": Vector((0, -1, 0)), "back": Vector((0, 1, 0)), "top": Vector((0, 0, 1)),
        "rside": Vector((1, 0, 0)), "q34": Vector((-1, -0.8, 0.6)), "q34l": Vector((-1, -1.0, 0.35)), "q34r": Vector((1, -1.0, 0.35)),
        # 보이는 모습 검사(메인 12-03): 게임 카메라(뒤 · 위 — 젬냥은 -Y 를 봄), 사람 눈높이 옆, 아래 45°(어깨 높이로 날 때 올려다봄) — --dist 로 거리
        "game": Vector((0.25, 0.85, 0.5)), "eye": Vector((-1.5, 0, 1.2)), "below": Vector((-0.7, -0.15, -0.7)),
        # 어깨 높이(1.4 m)로 나는 젬냥을 사람 눈높이(1.65 m)에서 옆 · 조금 뒤로 2 m — 위에서 7° 내려다봄(메인 12-03 날기 보고)
        "shoulder": Vector((-0.94, 0.33, 0.12))}
os.makedirs(OUT, exist_ok=True)
sc = bpy.context.scene
arm = next(o for o in sc.objects if o.type == "ARMATURE")
mesh = next(o for o in sc.objects if o.type == "MESH")
if "--hide-mat" in argv:
    import bmesh
    k = int(opt("--hide-mat", "1"))
    bm = bmesh.new()
    bm.from_mesh(mesh.data)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index == k], context="FACES")
    bm.to_mesh(mesh.data)
    bm.free()
if "--one-sided" not in argv:
    # 막은 언리얼에서 양면 재질(M_Gemew_Membrane) — 워크벤치는 판의 뒷면을 어둡게 칠해 「짙은 지느러미 · 갈고리」로 보였다(메인 2 차 ③의 갈고리).
    # 막 면을 뒤집은 복제를 같은 자리에 두고 뒷면을 버려(두 판 중 보는 쪽을 향한 판만 그려짐) 두 면 모두 앞면으로 찍는다
    import bmesh
    import numpy as np
    me_ = mesh.data
    cn = np.empty(len(me_.loops) * 3, np.float32)
    me_.corner_normals.foreach_get("vector", cn)  # 저장된 노멀(뒤집기는 면 차례만 바꾸고 이 노멀은 그대로라 뒷판이 여전히 어두웠다)
    n0 = len(me_.polygons)
    bm = bmesh.new()
    bm.from_mesh(me_)
    memb = [f for f in bm.faces if f.material_index == 1]
    dup = bmesh.ops.duplicate(bm, geom=memb)
    nf = [g for g in dup["geom"] if isinstance(g, bmesh.types.BMFace)]
    bmesh.ops.reverse_faces(bm, faces=nf)
    bm.to_mesh(me_)
    bm.free()
    me_.update()
    # 원래 면은 저장된 노멀 그대로, 복제 판(뒤에 붙음)은 제 면 노멀(뒤집힌 쪽)
    cn = cn.reshape(-1, 3)
    ln = np.zeros((len(me_.loops), 3), np.float32)
    ln[:len(cn)] = cn
    for p in me_.polygons:  # 막 판(원래 · 복제)은 모두 제 면 노멀 — 저장된 막 노멀이 판 방향과 어긋나 앞을 본 판도 어두웠다
        if p.material_index == 1:
            for li in p.loop_indices:
                ln[li] = p.normal
    me_.normals_split_custom_set([tuple(v) for v in ln])
    me_.update()
    sc.display.shading.show_backface_culling = True
    # 워크벤치 보기 금속성(glTF 금속 값이 들어옴)이 높으면 빛을 등진 막이 검게 비쳤다 — 언리얼 막은 반투명 박막이라 금속 빛이 아님
    for m_ in mesh.data.materials:
        if m_:
            m_.use_backface_culling = True  # 렌더 워크벤치는 장면 설정이 아니라 재질 칸을 본다
        if m_ and "Membrane" in m_.name:
            m_.metallic = 0.0
            m_.roughness = 0.5
for o in list(sc.objects):
    if o.type in ("CAMERA", "LIGHT"):
        bpy.data.objects.remove(o)
if "--ground" in argv:
    _gn = 80 if "--world" in argv else 40  # 이어 보기는 몸이 세상에서 1 m 가까이 감 — 4 m
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=_gn, y_subdivisions=_gn, size=_gn * 0.05, location=(0, 0, -0.001))
    g = bpy.context.active_object
    wf = g.modifiers.new("w", "WIREFRAME")
    wf.thickness = 0.0015
sc.render.engine = "BLENDER_WORKBENCH"
sc.display.shading.light = "STUDIO"
sc.display.shading.color_type = "TEXTURE"
if "--flat" in argv:
    sc.display.shading.light = "FLAT"  # 빛 없이 텍스처 색만(어두운 면이 텍스처인지 조명인지 가르기)
sc.render.resolution_x, sc.render.resolution_y = RES_X, RES_Y
sc.render.film_transparent = False
if sc.world is None:
    sc.world = bpy.data.worlds.new("w")
sc.world.color = (0.62, 0.64, 0.68)
if "--eevee" in argv:
    # 언리얼에 가까운 빛(막 양면 · 해 + 하늘) — 워크벤치는 막 한쪽 판을 검게 칠했다
    sc.render.engine = "BLENDER_EEVEE"
    if "--samples" in argv:  # 표본 수 낮춤(재부팅 전 EEVEE 렌더가 접근 위반으로 죽었다 — GPU 를 여러 세션이 함께 쓸 때 짐 줄이기)
        sc.eevee.taa_render_samples = int(opt("--samples", "16"))
    sc.world.use_nodes = True
    bg = sc.world.node_tree.nodes.get("Background")
    bg.inputs[0].default_value = (0.62, 0.64, 0.68, 1)
    bg.inputs[1].default_value = 1.0
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    sun.data.energy = 3.0
    sun.rotation_euler = (0.7, 0.2, -0.9)
    sc.collection.objects.link(sun)
    sc.view_settings.view_transform = "Standard"
    for m_ in mesh.data.materials:
        if m_:
            m_.use_backface_culling = False
            if hasattr(m_, "use_backface_culling_shadow"):
                m_.use_backface_culling_shadow = False
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
sc.collection.objects.link(cam)
sc.camera = cam
if "--persp" in argv:
    cam.data.type = "PERSP"
    cam.data.lens = float(opt("--persp", "50"))
else:
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = SIZE
cam.data.clip_end = 100
arm.animation_data_create()
for tr in arm.animation_data.nla_tracks:
    tr.mute = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gemew_root_motion as _rm  # noqa: E402


def use(an):
    act = bpy.data.actions[an]
    arm.animation_data.action = act
    if act.slots:
        arm.animation_data.action_slot = act.slots[0]
    return int(act.frame_range[0]), int(act.frame_range[1])


def root_m(an, t_):
    """액터가 동작 처음에서 t_ 까지 간 몸 → 세상 변환(rig_check to_world 와 같은 꼴: 가운데 둘레로 yaw 돌리고 앞(-Y)으로 d)."""
    sp_ = _rm.spec(an)
    if not sp_:
        if an in LOOP_V:  # 되풀이 걸음(표 밖): 고른 빠르기
            return Matrix.Translation((0, -LOOP_V[an] * t_, 0))
        return Matrix.Identity(4)
    py = 0.0
    if sp_.get("pivot"):
        hb = [arm.data.bones[b].head_local.y for b in sp_["pivot"] if b in arm.data.bones]
        py = sum(hb) / max(1, len(hb))
    piv = Matrix.Translation((0, py, 0))
    return Matrix.Translation((0, -_rm.dist(an, t_), 0)) @ piv @ Matrix.Rotation(math.radians(_rm.yaw(an, t_)), 4, "Z") @ piv.inverted()


# 되풀이 걸음 한 주기에 가는 거리(m) — 걷기는 표의 걷기 땅 속도 × 주기
LOOP_V = {"Gemew_Walk": _rm.WALK_V * _rm.WALK_F / _rm.FPS}


def shoot(vw, path, base=Vector((0, 0, 0))):
    d = DIRS[vw].normalized()
    at = AT.copy()
    if "--cam-low" in argv and vw in ("side", "rside", "front", "back"):
        at.z = 0.12
    at += base
    dist = 10 if cam.data.type == "ORTHO" else (float(opt("--dist", "0")) or SIZE / (2 * math.tan(cam.data.angle / 2)))
    cam.location = at + d * dist
    if cam.data.type != "ORTHO" and "--cam-low" in argv and vw != "top":
        at = AT.copy() + base
        at.z = cam.location.z  # 원근도 수평으로(눈높이)
    fwd = (at - cam.location).normalized()
    hint = Vector((0, -1, 0)) if vw == "top" else Vector((0, 0, 1))
    right = fwd.cross(hint).normalized()
    upv = right.cross(fwd).normalized()
    cam.rotation_euler = Matrix((right, upv, -fwd)).transposed().to_euler()
    if "--cam-low" in argv and vw != "top":
        cam.data.shift_y = (AT.z - 0.12) / SIZE  # 수평으로 보되 몸이 가운데에 오게 렌즈만 올림(직교 · 원근 모두 — 긴 쪽 폭 비)
    else:
        cam.data.shift_y = 0.0
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)


if "--world" in argv:
    # 이어 보기(사용자 GIF): SPEC = "Idle:1;WalkStart:1;Walk:2;..."(동작:되풀이) — 몸(아마추어 · 메시)을 루트 곡선대로 세상에서 옮기고
    # 땅은 세상에 두며 카메라는 몸 자리를 따라감(방향은 그대로 — 돌기가 보이게). <tag>_seq_<번호>_<보기>.png
    arm0, mesh0 = arm.matrix_world.copy(), mesh.matrix_world.copy()
    acc = Matrix.Identity(4)
    n = 0
    for part in SPEC.split(";"):
        an, reps = part.split(":")
        an = an if an.startswith("Gemew_") else "Gemew_" + an
        f0, f1 = use(an)
        loop = an in LOOP_V or an == "Gemew_Idle" or an == "Gemew_Hover"
        if "-" in reps:  # "Walk:18-25" — 되풀이 동작의 프레임 구간(0 아닌 위상으로 들고 남, 루트 곡선 표 walk_to · walk_from)
            a_, b_ = (int(x) for x in reps.split("-"))
            runs = [range(a_, b_ + 1)]
        else:
            a_ = f0
            runs = [range(f0, f1 if loop and f1 > f0 else f1 + 1)] * int(reps)  # 되풀이는 끝 = 첫 프레임을 뺌
        for rr in runs:
            for f in rr:
                sc.frame_set(f)
                m = acc @ root_m(an, (f - a_) / max(1, f1 - f0))
                arm.matrix_world = m @ arm0
                if mesh.parent != arm:
                    mesh.matrix_world = m @ mesh0
                bpy.context.view_layer.update()
                for vw in VIEWS:
                    shoot(vw, os.path.join(OUT, f"{TAG}_seq_{n:04d}_{vw}.png"), Vector((m.translation.x, m.translation.y, 0)))
                n += 1
            # 되풀이 · 구간은 그린 프레임 수만큼, 한 번 동작은 끝까지(끝 프레임 = 다음 동작 첫 자세)
            acc = acc @ root_m(an, (len(rr) if (loop or "-" in reps) else (f1 - f0)) / max(1, f1 - f0))
    print("[render] 끝", OUT, n, "프레임")
    sys.exit(0)

for part in SPEC.split(";"):
    an, fr = part.split(":")
    if not an.startswith("Gemew_"):
        an = "Gemew_" + an
    f0, f1 = use(an)
    if fr.startswith("@"):
        n_ = int(fr[1:])
        frames = [f0 + round((f1 - f0) * k / n_) for k in range(n_)]
    else:
        frames = [int(x) for x in fr.split(",")]
    for f in frames:
        sc.frame_set(f)
        if "--ground" in argv and "--root" in argv:
            # 루트 곡선(gemew_root_motion)대로 액터가 간 만큼 땅을 거꾸로 옮긴다 — 제자리 동작(출발 · 멈춤 · 돌기)에서 디딘 발이 땅에 서 있는지 보임
            g.matrix_world = root_m(an, (f - f0) / max(1, f1 - f0)).inverted() @ Matrix.Translation((0, 0, -0.001)) if _rm.spec(an) \
                else Matrix.Translation((0, 0, -0.001))
        for vw in VIEWS:
            shoot(vw, os.path.join(OUT, f"{TAG}_{an}_{f}_{vw}.png"))
print("[render] 끝", OUT)
