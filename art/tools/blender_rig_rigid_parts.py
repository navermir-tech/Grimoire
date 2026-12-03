"""그 종에만 있는 「따로 떠 있는 단단한 부위」를 리깅 세트에 넣는다 — 부위마다 제 뼈 · 무게 1 · 제 동작(흙닭 떠 도는 돌 셋 — docs/art/rigging-guide.md 「흙닭 게임 종」).

    "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" -b --factory-startup -P art/tools/blender_rig_rigid_parts.py -- <세트.glb> <부위.glb> <결과.glb>
        --parent stone_ring --prefix stone --slot ErdhenneStones
        [--motion idle=orbit:1,wingflap=orbit:1,walk=bob,run=bob,death=drop]
        [--add-action run=<다른 세트.glb>:walk]
        [--bob 0.012] [--smooth 0.25] [--drop 0.15,0.28,-0.22,0.10]

공용 새 뼈대(번개매와 같은 날개 · 다리 뼈)에 억지로 얹지 않는다: 부위 조각(떨어진 덩어리)마다 뼈 하나(<prefix>_1 …, 부모 = --parent 뼈, 이어지지 않음)를
조각 가운데에 세우고 그 조각 정점을 그 뼈에 무게 1 로 묶어 몸 메시에 합친다(재질 슬롯 = --slot 이름 — 언리얼 슬롯 이름이 여기서 온다).
세트에 이미 있는 동작은 그대로 두고 부위 뼈 키만 더한다. 부위는 **뼈대 공간에서 수평을 지킨다** — 머리가 숙이거나 까딱여도 고리가 기울지 않고,
고리 가운데는 부모 뼈 머리 자리를 고리 안 이동 평균(--smooth = 고리 길이의 몫)으로 느슨하게 따라간다(「떠 있는」 느낌 · 걷기 머리 까딱에 덜컹거리지 않게).

동작(--motion <동작>=<꼴>):
  orbit:N  고리 한 바퀴 동안 수직축 둘레로 N 바퀴 돈다(고리가 이어지게 정수) + 조각마다 위상이 다른 오르내림(--bob m)
  bob      돌지 않고 오르내리기만
  still    자리만 따라감
  drop     (되풀이 없는 동작 — 죽기) 그 자리에서 떨어져 땅에 놓인다: --drop <시작 몫>,<떨어지는 시간 s>,<앞뒤 밀기 m(뼈대 −Y 가 앞)>,<바깥 밀기 m>
--add-action 새이름=<glb>:<동작> : 같은 뼈대의 다른 GLB 에서 동작 하나를 옮겨 온다(흙닭 달리기 = 빠른 걸음으로 구운 걷기).
"""
import math
import os
import sys

import bpy
from mathutils import Matrix, Quaternion, Vector

argv = sys.argv[sys.argv.index("--") + 1:]
if len(argv) < 3:
    sys.exit(__doc__)
SRC, PARTS, DST = (os.path.abspath(a) for a in argv[:3])


def opt(name, default):
    return argv[argv.index(name) + 1] if name in argv else default


PARENT = opt("--parent", "stone_ring")
PREFIX = opt("--prefix", "stone")
SLOT = opt("--slot", "")
MOTION = dict(m.split("=") for m in opt("--motion", "").split(",") if m)
ADD = [a for a in opt("--add-action", "").split(",") if a]
BOB = float(opt("--bob", "0.012"))
SMOOTH = float(opt("--smooth", "0.25"))
DROP = [float(x) for x in opt("--drop", "0.15,0.28,-0.22,0.10").split(",")]


def log(m):
    print(f"[rigid_parts] {m}")


def base(name):
    return name.split(".")[0]


bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=SRC)
arm = next(o for o in bpy.data.objects if o.type == "ARMATURE")
body = next(o for o in bpy.data.objects if o.type == "MESH" and any(m.type == "ARMATURE" for m in o.modifiers))
actions = {a.name: a for a in bpy.data.actions}
log(f"세트 {os.path.basename(SRC)}: 뼈 {len(arm.data.bones)} · 동작 {sorted(actions)} · 몸 정점 {len(body.data.vertices)} · 슬롯 {[s.name for s in body.material_slots]}")
if PARENT not in arm.data.bones:
    sys.exit(f"부모 뼈 없음: {PARENT}")

# ── 다른 GLB 에서 동작 옮겨 오기(같은 뼈 이름 · 같은 쉰 자세여야 한다)
for spec in ADD:
    new, rest = spec.split("=")
    path, src_act = rest.rsplit(":", 1)
    before_objs = set(bpy.data.objects)
    before_acts = set(bpy.data.actions)
    bpy.ops.import_scene.gltf(filepath=os.path.abspath(path))
    got = [a for a in bpy.data.actions if a not in before_acts]
    pick = next((a for a in got if base(a.name) == src_act), None)
    if pick is None:
        sys.exit(f"동작 없음 {src_act} — {path} 에는 {[a.name for a in got]}")
    other = next(o for o in bpy.data.objects if o not in before_objs and o.type == "ARMATURE")
    diff = [(b.name, round((b.matrix_local.translation - arm.data.bones[b.name].matrix_local.translation).length, 6))
            for b in other.data.bones if b.name in arm.data.bones]
    worst = max(d for _, d in diff)
    missing = [b.name for b in other.data.bones if b.name not in arm.data.bones]
    if worst > 1e-4 or missing:
        sys.exit(f"뼈대가 다르다 — 쉰 자리 차 최대 {worst} m · 없는 뼈 {missing}")
    pick.name = new
    pick.use_fake_user = True
    for a in got:
        if a is not pick:
            bpy.data.actions.remove(a)
    for o in [o for o in bpy.data.objects if o not in before_objs]:
        bpy.data.objects.remove(o, do_unlink=True)
    actions[new] = pick
    log(f"동작 옮김 {os.path.basename(path)}:{src_act} → {new}({int(pick.frame_range[1] - pick.frame_range[0])} 프레임) · 뼈 쉰 자리 차 최대 {worst} m")

# ── 부위 조각 → 뼈 · 무게 → 몸에 합침
before_objs = set(bpy.data.objects)
bpy.ops.import_scene.gltf(filepath=PARTS)
part_objs = [o for o in bpy.data.objects if o not in before_objs and o.type == "MESH"]
for o in [o for o in bpy.data.objects if o not in before_objs and o.type != "MESH"]:
    bpy.data.objects.remove(o, do_unlink=True)
bpy.ops.object.select_all(action="DESELECT")
for o in part_objs:
    o.select_set(True)
bpy.context.view_layer.objects.active = part_objs[0]
bpy.ops.object.parent_clear(type="CLEAR_KEEP_TRANSFORM")
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
if len(part_objs) > 1:
    bpy.ops.object.join()
part = bpy.context.view_layer.objects.active
inv = arm.matrix_world.inverted()
ring_rest = arm.data.bones[PARENT].matrix_local.translation.copy()

# 조각 = 이어진 덩어리. Tripo · 블렌더 각진 메시는 면마다 정점이 따로라(모서리로는 삼각형 하나씩 떨어져 있다) **같은 자리 정점을 한 점으로 보고** 묶는다
me = part.data
root = list(range(len(me.vertices)))


def find(i):
    while root[i] != i:
        root[i] = root[root[i]]
        i = root[i]
    return i


seen = {}
for v in me.vertices:
    k = tuple(round(c, 5) for c in v.co)
    if k in seen:
        root[find(v.index)] = find(seen[k])
    else:
        seen[k] = v.index
for poly in me.polygons:
    vs = list(poly.vertices)
    for o in vs[1:]:
        root[find(o)] = find(vs[0])
comp = {}
for v in me.vertices:
    comp.setdefault(find(v.index), []).append(v.index)
groups = list(comp.values())


