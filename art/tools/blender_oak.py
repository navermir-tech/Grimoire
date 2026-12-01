# 참나무 표본(아트 톤 2차 2단계, 2026-12-01 — docs/art/art-tone-pass2.md 「2. 나무 · 풀」).
#   blender -b --factory-startup -P art/tools/blender_oak.py -- [표본 이름 …]      (기본: A B)
#   → art/trees/SM_GrimOak_<이름>.glb(줄기 · 가지 = Bark, 잎 카드 = LeafCard) + art/trees/preview_<이름>.png
#
# 「AI 자동 생성」처럼 보이지 않게 — 앞 나무(구 덩이 + 단색 잎 수천 장)와 반대로:
# - 뼈대가 먼저: 줄기가 2~4 큰 가지로 갈라지고(다빈치 규칙 — 자식 굵기² 합 ≈ 부모 굵기²), 가지마다 위로 휘며(빛 쪽) 잔가지로 나뉜다.
#   수관은 가지 끝 무리에서 생기므로 덩이마다 크기 · 높이가 다르고 사이에 하늘이 보인다(콘셉트 참나무처럼 넓고 울퉁불퉁).
# - 잎은 그린 잎 덩이 아틀라스(2 × 2, art/trees/textures/T_GrimOak_Leaves.png)를 붙인 카드. 카드 법선은 수관 가운데에서 바깥으로
#   굽혀(bent normals) 수관 전체가 하나의 부드러운 덩이처럼 빛을 받고, 정점 색 R = 속 그늘(수관 속일수록 어둡게) · G = 잎 색 흔들림.
# - 값은 표본마다 다른 시드 · 모양 표(SPECIES)에서 — 한 규칙을 고르게 반복하지 않게 가지 수 · 각 · 휨을 표본마다 따로 준다.
import math
import os
import random
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector, noise
from mathutils.kdtree import KDTree

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.environ.get("GRIM_OAK_OUT") or os.path.abspath(os.path.join(HERE, "..", "trees"))   # 전후 비교는 GRIM_OAK_OUT 로 다른 폴더에

# 표본 모양 — height 키(m), spread 수관 너비 / 키, limbs 큰 가지 수, split 갈라지는 높이(키 비율), droop 가지 끝 처짐, gnarl 굽음
_BIG = dict(height=11.0, spread=1.8, limbs=4, split=0.30, limb_angle=(50, 70), droop=0.0, gnarl=0.6, trunk_r=0.62, lean=0.05, masses=5, cards=330, roots=7, mass_scale=1.1, mass_flat=(0.7, 0.9))
_MID = dict(height=8.5, spread=1.9, limbs=3, split=0.36, limb_angle=(48, 70), droop=0.0, gnarl=0.75, trunk_r=0.45, lean=0.08, masses=4, cards=250, roots=6, mass_scale=1.0, mass_flat=(0.65, 0.85))
_SMALL = dict(height=6.0, spread=2.1, limbs=3, split=0.42, limb_angle=(45, 68), droop=0.0, gnarl=0.9, trunk_r=0.3, lean=0.12, masses=3, cards=180, roots=5, mass_scale=0.85, mass_flat=(0.6, 0.8))
# 사과나무(Q282 — 마탑 근처 2~3 그루, 공격 채집 D33 의 몸): 낮게 갈라진 둥근 갓, 잎이 작고, 열매(fruit)는 따로 메시 — D33 의 「덧붙은 메시」(열매가 빠지면 숨는다)
_APPLE = dict(height=5.0, spread=2.0, limbs=4, split=0.3, limb_angle=(48, 70), droop=0.25, gnarl=0.85, trunk_r=0.2, lean=0.1, masses=4, cards=210, roots=3, mass_scale=0.95, mass_flat=(0.75, 0.95),
              leaf=0.75, tip_out=2.6, cap=True, fruit=42, fruit_r=(0.11, 0.14))
_BUSH = dict(height=2.6, spread=1.4, limbs=5, split=0.05, limb_angle=(30, 60), droop=0.0, gnarl=0.5, trunk_r=0.12, lean=0.0, masses=3, cards=170, roots=0, mass_scale=1.0, mass_flat=(0.6, 0.8))
# 종 넷 × 변형(시드 · 키 · 덩이 수를 흔든다 — 이웃에 같은 나무가 서지 않게 배치 스크립트가 고른다). 「A · B · C」는 첫 표본(호환)
SPECIES = {
    "A": dict(_BIG, seed=11), "B": dict(_SMALL, seed=41, height=7.5, spread=2.3, masses=4, cards=200), "C": dict(_BUSH, seed=73),
    "Big1": dict(_BIG, seed=11), "Big2": dict(_BIG, seed=113, height=12.0, limbs=5, masses=6, lean=0.08), "Big3": dict(_BIG, seed=157, height=10.0, spread=2.1, masses=4, gnarl=0.8),
    "Mid1": dict(_MID, seed=23), "Mid2": dict(_MID, seed=211, height=9.0, masses=5, lean=0.12), "Mid3": dict(_MID, seed=307, spread=2.2, limbs=4),
    "Small1": dict(_SMALL, seed=41), "Small2": dict(_SMALL, seed=401, height=5.2, masses=2, lean=0.18),
    "Apple1": dict(_APPLE, seed=811), "Apple2": dict(_APPLE, seed=877, height=4.4, limbs=3, masses=3, lean=0.16), "Apple3": dict(_APPLE, seed=919, height=5.6, spread=1.8, masses=5, fruit=50),
    "Bush1": dict(_BUSH, seed=73), "Bush2": dict(_BUSH, seed=503, height=1.9, masses=2, cards=120), "Bush3": dict(_BUSH, seed=601, height=3.2, spread=1.7, masses=4, cards=210),
}
# 맞출 키(m) — 검수 2판 전 나무의 키. 배치(tower_trees.py 시야 규칙 · 사과나무 자리 검사)가 이 키로 정해져 있어, 가지를 고친 뒤에도 키를 그대로 둔다(가지 높이 자람만 눌러 맞춘다)
FIT_H = {"Apple1": 8.037, "Apple2": 6.21, "Apple3": 7.665, "Big1": 12.781, "Big2": 15.196, "Big3": 13.879, "Bush1": 2.048, "Bush2": 1.873, "Bush3": 3.439, "Mid1": 10.525, "Mid2": 11.068, "Mid3": 14.268, "Small1": 8.441, "Small2": 6.43}

