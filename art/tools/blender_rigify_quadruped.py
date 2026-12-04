"""블렌더 Rigify 네발 공용 뼈대(늑대 메타리그 이름 31)를 생물 메시에 맞춰 붙인다 — Q253 ③ · 기준 docs/art/rigging-guide.md 「뼈」.

    "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" -b --factory-startup -P art/tools/blender_rigify_quadruped.py -- <메시.glb> <결과.glb>
        [면 25000] [--foot digi|plant|ungu] [--ratio front.elbow=0.84,…] [--tail-min-z 0.3] [--splay 1] [--weld-first 1] [--debug <그림.png>]
        [--joint-z front=2.10,hind=2.15] [--landmark W=-0.35:2.50,N=…,B=…,skull=…,nose=…] [--extra-bone horn=spine.011:-1.56:3.62:-2.45:4.27]

1. 메시를 합치고 면을 줄인 뒤 같은 자리 정점을 붙인다(Tripo 는 UV 이음마다 정점이 갈라져 뼈 열이 빈다).
2. 늑대 메타리그에서 게임 뼈 31(척추 · 목 · 머리 · 꼬리 · 다리 넷 × 어깨뼈/허벅지 · 정강이 · 발 · 발가락)만 남기고 맨 위에 root.
   이름 · 위계는 네발 공용 계약 — 바꾸지 않는다(언리얼 리타깃 · RigBody 가 기댄다).
3. **맞추기(2026-12-02 다시 씀)**: 예전에는 메타리그를 메시 경계 상자에 축마다 늘여 관절이 메시 관절과 다리 반지름 2 ~ 3 배
   어긋났다(불씨여우 — 달리면 다리가 늘어나 보임). 이제는
   - 발 넷(바닥 정점 무리)에서 **다리 기둥 중심선**을 위로 따라 올라가며(높이 조각마다 단면 가운데) 몸통에 닿을 때까지 찾고,
   - 관절 높이는 발 종류별 해부 비율(늑대 메타리그 = 발가락 걷기, 발바닥 · 굽은 그 위에서 고친 값 — 표 RATIO)로,
   - 관절의 앞뒤 · 좌우 자리는 그 높이의 **기둥 단면 가운데**(몸통 안이면 비율 표의 앞뒤 옮김)로 둔다.
   - 굽는 쪽이 보이게 쉰 자세에서 무릎 · 팔꿈치 · 발목을 해부 방향으로 조금 굽힌다(IK 가 굽힐 쪽을 안다).
   - 척추는 위 윤곽선 아래(몸 두께 35 %), 목 · 머리는 앞쪽 머리 덩어리, 꼬리는 꼬리 정점의 거리 사분위 가운데.
   - 뼈 굴림: 다리 · 척추 뼈의 로컬 X = 몸 옆(+X) — 굽힘 축이 모든 뼈에서 같다.
4. 가중치는 art/tools/blender_rig_weights.py --mode heat --region all 로 따로 칠한다(이 스크립트는 뼈 열로 대략만).
"""
import math
import sys

import addon_utils
import bmesh
import bpy
import numpy as np
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
SRC, DST = argv[0], argv[1]
FACES = int(argv[2]) if len(argv) > 2 and not argv[2].startswith("--") else 25000


def opt(name, default):
    return argv[argv.index(name) + 1] if name in argv else default


FOOT = opt("--foot", "digi")
DEBUG = opt("--debug", "")
SPLAY = opt("--splay", "0") == "1"  # 벌린 다리 몸(볼퍼팅어) — 엉덩이 · 어깨를 몸통 옆으로
# 선택(기본 끔): 면을 줄이기 **전에** 같은 자리 정점을 붙인다 — glTF 는 UV 이음마다 정점이 갈라져 있어, 그대로 줄이면 이음마다 따로 줄어
# 털 조각 사이에 속이 비치는 실금이 생긴다(구릉 멧돼지 12-04 — 게임 그림에서 온몸에 흰 실금). UV 는 면 모서리에 남는다
WELD_FIRST = opt("--weld-first", "0") == "1"
KEEP_PREFIX = ("spine", "shoulder.", "front_thigh.", "front_shin.", "front_foot.", "front_toe.", "thigh.", "shin.", "foot.", "toe.")

