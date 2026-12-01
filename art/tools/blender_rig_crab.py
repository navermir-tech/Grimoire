"""게 · 갑각류 공용 뼈대(카르키노스 — 걷는 다리 8 + 집게 2) — docs/art/rigging-guide.md 「게(갑각류) 공용 뼈대」(#crab).

    "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" -b --factory-startup -P art/tools/blender_rig_crab.py -- <메시.glb> <결과.glb>
        --hints <fit_hints.json> [면 25000] [--debug <뼈자리.png>]

이름 · 위계(게 공용 계약):
  root → body(등딱지 — 굽지 않는 한 뼈, 등딱지 정점 100 %)
  body → leg<n>.<L|R>(밑마디 → 무릎 — 위로 솟음) → leg<n>_mid(무릎 → 발목) → leg<n>_tip(발목 → 발끝) — n = 1(앞) ~ 4(뒤)
  body → claw_arm.<L|R>(어깨 → 팔꿈치) → claw_fore(팔꿈치 → 손목) → claw_hand(손목 → 고정 손가락 끝) ; claw_hand → claw_finger(움직이는 손가락)
관절 꼭지: 다리 무릎은 위(몸 밖으로 솟은 아치), 발목은 아래 — 게 다리는 몸 옆으로 뻗어 몸 옆축(앞뒤 평면)이 아니라 **다리마다 세로 평면**에서 굽는다.

맞추기: 다리마다 힌트(위에서 본 발끝 x, y)에서 몸 가운데 쪽으로 다리 단면 가운데(폭 안 정점 가운데)를 따라가 중심선을 얻고,
  밑마디 = 등딱지 가장자리(몸 반지름 0.85 배) · 무릎 = 중심선 가장 높은 점 · 발목 = 무릎 ↔ 발끝 55 % · 발끝 = 땅에 가장 가까운 점.
  집게는 힌트의 꺾은 선(어깨 · 팔꿈치 · 손목 · 끝, x y)마다 둘레 정점 가운데 높이로. 자동 찾기는 Tripo 등딱지의 돌 · 산호 장식 · 조각난 면 때문에 흔들려
  (2026-12-02 카르키노스 — 메시 이음으로 54 조각, 각도 봉우리 12 ~ 13) 위에서 본 그림을 보고 힌트를 적는다(art/creatures/<종>/rig/fit_hints.json).
무게: 등딱지(몸 반지름 안 · 다리 밑마디보다 위) = body 100 %, 다리 · 집게는 그 다리 마디 선분까지 거리로(가우스, 이웃 마디만 섞임 — 다리끼리 안 섞임),
  밑마디 둘레는 body 와 섞임. 그 뒤 동작을 굽고 blender_rig_relax.py 로.
"""
import json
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


HINTS = json.load(open(opt("--hints", ""), encoding="utf-8"))
DEBUG = opt("--debug", "")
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
cx, cy = float(np.median(V[:, 0])), float(np.median(V[:, 1]))
R = np.hypot(V[:, 0] - cx, V[:, 1] - cy)
# 등딱지 반지름: 몸 높이 가운데 띠에서 정점 반지름 60 백분위(다리 · 집게는 그 밖으로 가늘게 뻗는다)
band = (V[:, 2] > z0 + 0.35 * HM) & (V[:, 2] < z0 + 0.65 * HM)
RC = float(np.percentile(R[band], 60))
print(f"[crab] 키 {HM:.2f} m · 가운데 ({cx:.2f}, {cy:.2f}) · 등딱지 반지름 {RC:.2f} m")


def centroid_near(xy, rad, zmax=None, zmin=None):
    m = np.hypot(V[:, 0] - xy[0], V[:, 1] - xy[1]) < rad
    if zmax is not None:
        m &= V[:, 2] < zmax
    if zmin is not None:
        m &= V[:, 2] > zmin
    return V[m].mean(0) if m.sum() >= 3 else None


def leg_line(tip_xy):
    """발끝(위에서 본 x, y)에서 몸 가운데 쪽으로 다리 중심선 — (거리, 점) 목록. 다리 폭 = 키 4 %, 등딱지 아래만(등 위 장식 빼기)."""
    t = np.array(tip_xy, float)
    c = np.array([cx, cy])
    d = c - t
    L = float(np.linalg.norm(d))
    u = d / L
    nrm = np.array([-u[1], u[0]])
    rel = V[:, :2] - t
    s = rel @ u
    w = np.abs(rel @ nrm)
    pts = []
    zc = None
    for k in np.arange(0.0, L - 0.55 * RC, 0.03 * HM):
        m = (np.abs(s - k) < 0.03 * HM) & (w < 0.06 * HM) & (V[:, 2] < z0 + 0.7 * HM)
        if zc is not None:  # 앞 단면 높이 둘레만 — 등딱지 가장자리(위로 덮인 테) 정점을 집지 않게 다리를 따라간다
            m &= np.abs(V[:, 2] - zc) < 0.07 * HM
        if m.sum() < 4:
            continue
        c = V[m].mean(0)
        zc = float(c[2])
        pts.append((k, c))
    return pts


