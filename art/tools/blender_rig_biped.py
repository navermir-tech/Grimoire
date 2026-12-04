"""두 발 사람 꼴 공용 뼈대(팔 둘 + 머리 위 잎 다발) — 맨드레이크 — docs/art/rigging-guide.md 「맨드레이크」(#mandrake).

    "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" -b --factory-startup -P art/tools/blender_rig_biped.py -- <메시.glb> <결과.glb>
        [면 25000] [--leaves 6] [--ratio knee=0.58,ankle=0.20] [--debug <뼈자리.png>]

네발(blender_rigify_quadruped.py) · 두 발 새(blender_rig_bird.py)와 같은 생각 — 메시를 높이 띠로 잘라 덩어리(다리 둘 · 몸통 · 팔 · 잎)를 가르고 그 가운데에 뼈를 놓는다.
이름 · 위계(Rigify 사람 메타리그 이름 — rig_legs.profile 이 "biped" 로 안다):
  root(땅) → hips(사타구니 바로 위) → spine → chest(어깨 높이) → head(얼굴 — 목 없음) → leaf<i>.001 → leaf<i>.002(머리 위 잎 다발, 방위 i 칸마다 한 사슬)
                                                                              head → leaf0.001(가운데 꽃 · 열매 줄기 — 있을 때)
                                       chest → upper_arm.<L|R> → forearm → hand(손가락 끝까지 한 뼈)
             hips → thigh.<L|R> → shin → foot(발목 → 발 볼) → toe(발 볼 → 발끝)
관절 꼭지: 무릎 앞(+1) · 발목(뒤꿈치) 뒤(-1) — 네발 뒷다리와 같은 규칙이라 rig_legs.Legs · rig_check 관절 표가 그대로 쓴다.

맞추기:
- 발 둘 = 바닥 띠의 좌우 덩어리, 다리 기둥 = 두 덩어리가 하나로 합쳐지는 높이(사타구니)까지. 엉덩이 관절은 사타구니 조금 위 · 다리 기둥 가운데.
  무릎 · 발목은 엉덩이 관절 높이에 대한 비(RATIO — --ratio 로 덮어씀), 무릎은 굽는 쪽이 보이게 조금 앞으로.
- 몸통 = 가운데 덩어리. 폭이 갑자기 넓어지는 첫 높이 = 어깨(팔이 몸통에 붙는 곳), 그 위에서 다시 넓어지는 높이 = 머리 꼭대기(잎이 시작).
- 팔 = 어깨 아래에서 몸통 · 다리가 아닌 옆 덩어리. 어깨 → 가장 먼 끝(손가락 끝) 선의 42 % · 72 % 단면 가운데에 팔꿈치 · 손목.
- 잎 = 머리 꼭대기 위 정점 + 어깨 위에서 몸통 밖으로 늘어진 정점. 꼭대기 가운데에서 방위를 --leaves 칸으로 나눠 칸마다 가운데 · 끝.
가중치는 art/tools/blender_rig_weights.py --mode heat --region all, 동작은 art/tools/blender_biped_actions.py.
"""
import math
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Euler, Vector

argv = sys.argv[sys.argv.index("--") + 1:]
SRC, DST = argv[0], argv[1]
FACES = int(argv[2]) if len(argv) > 2 and not argv[2].startswith("--") else 25000


def opt(name, default):
    return argv[argv.index(name) + 1] if name in argv else default


DEBUG = opt("--debug", "")
NLEAF = int(opt("--leaves", "6"))
# 엉덩이 관절 높이에 대한 비: knee · ankle · ball = 높이, knee_dy = 무릎을 앞으로 내는 거리, ball_t = 발목 → 발끝 선에서 발 볼 자리
RATIO = dict(knee=0.58, ankle=0.20, ball=0.05, knee_dy=0.14, ball_t=0.6, hip_up=0.04, elbow=0.42, wrist=0.72)
for _kv in filter(None, opt("--ratio", "").split(",")):
    _k, _v = _kv.split("=")
    if _k not in RATIO:
        raise SystemExit(f"[biped] --ratio 에 없는 이름 {_k} (있는 이름: {sorted(RATIO)})")
    RATIO[_k] = float(_v)

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=SRC)
meshes = [o for o in bpy.context.scene.objects if o.type == "MESH" and len(o.data.polygons) > 200]
for o in list(bpy.context.scene.objects):
    if o not in meshes:
        bpy.data.objects.remove(o, do_unlink=True)
for o in meshes:
    o.select_set(True)
bpy.context.view_layer.objects.active = meshes[0]
if len(meshes) > 1:
    bpy.ops.object.join()