# 관절 높이 비율(앞다리 = 어깨 관절 높이, 뒷다리 = 엉덩이 관절 높이에 대한 비) · 앞뒤 옮김(같은 높이 단위, + = 뒤)
# digi: 늑대 메타리그에서 잰 값(어깨 관절 0.69 · 팔꿈치 0.442 · 앞발목 0.17 · 발 볼 0.041 / 엉덩이 0.738 · 무릎 0.473 · 뒷발목 0.247)
# plant(곰 · 오초): 발목 · 뒷발목이 땅 가까이, ungu(사슴 · 말 · 멧돼지 · 켈피): 대롱뼈가 길어 앞발목 · 뒷발목이 높다 — 해부 그림에서 어림
RATIO = {
    "digi": dict(front=dict(elbow=0.64, carpus=0.246, ball=0.06, scap=1.29, scap_dy=0.08, elbow_dy=0.13, carpus_dy=0.15, ball_dy=0.10),
                 hind=dict(stifle=0.64, hock=0.335, ball=0.056, stifle_dy=-0.10, hock_dy=0.18, ball_dy=0.10)),
    "plant": dict(front=dict(elbow=0.58, carpus=0.12, ball=0.05, scap=1.25, scap_dy=0.08, elbow_dy=0.10, carpus_dy=0.10, ball_dy=0.02),
                  hind=dict(stifle=0.58, hock=0.14, ball=0.05, stifle_dy=-0.10, hock_dy=0.12, ball_dy=-0.12)),
    "ungu": dict(front=dict(elbow=0.66, carpus=0.36, ball=0.12, scap=1.30, scap_dy=0.10, elbow_dy=0.14, carpus_dy=0.14, ball_dy=0.12),
                 hind=dict(stifle=0.68, hock=0.42, ball=0.12, stifle_dy=-0.12, hock_dy=0.20, ball_dy=0.14)),
}[FOOT]
# --ratio front.elbow=0.84,hind.hock=0.51 … : 종마다 비율 표 값을 덮어쓴다(기본은 표 그대로). 켈피(말)는 위팔뼈가 짧고 가팔라 팔꿈치가 배 선(어깨 관절의 0.84)에,
# 무릎이 옆구리 주름(엉덩이 관절의 0.85)에 있다 — 표의 굽 값(사슴 어림 0.66 · 0.68)으로는 팔꿈치 · 무릎이 아래팔 · 정강이 한가운데에 놓였다
for _kv in filter(None, opt("--ratio", "").split(",")):
    _k, _v = _kv.split("=")
    _leg, _name = _k.split(".")
    if _name not in RATIO[_leg]:
        raise SystemExit(f"[rigify] --ratio 에 없는 이름 {_k} (있는 이름: {sorted(RATIO[_leg])})")
    RATIO[_leg][_name] = float(_v)

bpy.ops.wm.read_factory_settings(use_empty=True)
addon_utils.enable("rigify", default_set=True)
bpy.ops.import_scene.gltf(filepath=SRC)
meshes = [o for o in bpy.context.scene.objects if o.type == "MESH" and len(o.data.polygons) > 200]
for o in list(bpy.context.scene.objects):
    if o not in meshes:
        bpy.data.objects.remove(o, do_unlink=True)
bpy.ops.object.select_all(action="DESELECT")
for o in meshes:
    o.select_set(True)
bpy.context.view_layer.objects.active = meshes[0]
if len(meshes) > 1:
    bpy.ops.object.join()
mesh = bpy.context.view_layer.objects.active
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
before = len(mesh.data.polygons)
if WELD_FIRST:
    bm = bmesh.new()
    bm.from_mesh(mesh.data)
    nv0 = len(bm.verts)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.00001)
    bm.to_mesh(mesh.data)
    bm.free()
    print(f"[rigify] 줄이기 전 정점 붙임 {nv0} → {len(mesh.data.vertices)}")
if before > FACES:
    dec = mesh.modifiers.new("dec", "DECIMATE")
    dec.ratio = FACES / before
    bpy.ops.object.modifier_apply(modifier=dec.name)
