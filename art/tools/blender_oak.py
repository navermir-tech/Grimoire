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

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.abspath(os.path.join(HERE, "..", "trees"))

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
class Mesh:
    def __init__(self):
        self.v, self.f, self.uv, self.col, self.mat, self.nrm = [], [], [], [], [], []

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

    def card(self, corners, uvs, normal_list, cols, mat):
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


def tube(mesh, pts, radii, sides=10):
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


def build(name, sp):
    rng = random.Random(sp["seed"])
    mesh = Mesh()
    H = sp["height"]
    tips = []          # (끝 점, 끝 방향, 굵기 단계)

    # 줄기(밑동이 벌어진다 — 뿌리 판)
    lean = Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), 0)).normalized() * sp["lean"]
    trunk = bend_path(Vector((0, 0, -0.3)), Vector((0, 0, 1)) + lean, H * sp["split"] + 0.3, 7, rng, 0.0, 0.0, sp["gnarl"] * 0.4)
    r0 = sp["trunk_r"]
    tube(mesh, trunk, [r0 * (1.0 + 1.1 * max(0, 1 - i / 2.0) ** 2) * (1 - 0.3 * i / 7) for i in range(len(trunk))], 14)
    for k in range(sp["roots"]):                         # 뿌리 판 — 밑동에서 벌어져 곧 땅으로 파고든다(막대처럼 뻗지 않게)
        a = 2 * math.pi * k / max(sp["roots"], 1) + rng.uniform(-0.3, 0.3)
        d = Vector((math.cos(a), math.sin(a), -0.75))
        root = bend_path(Vector((math.cos(a) * r0 * 0.5, math.sin(a) * r0 * 0.5, 0.7)), d, rng.uniform(0.9, 1.3) * min(1.0, r0 / 0.3), 4, rng, 0.0, 0.0, 0.15)   # 가는 줄기(사과나무)는 뿌리도 짧게 — 말뚝처럼 삐져나왔다
        tube(mesh, root, [r0 * 0.8 * (1 - i / 4.5) ** 1.5 + 0.03 for i in range(len(root))], 8)

    fork = trunk[-1]
    r_limb = r0 * 0.85 / math.sqrt(sp["limbs"]) * 1.25
    az0 = rng.uniform(0, 360)

    def branch(start, d, length, radius, level):
        segs = max(3, int(length / 0.7))
        up = (0.25, 0.45, 0.6)[min(level, 2)]
        pts = bend_path(start, d, length, segs, rng, up, sp["droop"] * (0.5 + level * 0.5), sp["gnarl"])
        radii = [radius * (1 - 0.65 * i / segs) for i in range(len(pts))]
        tube(mesh, pts, radii, (10, 8, 6, 5)[min(level, 3)])
        if level >= 3 or length < 0.9:
            tips.append((pts[-1], (pts[-1] - pts[-2]).normalized(), level))
            for j in range(1, len(pts) - 1, 2):          # 잔가지 끝에도 잎(가지 안쪽이 비지 않게)
                if rng.random() < 0.5:
                    tips.append((pts[j], (pts[j] - pts[j - 1]).normalized(), level + 1))
            return
        n_child = rng.choice((2, 3, 3, 4))
        for c in range(n_child):
            at = rng.uniform(0.35, 0.92)
            i = min(len(pts) - 2, int(at * segs))
            base = pts[i]
            pd = (pts[i + 1] - pts[i]).normalized()
            x, y = frame(pd)
            spin = rng.uniform(0, 2 * math.pi)
            side = (x * math.cos(spin) + y * math.sin(spin))
            cd = (pd * 0.55 + side * rng.uniform(0.6, 1.0) + Vector((0, 0, rng.uniform(0.0, 0.4)))).normalized()
            branch(base, cd, length * rng.uniform(0.5, 0.72), radii[i] * rng.uniform(0.5, 0.68), level + 1)
        tips.append((pts[-1], (pts[-1] - pts[-2]).normalized(), level))

    for li in range(sp["limbs"]):
        az = math.radians(az0 + 360 * li / sp["limbs"] + rng.uniform(-25, 25))
        el = math.radians(90 - rng.uniform(*sp["limb_angle"]))
        d = Vector((math.cos(az) * math.cos(el), math.sin(az) * math.cos(el), math.sin(el)))
        L = H * rng.uniform(0.42, 0.58) * sp["spread"] * 0.75
        branch(fork + Vector((0, 0, rng.uniform(-0.6, 0.3))) - d * 0.3, d, L, r_limb * rng.uniform(0.85, 1.15), 0)     # 줄기 속에서 시작(이음매 가림)
    # 가운데 위로 짧은 꼭대기 가지(수관 위가 비지 않게)
    branch(fork, Vector((rng.uniform(-0.2, 0.2), rng.uniform(-0.2, 0.2), 1)), H * 0.3, r_limb * 0.7, 1)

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
            u0, v0 = rng.choice(cells)
            mesh.card(corners, [(u0, v0), (u0 + 0.5, v0), (u0 + 0.5, v0 + 0.5), (u0, v0 + 0.5)], [u] * 4, [(0.12, hue, 0.0, 1.0)] * 4, 1)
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
            mesh.card(corners, uvs, nrms, cols, 1)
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
            u0, v0 = rng.choice(cells)
            mesh.card(corners, [(u0, v0), (u0 + 0.5, v0), (u0 + 0.5, v0 + 0.5), (u0, v0 + 0.5)], [fwd] * 4, [(0.7, 0.5, 0.35, 1.0)] * 4, 1)
    mesh.fruit = build_fruit(sp, masses, rng) if sp.get("fruit") else None
    mesh.info = dict(fork_z=round(fork.z, 3), trunk_r=round(r0, 3), height=round(zhi, 3), crown_r=round(max(max(r.x, r.y) + math.hypot(c.x, c.y) for c, r, _ in masses), 3))   # 충돌 캡슐 · 배치용
    return mesh, len(tips)


def build_fruit(sp, masses, rng):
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
        bpy.data.objects.remove(obj)
        if mesh.fruit:                                                       # 같은 원점 · 크기의 열매 메시(D33 덧붙은 메시)
            fobj = to_object(f"{stem}_Fruit", mesh.fruit, ("Apple",))
            print(f"[oak] {nm}: 사과 {len(mesh.fruit.f) // 70}, 면 {len(mesh.fruit.f)}")
            export(fobj, os.path.join(OUT, f"{stem}_Fruit.glb"))
            bpy.data.objects.remove(fobj)