def centroid(idx):
    c = Vector()
    for i in idx:
        c += part.matrix_world @ me.vertices[i].co
    return inv @ (c / len(idx))


groups.sort(key=lambda g: math.atan2((centroid(g) - ring_rest).y, (centroid(g) - ring_rest).x))
cents = [centroid(g) for g in groups]
names = [f"{PREFIX}_{i + 1}" for i in range(len(groups))]
uv_name = body.data.uv_layers.active.name if body.data.uv_layers.active else None
for g in list(part.vertex_groups):
    part.vertex_groups.remove(g)
for g, n in zip(groups, names):
    part.vertex_groups.new(name=n).add(g, 1.0, "REPLACE")
if uv_name and part.data.uv_layers.active and part.data.uv_layers.active.name != uv_name:
    part.data.uv_layers.active.name = uv_name
for sl in part.material_slots:
    if sl.material and SLOT:
        sl.material.name = SLOT
half = [max((part.matrix_world @ me.vertices[i].co).z for i in g) - min((part.matrix_world @ me.vertices[i].co).z for i in g) for g in groups]
rel = [[inv @ (part.matrix_world @ me.vertices[i].co) - c for i in g] for g, c in zip(groups, cents)]   # 조각 가운데에서 본 정점(뼈대 공간) — 떨어진 뒤 땅에 닿는 높이를 잰다
pieces = [part]
n_pieces = len(groups)

bpy.ops.object.select_all(action="DESELECT")
bpy.context.view_layer.objects.active = arm
arm.select_set(True)
bpy.ops.object.mode_set(mode="EDIT")
for n, c in zip(names, cents):
    eb = arm.data.edit_bones.new(n)
    eb.head = c
    eb.tail = c + Vector((0, 0, 0.03))
    eb.roll = 0.0
    eb.parent = arm.data.edit_bones[PARENT]
    eb.use_connect = False
    eb.use_deform = True
bpy.ops.object.mode_set(mode="OBJECT")

bpy.ops.object.select_all(action="DESELECT")
for o in pieces:
    o.select_set(True)
body.select_set(True)
bpy.context.view_layer.objects.active = body
bpy.ops.object.join()
log(f"부위 {n_pieces} 조각({[len(g) for g in groups]} 정점) → 뼈 {names}(부모 {PARENT}) · 가운데 {[tuple(round(x, 3) for x in c) for c in cents]} · 두께 {[round(h, 3) for h in half]} m · "
    f"합친 몸 정점 {len(body.data.vertices)} · 슬롯 {[s.name for s in body.material_slots]}")

# ── 동작마다 부위 뼈 키
sc = bpy.context.scene
if arm.animation_data is None:
    arm.animation_data_create()
for tr in list(arm.animation_data.nla_tracks):
    arm.animation_data.nla_tracks.remove(tr)
rest_m = {n: arm.data.bones[n].matrix_local.copy() for n in names}
offs = [c - ring_rest for c in cents]
pring = arm.pose.bones[PARENT]


def use(act):
    arm.animation_data.action = act
    try:
        if act.slots:
            arm.animation_data.action_slot = act.slots[0]
    except Exception as e:  # 슬롯이 다른 물체 것일 때 — 아래 키 넣기가 새 슬롯을 만든다
        log(f"슬롯 잡기 실패({act.name}): {e}")


