"""다리 없는 몸 공용 뼈대 — 세이렌(어인) · 달팽이(껍데기) · 해파리(우산 + 촉수) — docs/art/rigging-guide.md 「다리 없는 몸」(#chain-bodies).

    "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" -b --factory-startup -P art/tools/blender_rig_body.py -- <메시.glb> <결과.glb>
        --kind siren|snail|jelly [면 25000] [--shell <껍데기.glb>] [--debug <뼈자리.png>]

이름 · 위계(rig_legs.profile 이 이 이름으로 종류를 안다):
  siren: root → hips(골반 → 허리) → spine → chest → neck → head, chest → upper_arm.<L|R> → forearm → hand,
         hips → tail.001 … tail.006(허리 → 지느러미 밑동, 앞뒤 S 자 중심선) → fin.L · fin.R(부채 지느러미 양 끝)
  snail: root → body(발 가운데) → foot_back.001 → foot_back.002(발 뒤 끝), body → foot_front → neck.001 → neck.002 → head
         → eye.<L|R>.001 → .002(눈 더듬이) · tentacle.<L|R>(아래 더듬이), body → shell(껍데기 — 껍데기 정점 100 %)
  jelly: root → body(우산 가운데, 움직이지 않음) → bell(우산 — 크기로 맥박, 자식 없음), body → tent<i>.001 … .005(메시 조각마다 한 사슬)
맞추기: 메시 높이 · 길이 비율 + 조각 단면 가운데(세이렌 몸 · 꼬리 중심선, 팔은 몸통 폭 밖 정점), 달팽이 더듬이 끝 = 앞 위 · 앞 아래 끝점,
  해파리 촉수 = 메시 조각(섬)마다 위 → 아래 단면 가운데.
무게: 정점마다 가장 가까운 뼈 100 %, 관절 둘레(뼈 길이 0.3 배 — --blend)만 부모 · 가장 가까운 자식과 섞어 관절에서 반반.
  달팽이 껍데기(--shell 겉껍질 메시에서 키 0.1 배 안) = shell 100 %, 해파리는 조각마다 제 사슬만(촉수끼리 안 섞임) · 우산 조각 = bell.
  그 뒤 동작(blender_body_actions.py)을 굽고 blender_rig_relax.py 로.
유리 겉껍질(SM_LouCarcolhShell · SM_StormJellyBell)은 무게 없이 언리얼에서 shell · bell 뼈 소켓에 붙인다(맥박 크기를 따라감).
"""
import math
import os
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Euler, Vector, kdtree

argv = sys.argv[sys.argv.index("--") + 1:]
SRC, DST = argv[0], argv[1]
FACES = int(argv[2]) if len(argv) > 2 and not argv[2].startswith("--") else 25000


def opt(name, default):
    return argv[argv.index(name) + 1] if name in argv else default


KIND = opt("--kind", "")
DEBUG = opt("--debug", "")
if KIND not in ("siren", "snail", "jelly"):
    raise SystemExit("--kind siren|snail|jelly")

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
if len(mesh.data.polygons) > FACES:
    dec = mesh.modifiers.new("dec", "DECIMATE")
    dec.ratio = FACES / len(mesh.data.polygons)
    bpy.ops.object.modifier_apply(modifier=dec.name)
bm = bmesh.new()
bm.from_mesh(mesh.data)
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0005)
bm.to_mesh(mesh.data)
bm.free()
V = np.array([v.co[:] for v in mesh.data.vertices])
NV = len(V)
z0 = float(V[:, 2].min())
HM = float(np.ptp(V[:, 2]))
cx = float((V[:, 0].min() + V[:, 0].max()) / 2)
print(f"[body] {KIND} 키 {HM:.2f} m · 정점 {NV}")


def islands():
    """메시 조각(모서리로 이어진 정점 무리) — 정점마다 조각 번호."""
    E = np.array([e.vertices[:] for e in mesh.data.edges], dtype=np.int64)
    par = np.arange(NV)

    def find(a):
        while par[a] != a:
            par[a] = par[par[a]]
            a = par[a]
        return a
    for a, b in E:
        ra, rb = find(a), find(b)
        if ra != rb:
            par[ra] = rb
    roots = np.array([find(i) for i in range(NV)])
    _, lab = np.unique(roots, return_inverse=True)
    return lab.ravel()


def slab(axis, val, w, sel=None):
    m = np.abs(V[:, axis] - val) < w
    if sel is not None:
        m &= sel
    return V[m]


def mid_at_z(z, w, sel=None):
    s = slab(2, z, w, sel)
    if len(s) == 0:
        return None
    return np.array([np.median(s[:, 0]), (s[:, 1].min() + s[:, 1].max()) / 2, z])