bm = bmesh.new()
bm.from_mesh(mesh.data)
nv = len(bm.verts)
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0005)
bm.to_mesh(mesh.data)
bm.free()
print(f"[rigify] 메시 {mesh.name}: 면 {before} → {len(mesh.data.polygons)}, 정점 붙임 {nv} → {len(mesh.data.vertices)}")

V = np.array([v.co[:] for v in mesh.data.vertices])  # 변환 적용됨 = 월드
z0 = V[:, 2].min()
HM = float(np.ptp(V[:, 2]))
cx = float((V[:, 0].min() + V[:, 0].max()) / 2)

# ── 발 넷 ──────────────────────────────────────────────────────────
low = V[V[:, 2] < z0 + 0.05 * HM]
ys = np.sort(low[:, 1])
gap = np.argmax(np.diff(ys))                     # 앞발 무리와 뒷발 무리 사이 가장 큰 틈
ycut = (ys[gap] + ys[gap + 1]) / 2
feet = {}
for front in (True, False):
    for left in (True, False):
        g = low[((low[:, 1] < ycut) == front) & ((low[:, 0] > cx) == left)]
        feet[(front, left)] = g.mean(0) if len(g) else None


def _clusters(P, cell):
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


# 발 = 땅에 닿는 정점 덩어리 중 사분면마다 가장 큰 것(몸 가운데 줄 덩어리 — 땅에 누운 꼬리 · 턱 · 털 치마 — 는 뺀다).
# 사분면 평균만 내면 아팡크는 누운 꼬리 · 앞발 사이 턱에 끌려 발 볼이 몸 안쪽 0.3 ~ 0.5 m 로 잡혀 발 뼈가 발 밖을 지났다(4 판)
_cs = [c for c in _clusters(low, 0.025 * HM) if len(c) >= 5]
_maxx = max((float(np.abs(low[c, 0] - cx).mean()) for c in _cs), default=1.0)
for (front, left) in list(feet):
    cand = [c for c in _cs if ((low[c, 1].mean() < ycut) == front) and ((low[c, 0].mean() > cx) == left)
            and abs(low[c, 0].mean() - cx) > 0.35 * _maxx]
    if cand:
        feet[(front, left)] = low[max(cand, key=len)].mean(0)
print(f"[rigify] 키 {HM:.3f} m · 앞뒤 발 나눔 y {ycut:.3f} · 발 {[(k, None if v is None else np.round(v, 3)) for k, v in feet.items()]}")


mid = V[np.abs(V[:, 0] - cx) < 0.25 * (V[:, 0].max() - V[:, 0].min())]


def top_z(y, w=0.03):
    s = mid[np.abs(mid[:, 1] - y) < w * HM]
    return float(s[:, 2].max()) if len(s) else z0 + 0.7 * HM


LEGX = min(abs(f[0] - cx) for f in feet.values())
between = V[(np.abs(V[:, 0] - cx) < 0.6 * LEGX) & (V[:, 2] > z0 + 0.12 * HM)]  # 좌우 다리 사이 · 발 위 — 배 · 가슴 아래


def belly_z(y, w=0.04):
    s = between[np.abs(between[:, 1] - y) < w * HM]
    return float(s[:, 2].min()) if len(s) else z0 + 0.4 * HM