FIT_R = {"Apple1": 5.735, "Apple2": 4.806, "Apple3": 7.076, "Big1": 9.894, "Big2": 10.882, "Big3": 10.545, "Bush1": 1.875, "Bush2": 1.456, "Bush3": 3.025, "Mid1": 10.018, "Mid2": 8.425, "Mid3": 11.851, "Small1": 6.51, "Small2": 4.851}   # 맞출 수관 반지름(m) — 사과나무 자리 검사(지붕 겹침)도 이 크기로 했다


class Mesh:
    def __init__(self):
        self.v, self.f, self.uv, self.col, self.mat, self.nrm = [], [], [], [], [], []
        self.chains, self.leaves = [], []        # 검수용 뼈대(art/tools/oak_check.py) — 관 중심선 · 반지름 · 부모, 잎 카드 가운데

    def quad_strip(self, rings, mat, uv_v):
        """rings = [[(pos, normal)] × n] 같은 꼭짓점 수 고리들을 잇는다"""
        n = len(rings[0])
        base = len(self.v)
        for ri, ring in enumerate(rings):
            for k, (p, nr) in enumerate(ring):
                self.v.append(p)
                self.nrm.append(nr)
        for ri in range(len(rings) - 1):
            for k in range(n - 1):
                a = base + ri * n + k
                b = a + 1
                c = a + n + 1
                d = a + n
                self.f.append((a, b, c, d))
                self.uv.append([(k / (n - 1) * 2.0, uv_v[ri]), ((k + 1) / (n - 1) * 2.0, uv_v[ri]),
                                ((k + 1) / (n - 1) * 2.0, uv_v[ri + 1]), (k / (n - 1) * 2.0, uv_v[ri + 1])])
                self.col.append([(1, 0.5, 0, 1)] * 4)
                self.mat.append(mat)

    def card(self, corners, uvs, normal_list, cols, mat, kind="leaf"):
        if mat == 1:
            self.leaves.append((sum(corners, Vector()) / 4, kind))
        base = len(self.v)
        self.v.extend(corners)
        self.nrm.extend(normal_list)
        self.f.append(tuple(range(base, base + 4)))
        self.uv.append(uvs)
        self.col.append(cols)
        self.mat.append(mat)


def frame(t):
    """접선 t 에 수직인 두 축"""
    up = Vector((0, 0, 1)) if abs(t.z) < 0.95 else Vector((1, 0, 0))
    x = t.cross(up).normalized()
    y = t.cross(x).normalized()
    return x, y


def tube(mesh, pts, radii, sides=10, kind="branch", parent=-1, level=0):
    """중심선 pts · 반지름 radii 로 줄기 관 — 평행 이동 틀(꼬이지 않게), 껍질 UV 는 둘레 2 바퀴 · 길이 1 m 당 0.7"""
    rings, vs, acc = [], [], 0.0
    x, y = frame((pts[1] - pts[0]).normalized())
    for i, p in enumerate(pts):
        t = ((pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)])).normalized()
        # 평행 이동: 앞 틀을 새 접선에 맞게 돌린다
        x = (x - t * x.dot(t)).normalized()
        y = t.cross(x).normalized()
        if i:
            acc += (p - pts[i - 1]).length
        ring = []
        for k in range(sides + 1):
            a = 2 * math.pi * k / sides
            d = x * math.cos(a) + y * math.sin(a)
            bump = 1.0 + 0.08 * noise.noise(p * 2.3 + d * 1.7)       # 껍질 판 굴곡
            ring.append((p + d * radii[i] * bump, d))
        rings.append(ring)
        vs.append(acc * 0.7)
    mesh.quad_strip(rings, 0, vs)
    mesh.chains.append(dict(pts=[tuple(round(c, 4) for c in p) for p in pts], radii=[round(r, 4) for r in radii], kind=kind, parent=parent, level=level))
    return len(mesh.chains) - 1


def bend_path(start, direction, length, segs, rng, up_pull, droop, gnarl):
    """시작 · 방향 · 길이로 휜 가지 중심선 — 위로 당김(빛) · 끝 처짐 · 굽음(노이즈)"""
    pts = [start]
    d = direction.normalized()
    step = length / segs
    seed = Vector((rng.uniform(0, 99), rng.uniform(0, 99), rng.uniform(0, 99)))
    for i in range(segs):
        t = (i + 1) / segs
        wob = Vector((noise.noise(seed + Vector((t * 2.0, 0, 0))), noise.noise(seed + Vector((0, t * 2.0, 3))), noise.noise(seed + Vector((5, 0, t * 2.0)))))
        d = (d + Vector((0, 0, up_pull * (1 - t) - droop * t * t)) * 0.35 + wob * gnarl * 0.35).normalized()
        if d.z < -0.15 and up_pull > 0:                                   # 가지는 땅으로 곤두박질치지 않는다(뿌리는 up_pull 0 — 예외)
            d.z = -0.15
            d.normalize()
        pts.append(pts[-1] + d * step)
    return pts