for an in sorted(actions):
    act = actions[an]
    kind = MOTION.get(base(an), "still")
    use(act)
    f0, f1 = int(round(act.frame_range[0])), int(round(act.frame_range[1]))
    n = f1 - f0
    centers = []
    for f in range(f0, f1 + 1):
        sc.frame_set(f)
        bpy.context.view_layer.update()
        centers.append(pring.matrix.translation.copy())
    loop = not kind.startswith("drop")
    if loop and n > 0:
        w = max(0, int(round(SMOOTH * n / 2)))
        ring = []
        for i in range(n):
            acc = Vector()
            for k in range(-w, w + 1):
                acc += centers[(i + k) % n]
            ring.append(acc / (2 * w + 1))
        ring.append(ring[0].copy())
    else:
        ring = centers
    turns = float(kind.split(":")[1]) if kind.startswith("orbit") else 0.0
    amp = BOB if kind.startswith("orbit") or kind == "bob" else 0.0
    prev = {}
    start = {}
    for i, f in enumerate(range(f0, f1 + 1)):
        sc.frame_set(f)
        t = i / n if n else 0.0
        for j, bn in enumerate(names):
            pb = arm.pose.bones[bn]
            pb.rotation_mode = "QUATERNION"
            if loop:
                rz = Matrix.Rotation(2 * math.pi * turns * t, 4, "Z")
                pos = ring[i] + rz.to_3x3() @ offs[j] + Vector((0, 0, amp * math.sin(2 * math.pi * (t + j / len(names)))))
                rot = rz.to_3x3() @ rest_m[bn].to_3x3()
            else:
                t0, fall, push_y, push_out = DROP
                dur = n / sc.render.fps
                ts = t * dur - t0 * dur
                if bn not in start:
                    start[bn] = centers[0] + offs[j]
                p0 = (centers[min(i, int(t0 * n))] + offs[j]) if ts <= 0 else start[bn]
                if ts <= 0:
                    start[bn] = p0.copy()
                    pos, tilt = p0, 0.0
                else:
                    u = min(1.0, ts / fall)
                    ang = math.radians(25 + 20 * j)
                    lay = Matrix.Rotation(ang, 3, "X")
                    floor = -min((lay @ r).z for r in rel[j]) + 0.003   # 기울어 누운 조각의 가장 낮은 점이 땅 위 3 mm
                    out = Vector((offs[j].x, offs[j].y, 0))
                    out = out.normalized() * push_out if out.length > 1e-6 else Vector()
                    land = Vector((p0.x + out.x, p0.y + out.y + push_y, floor))
                    pos = Vector((p0.x + (land.x - p0.x) * u, p0.y + (land.y - p0.y) * u, p0.z + (floor - p0.z) * u * u))
                    tilt = u
                    low = pos.z + min((Matrix.Rotation(tilt * ang, 3, "X") @ r).z for r in rel[j])
                    if low < 0.003:   # 떨어지는 길에서도 땅 아래로 들어가지 않게
                        pos.z += 0.003 - low
                rot = (Matrix.Rotation(tilt * math.radians(25 + 20 * j), 3, "X") @ rest_m[bn].to_3x3())
            m = rot.to_4x4()
            m.translation = pos
            pb.matrix = m
            bpy.context.view_layer.update()
            q = pb.rotation_quaternion.copy()
            if bn in prev and prev[bn].dot(q) < 0:
                q = Quaternion((-q.w, -q.x, -q.y, -q.z))
                pb.rotation_quaternion = q
            prev[bn] = q
            pb.keyframe_insert("location", frame=f)
            pb.keyframe_insert("rotation_quaternion", frame=f)
    log(f"동작 {an}: {kind} · {n} 프레임 · {'되풀이' if loop else '한 번'} · 고리 가운데 움직임 {max((c - centers[0]).length for c in centers) * 100:.1f} cm"
        f"(고른 뒤 {max((c - ring[0]).length for c in ring) * 100:.1f} cm)")

arm.animation_data.action = None
for an in sorted(actions):
    tr = arm.animation_data.nla_tracks.new()
    tr.name = an
    st = tr.strips.new(an, 0, actions[an])
    try:
        if actions[an].slots and st.action_slot is None:
            st.action_slot = actions[an].slots[0]
    except Exception as e:
        log(f"NLA 슬롯 잡기 실패({an}): {e}")
sc.frame_set(0)
bpy.ops.export_scene.gltf(filepath=DST, export_format="GLB", export_animations=True, export_animation_mode="ACTIONS")
log(f"저장 {DST}")