mesh = bpy.context.view_layer.objects.active
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
# 맞추기는 줄이기 전 촘촘한 메시로 잰다(줄인 뒤엔 띠마다 정점이 성겨 덩어리가 끊긴다) — 줄이기는 뼈대를 붙이기 바로 앞에
V = np.array([v.co[:] for v in mesh.data.vertices])
z0 = float(V[:, 2].min())
H = float(np.ptp(V[:, 2]))
print(f"[biped] 키 {H:.3f} m · 정점 {len(V)}(맞춤) → 면 {FACES} 로 줄여 저장")

# ── 높이 띠 · 덩어리 ──────────────────────────────────────────────────
NS = 80
DZ = H / NS
GAP = 0.02 * H
SL = np.clip(((V[:, 2] - z0) / DZ).astype(int), 0, NS - 1)


def clusters(k):
    """띠 k 의 x 덩어리들: (xmin, xmax, 정점 번호) — 작은 부스러기(8 개 아래)는 버린다."""
    idx = np.where(SL == k)[0]
    if len(idx) < 8:
        return []
    order = idx[np.argsort(V[idx, 0])]
    xs = V[order, 0]
    out, start = [], 0
    for c in list(np.where(np.diff(xs) > GAP)[0]) + [len(xs) - 1]:
        part = order[start:c + 1]
        start = c + 1
        if len(part) >= 8:
            out.append((float(V[part, 0].min()), float(V[part, 0].max()), part))
    return out


def center(part, k):
    return np.array([(V[part, 0].min() + V[part, 0].max()) / 2, (V[part, 1].min() + V[part, 1].max()) / 2, z0 + (k + 0.5) * DZ])


CL = [clusters(k) for k in range(NS)]
# 발 둘: 바닥 띠들의 정점을 좌우로(가운데 = 바닥 정점 x 의 가장 큰 틈)
low = V[V[:, 2] < z0 + 0.03 * H]
xs = np.sort(low[:, 0])
gi = int(np.argmax(np.diff(xs)))
cx = float((xs[gi] + xs[gi + 1]) / 2)
FOOT = {sg: low[(low[:, 0] - cx) * sg > 0] for sg in (1, -1)}
foot_x = {sg: float(np.median(FOOT[sg][:, 0])) for sg in (1, -1)}
# 사타구니: 아래에서 올라가며 가운데(cx)를 품고 두 발 사이 거리의 반보다 넓은 덩어리가 처음 나오는 띠
# (두 발 x 를 모두 품는 덩어리로 찾으면 발이 엉덩이보다 벌어진 몸은 팔이 붙는 어깨 높이까지 올라갔다 — 맨드레이크 0.18 m)
crotch = next(k for k in range(NS) if any(a <= cx <= b and (b - a) >= 0.5 * (foot_x[1] - foot_x[-1]) for a, b, _ in CL[k]))
LEGC = {1: [], -1: []}  # 다리 기둥 가운데(띠마다)
LEGV = {1: [], -1: []}
for sg in (1, -1):
    prev = foot_x[sg]
    for k in range(crotch):
        side = [(a, b, p) for a, b, p in CL[k] if (((a + b) / 2) - cx) * sg > 0]
        if not side:
            continue
        a, b, p = min(side, key=lambda c: abs((c[0] + c[1]) / 2 - prev))
        if abs((a + b) / 2 - prev) > 0.12 * H:
            continue
        prev = (a + b) / 2
        LEGC[sg].append(center(p, k))
        LEGV[sg].append((k, p))
ZC = z0 + crotch * DZ


def central(k):
    c = [(a, b, p) for a, b, p in CL[k] if a <= cx <= b]
    return max(c, key=lambda q: len(q[2])) if c else None


TR = {k: central(k) for k in range(crotch, NS)}
wid = {k: (c[1] - c[0]) for k, c in TR.items() if c}
k1 = [k for k in sorted(wid) if k < crotch + max(4, int(0.18 * NS))]
WMED = float(np.median([wid[k] for k in k1]))
# 어깨: 사타구니 위에서 몸통 폭이 처음 크게 넓어지는 띠(팔이 붙는 곳) — 그 위에서 폭이 돌아왔다가 다시 넓어지는 띠 = 머리 꼭대기(잎)
ks = next((k for k in sorted(wid) if k > crotch + 3 and wid[k] > 1.45 * WMED), None)
if ks is None:
    raise SystemExit("[biped] 어깨(몸통 폭이 넓어지는 높이)를 못 찾음 — 팔이 몸통에 붙은 메시인지 본다")