# 검수 2판(2026-12-01 — 사용자 「인위적으로 꺾인 가지 · 가지 없이 잎만 · 갈래에서 끊겨 보임」, art/tools/oak_check.py):
# 가지 방향은 예전 굽음 규칙(위로 당김 · 처짐 · 노이즈)으로 정한 「겨냥」을 쫓되 마디마다 MAX_TURN° 까지만 돈다 — 굵은 가지일수록 천천히.
# 자식 가지는 부모 방향에서 비스듬히 나와(밑동이 부모 쪽으로 누움) 차츰 제 방향으로 휜다 — 한 점에서 옆으로 튀어나온 막대가 아니게.
MAX_TURN = (14.0, 17.0, 22.0, 26.0)     # 단계(큰 가지 0 · 1 · 2 · 3+)별 1 m 당 최대 회전(°)
SEG_LEN = (0.5, 0.6, 0.75, 0.85)        # 단계별 마디 길이(m) — 굵은 가지는 짧은 마디로 둥글게


def rotate_toward(d, want, max_deg):
    a = d.angle(want, 0.0)
    m = math.radians(max_deg)
    if a <= m:
        return want.copy()
    axis = d.cross(want)
    if axis.length < 1e-6:
        return d.copy()
    return (Matrix.Rotation(m, 3, axis.normalized()) @ d).normalized()


def grow_path(start, d0, aim, length, segs, rng, up_pull, droop, gnarl, max_turn):
    """예전 bend_path 의 휨 규칙을 「겨냥」에 쓰고, 실제 방향 d 는 d0 에서 출발해 겨냥을 마디당 max_turn(1 m 기준)까지만 쫓는다"""
    pts = [start]
    aim = aim.normalized()
    d = d0.normalized()
    step = length / segs
    k = step / 0.65                                                    # 예전 마디(약 0.65 m)와 같은 1 m 당 휨
    seed = Vector((rng.uniform(0, 99), rng.uniform(0, 99), rng.uniform(0, 99)))
    for i in range(segs):
        t = (i + 1) / segs
        wob = Vector((noise.noise(seed + Vector((t * 2.0, 0, 0))), noise.noise(seed + Vector((0, t * 2.0, 3))), noise.noise(seed + Vector((5, 0, t * 2.0)))))
        aim = (aim + (Vector((0, 0, up_pull * (1 - t) - droop * t * t)) * 0.35 + wob * gnarl * 0.35) * k).normalized()
        if aim.z < -0.15:                                              # 가지는 땅으로 곤두박질치지 않는다
            aim.z = -0.15
            aim.normalize()
        d = rotate_toward(d, aim, max_turn * step)
        pts.append(pts[-1] + Vector((d.x * KXY[0], d.y * KXY[0], d.z * KZ[0])) * step)   # KZ · KXY: 키 · 수관 폭 맞추기(가지 자람만 누르거나 늘린다)
    return pts


KZ = [1.0]
KXY = [1.0]


def build(name, sp):
    """키 맞추기: 한 번 만들어 키를 재고, 가지의 높이 자람(KZ)을 줄이거나 늘려 FIT_H 에 맞춘 뒤 다시 만든다(같은 시드)"""
    KZ[0] = KXY[0] = 1.0
    mesh, n = _build(name, sp)
    want, want_r = FIT_H.get(name), FIT_R.get(name)
    best = None
    for _ in range(7):
        if not want:
            break
        err = abs(mesh.info["height"] / want - 1) + abs(mesh.info["crown_r"] / want_r - 1)
        if best is None or err < best[0]:
            best = (err, mesh, n, KZ[0], KXY[0])
        h, fz, cr = mesh.info["height"], mesh.info["fork_z"], mesh.info["crown_r"]
        if abs(h - want) < 0.05 * want and abs(cr - want_r) < 0.08 * want_r:
            break
        KZ[0] = max(0.55, min(1.3, KZ[0] * (want - fz) / max(h - fz, 0.3)))
        KXY[0] = max(0.6, min(1.3, KXY[0] * want_r / max(cr, 0.3)))
        mesh, n = _build(name, sp)
    if best and abs(mesh.info["height"] / want - 1) + abs(mesh.info["crown_r"] / want_r - 1) > best[0]:
        _, mesh, n, KZ[0], KXY[0] = best                                 # 흔들리면 가장 가까웠던 판
    mesh.info["kz"], mesh.info["kxy"] = round(KZ[0], 3), round(KXY[0], 3)
    KZ[0] = KXY[0] = 1.0
    return mesh, n


def bezier(p0, p1, p2, n):
    return [p0 * (1 - t) ** 2 + p1 * (2 * (1 - t) * t) + p2 * t * t for t in (i / n for i in range(n + 1))]