# ── 다리 기둥 중심선(발에서 위로) ─────────────────────────────────────
def trace(foot, left):
    dz = 0.025 * HM
    c = foot[:2].copy()
    pts, rads = [], []
    z = z0 + 0.01 * HM
    miss = 0
    while z < z0 + 0.85 * HM:
        sl = V[(V[:, 2] >= z) & (V[:, 2] < z + dz) & ((V[:, 0] > cx) == left)]
        if len(sl) == 0:
            break
        r_track = max(2.5 * (np.median(rads) if rads else 0.04 * HM), 0.04 * HM)
        d = np.linalg.norm(sl[:, :2] - c, axis=1)
        s = sl[d < r_track]
        if len(s) < 3:  # 면을 줄인 메시는 얇은 조각에 점이 없을 때가 있다 — 셋 잇달아 비면 끝
            miss += 1
            if miss >= 3:
                print(f"[rigify]   기둥 끝 z {z:.3f}: 조각 점 {len(s)} (따라가는 반지름 {r_track * 1000:.0f} mm)")
                break
            z += dz
            continue
        miss = 0
        rr = float(np.median(np.linalg.norm(s[:, :2] - s[:, :2].mean(0), axis=1)))
        # 몸통에 닿음: 배 높이(좌우 다리 사이 몸 아래)에 닿거나, 단면 반지름이 발 위 다리 반지름의 2.5 배를 넘으면 멈춤
        lim = max(belly_z(float(c[1])), z0 + 0.30 * (top_z(float(c[1])) - z0))  # 다리 사이로 늘어진 털(여우 가슴 털)은 배가 아니다
        if z > lim + 0.01 * HM:
            print(f"[rigify]   기둥 끝 z {z:.3f}: 배 높이 {lim:.3f}")
            break
        if len(rads) > 8 and rr > 2.5 * np.median(rads[3:]):
            print(f"[rigify]   기둥 끝 z {z:.3f}: 단면 반지름 {rr * 1000:.0f} mm")
            break
        step = s[:, :2].mean(0) - c
        if len(pts) and np.linalg.norm(step) > dz:  # 조각마다 옆으로 조각 높이까지만(45°) — 털 치마로 끌려 아팡크 앞오 팔꿈치가 1.3 m 뒤로 갔다(4 판)
            step = step / np.linalg.norm(step) * dz
        c = c + step
        pts.append((z + dz / 2, c[0], c[1]))
        rads.append(rr)
        z += dz
    return np.array(pts), np.array(rads)


cols = {}
for (front, left), f in feet.items():
    if f is None:
        raise SystemExit(f"[rigify] 발을 못 찾음 {front, left}")
    p, r = trace(f, left)
    cols[(front, left)] = (p, r)
    print(f"[rigify] {'앞' if front else '뒤'}{'왼' if left else '오'} 기둥: {z0:.3f} → {p[-1, 0]:.3f} m · 반지름 가운데 {np.median(r) * 1000:.0f} mm · 조각 {len(p)}")


def at(col, z):
    """기둥 중심선의 높이 z 자리(x, y) — 기둥 위면 None."""
    p, _ = col
    if z > p[-1, 0] or z < p[0, 0]:
        return None
    i = int(np.searchsorted(p[:, 0], z))
    i = min(max(i, 1), len(p) - 1)
    t = (z - p[i - 1, 0]) / max(p[i, 0] - p[i - 1, 0], 1e-9)
    return p[i - 1, 1:] * (1 - t) + p[i, 1:] * t


# ── 몸 위 윤곽선 · 척추 높이 ────────────────────────────────────────────






yF = float(np.mean([cols[(True, l)][0][-1, 2] for l in (True, False)]))   # 앞다리 기둥 꼭대기 y
yH = float(np.mean([cols[(False, l)][0][-1, 2] for l in (True, False)]))  # 뒷다리
backF, backH = top_z(yF), top_z(yH)
bellyF, bellyH = belly_z(yF), belly_z(yH)
# 엉덩이 · 어깨 관절 높이: 몸통(배 ↔ 등) 가운데보다 조금 위
hipZ = bellyH + 0.55 * (backH - bellyH)
shZ = bellyF + 0.45 * (backF - bellyF)
# 선택(기본 끔 — 유니콘 12-04): --joint-z front=2.10,hind=2.15 = 어깨 · 엉덩이 관절 높이(m, 땅에서)를 직접 준다. 목을 세운 몸(말 · 유니콘)은
# 앞다리 위 「등」 높이가 목 · 갈기 · 뿔로 재져(유니콘 3.83 m — 어깨는 2.8 m) 어깨 관절이 0.2 m 높게 나왔다
JOINT_Z = {k: float(v) for k, v in (kv.split("=") for kv in opt("--joint-z", "").split(",") if kv)}
if "front" in JOINT_Z:
    shZ = z0 + JOINT_Z["front"]
    backF = min(backF, z0 + 1.4 * JOINT_Z["front"])  # 어깨뼈 꼭대기 한도(등 높이)도 목 높이로 재지 않게
if "hind" in JOINT_Z:
    hipZ = z0 + JOINT_Z["hind"]