BONES = []  # (이름, 머리, 꼬리, 부모)


def bone(n, h, t, parent=None):
    BONES.append((n, Vector(tuple(map(float, h))), Vector(tuple(map(float, t))), parent))


REGION = {}  # 뼈 이름 → 그 뼈만 받는 정점 마스크(조각 · 껍데기)
ONLY = None  # 정점마다 받을 수 있는 뼈 모음(조각 제한)

# ── 맞추기 ─────────────────────────────────────────────────────────────
if KIND == "siren":
    H = HM
    # 몸통 가운데 폭(팔 빼고): 키 0.5 ~ 0.75 단면 x 폭 30 백분위
    core = np.abs(V[:, 0] - cx) < 0.09 * H
    P = {}
    for n, r in (("fin", 0.27), ("tail1", 0.36), ("tail2", 0.42), ("tail3", 0.47), ("hips", 0.50), ("spine", 0.58), ("chest", 0.68),
                 ("neck", 0.80), ("head", 0.86), ("top", 1.0)):
        p = mid_at_z(z0 + r * H, 0.02 * H, core)
        P[n] = p if p is not None else np.array([cx, 0.0, z0 + r * H])
    P["top"][2] = z0 + H
    # 꼬리: 허리 → 지느러미 밑동을 여섯 마디로(단면 가운데를 따라 S 자)
    tz = np.linspace(P["hips"][2], P["fin"][2], 7)
    tp = [mid_at_z(z, 0.02 * H, core) for z in tz]
    tp = [p if p is not None else np.array([cx, 0.0, z]) for p, z in zip(tp, tz)]
    bone("root", (cx, 0, z0), (cx, 0, z0 + 0.1 * H))
    bone("hips", P["hips"], P["spine"], "root")
    bone("spine", P["spine"], P["chest"], "hips")
    bone("chest", P["chest"], P["neck"], "spine")
    bone("neck", P["neck"], P["head"], "chest")
    bone("head", P["head"], P["top"], "neck")
    for i in range(6):
        bone(f"tail.{i + 1:03d}", tp[i], tp[i + 1], "hips" if i == 0 else f"tail.{i:03d}")
    # 지느러미: 밑동 → 아래 양 끝(쪽마다 가장 바깥 · 낮은 점)
    finv = V[V[:, 2] < P["fin"][2]]
    for s, sg in (("L", 1), ("R", -1)):
        side = finv[(finv[:, 0] - cx) * sg > 0]
        far = side[np.argmax((side[:, 0] - cx) * sg - 0.5 * (side[:, 2] - z0))]
        bone(f"fin.{s}", tp[6], (far[0] * 0.9 + cx * 0.1, far[1], far[2] + 0.03 * H), "tail.006")
    # 팔: 어깨 = 가슴 높이 몸통 가장자리, 손끝 = 몸통 폭 밖 그 쪽에서 어깨와 가장 먼 점
    shz = P["chest"][2] + 0.6 * (P["neck"][2] - P["chest"][2])
    for s, sg in (("L", 1), ("R", -1)):
        sh = np.array([cx + sg * 0.075 * H, P["chest"][1], shz])
        arm_v = V[((V[:, 0] - cx) * sg > 0.11 * H) & (V[:, 2] > P["hips"][2] - 0.1 * H) & (V[:, 2] < shz + 0.02 * H)]
        d = np.linalg.norm(arm_v - sh, axis=1)
        tip = arm_v[np.argmax(d)]
        L = float(d.max())

        def ring(t):
            m = np.abs(d - t * L) < 0.04 * L
            return arm_v[m].mean(0) if m.sum() > 3 else sh + (tip - sh) * t
        el, wr = ring(0.45), ring(0.82)
        bone(f"upper_arm.{s}", sh, el, "chest")
        bone(f"forearm.{s}", el, wr, f"upper_arm.{s}")
        bone(f"hand.{s}", wr, tip, f"forearm.{s}")