def _build(name, sp):
    rng = random.Random(sp["seed"])
    mesh = Mesh()
    H = sp["height"]
    tips = []          # (끝 점, 끝 방향, 굵기 단계)

    # 줄기(밑동이 벌어진다 — 뿌리 판)
    lean = Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), 0)).normalized() * sp["lean"]
    trunk = bend_path(Vector((0, 0, -0.3)), Vector((0, 0, 1)) + lean, H * sp["split"] + 0.3, 7, rng, 0.0, 0.0, sp["gnarl"] * 0.4)
    r0 = sp["trunk_r"]
    fork = trunk[-1]
    tdir = (trunk[-1] - trunk[-2]).normalized()
    trunk_r = [r0 * (1.0 + 1.1 * max(0, 1 - i / 2.0) ** 2) * (1 - 0.15 * i / 7) for i in range(len(trunk))]
    rt = trunk_r[-1]
    # 꼭대기 뚜껑 — 큰 가지 · 꼭대기 가지가 이 속에서 나온다(예전엔 굵은 관 끝이 열린 채 갈래 위로 그루터기처럼 보였다)
    trunk_id = tube(mesh, trunk + [fork + tdir * rt * 0.5, fork + tdir * rt * 0.9, fork + tdir * rt * 1.05], trunk_r + [rt * 0.75, rt * 0.35, 0.003], 14, "trunk")
    for k in range(sp["roots"]):                         # 뿌리 판 — 줄기 속에서 비스듬히 나와 곧 땅으로 파고든다(예전엔 말뚝처럼 비죽 섰다)
        a = 2 * math.pi * k / max(sp["roots"], 1) + rng.uniform(-0.3, 0.3)
        d = Vector((math.cos(a), math.sin(a), -1.0))
        root = bend_path(Vector((math.cos(a) * r0 * 0.35, math.sin(a) * r0 * 0.35, 0.1 + 0.5 * min(1.0, r0 / 0.45))), d, rng.uniform(0.8, 1.1) * min(1.0, r0 / 0.3), 4, rng, 0.0, 0.0, 0.1)
        tube(mesh, root, [r0 * 0.6 * (1 - i / 4.5) ** 1.5 + 0.02 for i in range(len(root))], 8, "root", trunk_id)

    # 큰 가지 굵기: 다빈치 규칙(줄기 꼭대기 단면 ≈ 큰 가지 단면 합 — 예전엔 합이 약 2.3 배라 갈래에서 굵기가 튀었다)
    r_limb = rt * 1.25 / math.sqrt(sp["limbs"] + 0.5)          # 콘셉트 참나무처럼 굵은 큰 가지(다빈치 비 약 1.2 까지)
    az0 = rng.uniform(0, 360)

    def branch(start, d0, aim, length, radius, level, parent=0):
        lv = min(level, 3)
        segs = max(3, math.ceil(length / SEG_LEN[lv]))
        up = (0.25, 0.45, 0.6)[min(level, 2)]
        pts = grow_path(start, d0, aim, length, segs, rng, up, sp["droop"] * (0.5 + level * 0.5), sp["gnarl"], MAX_TURN[lv])
        last = level >= 3 or length < 0.9
        kids = []
        if not last:
            for c in range(rng.choice((2, 3, 3, 4))):
                at = rng.uniform(0.35, 0.92)
                kids.append(dict(i=min(len(pts) - 2, int(at * segs)), spin=rng.uniform(0, 2 * math.pi), side=rng.uniform(0.6, 1.0),
                                 lift=rng.uniform(0.0, 0.4), lk=rng.uniform(0.5, 0.72), rk=rng.uniform(0.5, 0.68)))
        # 굵기: 끝으로 고르게 가늘어지고, 자식이 갈라진 뒤엔 그 단면만큼 덜어 낸다(다빈치 — 부모 단면 ≈ 자식 단면 합)
        base_r = [radius * (1 - 0.55 * j / segs) for j in range(len(pts))]
        r2 = [x * x for x in base_r]
        for kd in kids:
            kd["r"] = base_r[kd["i"]] * kd["rk"]
            for j in range(kd["i"] + 1, len(pts)):
                r2[j] -= 0.4 * kd["r"] ** 2
        radii = []
        for j in range(len(pts)):
            r = max(math.sqrt(max(r2[j], 0.0)), base_r[j] * 0.35, 0.006)
            radii.append(min(r, radii[-1]) if radii else r)
        end_d = (pts[-1] - pts[-2]).normalized()
        me = tube(mesh, pts + [pts[-1] + end_d * min(0.12, radii[-1] * 2.0)], radii + [0.002], (10, 8, 6, 5)[lv], "branch", parent, level)   # 끝을 닫는다(열린 관 끝)
        if last:
            tips.append((pts[-1], end_d, level))
            for j in range(1, len(pts) - 1, 2):          # 잔가지 끝에도 잎(가지 안쪽이 비지 않게)
                if rng.random() < 0.5:
                    tips.append((pts[j], (pts[j] - pts[j - 1]).normalized(), level + 1))
            return
        for kd in kids:
            i = kd["i"]
            pd = (pts[i + 1] - pts[i]).normalized()
            x, y = frame(pd)
            side = (x * math.cos(kd["spin"]) + y * math.sin(kd["spin"]))
            cd = (pd * 0.55 + side * kd["side"] + Vector((0, 0, kd["lift"]))).normalized()
            rc = min(kd["r"], radii[i] * 0.85)
            # 밑동은 부모 쪽으로 누워 나온다(부모와 cd 사이 50~60 %) — 굵은 자식일수록 부모를 더 따른다
            lean_in = 0.55 if rc < 0.06 else 0.4
            branch(pts[i] - pd * min(0.15, radii[i]), pd.lerp(cd, lean_in).normalized(), cd, length * kd["lk"], rc, level + 1, me)
        tips.append((pts[-1], end_d, level))

    for li in range(sp["limbs"]):
        az = math.radians(az0 + 360 * li / sp["limbs"] + rng.uniform(-25, 25))
        el = math.radians(90 - rng.uniform(*sp["limb_angle"]))
        d = Vector((math.cos(az) * math.cos(el), math.sin(az) * math.cos(el), math.sin(el)))
        L = H * rng.uniform(0.42, 0.58) * sp["spread"] * 0.75
        sink = min(rng.uniform(0.5, 1.1), (fork - trunk[0]).length * 0.6)       # 덤불은 줄기가 짧다 — 줄기 밑 밖에서 시작하지 않게
        # 줄기 속(꼭대기에서 0.5~1.1 m 아래)에서 줄기와 제 방향 가운데로 나와 차츰 바깥으로 — 줄기가 큰 가지들로 부드럽게 갈라진다.
        # (첫 판은 줄기 방향 그대로 나와 너무 오래 위로 자라 키가 최대 37 % 커지고 수관이 좁아졌다)
        branch(fork - tdir * sink + d.to_2d().to_3d().normalized() * rt * 0.25, tdir.lerp(d, 0.5).normalized(), d, L + sink, r_limb * rng.uniform(0.9, 1.1), 0, trunk_id)
    # 가운데 위로 짧은 꼭대기 가지(수관 위가 비지 않게) — 줄기를 그대로 이어 받는다
    branch(fork - tdir * 0.5, tdir, Vector((rng.uniform(-0.2, 0.2), rng.uniform(-0.2, 0.2), 1)), H * 0.3 + 0.5, r_limb * 0.75, 1, trunk_id)

    # 수관 덩이(콘셉트 참나무 — 큰 덩이 3~5 가 층을 이루고 사이는 빈다): 가지 끝을 k-평균으로 무리 지어 덩이 하나씩.
    pts = [p for p, _, _ in tips]
    K = min(sp["masses"], len(pts))
    cents = [pts[int(i * len(pts) / K)].copy() for i in range(K)]
    for _ in range(12):
        groups = [[] for _ in range(K)]
        for p in pts:
            groups[min(range(K), key=lambda k: (p - cents[k]).length)].append(p)
        cents = [sum(g, Vector()) / len(g) if g else cents[k] for k, g in enumerate(groups)]
    masses = []
    for k, g in enumerate(groups):
        if not g:
            continue
        c = cents[k] + Vector((0, 0, 0.5 + rng.uniform(-0.5, 0.9) * sp["height"] / 10))     # 층: 덩이 높이를 흔든다
        rx = max(1.0, max(abs(p.x - c.x) for p in g) * 0.8 + 0.5) * sp["mass_scale"]
        ry = max(1.0, max(abs(p.y - c.y) for p in g) * 0.8 + 0.5) * sp["mass_scale"]
        rz = max(0.8, min(rx, ry) * rng.uniform(*sp["mass_flat"]))        # 위가 둥글고 밑이 평평한 구름
        c.z = max(c.z, fork.z + rz * 0.85 + 0.3)                       # 덩이가 첫 갈래보다 낮게 처져 땅에 닿지 않게(Big3 · Mid1 첫 판)
        masses.append((c, Vector((rx, ry, rz)), len(g)))
    if sp.get("cap"):
        # 꼭대기 덩이(사과나무 — 메인 지적 「수관 윗면이 칼로 자른 듯 평평」): 덩이들 무게 가운데 위에 둥근 덩이 하나. 난수를 쓰지 않는다(다른 종 그대로)
        tot = sum(n for _, _, n in masses)
        cx = sum(c.x * n for c, _, n in masses) / tot
        cy = sum(c.y * n for c, _, n in masses) / tot
        rr = sum(max(r.x, r.y) * n for _, r, n in masses) / tot
        top = max(c.z + r.z for c, r, _ in masses)
        rc = Vector((rr * 0.8, rr * 0.8, rr * 0.62))
        masses.append((Vector((cx, cy, top - rc.z * 0.3)), rc, max(1, int(tot * 0.35))))
    # 잔가지 그물(검수 2판 — 「가지 없이 잎만」: 예전엔 덩이 겉 잎 카드의 약 70 % 가 가지에서 0.45 m 넘게 떠 있었다).
    # 덩이마다 겉 · 속 목표점을 뿌리고, 가까운 목표부터 가장 가까운 나무 점에서 잔가지를 뻗는다 — 잔가지가 다시 잔가지를 낳아 덩이 속을 채운다.
    wood = []                                                         # (자리, 반지름, 방향)
    def add_wood(ch_pts, ch_r):
        for i in range(len(ch_pts) - 1):
            seg = ch_pts[i + 1] - ch_pts[i]
            n = max(1, int(seg.length / 0.25))
            dirn = seg.normalized() if seg.length > 1e-6 else Vector((0, 0, 1))
            for k in range(n):
                t = k / n
                wood.append((ch_pts[i] + seg * t, ch_r[i] + (ch_r[i + 1] - ch_r[i]) * t, dirn))
    for ch in mesh.chains:
        if ch["kind"] == "branch":
            add_wood([Vector(q) for q in ch["pts"][:-1]], ch["radii"][:-1])
    n_attach = len(wood)
    targets = []
    for mi, (c, r, n) in enumerate(masses):
        for _ in range(max(6, int(sp["cards"] * 0.2 * (0.4 + 0.6 * n / total_tips_share(masses))))):
            while True:
                u = Vector((rng.gauss(0, 1), rng.gauss(0, 1), rng.gauss(0, 1))).normalized()
                if u.z > -0.35 or rng.random() < 0.35:
                    break
            dpt = rng.uniform(0.45, 0.95)
            targets.append((Vector((c.x + u.x * r.x * dpt, c.y + u.y * r.y * dpt, c.z + u.z * r.z * dpt)), mi))
    kd0 = KDTree(len(wood))
    for i, (q, _, _) in enumerate(wood):
        kd0.insert(q, i)
    kd0.balance()

    def gap_to(T, idxs):
        return min(((T - wood[i][0]).length - wood[i][1], i) for i in idxs)

    best = [gap_to(T, [i for _, i, _ in kd0.find_n(T, 8)]) for T, _ in targets]
    twig_tips = [[] for _ in masses]
    left = set(range(len(targets)))
    while left:
        j = min(left, key=lambda j: best[j][0])
        left.discard(j)
        g, wi = best[j]
        T, mi = targets[j]
        if g < 0.3:
            continue
        q, rq, dq = wood[wi]
        to = T - q
        reach = min(to.length, 2.6)
        end = q + to.normalized() * reach
        d0 = dq.lerp(to.normalized(), 0.6).normalized()
        n_seg = max(2, math.ceil(reach / 0.6))
        tp = bezier(q, q + d0 * reach * 0.5 + Vector((0, 0, 0.08 * reach)), end, n_seg)
        r_start = min(rq * 0.55, 0.012 + 0.012 * reach)
        tr = [r_start + (0.004 - r_start) * (k / n_seg) for k in range(n_seg + 1)]
        end_d = (tp[-1] - tp[-2]).normalized()
        tube(mesh, tp + [tp[-1] + end_d * 0.03], tr + [0.0015], 3, "twig", -1, 4)
        first = len(wood)
        add_wood(tp, tr)
        wood.append((tp[-1], 0.004, end_d))
        twig_tips[mi].append((tp[-1], end_d))
        for k in left:
            gk = gap_to(targets[k][0], range(first, len(wood)))
            if gk < best[k]:
                best[k] = gk
        if reach < to.length - 0.3:                                    # 멀어서 반만 뻗었으면 다시 줄 세운다
            best[j] = gap_to(T, range(first, len(wood)))
            left.add(j)
    kd = KDTree(len(wood))
    for i, (q, _, _) in enumerate(wood):
        kd.insert(q, i)
    kd.balance()

    def snap(q0, maxd=0.36):
        """잎 카드 가운데를 가장 가까운 가지 겉에서 maxd 안으로(덩이 모양은 거의 그대로 — 잔가지가 목표점까지 닿아 있다)"""
        co, i, dist = kd.find(q0)
        if dist - wood[i][1] > maxd:
            return co + (q0 - co).normalized() * (maxd + wood[i][1])
        return q0

    def snap_card(corners):
        """카드 가운데(네 모서리 평균 — 카드는 위로 길어 기준점보다 위에 있다)를 가지 겉 가까이로 옮긴다"""
        cen = sum(corners, Vector()) / 4
        mv = snap(cen) - cen
        return [q + mv for q in corners] if mv.length > 1e-6 else corners

    zlo = min(c.z - r.z for c, r, _ in masses)
    zhi = max(c.z + r.z for c, r, _ in masses)
    total = sum(n for _, _, n in masses)
    cells = [(0.0, 0.5), (0.5, 0.5), (0.0, 0.0), (0.5, 0.0)]     # 2 × 2 칸의 왼쪽 아래(UV)
    for c, r, n in masses:
        hue = rng.uniform(0.2, 0.8)                                     # 덩이마다 색 조금 다르게(G)
        # 속 그늘 껍질(깊이 0.35~0.6): 어두운 카드로 덩이 속을 메운다 — 겉 카드 사이로 하늘 대신 깊은 그늘이 보인다(콘셉트의 덩이 깊이감)
        for _ in range(int(sp["cards"] * 0.25 * (0.4 + 0.6 * n / total))):
            u = Vector((rng.gauss(0, 1), rng.gauss(0, 1), rng.gauss(0, 1))).normalized()
            q0 = Vector((c.x + u.x * r.x * rng.uniform(0.35, 0.6), c.y + u.y * r.y * rng.uniform(0.35, 0.6), c.z + u.z * r.z * rng.uniform(0.35, 0.6)))
            fwd = u
            right = Vector((0, 0, 1)).cross(fwd)
            right = right.normalized() if right.length > 1e-3 else Vector((1, 0, 0))
            upv = fwd.cross(right).normalized()
            hw = rng.uniform(0.6, 0.95)
            corners = [q0 - right * hw - upv * hw, q0 + right * hw - upv * hw, q0 + right * hw + upv * hw, q0 - right * hw + upv * hw]
            corners = snap_card(corners)
            u0, v0 = rng.choice(cells)
            mesh.card(corners, [(u0, v0), (u0 + 0.5, v0), (u0 + 0.5, v0 + 0.5), (u0, v0 + 0.5)], [u] * 4, [(0.12, hue, 0.0, 1.0)] * 4, 1, "inner")
        for _ in range(int(sp["cards"] * (0.4 + 0.6 * n / total) * len(masses) / max(len(masses), 1))):
            # 덩이 겉 껍질(깊이 0.6~1) — 위쪽 · 바깥에 더 많이, 밑면은 적게
            while True:
                u = Vector((rng.gauss(0, 1), rng.gauss(0, 1), rng.gauss(0, 1))).normalized()
                if u.z > -0.35 or rng.random() < 0.35:
                    break
            depth = rng.uniform(0.6, 1.0) ** 0.5 * (1.0 + 0.28 * noise.noise(u * 1.8 + c * 0.37))   # 울퉁불퉁한 덩이(매끈한 공이 아니게)
            q0 = Vector((c.x + u.x * r.x * depth, c.y + u.y * r.y * depth, c.z + u.z * r.z * depth))
            s_ = rng.uniform(0.9, 1.5) * (0.75 if sp["height"] < 4 else 1.0) * sp.get("leaf", 1.0)
            fwd = (u + Vector((rng.gauss(0, 0.35), rng.gauss(0, 0.35), rng.gauss(0, 0.3)))).normalized()
            upv = (Vector((0, 0, 1)) + Vector((rng.gauss(0, 0.5), rng.gauss(0, 0.5), 0))).normalized()
            right = upv.cross(fwd)
            if right.length < 1e-3:
                right = Vector((1, 0, 0))
            right.normalize()
            upv = fwd.cross(right).normalized()
            M = Matrix.Rotation(rng.uniform(-0.6, 0.6), 3, fwd)
            right, upv = M @ right, M @ upv
            hw = s_ * 0.5
            corners = [q0 - right * hw - upv * hw * 0.6, q0 + right * hw - upv * hw * 0.6, q0 + right * hw + upv * hw * 1.4, q0 - right * hw + upv * hw * 1.4]
            corners = snap_card(corners)
            u0, v0 = rng.choice(cells)
            uvs = [(u0, v0), (u0 + 0.5, v0), (u0 + 0.5, v0 + 0.5), (u0, v0 + 0.5)]
            nrms, cols = [], []
            for q in corners:
                e = Vector(((q.x - c.x) / r.x, (q.y - c.y) / r.y, (q.z - c.z) / r.z))
                nrms.append((e.normalized() * 0.85 + fwd * 0.15).normalized())      # 덩이마다 굽힌 법선 — 덩이 하나가 한 덩어리로 빛을 받는다
                d_out = min(1.0, e.length)
                top = max(0.0, min(1.0, e.z * 0.5 + 0.5))                         # 덩이 안 높이(0 밑 ~ 1 위)
                h_all = (q.z - zlo) / max(zhi - zlo, 0.1)                           # 나무 전체 높이
                ao = 0.12 + 0.88 * (d_out ** 1.8) * (0.3 + 0.7 * top ** 1.3)       # R: 속 · 밑 그늘(덩이 아래쪽을 확실히 어둡게 — 메인 지적)
                sun = max(0.0, min(1.0, top * 0.7 + h_all * 0.5 - 0.2)) * d_out    # B: 해 받는 위쪽(황금 연두)
                cols.append((ao, hue, sun, 1.0))
            mesh.card(corners, uvs, nrms, cols, 1, "shell")
    # 덩이 밖으로 뻗은 가지 끝에도 작은 잎 무리(맨 가지가 막대처럼 삐져나오지 않게)
    for p, d, level in tips:
        dist = min(((p.x - c.x) / r.x) ** 2 + ((p.y - c.y) / r.y) ** 2 + ((p.z - c.z) / r.z) ** 2 for c, r, _ in masses)
        if dist < 1.2 or dist > sp.get("tip_out", 99.0) or p.z < fork.z + 0.5:     # tip_out: 덩이에서 멀리 뜬 잎 무리 막기(사과나무 — 갓이 둥글게)                               # 첫 갈래 아래로 처진 가지 끝엔 잎을 달지 않는다(땅에 닿는 잎 무리)
            continue
        for _ in range(rng.randint(3, 6)):
            q0 = p + Vector((rng.gauss(0, 0.35), rng.gauss(0, 0.35), rng.gauss(0.15, 0.25)))
            out = (q0 - Vector((0, 0, zlo + (zhi - zlo) * 0.4)))
            out.z *= 0.6
            fwd = (out.normalized() + Vector((rng.gauss(0, 0.3), rng.gauss(0, 0.3), rng.gauss(0.2, 0.2)))).normalized()   # 바깥을 본다(옆으로 선 납작한 판이 안 보이게)
            right = Vector((0, 0, 1)).cross(fwd)
            right = right.normalized() if right.length > 1e-3 else Vector((1, 0, 0))
            upv = fwd.cross(right).normalized()
            hw = rng.uniform(0.35, 0.55)
            corners = [q0 - right * hw - upv * hw * 0.6, q0 + right * hw - upv * hw * 0.6, q0 + right * hw + upv * hw * 1.4, q0 - right * hw + upv * hw * 1.4]
            corners = snap_card(corners)
            u0, v0 = rng.choice(cells)
            mesh.card(corners, [(u0, v0), (u0 + 0.5, v0), (u0 + 0.5, v0 + 0.5), (u0, v0 + 0.5)], [fwd] * 4, [(0.7, 0.5, 0.35, 1.0)] * 4, 1, "tip")
    mesh.fruit = build_fruit(sp, masses, rng, twig_tips) if sp.get("fruit") else None
    mesh.info = dict(fork_z=round(fork.z, 3), trunk_r=round(r0, 3), height=round(zhi, 3), crown_r=round(max(max(r.x, r.y) + math.hypot(c.x, c.y) for c, r, _ in masses), 3))   # 충돌 캡슐 · 배치용
    return mesh, len(tips)