kn = next((k for k in sorted(wid) if k > ks and wid[k] < 1.25 * WMED), ks + 1)  # 폭이 돌아온 띠
kk = next((k for k in sorted(wid) if k > kn + 2 and wid[k] > 1.45 * WMED), None)
if kk is None:
    kk = max(wid)  # 잎이 없는 몸 — 머리 꼭대기 = 메시 꼭대기
ZS, ZK = z0 + ks * DZ, z0 + kk * DZ
print(f"[biped] 사타구니 {ZC - z0:.3f} · 어깨 {ZS - z0:.3f} · 머리 꼭대기 {ZK - z0:.3f} m · 몸통 폭 {WMED:.3f} m · 가운데 x {cx:+.3f}")


def trunk_at(z):
    """몸통 가운데 (x, y, z) — 팔 · 잎이 붙어 폭이 부푼 띠는 건너뛰고 가장 가까운 좁은 띠에서."""
    k = int(np.clip((z - z0) / DZ, crotch, NS - 1))
    ok = [j for j in wid if wid[j] < 1.25 * WMED and crotch <= j < kk]
    j = min(ok, key=lambda q: abs(q - k)) if ok else k
    c = center(TR[j][2], j)
    c[2] = z
    return Vector(c.tolist())


# ── 팔 ────────────────────────────────────────────────────────────────
ARMV = {1: [], -1: []}
for k in range(ks):
    legp = {id(p) for sg in (1, -1) for kk_, p in LEGV[sg] if kk_ == k}
    for a, b, p in CL[k]:
        if id(p) in legp or (TR.get(k) and p is TR[k][2]):
            continue
        if z0 + k * DZ < z0 + 0.04 * H:  # 바닥 띠의 발가락 부스러기
            continue
        ARMV[1 if (a + b) / 2 > cx else -1].append(p)
ARM = {}
for sg in (1, -1):
    if not ARMV[sg]:
        continue
    P = V[np.concatenate(ARMV[sg])]
    top = P[P[:, 2] > ZS - 3 * DZ]
    S = Vector((cx + sg * 0.45 * WMED, float(np.median(top[:, 1])) if len(top) else float(np.median(P[:, 1])), ZS + 0.5 * DZ))
    d = np.linalg.norm(P - np.array(S), axis=1)
    tip = Vector(P[d >= np.percentile(d, 96)].mean(0).tolist())
    ax = (tip - S)
    ln = ax.length
    t = ((P - np.array(S)) @ np.array(ax.normalized())) / ln

    def at(tt):
        s = P[np.abs(t - tt) < 0.07]
        return Vector(s.mean(0).tolist()) if len(s) >= 5 else S.lerp(tip, tt)
    ARM[sg] = dict(shoulder=S, elbow=at(RATIO["elbow"]), wrist=at(RATIO["wrist"]), tip=tip)
    print(f"[biped] 팔 {'L' if sg > 0 else 'R'}: 어깨 {tuple(round(v, 3) for v in S)} · 팔꿈치 {tuple(round(v, 3) for v in ARM[sg]['elbow'])} · "
          f"손목 {tuple(round(v, 3) for v in ARM[sg]['wrist'])} · 끝 {tuple(round(v, 3) for v in tip)} · 정점 {len(P)}")

# ── 다리 ──────────────────────────────────────────────────────────────
LEG = {}
for sg in (1, -1):
    C = np.array(LEGC[sg])
    topc = C[-1]
    hip = Vector((float(topc[0]), float(topc[1]), ZC + RATIO["hip_up"] * H))
    LH = hip.z - z0

    def col(z):
        i = int(np.argmin(np.abs(C[:, 2] - z)))
        return Vector((float(C[i, 0]), float(C[i, 1]), z))
    knee = col(z0 + RATIO["knee"] * LH) + Vector((0, -RATIO["knee_dy"] * LH, 0))
    ankle = col(z0 + RATIO["ankle"] * LH)
    F = FOOT[sg]
    ytip = float(np.percentile(F[:, 1], 2))  # 발끝(앞 = -Y)
    fx = float(np.median(F[:, 0]))
    bz = z0 + RATIO["ball"] * LH
    ball = Vector((ankle.x + 0.5 * (fx - ankle.x), ankle.y + RATIO["ball_t"] * (ytip - ankle.y), bz))
    tipf = Vector((ball.x + 0.5 * (fx - ankle.x), ytip, bz))
    LEG[sg] = dict(hip=hip, knee=knee, ankle=ankle, ball=ball, tip=tipf)
    print(f"[biped] 다리 {'L' if sg > 0 else 'R'}: 엉덩이 {tuple(round(v, 3) for v in hip)} · 무릎 {tuple(round(v, 3) for v in knee)} · "
          f"발목 {tuple(round(v, 3) for v in ankle)} · 발 볼 {tuple(round(v, 3) for v in ball)} · 발끝 {tuple(round(v, 3) for v in tipf)}")