elif KIND == "snail":
    L = float(np.ptp(V[:, 1]))
    yf, yb = float(V[:, 1].min()), float(V[:, 1].max())  # 앞(머리 -Y) · 뒤
    zf = lambda y: float(np.median(slab(1, y, 0.03 * L, V[:, 2] < z0 + 0.25 * HM)[:, 2])) if len(slab(1, y, 0.03 * L, V[:, 2] < z0 + 0.25 * HM)) else z0 + 0.1 * HM
    y_at = lambda t: yf + t * L
    footz = z0 + 0.10 * HM
    bone("root", (cx, 0, z0), (cx, -0.1 * L, z0))
    bone("body", (cx, y_at(0.62), footz), (cx, y_at(0.40), footz), "root")
    bone("foot_back.001", (cx, y_at(0.62), footz), (cx, y_at(0.80), z0 + 0.07 * HM), "body")
    bone("foot_back.002", (cx, y_at(0.80), z0 + 0.07 * HM), (cx, yb, z0 + 0.03 * HM), "foot_back.001")
    bone("foot_front", (cx, y_at(0.40), footz), (cx, y_at(0.24), z0 + 0.14 * HM), "body")
    # 목 · 머리: 앞 끝 몸(더듬이 빼고 — 가운데 폭 안) 단면 가운데를 따라 위로
    neckv = V[(np.abs(V[:, 0] - cx) < 0.12 * L) & (V[:, 1] < y_at(0.24))]

    def neck_mid(t):
        # 발 위 목 단면(발바닥 띠 · 더듬이 빼고)의 위아래 가운데 — 아래 70 % 중앙값은 발바닥으로 끌려 목이 땅에 붙었다
        y = y_at(t)
        s = neckv[(np.abs(neckv[:, 1] - y) < 0.03 * L) & (neckv[:, 2] > z0 + 0.2 * HM)]
        if len(s) > 10:
            s = s[s[:, 2] < np.percentile(s[:, 2], 80)]
        return np.array([cx, y, float((s[:, 2].min() + s[:, 2].max()) / 2)]) if len(s) else np.array([cx, y, z0 + 0.5 * HM])
    n1, n2, hd = neck_mid(0.17), neck_mid(0.10), neck_mid(0.04)
    bone("neck.001", (cx, y_at(0.24), z0 + 0.14 * HM), n1, "foot_front")
    bone("neck.002", n1, n2, "neck.001")
    bone("head", n2, hd, "neck.002")
    # 눈 더듬이 끝 = 앞 1/5 에서 가장 높은 점(쪽마다), 아래 더듬이 끝 = 앞 끝 근처 낮은 쪽(쪽마다 가장 바깥)
    front = V[V[:, 1] < y_at(0.2)]
    for s, sg in (("L", 1), ("R", -1)):
        sd = front[(front[:, 0] - cx) * sg > 0.01 * L]
        tip = sd[np.argmax(sd[:, 2])]
        base = np.array([cx + sg * 0.03 * L, hd[1] + 0.01 * L, hd[2] + 0.06 * HM])
        midp = base + (tip - base) * 0.5
        bone(f"eye.{s}.001", base, midp, "head")
        bone(f"eye.{s}.002", midp, tip, f"eye.{s}.001")
        low = sd[(sd[:, 2] < hd[2] + 0.02 * HM) & (sd[:, 2] > hd[2] - 0.2 * HM)]
        lt = low[np.argmax((low[:, 0] - cx) * sg - 2.0 * (low[:, 1] - yf))] if len(low) else hd + np.array([sg * 0.1 * L, -0.03 * L, -0.05 * HM])
        bone(f"tentacle.{s}", (cx + sg * 0.03 * L, hd[1], hd[2] - 0.02 * HM), lt, "head")
    # 껍데기: --shell 겉껍질 메시(유리)와 가까운 정점 = shell 100 %
    shp = opt("--shell", "")
    if shp:
        bpy.ops.import_scene.gltf(filepath=shp)
        so = [o for o in bpy.context.selected_objects if o.type == "MESH"][0]
        SV = np.array([so.matrix_world @ v.co for v in so.data.vertices])
        bpy.data.objects.remove(so, do_unlink=True)
        kd = kdtree.KDTree(len(SV))
        for i, p in enumerate(SV):
            kd.insert(Vector(tuple(p)), i)
        kd.balance()
        dsh = np.array([kd.find(Vector(tuple(p)))[2] for p in V])
        REGION["shell"] = dsh < 0.08 * HM
        sc = SV.mean(0)
        sbz = float(np.percentile(SV[:, 2], 5))
        bone("shell", (sc[0], sc[1], sbz), (sc[0], sc[1], sbz + 0.5 * (SV[:, 2].max() - sbz)), "body")
        print(f"[body] 껍데기 정점 {int(REGION['shell'].sum())}(겉껍질에서 키 0.08 배 안)")
    else:
        raise SystemExit("달팽이는 --shell <겉껍질.glb> 가 있어야 껍데기 정점을 가른다")

