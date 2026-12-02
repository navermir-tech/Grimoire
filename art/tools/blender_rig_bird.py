"""두 발 새 공용 뼈대(+ 날개 세트) — 할시온 물총새 · 번개매 · 천둥새 · 키키모라 늪새 · 흙닭 · 페리톤(사슴 다리 둘 + 굽) — docs/art/rigging-guide.md 「두 발 새 · 페리톤」 · 「날개」.

    "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" -b --factory-startup -P art/tools/blender_rig_bird.py -- <메시.glb> <결과.glb>
        [면 25000] [--legs bird|hoof] [--neck front|width] [--wing-no-tail 1] [--wing-above-hip 1] [--head-top 1] [--breast 1] [--debug <뼈자리.png>]
    --neck width: 선 긴 목(페리톤) — 머리에서 아래로 앞뒤 두께를 재 목 밑동을 잡는다(기본 front = 코끝까지 비율)

Rigify 에는 새 메타리그가 없다(가이드 조사) — 그래서 우리 뼈대를 만든다. 이름 · 위계(두 발 새 공용 계약 — 바꾸지 않는다):
  root → spine.001(골반 · 꼬리 밑동) → spine.002 → chest → neck.001 → neck.002 → neck.003 → head
                       spine.001 → tail.001 → tail.002 → tail_fan.L · tail_fan.R(꽁지깃 펼침)
                       spine.001 → thigh.<L|R>(허벅지 — 몸 속에 숨음) → shin(정강이 = 경부족근골) → tarsus(부척골, 페리톤 = 대롱뼈) → toe(앞 발가락, 페리톤 = 발굽 위 마디 → 굽)
                                                                                                    tarsus → toe_back(뒤 발가락 — 새만)
                       chest → wing_upper.<L|R>(위팔) → wing_fore(아래팔 = 노 · 자뼈) → wing_hand(손허리 · 손가락) ; wing_fore → wing_sec(둘째깃 판) ; wing_hand → wing_prim(첫째깃 판)
관절 꼭지(art/tools/rig_legs.py profile "bird"): 무릎 앞(+1, 숨음) · 발목 = 「거꾸로 무릎」 뒤(-1). 날개는 팔꿈치 · 손목이 함께 접힌다(동작 스크립트).

맞추기(blender_rigify_quadruped.py 와 같은 생각):
- 발 둘(바닥 정점 무리)에서 다리 기둥 중심선을 위로 따라가 배(좌우 다리 사이 몸 아래)까지 — 그 기둥 단면 가운데에 발목 · 발 볼.
- 숨은 무릎 · 엉덩이는 몸 속이라 해부 비율(엉덩이 높이에 대한 비 · 앞뒤 옮김 — RATIO)로. 굽는 쪽이 보이게 쉰 자세에서 조금 굽힘.
- 몸: 위 · 아래 윤곽 가운데에 척추, 앞쪽 머리 덩어리 = 목 · 머리, 뒤 = 꼬리. 날개: 몸통 폭 밖 정점 — **편 날개**(시트 · Tripo 입력 자세)에서
  어깨(몸에 가장 가까운 띠) → 끝(가장 먼 점) 선 위 35 % · 60 % 에 팔꿈치 · 손목(앞 가장자리 쪽). 접은 날개 메시는 관절을 손으로 고친다.
- 가중치는 art/tools/blender_rig_weights.py --mode heat --region all 로.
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


LEGS_KIND = opt("--legs", "bird")
DEBUG = opt("--debug", "")
# 엉덩이 관절 높이에 대한 비(높이) · 앞뒤 옮김(+ = 뒤, 같은 단위)
RATIO = {
    "bird": dict(knee=0.78, ankle=0.40, ball=0.05, knee_dy=-0.22, ankle_dy=0.10, ball_dy=0.02),   # 새: 무릎은 몸 속 앞, 발목은 몸 밖
    "hoof": dict(knee=0.70, ankle=0.42, ball=0.12, knee_dy=-0.15, ankle_dy=0.18, ball_dy=0.12),   # 사슴 뒷다리: 무릎 · 뒷발목 · 발굽 위 마디
}[LEGS_KIND]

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
z0 = float(V[:, 2].min())
HM = float(np.ptp(V[:, 2]))
cx = float((V[:, 0].min() + V[:, 0].max()) / 2)

# ── 발 둘 · 다리 기둥 ─────────────────────────────────────────────────
low = V[V[:, 2] < z0 + 0.04 * HM]


def _comps(P, cell):
    keys = {}
    for i, k in enumerate(map(tuple, np.floor(P / cell).astype(np.int64))):
        keys.setdefault(k, []).append(i)
    seen, out = set(), []
    for k in keys:
        if k in seen:
            continue
        stack, idx = [k], []
        seen.add(k)
        while stack:
            q = stack.pop()
            idx += keys[q]
            for a in (-1, 0, 1):
                for b in (-1, 0, 1):
                    for e in (-1, 0, 1):
                        nb = (q[0] + a, q[1] + b, q[2] + e)
                        if nb in keys and nb not in seen:
                            seen.add(nb)
                            stack.append(nb)
        out.append(np.array(idx))
    return out


# 발 = 쪽마다 땅 닿는 정점 덩어리 중 큰 것들 가운데 가장 앞 — 쪽 평균만 내면 땅에 끌리는 꽁지깃이 발로 들어갔다(천둥새: 다리 6 · 뒤발가락이 꼬리 끝).
# 앉은 새(할시온 — 꽁지가 발보다 아래로 늘어짐)는 발이 땅에 없다 → --hints <json> 의 "feet": {"L": [x, y, z], "R": [...]} 로 준다
HINTS = json.load(open(opt("--hints", ""), encoding="utf-8")) if opt("--hints", "") else {}
feet = {}
FOOTPTS = {}  # 쪽마다 고른 발 덩어리 정점(발가락 끝 · 뒤발가락을 이 안에서만 — 발이 붙은 늪새는 반경으로 찾으면 남의 발가락을 집었다)
for left in (True, False):
    # 쪽마다 따로 덩어리를 묶는다 — 두 발이 맞닿으면(늪새) 한 덩어리가 되어 한쪽 발이 가운데로 잡혔다
    side_low = np.where((low[:, 0] > cx) == left)[0]
    side_c = [side_low[c] for c in _comps(low[side_low], 0.015 * HM) if len(c) >= 3]
    big = max((len(c) for c in side_c), default=0)
    side_c = [c for c in side_c if len(c) >= 0.25 * big]
    if side_c:
        best = min(side_c, key=lambda c: low[c, 1].mean())  # 가장 앞(머리 -Y) — 발은 몸 밑, 꽁지는 뒤(천둥새 꽁지가 땅에 끌림)
        feet[left] = low[best].mean(0)
        FOOTPTS[left] = low[best]
    else:
        feet[left] = low[(low[:, 0] > cx) == left].mean(0)
    if "feet" in HINTS:
        feet[left] = np.array(HINTS["feet"]["L" if left else "R"], float)
        FOOTPTS.pop(left, None)
LEGX = min(abs(f[0] - cx) for f in feet.values())
between = V[(np.abs(V[:, 0] - cx) < 0.6 * LEGX) & (V[:, 2] > z0 + 0.12 * HM)]


EDGES = np.array([e.vertices[:] for e in mesh.data.edges], dtype=np.int64).reshape(-1, 2)


def _band_reach(ztop, foot):
    """z < ztop 띠 안에서 메시 모서리로 foot(xy) 가장 가까운 띠 정점과 이어진 정점 마스크."""
    inb = V[:, 2] < ztop
    e = EDGES[inb[EDGES[:, 0]] & inb[EDGES[:, 1]]]
    idx = np.where(inb)[0]
    if len(idx) == 0:
        return inb
    seed = idx[np.argmin(np.linalg.norm(V[idx, :2] - np.asarray(foot)[:2], axis=1))]
    adj = {}
    for a, b in e:
        adj.setdefault(a, []).append(b)
        adj.setdefault(b, []).append(a)
    seen, stack = {seed}, [seed]
    while stack:
        for n in adj.get(stack.pop(), ()):
            if n not in seen:
                seen.add(n)
                stack.append(n)
    m = np.zeros(len(V), bool)
    m[list(seen)] = True
    return m


def belly_z(y, w=0.05):
    s = between[np.abs(between[:, 1] - y) < w * HM]
    return float(s[:, 2].min()) if len(s) else z0 + 0.4 * HM


def trace(foot, left):
    dz = 0.02 * HM
    c = foot[:2].copy()
    pts, rads, miss = [], [], 0
    z = max(z0 + 0.01 * HM, float(foot[2]) - 0.01 * HM)  # 앉은 새는 발 높이에서 시작
    while z < z0 + 0.85 * HM:
        sl = V[(V[:, 2] >= z) & (V[:, 2] < z + dz) & ((V[:, 0] > cx) == left)]
        r_track = max(2.5 * (np.median(rads) if rads else 0.03 * HM), 0.03 * HM)
        s = sl[np.linalg.norm(sl[:, :2] - c, axis=1) < r_track] if len(sl) else sl
        if len(s) < 3:
            miss += 1
            if miss >= 3:
                break
            z += dz
            continue
        miss = 0
        if z > belly_z(float(c[1])) + 0.01 * HM:
            break
        c = s[:, :2].mean(0)
        pts.append((z + dz / 2, c[0], c[1]))
        rads.append(float(np.median(np.linalg.norm(s[:, :2] - c, axis=1))))
        z += dz
    return np.array(pts)


def at(col, z):
    if len(col) == 0 or z > col[-1, 0] or z < col[0, 0]:
        return None
    i = min(max(int(np.searchsorted(col[:, 0], z)), 1), len(col) - 1)
    t = (z - col[i - 1, 0]) / max(col[i, 0] - col[i - 1, 0], 1e-9)
    return col[i - 1, 1:] * (1 - t) + col[i, 1:] * t


cols = {left: trace(feet[left], left) for left in (True, False)}
for left, col in cols.items():
    print(f"[bird] {'왼' if left else '오'} 다리 기둥: 조각 {len(col)} · 꼭대기 {col[-1, 0] if len(col) else float('nan'):.3f} m")
legy = float(np.mean([f[1] for f in feet.values()]))
mid = V[np.abs(V[:, 0] - cx) < 0.8 * LEGX]


def top_z(y, w=0.04):
    s = mid[np.abs(mid[:, 1] - y) < w * HM]
    return float(s[:, 2].max()) if len(s) else z0 + 0.7 * HM


bz, tz = belly_z(legy), top_z(legy)
hipZ = bz + 0.45 * (tz - bz)
FZ = min(float(f[2]) for f in feet.values()) if "feet" in HINTS else z0  # 발 높이(앉은 새는 땅이 아니라 발)
h = hipZ - FZ
J = {}
for left, col in cols.items():
    side = 1 if left else -1
    pos = {}
    xs = float(np.mean(col[:, 1])) if len(col) else feet[left][0]
    for n in ("ball", "ankle", "knee"):
        z = FZ + RATIO[n] * h
        xy = at(col, z)
        if xy is None and len(col) >= 4 and z > col[-1, 0] and z - col[-1, 0] < 0.25 * h:
            # 기둥 꼭대기 조금 위(몸 속으로 들어간 다리): 기둥 끝 네 조각의 기울기로 연장
            k = (col[-1, 1:] - col[-4, 1:]) / max(col[-1, 0] - col[-4, 0], 1e-6)
            xy = col[-1, 1:] + k * (z - col[-1, 0])
        if xy is None and len(col) and z < col[0, 0]:  # 기둥 맨 아래보다 낮은 관절(짧은 다리 — 할시온 발 볼)은 맨 아래 조각 자리
            xy = col[0, 1:].copy()
        if xy is None and not pos:
            xy = np.array(feet[left][:2])
        if xy is None:
            base = pos.get("ankle", pos.get("ball"))
            xy = np.array([cx + (xs - cx) * 0.95, base.y + (RATIO[n + "_dy"] - RATIO["ankle_dy" if n == "knee" else "ball_dy"]) * h])
        pos[n] = Vector((float(xy[0]), float(xy[1]), float(z)))
    pos["hip"] = Vector((cx + (pos["knee"].x - cx) * 0.85, pos["knee"].y - RATIO["knee_dy"] * h, hipZ))
    # 굽는 쪽이 보이게: 무릎은 엉덩이 ↔ 발목 선보다 앞, 발목은 무릎 ↔ 발 볼 선보다 뒤로 다리 높이 4 % 넘게
    for a, b, c, apex in (("hip", "knee", "ankle", +1), ("knee", "ankle", "ball", -1)):
        A, Bp, C = pos[a], pos[b], pos[c]
        mid_y = A.y + (C.y - A.y) * (Bp.z - A.z) / ((C.z - A.z) or 1e-9)
        want = mid_y - apex * 0.04 * h
        if (Bp.y - want) * apex > 0:
            Bp.y = want
    lowf = V[(V[:, 2] < FZ + 0.04 * HM) & (V[:, 2] > FZ - 0.02 * HM)]  # 발 높이 띠(앉은 새는 땅이 아니라 발 높이)
    front = lowf[((lowf[:, 0] > cx) == left) & (np.linalg.norm(lowf[:, :2] - feet[left][:2], axis=1) < 0.12 * HM)]  # 발 둘레만(꽁지깃 빼고)
    if left in FOOTPTS and len(FOOTPTS[left]) >= 3:
        front = FOOTPTS[left]
    if len(front) == 0:
        front = low[((low[:, 0] > cx) == left)]
    tipf = front[np.argmin(front[:, 1])]
    pos["tip"] = Vector((float(tipf[0]), float(tipf[1]), FZ + 0.005 * HM))
    if LEGS_KIND == "bird":
        # 뒤발가락: 발 높이 띠(키 0.08 배) 안에서 메시 모서리로 발 볼과 이어진 정점 중 가장 뒤(같은 쪽 · 발 x 둘레 · 볼 뒤 키 0.3 배 안).
        # 발 덩어리 안에서만 찾으면 큰 새(천둥새)는 뒤발가락이 따로 덩어리라 끝이 부척골 무게로 남아 디딤 끝에 땅을 381 mm 팠고(4 판),
        # 거리로만 넓히면 번개매는 땅에 끌리는 꽁지 끝을 집어 toe_back · tail 이 찢어졌다 — 꽁지는 몸통을 거쳐서만 발과 이어진다
        reach = _band_reach(FZ + 0.08 * HM, feet[left])
        bk = V[reach & ((V[:, 0] > cx) == left) & (np.abs(V[:, 0] - feet[left][0]) < 0.08 * HM)
               & (V[:, 2] < FZ + 0.04 * HM) & (V[:, 1] > feet[left][1]) & (V[:, 1] - feet[left][1] < 0.3 * HM)]
        back = bk[np.argmax(bk[:, 1])] if len(bk) else front[np.argmax(front[:, 1])]
        pos["back"] = Vector((float(back[0]), float(back[1]), FZ + 0.005 * HM))
    J[left] = pos
    print(f"[bird] {'왼' if left else '오'} 다리: " + " · ".join(f"{k} ({v.x:.3f}, {v.y:.3f}, {v.z:.3f})" for k, v in pos.items()))

# ── 몸 · 목 · 머리 · 꼬리 ─────────────────────────────────────────────
body = V[(V[:, 2] > bz) & (np.abs(V[:, 0] - cx) < 1.6 * LEGX)]
headv = V[V[:, 2] > z0 + 0.55 * HM]
nose = Vector(V[np.argmin(np.where(V[:, 2] > bz, V[:, 1], 1e9))])
if opt("--head-top", "0") == "1":
    # 가슴이 부리보다 앞으로 나온 통통한 새(흙닭 — 닭 가슴)는 가장 앞 점이 가슴이라 목이 가슴 아래로 내려갔다(머리 z 0.26).
    # 키 위 25 % 안에서 가장 앞 점을 코끝으로
    _top = V[:, 2] > z0 + 0.75 * HM
    nose = Vector(V[np.argmin(np.where(_top, V[:, 1], 1e9))])
    print(f"[bird] 코끝(위 25 % 안) {tuple(round(v, 3) for v in nose)}")
yb_front = float(np.percentile(body[:, 1], 3))
yb_back = float(np.percentile(body[:, 1], 97))


def spine_pt(y):
    t, b = top_z(y), belly_z(y)
    return Vector((cx, y, b + 0.6 * (t - b)))


hip_y = float(np.mean([J[l]["hip"].y for l in J]))
L = max(abs(hip_y - yb_front), 0.1 * HM)
P0 = spine_pt(hip_y + 0.12 * L)
P1 = spine_pt(hip_y - 0.30 * L)
C0 = spine_pt(hip_y - 0.65 * L)
N = spine_pt(yb_front + 0.10 * L)
N.z = max(N.z, C0.z)
if opt("--neck", "front") == "width":
    # 긴 목 몸(페리톤 — 사슴 목, 5 판 2 차): 몸 앞 끝을 코끝(yb_front)으로 잡으면 가슴 뼈가 목 · 얼굴로 올라가 얼굴이 찢어졌다(chest 4 배).
    # 선 목(사슴 목이 가슴 위로 곧게 섬)은 앞뒤로 재면 가슴 앞 끝과 코끝이 겹친다 — 머리에서 아래로 가운데 줄(날개 뺌) 앞뒤 두께를 재
    # 목 두께의 1.8 배를 넘는 높이 = 가슴 위(목 밑동)
    md = V[(np.abs(V[:, 0] - cx) < 0.5 * LEGX) & (V[:, 1] < hip_y)]
    sk = Vector(np.mean(V[np.linalg.norm(V - np.array(nose), axis=1) < 0.25 * L], axis=0))
    step = 0.02 * HM
    zs = np.arange(sk.z, hipZ, -step)
    dep, cy = [], []
    for z_ in zs:
        sl = md[np.abs(md[:, 2] - z_) < step]
        dep.append(float(np.ptp(sl[:, 1])) if len(sl) > 5 else 0.0)
        cy.append(float(np.mean(sl[:, 1])) if len(sl) else sk.y)
    dep = np.array(dep)
    print("[bird] 앞뒤 두께 " + " ".join(f"{z_:.2f}:{d_:.2f}" for z_, d_ in zip(zs[::3], dep[::3])))
    front_t, nz = yb_front, None
    k0 = int(np.argmax(zs < sk.z - 0.06 * HM)) if np.any(zs < sk.z - 0.06 * HM) else 0
    if len(dep) > k0 + 2:
        dneck = float(np.min(dep[k0:k0 + max(3, len(dep) // 4)]))
        big = np.where((np.arange(len(dep)) > k0) & (dep > 1.8 * dneck))[0]
        if len(big):
            nz = float(zs[big[0]])
            front_t = cy[big[0]]
    Lt = max(abs(hip_y - front_t), 0.1 * HM)
    P1 = spine_pt(hip_y - 0.35 * Lt)
    C0 = spine_pt(hip_y - 0.75 * Lt)
    N = spine_pt(front_t)
    if nz is not None:
        N = Vector((cx, front_t, nz))
    N.z = max(N.z, C0.z)
    print(f"[bird] 목 밑동(앞뒤 두께) y {front_t:.3f} — 코끝 {yb_front:.3f} · 엉덩이 {hip_y:.3f}, 몸통 길이 {Lt:.3f}(코끝까지 {L:.3f})")
near = V[np.linalg.norm(V - np.array(nose), axis=1) < 0.25 * L]
skull = Vector(near.mean(0)) if len(near) else nose
neck = [N.lerp(skull, k / 3) for k in range(4)]  # neck.001 · .002 · .003 머리 + 머리 뼈 머리
tailv = V[V[:, 1] > P0.y + 0.05 * L]
if len(tailv) > 30:
    d = np.linalg.norm(tailv - np.array(P0), axis=1)
    T = [Vector(tailv[np.abs(d - q) < 0.08 * L].mean(0)) for q in np.quantile(d, [0.4, 0.97])]
else:
    T = [P0 + Vector((0, 0.15 * L, 0)), P0 + Vector((0, 0.3 * L, 0))]
# 날개: 몸통 폭 밖 · 배 위
halfw = 1.25 * LEGX + 0.02 * HM
wingv = V[(np.abs(V[:, 0] - cx) > halfw) & (V[:, 2] > bz + 0.1 * (tz - bz))]
if opt("--wing-no-tail", "0") == "1":
    # 꽁지 뭉치가 몸통 폭보다 넓은 메시(흙닭 fix3 — 둥근 꽁지 부채)는 꽁지가 날개 덩어리로 잡혀 날개 끝이 꽁지에 갔다(찢어짐 1400).
    # 꽁지 밑동(꽁지 정점이 시작하는 곳) 뒤 정점은 날개에서 뺀다 — 접은 날개가 꽁지 위로 뻗은 메시(늪새)에는 쓰지 않는다
    wingv = wingv[wingv[:, 1] < P0.y + 0.05 * L]
if opt("--wing-above-hip", "0") == "1":
    # 깃 바지가 몸통 폭보다 넓은 다리(흙닭)는 허벅지 깃이 날개로 잡혀 날개 끝이 허벅지(0.12 m)에 갔다 — 엉덩이 높이 위만 날개
    wingv = wingv[wingv[:, 2] > hipZ]
W = {}
for left in (True, False):
    w = wingv[(wingv[:, 0] > cx) == left]
    if len(w) < 30:
        continue
    ax = np.abs(w[:, 0] - cx)
    inner = w[ax < ax.min() + 0.03 * HM]
    # 어깨 = 몸에 가장 가까운 띠의 **위쪽**(5 판): 날개 안쪽 셋째깃이 옆구리를 따라 허벅지까지 몸에 붙은 메시(번개매 시험 — 1 m)는
    # 띠 평균이 엉덩이 높이(1.96 m, 가슴 2.81 m)로 내려가 접을 때 날개 ↔ 허벅지가 찢어졌다. 띠의 위 25 % 만 쓴다
    # 단 셋째깃이 옆구리에 붙은 채로 어깨만 위로 올리면 그 깃이 위팔 무게로 옆구리에서 뜯겨 더 찢어졌다(접기 · 날갯짓 찢어짐 5 → 16 ~ 44) —
    # 셋째깃을 몸에서 뗀 메시(새 기준 — 날개 자르기)는 top(기본), 붙은 옛 메시는 --shoulder mean
    if opt("--shoulder", "top") == "top" and len(inner) > 8:  # 5 판 2 차 기본 top(날개를 어깨 아래에서 뗀 메시 기준 — 붙은 메시는 --shoulder mean)
        root = inner[inner[:, 2] >= np.quantile(inner[:, 2], 0.75)].mean(0)
    else:
        root = inner.mean(0)
    if "shoulder" in HINTS:  # --hints 의 "shoulder": {"L": [x, y, z], "R": [...]} 로 손으로 줄 수도 있다
        root = np.array(HINTS["shoulder"]["L" if left else "R"], float)
    dist = np.linalg.norm(w - root, axis=1)
    tip = w[np.argmax(dist)]
    u = (tip - root) / np.linalg.norm(tip - root)
    t = (w - root) @ u
    pts = {}
    for name, f in (("elbow", 0.35), ("wrist", 0.60)):
        band = w[np.abs(t - f * t.max()) < 0.04 * t.max()]
        if len(band) < 3:  # 접은 날개(늪새)는 띠가 비어 손목이 NaN 이었다 — 어깨 ↔ 끝 선 위 그 비율 자리
            band = (root + (tip - root) * f)[None, :]
        lead = band[np.argsort(band[:, 1])[: max(3, len(band) // 4)]].mean(0)  # 앞 가장자리 쪽 띠(뼈는 앞 가장자리를 따라)
        cen = band.mean(0)
        pts[name] = Vector((cen * 0.4 + lead * 0.6).tolist())
    sh = Vector(root.tolist())
    sh.x = cx + (1 if left else -1) * max(abs(sh.x - cx) - 0.02 * HM, halfw * 0.8)
    W[left] = dict(shoulder=sh, elbow=pts["elbow"], wrist=pts["wrist"], tip=Vector(tip.tolist()))
    print(f"[bird] {'왼' if left else '오'} 날개: " + " · ".join(f"{k} ({v.x:.3f}, {v.y:.3f}, {v.z:.3f})" for k, v in W[left].items()))

# ── 다리 · 날개 수 세기(시트 · Tripo 가 다리를 넷으로 만들거나 날개를 하나 더 만드는 일이 있었다 — 페리톤 시트 · 젬냥 판 S) ──
def clusters(P, cell):
    """점들을 격자(cell) 이웃으로 이은 덩어리 수 · 덩어리마다 점 수."""
    keys = {}
    for i, k in enumerate(map(tuple, np.floor(P / cell).astype(np.int64))):
        keys.setdefault(k, []).append(i)
    seen, out = set(), []
    for k in keys:
        if k in seen:
            continue
        stack, n = [k], 0
        seen.add(k)
        while stack:
            c = stack.pop()
            n += len(keys[c])
            for d in [(a, b, e) for a in (-1, 0, 1) for b in (-1, 0, 1) for e in (-1, 0, 1)]:
                nb = (c[0] + d[0], c[1] + d[1], c[2] + d[2])
                if nb in keys and nb not in seen:
                    seen.add(nb)
                    stack.append(nb)
        out.append(n)
    return [n for n in out if n >= 0.05 * max(out)]


def cluster_centers(P, cell):
    keys = {}
    for i, k in enumerate(map(tuple, np.floor(P / cell).astype(np.int64))):
        keys.setdefault(k, []).append(i)
    seen, out = set(), []
    for k in keys:
        if k in seen:
            continue
        stack, idx = [k], []
        seen.add(k)
        while stack:
            c = stack.pop()
            idx += keys[c]
            for d in [(a, b, e) for a in (-1, 0, 1) for b in (-1, 0, 1) for e in (-1, 0, 1)]:
                nb = (c[0] + d[0], c[1] + d[1], c[2] + d[2])
                if nb in keys and nb not in seen:
                    seen.add(nb)
                    stack.append(nb)
        out.append(P[idx].mean(0))
    return out


# 쪽마다 따로 땅 닿는 덩어리를 세고(맞닿은 두 발이 하나로 세이지 않게 — 늪새 · 번개매), 고른 발보다 키 0.3 배 넘게 뒤의 덩어리(끌리는 꽁지)는 뺀다.
# 앉은 새(--hints feet)는 발이 땅에 없어 힌트 발 둘을 센다.
FEET = []
for left in (True, False):
    if "feet" in HINTS:
        FEET.append(feet[left])
        continue
    side_low = low[(low[:, 0] > cx) == left]
    cs = [c for c in _comps(side_low, 0.04 * HM) if len(c) >= 3]  # 세기는 굵은 격자 — 가는 격자는 발가락 하나하나를 발로 셌다(번개매 5 · 천둥새 10)
    big = max((len(c) for c in cs), default=0)
    for c in cs:
        m = side_low[c].mean(0)
        if len(c) >= 0.25 * big and m[1] - feet[left][1] < 0.3 * HM:
            FEET.append(m)
N_LEGS = len(FEET)
# 왼 · 오를 따로 센다 — 짝이 안 맞으면(카르키노스 한쪽 5 · 다른 쪽 4 로 나온 일) 메시를 먼저 고친다
N_L = sum(1 for c in FEET if c[0] > cx)
N_R = N_LEGS - N_L
print(f"[bird] 발 {N_LEGS}(왼 {N_L} · 오 {N_R}): " + ", ".join(f"({c[0]:.2f}, {c[1]:.2f})" for c in FEET))
if N_L != N_R:
    print(f"[bird] ⚠ 왼 · 오 발 수가 다르다(왼 {N_L} · 오 {N_R}) — 시트 · Tripo 메시를 먼저 고친다")
N_WINGS = len(clusters(wingv, 0.04 * HM)) if len(wingv) else 0
print(f"[bird] 메시에서 센 다리 {N_LEGS} · 날개 {N_WINGS}(몸통 폭 밖 덩어리) — 기대 다리 2 · 날개 2")
if N_LEGS != 2:
    print("[bird] ⚠ 다리 수가 2 가 아니다 — 시트 · Tripo 메시를 먼저 고친다(뼈대로 고칠 일이 아니다)")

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


root = bone("root", Vector((cx, (P0.y + N.y) / 2, z0)), Vector((cx, (P0.y + N.y) / 2 - 0.1 * HM, z0)))
bone("spine.001", P0, P1, "root")
bone("spine.002", P1, C0, "spine.001")
bone("chest", C0, N, "spine.002")
for i, n in enumerate(("neck.001", "neck.002", "neck.003")):
    bone(n, neck[i], neck[i + 1], "chest" if i == 0 else f"neck.00{i}")
bone("head", skull, nose, "neck.003")
if opt("--breast", "0") == "1":
    # 통통한 가슴 새(흙닭): 목을 머리 쪽으로 바로 맞추면 앞으로 나온 가슴 정점이 다리(정강이) · 위팔 무게를 받아 가만히에서도 찢어졌다(12 → 41).
    # 가슴뼈(용골) 자리에 무게 받는 뼈 하나 — 가슴 뼈(chest) 자식, 동작은 키를 넣지 않아 몸통을 따라감
    _bv = V[(V[:, 1] < C0.y) & (V[:, 2] > bz) & (V[:, 2] < C0.z) & (np.abs(V[:, 0] - cx) < LEGX)]
    if len(_bv) > 20:
        _bp = Vector(_bv.mean(0))
        bone("breast", C0, Vector((cx, _bp.y, _bp.z)), "chest")
        print(f"[bird] 가슴뼈 breast {tuple(round(v, 3) for v in C0)} → {tuple(round(v, 3) for v in _bp)}")
bone("tail.001", P0, T[0], "spine.001")
bone("tail.002", T[0], T[1], "tail.001")
for s, sg in (("L", 1), ("R", -1)):
    fan = T[1] + Vector((sg * 0.04 * L, 0.0, 0.0))
    bone(f"tail_fan.{s}", T[0], fan, "tail.001")
for left, pos in J.items():
    s = "L" if left else "R"
    bone(f"thigh.{s}", pos["hip"], pos["knee"], "spine.001")
    bone(f"shin.{s}", pos["knee"], pos["ankle"], f"thigh.{s}")
    bone(f"tarsus.{s}", pos["ankle"], pos["ball"], f"shin.{s}")
    bone(f"toe.{s}", pos["ball"], pos["tip"], f"tarsus.{s}")
    if "back" in pos:
        bone(f"toe_back.{s}", pos["ball"], pos["back"], f"tarsus.{s}")
for left, w in W.items():
    s = "L" if left else "R"
    bone(f"wing_upper.{s}", w["shoulder"], w["elbow"], "chest")
    bone(f"wing_fore.{s}", w["elbow"], w["wrist"], f"wing_upper.{s}")
    bone(f"wing_hand.{s}", w["wrist"], w["tip"], f"wing_fore.{s}")
    back = Vector((0, 0.25 * L, 0))
    bone(f"wing_sec.{s}", w["elbow"], w["elbow"].lerp(w["wrist"], 0.5) + back, f"wing_fore.{s}")
    bone(f"wing_prim.{s}", w["wrist"], w["wrist"].lerp(w["tip"], 0.6) + back, f"wing_hand.{s}")
# 굴림: 다리 · 척추 = 로컬 X 가 몸 옆(+X), 날개 = 로컬 Z 가 위(+Z) — 날갯짓 축이 뼈마다 같게
for b in eb:
    y = (b.tail - b.head).normalized()
    ref = Vector((0, 0, 1)) if b.name.startswith(("wing", "tail_fan")) else Vector((1, 0, 0)).cross(y)
    if ref.length > 1e-3 and abs(ref.normalized().dot(y)) < 0.95:
        b.align_roll(ref.normalized())
for b in eb:
    b.use_deform = b.name != "root"
bpy.ops.object.mode_set(mode="OBJECT")
print(f"[bird] 뼈 {len(arm.data.bones)} · 다리 {LEGS_KIND} · 날개 {len(W)}")
bpy.ops.object.select_all(action="DESELECT")
mesh.select_set(True)
arm.select_set(True)
bpy.context.view_layer.objects.active = arm
bpy.ops.object.parent_set(type="ARMATURE_AUTO")
empty = [v for v in mesh.data.vertices if not v.groups]
if empty:  # 빈 정점은 가장 가까운 뼈 100 % — 가중치 도구가 다시 칠한다
    mids = {b.name: (b.head_local + b.tail_local) / 2 for b in arm.data.bones if b.use_deform}
    for v in empty:
        n = min(mids, key=lambda k: (mids[k] - v.co).length)
        (mesh.vertex_groups.get(n) or mesh.vertex_groups.new(name=n)).add([v.index], 1.0, "REPLACE")
print(f"[bird] 뼈 열(대략) 빈 정점 {len(empty)}")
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
    cam.data.ortho_scale = max(float(np.ptp(V[:, 0])), float(np.ptp(V[:, 1])), HM * 700 / 520) * 1.1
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
print(f"[bird] 저장 {DST}")