# ── 몸통 · 머리 ────────────────────────────────────────────────────────
ZH = ZC + 0.02 * H
P_hips = trunk_at(ZH)
P_spine = trunk_at(ZH + 0.45 * (ZS - ZH))
P_chest = trunk_at(ZS - 0.06 * (ZK - ZH))
P_head = trunk_at(ZS + 0.35 * (ZK - ZS))
P_top = trunk_at(ZK)

# ── 잎 다발 ────────────────────────────────────────────────────────────
armset = set(np.concatenate(ARMV[1] + ARMV[-1]).tolist()) if (ARMV[1] or ARMV[-1]) else set()
leaf_mask = V[:, 2] > ZK
for k in range(kn, kk):  # 어깨 위 ~ 꼭대기 아래: 몸통 덩어리 밖으로 늘어진 잎 끝
    for a, b, p in CL[k]:
        if TR.get(k) and p is TR[k][2]:
            continue
        leaf_mask[p] = True
LEAF = []
LV = V[leaf_mask]
if len(LV) > 50:
    Cc = np.array(P_top)
    rel = LV - Cc
    rad = np.hypot(rel[:, 0], rel[:, 1])
    az = np.degrees(np.arctan2(rel[:, 1], rel[:, 0])) % 360
    outer = rad > 0.5 * WMED
    step = 360.0 / NLEAF
    # 칸 시작 각: 칸 경계 ±6° 에 걸리는 정점이 가장 적게(잎 한 장이 두 칸으로 갈리지 않게)
    best = min(range(0, int(step), 5), key=lambda o: int((outer & (np.minimum((az - o) % step, step - (az - o) % step) < 6)).sum()))
    for i in range(NLEAF):
        m = outer & (((az - best) % 360) // step == i)
        if m.sum() < 0.02 * len(LV):
            continue
        Pm = LV[m]
        d = np.linalg.norm(Pm - Cc, axis=1)
        tip = Pm[d >= np.percentile(d, 95)].mean(0)
        mid = Pm[(d > 0.35 * d.max()) & (d < 0.6 * d.max())]
        mid = mid.mean(0) if len(mid) >= 5 else (Cc + tip) / 2
        LEAF.append((len(LEAF) + 1, Vector(mid.tolist()), Vector(tip.tolist())))
    inner = LV[~outer]
    STEM = Vector((float(Cc[0]), float(Cc[1]), float(inner[:, 2].max()))) if len(inner) > 20 and inner[:, 2].max() - ZK > 0.06 * H else None
    print(f"[biped] 잎 정점 {len(LV)} · 사슬 {len(LEAF)}(칸 {NLEAF} · 시작 각 {best}°)" + (f" · 가운데 줄기 {STEM.z - ZK:.3f} m" if STEM else ""))
else:
    STEM = None
    print("[biped] 잎 다발 없음")

# ── 뼈대 ──────────────────────────────────────────────────────────────
if len(mesh.data.polygons) > FACES:
    dec = mesh.modifiers.new("dec", "DECIMATE")
    dec.ratio = FACES / len(mesh.data.polygons)
    bpy.ops.object.modifier_apply(modifier=dec.name)
bm = bmesh.new()
bm.from_mesh(mesh.data)
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0005)
bm.to_mesh(mesh.data)
bm.free()
arm_data = bpy.data.armatures.new("Armature")
arm = bpy.data.objects.new("Armature", arm_data)
bpy.context.scene.collection.objects.link(arm)
bpy.context.view_layer.objects.active = arm
bpy.ops.object.mode_set(mode="EDIT")
eb = arm_data.edit_bones


def bone(name, head, tail, parent=None):
    b = eb.new(name)
    b.head, b.tail = head.copy(), tail.copy()
    if (b.tail - b.head).length < 1e-4:
        b.tail = b.head + Vector((0, 0, 0.01 * H))
    if parent:
        b.parent = eb[parent]
    return b


bone("root", Vector((cx, P_hips.y, z0)), Vector((cx, P_hips.y - 0.1 * H, z0)))
bone("hips", P_hips, P_spine, "root")
bone("spine", P_spine, P_chest, "hips")
bone("chest", P_chest, P_head, "spine")
bone("head", P_head, P_top, "chest")
for i, mid, tip in LEAF:
    bone(f"leaf{i}.001", P_top, mid, "head")
    bone(f"leaf{i}.002", mid, tip, f"leaf{i}.001")