elif KIND == "jelly":
    lab = islands()
    sizes = np.bincount(lab)
    order = np.argsort(-sizes)
    bell_i = order[0]
    bz = float(np.percentile(V[lab == bell_i][:, 2], 5))
    top = float(V[lab == bell_i][:, 2].max())
    cy = float(np.median(V[lab == bell_i][:, 1]))
    bone("root", (cx, cy, z0), (cx, cy, z0 + 0.1 * HM))
    bone("body", (cx, cy, bz), (cx, cy, bz + 0.3 * (top - bz)), "root")
    bone("bell", (cx, cy, bz), (cx, cy, top), "body")
    REGION["bell"] = lab == bell_i
    ONLY = np.full(NV, -1)
    k = 0
    for i in order[1:]:
        if sizes[i] < 30:
            continue
        P_ = V[lab == i]
        zt, zb_ = float(P_[:, 2].max()), float(P_[:, 2].min())
        if zt - zb_ < 0.08 * HM:  # 작은 조각(기포 등) — 우산에
            REGION["bell"] = REGION["bell"] | (lab == i)
            continue
        k += 1
        nseg = 5 if zt - zb_ > 0.4 * HM else 3
        zs = np.linspace(zt, zb_, nseg + 1)
        pts = []
        for z in zs:
            s = P_[np.abs(P_[:, 2] - z) < max(0.02 * HM, (zt - zb_) / (nseg * 3))]
            pts.append(s.mean(0) if len(s) else P_[np.argmin(np.abs(P_[:, 2] - z))])
        pts[0][2], pts[-1][2] = zt, zb_
        nm = f"tent{k:02d}"
        for j in range(nseg):
            bone(f"{nm}.{j + 1:03d}", pts[j], pts[j + 1], "body" if j == 0 else f"{nm}.{j:03d}")
        ONLY[lab == i] = k
    print(f"[body] 조각 {len(sizes)} · 우산 {int(sizes[bell_i])} 정점 · 사슬 {k}")

# ── 뼈대 ─────────────────────────────────────────────────────────────
arm_data = bpy.data.armatures.new("Armature")
arm = bpy.data.objects.new("Armature", arm_data)
bpy.context.scene.collection.objects.link(arm)
bpy.context.view_layer.objects.active = arm
bpy.ops.object.mode_set(mode="EDIT")
for n, h, t, p in BONES:
    eb = arm_data.edit_bones.new(n)
    eb.head, eb.tail = h, t
    if (t - h).length < 1e-4:
        eb.tail = h + Vector((0, 0, 0.01 * HM))
    eb.roll = 0
for n, h, t, p in BONES:
    if p:
        arm_data.edit_bones[n].parent = arm_data.edit_bones[p]
bpy.ops.object.mode_set(mode="OBJECT")
bones = [n for n, *_ in BONES]
col = {n: i for i, n in enumerate(bones)}
heads = {n: np.array(h[:]) for n, h, t, p in BONES}
tails = {n: np.array(t[:]) for n, h, t, p in BONES}
parent = {n: p for n, h, t, p in BONES}
children = {n: [m for m, *_r, q in BONES if q == n] for n in bones}
print(f"[body] 뼈 {len(bones)}")


def seg_dist(P, a, b):
    ab = b - a
    t = np.clip(((P - a) @ ab) / max(ab @ ab, 1e-12), 0, 1)
    return np.linalg.norm(P - (a + np.outer(t, ab)), axis=1)


# ── 무게 ─────────────────────────────────────────────────────────────
skin = [n for n in bones if n != "root" and not (KIND == "jelly" and n == "body")]
D = np.stack([seg_dist(V, heads[n], tails[n]) for n in skin], 1)
sk = {n: i for i, n in enumerate(skin)}
# 조각 · 영역 제한: 정점마다 받을 수 있는 뼈
allow = np.ones((NV, len(skin)), bool)
for n, m in REGION.items():  # 그 영역 정점은 그 뼈만, 다른 정점은 그 뼈를 못 받음
    allow[m] = False
    allow[m, sk[n]] = True
    allow[~m, sk[n]] = False
if KIND == "jelly":
    for i in range(NV):
        if ONLY[i] > 0:
            allow[i] = False
            for n in skin:
                if n.startswith(f"tent{ONLY[i]:02d}."):
                    allow[i, sk[n]] = True
    tents = [sk[n] for n in skin if n.startswith("tent")]
    allow[np.ix_(ONLY <= 0, tents)] = False