def total_tips_share(masses):
    return max(sum(n for _, _, n in masses), 1)


def build_fruit(sp, masses, rng, twig_tips=None):
    """사과 — 덩이 겉(깊이 0.85~1)에 조금 눌린 공. 옆 · 아래쪽에 많이(잎 밑에 매달린다), 큰 덩이에 많이.
    크기는 조금 과장(반지름 11~14 cm — 30~60 m 에서도 붉은 점으로 읽히게, 아트 방향 「형태는 조금 과장」).
    정점 색 R = 붉은 정도(몇은 노란 연두 — 덜 익음), G = 해 받는 위쪽 밝음"""
    m = Mesh()
    total = sum(n for _, _, n in masses)
    for c, r, n in masses:
        for _ in range(max(2, round(sp["fruit"] * n / total))):
            while True:
                u = Vector((rng.gauss(0, 1), rng.gauss(0, 1), rng.gauss(0, 1))).normalized()
                if -0.75 < u.z < 0.55:
                    break
            d = rng.uniform(0.85, 1.0)                                          # 1.06 은 갓 가장자리에서 잎 없이 뜬 사과가 보였다
            q = Vector((c.x + u.x * r.x * d, c.y + u.y * r.y * d, c.z + u.z * r.z * d))
            rad = rng.uniform(*sp["fruit_r"])
            mi = [m[0] for m in masses].index(c)
            if twig_tips and twig_tips[mi]:                                     # 검수 2판: 잔가지 끝에 매단다(가지 없이 뜬 사과가 없게)
                tip, _ = min(twig_tips[mi], key=lambda t: (t[0] - q).length)
                q = tip + Vector((rng.gauss(0, 0.06), rng.gauss(0, 0.06), -rad - 0.04))
            red = rng.uniform(0.75, 1.0) if rng.random() < 0.82 else rng.uniform(0.15, 0.4)
            seg, rings = 10, 7
            base = len(m.v)
            for i in range(rings + 1):
                th = math.pi * i / rings
                for k in range(seg):
                    ph = 2 * math.pi * k / seg
                    nrm = Vector((math.sin(th) * math.cos(ph), math.sin(th) * math.sin(ph), math.cos(th)))
                    dip = 1.0 - 0.18 * (max(0.0, nrm.z) ** 6) - 0.1 * (max(0.0, -nrm.z) ** 6)   # 꼭지 · 밑 오목
                    m.v.append(q + Vector((nrm.x * rad, nrm.y * rad, nrm.z * rad * 0.9)) * dip)
                    m.nrm.append(nrm)
            for i in range(rings):
                for k in range(seg):
                    a = base + i * seg + k
                    b = base + i * seg + (k + 1) % seg
                    m.f.append((a, a + seg, b + seg, b))                     # 바깥에서 반시계 — 바깥 법선
                    m.uv.append([(0, 0)] * 4)
                    m.col.append([(red, min(1.0, max(0.0, 0.3 + 0.5 * m.nrm[a].z + 0.25 * u.z)), 0, 1)] * 4)
                    m.mat.append(0)
    return m