LEGS = {}
for side in ("L", "R"):
    for i, tip in enumerate(HINTS["legs"][side]):
        line = leg_line(tip)
        if len(line) < 4:
            raise SystemExit(f"다리 {side}{i + 1}: 힌트 {tip} 둘레에 다리 정점이 모자람 — 힌트를 고친다")
        P = np.array([p for _, p in line])
        lowp = V[(np.hypot(V[:, 0] - tip[0], V[:, 1] - tip[1]) < 0.08 * HM)]
        tipp = lowp[np.argmin(lowp[:, 2])] if len(lowp) else P[0]
        base = P[-1]  # 등딱지 가장자리에 닿기 전 마지막 다리 단면
        span = np.linalg.norm(P[:, :2] - base[:2], axis=1)
        tot = float(np.linalg.norm(tipp[:2] - base[:2]))
        mid = (span > 0.15 * tot) & (span < 0.75 * tot)  # 무릎: 밑마디와 발끝 사이(양 끝 15 · 25 % 빼고) 가장 높은 단면
        knee = P[mid][np.argmax(P[mid][:, 2])] if mid.any() else base + 0.35 * (tipp - base)
        ankle = knee + 0.55 * (tipp - knee)
        # 발목은 메시 단면 가운데로(무릎 ↔ 발끝 선 위 점 둘레 가운데)
        near = centroid_near(ankle[:2], 0.05 * HM, zmax=knee[2] + 0.02 * HM)
        if near is not None:
            ankle = 0.5 * ankle + 0.5 * near
        LEGS[f"{i + 1}.{side}"] = dict(base=Vector(base), knee=Vector(knee), ankle=Vector(ankle), tip=Vector(tipp))
        print(f"[crab] 다리 {i + 1}.{side}: 밑 ({base[0]:.2f}, {base[1]:.2f}, {base[2]:.2f}) · 무릎 ({knee[0]:.2f}, {knee[1]:.2f}, {knee[2]:.2f}) · "
              f"발목 ({ankle[0]:.2f}, {ankle[1]:.2f}, {ankle[2]:.2f}) · 끝 ({tipp[0]:.2f}, {tipp[1]:.2f}, {tipp[2]:.2f})")
CLAWS = {}
for side, h in HINTS.get("claws", {}).items():
    pts = []
    for xy in h["path"]:
        c = centroid_near(xy, 0.07 * HM, zmax=z0 + 0.6 * HM)
        if c is None:
            raise SystemExit(f"집게 {side}: 힌트 {xy} 둘레에 정점이 없음")
        pts.append(Vector(c))
    f = centroid_near(h["finger"], 0.05 * HM, zmax=z0 + 0.6 * HM)
    CLAWS[side] = dict(pts=pts, finger=Vector(f) if f is not None else pts[-1])
    print(f"[crab] 집게 {side}: " + " → ".join(f"({p.x:.2f}, {p.y:.2f}, {p.z:.2f})" for p in pts))

# 몸 · 다리 · 집게 수(왼 · 오 따로 — 짝이 안 맞으면 경고)
nl = {s: len(HINTS["legs"][s]) for s in ("L", "R")}
print(f"[crab] 다리 {nl['L'] + nl['R']}(왼 {nl['L']} · 오 {nl['R']}) · 집게 {len(CLAWS)}")
if nl["L"] != nl["R"]:
    print("[crab] ⚠ 왼 · 오 다리 수가 다르다 — 메시를 먼저 고친다")

# ── 뼈대 ────────────────────────────────────────────────────────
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
        b.tail = b.head + Vector((0, 0, 0.01 * HM))
    if parent:
        b.parent = eb[parent]
    return b


bz = float(np.mean([L["base"].z for L in LEGS.values()]))
bone("root", Vector((cx, cy, z0)), Vector((cx, cy - 0.1 * HM, z0)))
bone("body", Vector((cx, cy, bz)), Vector((cx, cy, z0 + 0.9 * HM)), "root")
for n, L in LEGS.items():
    i, s = n.split(".")
    bone(f"leg{i}.{s}", L["base"], L["knee"], "body")
    bone(f"leg{i}_mid.{s}", L["knee"], L["ankle"], f"leg{i}.{s}")
    bone(f"leg{i}_tip.{s}", L["ankle"], L["tip"], f"leg{i}_mid.{s}")
for s, C in CLAWS.items():
    p = C["pts"]
    bone(f"claw_arm.{s}", p[0], p[1], "body")
    bone(f"claw_fore.{s}", p[1], p[2], f"claw_arm.{s}")
    bone(f"claw_hand.{s}", p[2], p[3], f"claw_fore.{s}")
    bone(f"claw_finger.{s}", p[2].lerp(p[3], 0.35), C["finger"], f"claw_hand.{s}")
for b in eb:  # 굴림: 로컬 Z 가 위 — 무릎 굽힘 = 다리마다 세로 평면(로컬 X 둘레)
    y = (b.tail - b.head).normalized()
    if abs(y.z) < 0.95:
        b.align_roll(Vector((0, 0, 1)))