print(f"[rigify] 앞 y {yF:.3f} 등 {backF:.3f} 배 {bellyF:.3f} · 뒤 y {yH:.3f} 등 {backH:.3f} 배 {bellyH:.3f} → 어깨 관절 {shZ:.3f} · 엉덩이 {hipZ:.3f}")

J = {}  # (앞?, 왼?) → 관절 이름 → Vector
for (front, left), col in cols.items():
    R = RATIO["front" if front else "hind"]
    side = 1 if left else -1
    top = shZ if front else hipZ
    h = top - z0
    p, rads = col
    xs = abs(p[:, 1] - cx).mean()
    names = ["shoulder", "elbow", "carpus", "ball"] if front else ["hip", "stifle", "hock", "ball"]
    zz = {names[0]: top, names[1]: z0 + R["elbow" if front else "stifle"] * h, names[2]: z0 + R["carpus" if front else "hock"] * h,
          names[3]: z0 + R["ball"] * h}
    pos = {}
    # 아래(발 볼)부터: 기둥 안이면 그 높이 단면 가운데, 위면 비율 표 앞뒤 옮김으로
    order = names[::-1]
    dy = {names[3]: 0.0, names[2]: R["carpus_dy" if front else "hock_dy"] - R["ball_dy"],
          names[1]: R["elbow_dy" if front else "stifle_dy"] - R["carpus_dy" if front else "hock_dy"], names[0]: -R["elbow_dy" if front else "stifle_dy"]}
    prev = None
    for n in order:
        xy = at(col, zz[n])
        if xy is None and zz[n] < p[0, 0]:
            # 기둥 맨 아래 조각보다 낮은 관절(발바닥 보행 발 볼 — 땅 위 5 %)은 맨 아래 조각 자리 — 예전엔 기둥 **꼭대기** 자리를 써서
            # 아팡크 · 거북 발 볼이 몸 안쪽 0.3 m 로 가 발 뼈가 발 밖을 지났다(4 판)
            xy = p[0, 1:].copy()
        if xy is None:
            base = prev if prev is not None else Vector((p[-1, 1], p[-1, 2], zz[n]))
            xy = np.array([cx + (base.x - cx) * (0.85 if n in ("shoulder", "hip") else 1.0), base.y + dy[n] * h])
        pos[n] = Vector((float(xy[0]), float(xy[1]), float(zz[n])))
        prev = pos[n]
    if SPLAY:
        # 벌린 다리(볼퍼팅어 — 비막 쉼 자세, 다리를 옆 아래로 40 ~ 50° 벌림): 기둥은 배 높이에서 끝나는데 그 위 관절을 발 x 에 두면
        # 엉덩이 · 어깨가 몸 밖(±0.19 m)에 떴다. 위 관절은 몸통 옆(그 높이 몸 단면 반폭의 0.6), 기둥 위 관절은 기둥 꼭대기 ↔ 위 관절 사이를 높이로 잇는다
        ytop = pos[names[0]].y
        sl = V[(np.abs(V[:, 1] - ytop) < 0.03 * HM) & (np.abs(V[:, 2] - top) < 0.03 * HM)]
        halfw = float(np.percentile(np.abs(sl[:, 0] - cx), 90)) if len(sl) > 10 else 0.25 * HM
        pos[names[0]].x = cx + side * 0.6 * halfw
        zc, xc = float(p[-1, 0]), float(p[-1, 1])
        for n in names[1:]:
            if pos[n].z > zc:
                t = (pos[n].z - zc) / max(top - zc, 1e-6)
                pos[n].x = xc + (pos[names[0]].x - xc) * t
    # 굽는 쪽이 보이게: 무릎 · 팔꿈치 · 발목이 위 · 아래 관절을 이은 선에서 해부 방향으로 다리 높이의 4 % 넘게
    def bend(a, b, c, apex):  # apex +1 = 앞(-Y)으로 꼭지
        mid_y = a.y + (c.y - a.y) * (b.z - a.z) / ((c.z - a.z) or 1e-9)
        want = mid_y - apex * 0.04 * h
        if (b.y - want) * apex > 0:  # 아직 덜 굽음
            b.y = want
    if front:
        bend(pos["shoulder"], pos["elbow"], pos["carpus"], -1)
        bend(pos["elbow"], pos["carpus"], pos["ball"], +1)
    else:
        bend(pos["hip"], pos["stifle"], pos["hock"], +1)
        bend(pos["stifle"], pos["hock"], pos["ball"], -1)
    pos["tip"] = Vector((pos["ball"].x, pos["ball"].y - 0.10 * h, z0 + 0.005 * HM))
    if front:
        pos["scap"] = Vector((cx + (pos["shoulder"].x - cx) * 0.55, pos["shoulder"].y + R["scap_dy"] * h, z0 + R["scap"] * h))
        pos["scap"].z = min(pos["scap"].z, backF - 0.02 * HM)
    J[(front, left)] = pos
    print(f"[rigify] {'앞' if front else '뒤'}{'왼' if left else '오'} 관절: " + " · ".join(f"{k} ({v.x:.3f}, {v.y:.3f}, {v.z:.3f})" for k, v in pos.items()))