def to_object(name, m, mat_names=("Bark", "LeafCard")):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in m.v], [], m.f)
    me.update()
    for nm in mat_names:
        mat = bpy.data.materials.get(nm) or bpy.data.materials.new(nm)
        me.materials.append(mat)
    uv = me.uv_layers.new(name="UVMap")
    col = me.color_attributes.new(name="Col", type="FLOAT_COLOR", domain="CORNER")
    for pi, poly in enumerate(me.polygons):
        poly.material_index = m.mat[pi]
        poly.use_smooth = True
        for k, li in enumerate(poly.loop_indices):
            uv.data[li].uv = m.uv[pi][k]
            col.data[li].color = m.col[pi][k]
    me.normals_split_custom_set_from_vertices([tuple(n) for n in m.nrm])
    obj = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def export(obj, path):
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", use_selection=True, export_apply=True, export_yup=True,
                              export_texcoords=True, export_normals=True, export_materials="EXPORT")


if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    names = argv or list(SPECIES)
    os.makedirs(OUT, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    import json
    for nm in names:
        mesh, n_tips = build(nm, SPECIES[nm])
        stem = f"SM_Grim{nm}" if nm.startswith("Apple") else f"SM_GrimOak_{nm}"     # 사과나무: SM_GrimApple1 (+ _Fruit)
        obj = to_object(stem, mesh)
        cards = sum(1 for x in mesh.mat if x == 1)
        print(f"[oak] {nm}: 꼭짓점 {len(mesh.v)}, 면 {len(mesh.f)}, 잎 카드 {cards}, 끝 {n_tips}")
        export(obj, os.path.join(OUT, f"{stem}.glb"))
        json.dump(mesh.info, open(os.path.join(OUT, f"{stem}.json"), "w"), indent=1)
        os.makedirs(os.path.join(OUT, "check"), exist_ok=True)                 # 검수용 뼈대(커밋 안 함 — art/tools/oak_check.py)
        json.dump(dict(chains=mesh.chains, leaves=[(tuple(round(c, 3) for c in p), k) for p, k in mesh.leaves], faces=len(mesh.f), verts=len(mesh.v)),
                  open(os.path.join(OUT, "check", f"{stem}_skel.json"), "w"))
        bpy.data.objects.remove(obj)
        if mesh.fruit:                                                       # 같은 원점 · 크기의 열매 메시(D33 덧붙은 메시)
            fobj = to_object(f"{stem}_Fruit", mesh.fruit, ("Apple",))
            print(f"[oak] {nm}: 사과 {len(mesh.fruit.f) // 70}, 면 {len(mesh.fruit.f)}")
            export(fobj, os.path.join(OUT, f"{stem}_Fruit.glb"))
            bpy.data.objects.remove(fobj)