for b in eb:
    b.use_deform = b.name != "root"
bpy.ops.object.mode_set(mode="OBJECT")
print(f"[crab] 뼈 {len(arm.data.bones)}")

# ── 무게: 등딱지 100 % · 다리 · 집게 = 마디 선분 거리 가우스(그 사슬 + body 만) ──
bones = [b.name for b in arm.data.bones if b.use_deform]
col = {n: i for i, n in enumerate(bones)}
heads = {b.name: np.array(b.head_local) for b in arm.data.bones}
tails = {b.name: np.array(b.tail_local) for b in arm.data.bones}


def seg_dist(p, a, b):
    ab = b - a
    t = np.clip(((p - a) @ ab) / max(ab @ ab, 1e-12), 0, 1)
    return np.linalg.norm(p - (a + np.outer(t, ab)), axis=1)


chains = {}
for n in LEGS:
    i, s = n.split(".")
    chains[f"leg{i}.{s}"] = [f"leg{i}.{s}", f"leg{i}_mid.{s}", f"leg{i}_tip.{s}"]
for s in CLAWS:
    chains[f"claw.{s}"] = [f"claw_arm.{s}", f"claw_fore.{s}", f"claw_hand.{s}", f"claw_finger.{s}"]
D = {k: np.min(np.stack([seg_dist(V, heads[b], tails[b]) for b in c], 1), 1) for k, c in chains.items()}
names = list(chains)
Dm = np.stack([D[k] for k in names], 1)
own = np.argmin(Dm, 1)  # 정점마다 가장 가까운 사슬 하나(다리끼리 안 섞임)
W = np.zeros((NV, len(bones)))
sig = 0.035 * HM
dmin = Dm[np.arange(NV), own]
# 사슬마다 다리 반지름(등딱지 밖 그 사슬 정점의 중심선 거리 60 백분위) — 단면이 가는 다리 · 굵은 집게가 다르다
rad = np.array([float(np.percentile(dmin[(own == ci) & (R > RC)], 60)) if ((own == ci) & (R > RC)).sum() > 20 else 0.05 * HM
                for ci in range(len(names))])
r_own = rad[own]
# 다리 몫: 반지름 1.2 배 안 = 1 → 1.8 배 = 0(이어지게 — 딱 자르면 다리 겉이 몸 · 다리로 갈라져 찢어졌다)
x = np.clip((dmin - 1.2 * r_own) / (0.6 * r_own), 0, 1)
amt = 1 - x * x * (3 - 2 * x)
# 등딱지(몸 반지름 안 · 밑마디 높이 위 · 다리 겉에서 먼 정점)는 body 100 %
shell = (R < RC) & (V[:, 2] > bz) & (dmin > 1.2 * r_own)
amt[shell] = 0
for ci, k in enumerate(names):
    m = (own == ci) & (amt > 0)
    if not m.any():
        continue
    cb = chains[k]
    dd = np.stack([seg_dist(V[m], heads[b], tails[b]) for b in cb], 1)
    w = np.exp(-0.5 * (dd / sig) ** 2) + 1e-9
    w /= w.sum(1, keepdims=True)
    # 밑마디 둘레는 body 와 섞어 이음을 무르게(밑마디 반지름 안쪽 0.08 · 바깥 0.04 키)
    base_r = np.hypot(heads[cb[0]][0] - cx, heads[cb[0]][1] - cy)
    tb = np.clip((R[m] - (base_r - 0.08 * HM)) / (0.12 * HM), 0, 1)
    a_ = amt[m] * tb
    idx = np.where(m)[0]
    for j, b in enumerate(cb):
        W[idx, col[b]] = w[:, j] * a_
    amt[idx] = a_
W[:, col["body"]] += 1 - amt
shell = amt < 0.01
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
print(f"[crab] 무게: 등딱지 {int(shell.sum())} 정점 body 100 % · 다리 · 집게 {NV - int(shell.sum())}")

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
            bpy.ops.mesh.primitive_cylinder_add(radius=0.006 * HM, depth=(tt - hh).length, location=(hh + tt) / 2)
            c = bpy.context.object
            c.rotation_mode = "QUATERNION"
            c.rotation_quaternion = (tt - hh).to_track_quat("Z", "Y")
            c.color = (0.9, 0.1, 0.1, 1)
            tmp.append(c)
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.014 * HM, location=hh)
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
                        ("front", Vector((0, -1, 0)), Euler((math.radians(90), 0, 0))),
                        ("top", Vector((0, 0, 1)), Euler((0, 0, 0)))):
        cam.location, cam.rotation_euler = ctr + d * size * 3, rot
        sc.render.filepath = DEBUG.replace(".png", f"_{tag}.png")
        bpy.ops.render.render(write_still=True)
    for o in tmp + [cam]:
        bpy.data.objects.remove(o, do_unlink=True)
bpy.ops.export_scene.gltf(filepath=DST, export_format="GLB", export_animations=False)
print(f"[crab] 저장 {DST}")