# ── 척추 · 목 · 머리 · 꼬리 ──────────────────────────────────────────
hip_y = float(np.mean([J[(False, l)]["hip"].y for l in (True, False)]))
sh_y = float(np.mean([J[(True, l)]["shoulder"].y for l in (True, False)]))
body = abs(hip_y - sh_y)


def spine_pt(y):
    t, b = top_z(y), belly_z(y)
    return Vector((cx, y, b + 0.68 * (t - b)))


P0 = spine_pt(hip_y + 0.22 * body)   # 꼬리 밑동(골반 뒤)
P1 = spine_pt(hip_y - 0.05 * body)   # 허리 뒤
W = spine_pt(sh_y - 0.02 * body)     # 어깨 위
spine_heads = [P1.lerp(W, k / 3) for k in range(4)]  # spine.005 · .006 · .007 · .008 머리
# 목 · 머리: 어깨 앞쪽 몸 덩어리
headv = V[V[:, 1] < sh_y - 0.15 * body]
if len(headv) < 20:
    raise SystemExit("[rigify] 머리를 못 찾음")
nose = Vector(headv[np.argmin(headv[:, 1])])
far = headv[np.linalg.norm(headv - np.array(nose), axis=1) < 0.30 * body]
skull = Vector(far.mean(0))
N = spine_pt(sh_y - 0.22 * body)
N.z = max(N.z, W.z)
B = N.lerp(skull, 0.55)
nose_end = skull.lerp(nose, 0.75)
# 꼬리: 골반 뒤 정점을 P0 에서의 거리 사분위로
tailv = V[V[:, 1] > P0.y + 0.02 * body]
TAIL_MIN_Z = float(opt("--tail-min-z", "0.3" if FOOT == "plant" else "0"))
if TAIL_MIN_Z > 0:
    # 짧은 꼬리 몸(곰 · 거북 — 발바닥 보행): 골반 뒤 정점 전부를 꼬리로 잡으면 엉덩이 털 치마 · 뒷다리 뒤쪽까지 땅으로 끌려 내려간다
    # (2026-12-02 오초 — 꼬리 끝이 땅 0.09 m) → 몸 가운데 줄(엉덩이 반폭 0.6 배 안) · 골반 높이 TAIL_MIN_Z 배 위만
    tailv = tailv[(np.abs(tailv[:, 0] - cx) < 0.6 * LEGX) & (tailv[:, 2] > z0 + TAIL_MIN_Z * (P0.z - z0))]
if len(tailv) > 40:
    d = np.linalg.norm(tailv - np.array(P0), axis=1)
    qs = np.quantile(d, [0.25, 0.5, 0.75, 0.97])
    T = [Vector(tailv[np.abs(d - q) < 0.06 * body].mean(0)) if (np.abs(d - q) < 0.06 * body).sum() else P0 + Vector((0, q, 0)) for q in qs]
else:
    T = [P0 + Vector((0, 0.1 * body * (k + 1), -0.03 * body * (k + 1))) for k in range(4)]