if STEM is not None:
    bone("leaf0.001", P_top, STEM, "head")
for sg, a in ARM.items():
    s = "L" if sg > 0 else "R"
    bone(f"upper_arm.{s}", a["shoulder"], a["elbow"], "chest")
    bone(f"forearm.{s}", a["elbow"], a["wrist"], f"upper_arm.{s}")
    bone(f"hand.{s}", a["wrist"], a["tip"], f"forearm.{s}")
for sg, g in LEG.items():
    s = "L" if sg > 0 else "R"
    bone(f"thigh.{s}", g["hip"], g["knee"], "hips")
    bone(f"shin.{s}", g["knee"], g["ankle"], f"thigh.{s}")
    bone(f"foot.{s}", g["ankle"], g["ball"], f"shin.{s}")
    bone(f"toe.{s}", g["ball"], g["tip"], f"foot.{s}")
# 굴림: 로컬 X 가 몸 옆(+X)
for b in eb:
    y = (b.tail - b.head).normalized()
    ref = Vector((1, 0, 0)).cross(y)
    if ref.length > 1e-3 and abs(ref.normalized().dot(y)) < 0.95:
        b.align_roll(ref.normalized())
for b in eb:
    b.use_deform = b.name != "root"
bpy.ops.object.mode_set(mode="OBJECT")
print(f"[biped] 뼈 {len(arm.data.bones)} · 팔 {len(ARM)} · 잎 사슬 {len(LEAF)}")
bpy.ops.object.select_all(action="DESELECT")
mesh.select_set(True)
arm.select_set(True)
bpy.context.view_layer.objects.active = arm
bpy.ops.object.parent_set(type="ARMATURE_AUTO")
empty = [v for v in mesh.data.vertices if not v.groups]
if empty:  # 빈 정점은 가장 가까운 뼈 100 % — 가중치 도구가 다시 칠한다
    mids = {b.name: (b.head_local + b.tail_local) / 2 for b in arm.data.bones if b.use_deform}
    for v in empty:
        n = min(mids, key=lambda q: (mids[q] - v.co).length)
        (mesh.vertex_groups.get(n) or mesh.vertex_groups.new(name=n)).add([v.index], 1.0, "REPLACE")
print(f"[biped] 뼈 열(대략) 빈 정점 {len(empty)}")
if DEBUG:
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_WORKBENCH"
    sc.display.shading.color_type = "OBJECT"
    sc.display.shading.show_xray = True
    sc.display.shading.xray_alpha = 0.55
    mesh.color = (0.75, 0.75, 0.78, 1)
    tmp = []
    for b in arm.data.bones:
        hh, tt = b.head_local, b.tail_local
        if b.name != "root":
            bpy.ops.mesh.primitive_cylinder_add(radius=0.005 * H, depth=(tt - hh).length, location=(hh + tt) / 2)
            c = bpy.context.object
            c.rotation_mode = "QUATERNION"
            c.rotation_quaternion = (tt - hh).to_track_quat("Z", "Y")
            c.color = (0.9, 0.1, 0.1, 1)
            tmp.append(c)
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.012 * H, location=hh)
        bpy.context.object.color = (1.0, 0.85, 0.1, 1)
        tmp.append(bpy.context.object)
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    sc.collection.objects.link(cam)
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = max(float(np.ptp(V[:, 0])), float(np.ptp(V[:, 1])), H * 700 / 520) * 1.1
    sc.camera = cam
    sc.render.resolution_x, sc.render.resolution_y = 700, 520
    ctr = Vector(((V.min(0) + V.max(0)) / 2).tolist())
    for tag, loc, rot in (("side", ctr + Vector((5, 0, 0)), Euler((math.radians(90), 0, math.radians(90)))),
                          ("front", ctr + Vector((0, -5, 0)), Euler((math.radians(90), 0, 0))),
                          ("top", ctr + Vector((0, 0, 5)), Euler((0, 0, 0)))):
        cam.location, cam.rotation_euler = loc, rot
        sc.render.filepath = DEBUG.replace(".png", f"_{tag}.png")
        bpy.ops.render.render(write_still=True)
    for o in tmp + [cam]:
        bpy.data.objects.remove(o, do_unlink=True)
bpy.ops.export_scene.gltf(filepath=DST, export_format="GLB", export_animations=False)
print(f"[biped] 저장 {DST}")