Dm = np.where(allow, D, np.inf)
near = np.argmin(Dm, 1)
dmin = Dm[np.arange(NV), near]
W = np.zeros((NV, len(bones)))
TAU = float(opt("--blend", "0.3"))  # 관절 둘레 섞임(뼈 길이 배수 — 관절에서 반반, 이만큼 안쪽에서 제 뼈 100 %)
for j, n in enumerate(skin):
    m = near == j
    if not m.any():
        continue
    # 가장 가까운 뼈를 따라 간 자리 t(0 = 머리 · 1 = 꼬리)로 부모 · 자식과 섞는다 — 거리 차 가우스는 굵은 몸통 · 짧은 꼬리 마디에서
    # 반경이 거리를 지배해 이웃 셋이 1/3 씩 나눠 가졌다(세이렌 꼬리 뼈 무게 0.5 넘는 정점 0)
    idx = np.where(m)[0]
    a, b = heads[n], tails[n]
    ab = b - a
    t = ((V[idx] - a) @ ab) / max(ab @ ab, 1e-12)
    wp = np.zeros(len(idx))
    wc = np.zeros(len(idx))
    par = parent.get(n)
    if par in sk:
        ok = np.isfinite(Dm[idx, sk[par]])
        wp = np.where(ok, 0.5 * np.clip(1 - t / TAU, 0, 1), 0)
    kids = [c for c in children[n] if c in sk]
    cbest = None
    if kids:
        dk = np.stack([np.linalg.norm(V[idx] - heads[c], axis=1) for c in kids], 1)
        cbest = np.argmin(dk, 1)
        ok = np.isfinite(Dm[idx][np.arange(len(idx)), np.array([sk[kids[c]] for c in cbest])])
        wc = np.where(ok, 0.5 * np.clip(1 - (1 - t) / TAU, 0, 1), 0)
    W[idx, col[n]] += 1 - wp - wc
    if par in sk:
        W[idx, col[par]] += wp
    if kids:
        for ci, c in enumerate(kids):
            sel = cbest == ci
            W[idx[sel], col[c]] += wc[sel]
# 같은 자리 정점 같은 값 · 4 뼈 · 합 1
key = np.round(V / 1e-5).astype(np.int64)
_, inv = np.unique(key, axis=0, return_inverse=True)
inv = inv.ravel()
G = np.zeros((inv.max() + 1, W.shape[1]))
np.add.at(G, inv, W)
W = (G / np.maximum(np.bincount(inv)[:, None], 1))[inv]
srt = -np.sort(-W, 1)
W = np.where(W >= srt[:, 3:4], W, 0)
W = np.where(W >= 0.01, W, 0)
W /= np.maximum(W.sum(1, keepdims=True), 1e-9)
for g in list(mesh.vertex_groups):
    mesh.vertex_groups.remove(g)
vg = {n: mesh.vertex_groups.new(name=n) for n in bones}
for n, g in vg.items():
    for i in np.where(W[:, col[n]] > 0)[0]:
        g.add([int(i)], float(W[i, col[n]]), "REPLACE")
mesh.parent = arm
mod = mesh.modifiers.new("Armature", "ARMATURE")
mod.object = arm
print("[body] 무게: " + " · ".join(f"{n} {int((W[:, col[n]] > 0.5).sum())}" for n in bones if (W[:, col[n]] > 0.5).sum()))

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
            bpy.ops.mesh.primitive_cylinder_add(radius=0.005 * HM, depth=(tt - hh).length, location=(hh + tt) / 2)
            c = bpy.context.object
            c.rotation_mode = "QUATERNION"
            c.rotation_quaternion = (tt - hh).to_track_quat("Z", "Y")
            c.color = (0.9, 0.1, 0.1, 1)
            tmp.append(c)
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.012 * HM, location=hh)
        bpy.context.object.color = (1.0, 0.85, 0.1, 1)
        tmp.append(bpy.context.object)
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    sc.collection.objects.link(cam)
    cam.data.type = "ORTHO"
    size = max(float(np.ptp(V[:, 0])), float(np.ptp(V[:, 1])), HM) * 1.1
    cam.data.ortho_scale = size
    cam.data.clip_end = size * 10
    sc.camera = cam
    sc.render.resolution_x, sc.render.resolution_y = 700, 700
    ctr = Vector(((V.min(0) + V.max(0)) / 2).tolist())
    for tag, d, rot in (("side", Vector((1, 0, 0)), Euler((math.radians(90), 0, math.radians(90)))),
                        ("front", Vector((0, -1, 0)), Euler((math.radians(90), 0, 0)))):
        cam.location, cam.rotation_euler = ctr + d * size * 3, rot
        sc.render.filepath = DEBUG.replace(".png", f"_{tag}.png")
        bpy.ops.render.render(write_still=True)
    for o in tmp + [cam]:
        bpy.data.objects.remove(o, do_unlink=True)
bpy.ops.export_scene.gltf(filepath=DST, export_format="GLB", export_animations=False)
print(f"[body] 저장 {DST}")