# 선택(기본 끔 — 유니콘 12-04): --landmark W=y:z,N=y:z,B=y:z,skull=y:z,nose=y:z = 어깨 위 · 목 밑 · 목 가운데 · 머리뼈 뒤 · 주둥이 끝을 직접 준다(m, 몸 가운데 줄).
# 뿔 · 갈기가 있는 세운 목은 「가장 앞 정점」이 뿔 끝이고 「위 윤곽」이 갈기라 목 · 머리 뼈가 갈기 속을 지나 뿔로 갔다. 준 이름만 덮어쓴다
_LM = {}
for _kv in filter(None, opt("--landmark", "").split(",")):
    _k, _v = _kv.split("=")
    _y, _z = _v.split(":")
    _LM[_k] = Vector((cx, float(_y), z0 + float(_z)))
if _LM:
    W = _LM.get("W", W)
    N = _LM.get("N", N)
    skull = _LM.get("skull", skull)
    B = _LM.get("B", N.lerp(skull, 0.55))
    nose_end = _LM.get("nose", nose_end)
    spine_heads = [P1.lerp(W, k / 3) for k in range(4)]
    print(f"[rigify] --landmark {sorted(_LM)} → 어깨 위 {tuple(round(c, 3) for c in W)} · 목 {tuple(round(c, 3) for c in N)} · 머리뼈 {tuple(round(c, 3) for c in skull)} · 주둥이 {tuple(round(c, 3) for c in nose_end)}")
print(f"[rigify] 척추 꼬리 밑동 {tuple(round(c, 3) for c in P0)} · 어깨 위 {tuple(round(c, 3) for c in W)} · 목 {tuple(round(c, 3) for c in N)} · 코 {tuple(round(c, 3) for c in nose)} · 꼬리 끝 {tuple(round(c, 3) for c in T[-1])}")

# ── 메타리그에 놓기 ───────────────────────────────────────────────
bpy.ops.object.armature_wolf_metarig_add()
arm = bpy.context.object
bpy.ops.object.mode_set(mode="EDIT")
eb = arm.data.edit_bones
for b in list(eb):
    if not b.name.startswith(KEEP_PREFIX):
        eb.remove(b)


def place(name, head, tail):
    b = eb[name]
    b.use_connect = False
    b.head, b.tail = head.copy(), tail.copy()


place("spine.004", P0, spine_heads[0])
for i, n in enumerate(("spine.005", "spine.006", "spine.007")):
    place(n, spine_heads[i], spine_heads[i + 1])
place("spine.008", spine_heads[3], N)
place("spine.009", N, B)
place("spine.010", B, skull)
place("spine.011", skull, nose_end)
place("spine.003", P0, T[0])
place("spine.002", T[0], T[1])
place("spine.001", T[1], T[2])
place("spine", T[2], T[3])
for (front, left), pos in J.items():
    s = ".L" if left else ".R"
    if front:
        place("shoulder" + s, pos["scap"], pos["shoulder"])
        place("front_thigh" + s, pos["shoulder"], pos["elbow"])
        place("front_shin" + s, pos["elbow"], pos["carpus"])
        place("front_foot" + s, pos["carpus"], pos["ball"])
        place("front_toe" + s, pos["ball"], pos["tip"])
    else:
        place("thigh" + s, pos["hip"], pos["stifle"])
        place("shin" + s, pos["stifle"], pos["hock"])
        place("foot" + s, pos["hock"], pos["ball"])
        place("toe" + s, pos["ball"], pos["tip"])
# 선택(기본 끔 — 유니콘 12-04): --extra-bone horn=spine.011:hy:hz:ty:tz[;이름=…] = 공용 31 뼈에 더하는 잎 뼈(부모 · 머리 y:z · 꼬리 y:z, 몸 가운데 줄).
# 유니콘 뿔 — 머리뼈의 자식으로 따로 두면 뿔만 빛내거나 맞는 자리(약한 곳) · 빛줄기 소켓을 뼈로 잡는다. 공용 뼈의 이름 · 위계는 그대로
for _spec in filter(None, opt("--extra-bone", "").split(";")):
    _name, _rest = _spec.split("=")
    _par, _hy, _hz, _ty, _tz = _rest.split(":")
    _b = eb.new(_name)
    _b.head = Vector((cx, float(_hy), z0 + float(_hz)))
    _b.tail = Vector((cx, float(_ty), z0 + float(_tz)))
    _b.parent = eb[_par]
    _b.use_connect = False
    print(f"[rigify] 더한 뼈 {_name}(부모 {_par}) {tuple(round(c, 3) for c in _b.head)} → {tuple(round(c, 3) for c in _b.tail)}")
# 굴림: 로컬 X = 몸 옆(+X) — 굽힘 축이 모든 다리 · 척추 뼈에서 같게
for b in eb:
    y = (b.tail - b.head).normalized()
    z = Vector((1, 0, 0)).cross(y)
    if z.length > 1e-3:
        b.align_roll(z.normalized())
root = eb.new("root")
root.head = Vector((cx, (P0.y + N.y) / 2, z0))
root.tail = root.head + Vector((0, -0.1 * HM, 0))
for b in eb:
    if b.parent is None and b != root:
        b.parent = root
for b in eb:
    b.use_deform = b.name != "root"
names = sorted(b.name for b in eb)
bpy.ops.object.mode_set(mode="OBJECT")
print(f"[rigify] 뼈 {len(names)}")

bpy.ops.object.select_all(action="DESELECT")
mesh.select_set(True)
arm.select_set(True)
bpy.context.view_layer.objects.active = arm
bpy.ops.object.parent_set(type="ARMATURE_AUTO")
empty = sum(1 for v in mesh.data.vertices if not v.groups)
print(f"[rigify] 뼈 열(대략 — blender_rig_weights.py 로 다시 칠함) 그룹 {len(mesh.vertex_groups)} · 빈 정점 {empty}/{len(mesh.data.vertices)}")
if empty > 0:  # 빈 정점은 가장 가까운 뼈 100 % — 가중치 도구가 다시 칠할 때 무게 없는 정점이 없게
    heads = {b.name: (b.head_local + b.tail_local) / 2 for b in arm.data.bones if b.use_deform}
    for v in mesh.data.vertices:
        if not v.groups:
            n = min(heads, key=lambda k: (heads[k] - v.co).length)
            g = mesh.vertex_groups.get(n) or mesh.vertex_groups.new(name=n)
            g.add([v.index], 1.0, "REPLACE")
arm.name = "Armature"
if DEBUG:  # 옆 · 앞에서 뼈 자리를 메시 위에 그린 그림(점검용)
    import os
    from mathutils import Euler
    sc = bpy.context.scene
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    sc.collection.objects.link(cam)
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = max(np.ptp(V[:, 1]), HM) * 1.15
    sc.camera = cam
    sc.render.engine = "BLENDER_WORKBENCH"
    sc.display.shading.color_type = "OBJECT"
    sc.display.shading.show_xray = True
    sc.display.shading.xray_alpha = 0.55
    mesh.color = (0.75, 0.75, 0.78, 1)
    for b in arm.data.bones:  # 뼈마다 가는 관(빨강) + 머리 공(노랑)
        h, t = b.head_local, b.tail_local
        bpy.ops.mesh.primitive_cylinder_add(radius=0.006 * HM, depth=(t - h).length, location=(h + t) / 2)
        cyl = bpy.context.object
        cyl.rotation_mode = "QUATERNION"
        cyl.rotation_quaternion = (t - h).to_track_quat("Z", "Y")
        cyl.color = (0.9, 0.1, 0.1, 1)
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.012 * HM, location=h)
        bpy.context.object.color = (1.0, 0.85, 0.1, 1)
    sc.render.resolution_x, sc.render.resolution_y = 700, 500
    ctr = Vector(((V.min(0) + V.max(0)) / 2).tolist())
    for tag, loc, rot in (("side", ctr + Vector((5, 0, 0)), Euler((math.radians(90), 0, math.radians(90)))),
                          ("front", ctr + Vector((0, -5, 0)), Euler((math.radians(90), 0, 0)))):
        cam.location, cam.rotation_euler = loc, rot
        sc.render.filepath = DEBUG.replace(".png", f"_{tag}.png")
        bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(cam, do_unlink=True)
    for o in list(bpy.context.scene.objects):  # 점검 그림용 관 · 공은 내보내지 않는다(12-02 — 언리얼에 정적 메시로 들어갔다)
        if o.type == "MESH" and o != mesh:
            bpy.data.objects.remove(o, do_unlink=True)
bpy.ops.export_scene.gltf(filepath=DST, export_format="GLB", export_animations=False)
print(f"[rigify] 저장 {DST}")
