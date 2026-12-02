"""마법탑 리디자인 1 단계 — 회색 뼈대(구조만) 키트. 평면 자료는 Scripts/Tutorial/tower3_plan.py 하나(docs/art/tower-redesign.md 「구현」).

    "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" -b --factory-startup -P art/tools/blender_tower_kit.py -- art/env/tower3-kit tower3

- 구조만: 밑동 비탈 · 정문 계단 · 기단 벽(창 · 문 구멍) · 지하 1층 · 대홀(기둥 고리 아치 · 대홀 계단 · 중이층 회랑 · 창가 발코니) ·
  14 m 천장(우물 구멍) · 테라스 · 몸 층(바깥벽 · 창 · 방 벽 · 칸막이 · 회랑 고리 난간 · 우물 안 나선 계단 · 계단참) · 까치발 띠 · 회랑 · 등실 뼈대 ·
  지붕 · 혼천의(단순) · 망루 · 떠 있는 고리 셋 · 마법진(평판) · 빛기둥 · 원판. 돌 쌓기 · 꾸밈은 2 단계(Q325 · Q327 시험 조각 뒤).
- 벽은 속이 꽉 찬 이어진 셸(Q325 잠정) — 낱돌 없음. 곡면은 방위 2° 조각, 창 · 문 · 아치 둘레는 0.5° 조각.
- 충돌은 같은 조각으로 따로 만든 SM_Tower3_Collision_* (언리얼에서 숨기고 복잡 충돌을 단순으로 — BUG-013). 계단 충돌은 비탈.
- UV 는 kit_common.Kit.add(면마다 다시 잰 법선 · 휜 면은 세모로) — art/tools/tower_uv_check.py 로 잰다.

좌표: 평면 자료는 +X = 북 · +Y = 동(언리얼 월드). 블렌더 +Y 는 언리얼 −Y 로 가므로(glTF) 점(r, 방위) = (r cos b, −r sin b).
"""
import math
import os
import sys

import bmesh
from mathutils import Matrix, Vector

from kit_common import Kit, T, cylinder, lathe, ring_band, set_stone_detail, sphere, torus

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "Scripts", "Tutorial"))
import tower3_plan as P  # noqa: E402

COARSE = 2.0          # 곡면 조각(도)
FINE = 0.5            # 구멍 · 아치 둘레 조각(도)
RAIL_H, RAIL_T = 1.05, 0.16
INF = 1e9


# ─────────────── 기하 도우미 ───────────────

def pol(r, b, z=0.0):
    a = math.radians(b)
    return Vector((r * math.cos(a), -r * math.sin(a), z))


def angdiff(a, b):
    return (a - b + 180.0) % 360.0 - 180.0


def arc_block(angles, za, zb, ri_a, ro_a, ri_b=None, ro_b=None):
    """방위 목록(늘어나는 순)을 따라 도는 고리 조각. 밑(za)은 반지름 ri_a ~ ro_a, 위(zb)는 ri_b ~ ro_b(등대 곡선 · 비탈).
    ri = 0 이면 가운데까지 찬 부채꼴. 마지막 방위 = 첫 방위 + 360 이면 닫힌 고리(끝 막이 없음)"""
    ri_b = ri_a if ri_b is None else ri_b
    ro_b = ro_a if ro_b is None else ro_b
    closed = abs(angles[-1] - angles[0] - 360.0) < 1e-6
    angs = angles[:-1] if closed else angles
    n = len(angs)
    bm = bmesh.new()
    solid = ri_a < 1e-4 and ri_b < 1e-4
    OB = [bm.verts.new(pol(ro_a, a, za)) for a in angs]
    OT = [bm.verts.new(pol(ro_b, a, zb)) for a in angs]
    if solid:
        cb, ct = bm.verts.new((0, 0, za)), bm.verts.new((0, 0, zb))
    else:
        IB = [bm.verts.new(pol(ri_a, a, za)) for a in angs]
        IT = [bm.verts.new(pol(ri_b, a, zb)) for a in angs]
    segs = n if closed else n - 1
    for i in range(segs):
        j = (i + 1) % n
        bm.faces.new((OB[i], OB[j], OT[j], OT[i]))
        if solid:
            bm.faces.new((cb, OB[j], OB[i]))
            bm.faces.new((ct, OT[i], OT[j]))
        else:
            bm.faces.new((IB[j], IB[i], IT[i], IT[j]))
            bm.faces.new((IB[i], IB[j], OB[j], OB[i]))
            bm.faces.new((IT[i], OT[i], OT[j], IT[j]))
    if not closed:
        if solid:
            bm.faces.new((cb, OB[0], OT[0], ct))
            bm.faces.new((cb, ct, OT[-1], OB[-1]))
        else:
            bm.faces.new((IB[0], OB[0], OT[0], IT[0]))
            bm.faces.new((IB[-1], IT[-1], OT[-1], OB[-1]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def grid(a0, a1, step=COARSE, extra=()):
    """a0 ~ a1 을 step 이하로 나눈 방위 + 꼭 넣을 방위(구멍 가장자리 등)"""
    n = max(1, int(math.ceil((a1 - a0) / step - 1e-9)))
    pts = {round(a0 + (a1 - a0) * k / n, 6) for k in range(n + 1)}
    for e in extra:
        for e2 in (e, e - 360.0, e + 360.0):
            if a0 < e2 < a1:
                pts.add(round(e2, 6))
    return sorted(pts)


def opening_top(o, c, r):
    """방위 c 에서 구멍 o 의 위 높이(아치면 반원) — x = 바깥면 호 길이"""
    x = math.radians(angdiff(c, o["b"])) * r
    if o.get("spring") is None:
        return o["top"]
    hw = o["w"] / 2
    return o["spring"] + math.sqrt(max(0.0, hw * hw - x * x))


def half_deg(o, r):
    return math.degrees(o["w"] / 2 / r)


def wall_ring(kit, r_in, r_out, z0, z1, openings=(), mat="Stone", a0=0.0, a1=360.0, max_dz=None):
    """곡면 벽(이어진 셸) — 구멍(o = dict(b 방위, w 폭 m, z0, top | spring))은 빼고, 같은 높이 구간이 이어지는 방위는 한 조각으로.
    r_in · r_out 은 수나 z 의 함수(등대 곡선). max_dz = 높이로 나눌 간격(곡선 벽)"""
    rin = r_in if callable(r_in) else (lambda z, v=r_in: v)
    rout = r_out if callable(r_out) else (lambda z, v=r_out: v)
    rref = rout((z0 + z1) / 2)
    extra, fine = [], []
    for o in openings:
        h = half_deg(o, rref)
        extra += [o["b"] - h, o["b"] + h]
        fine.append((o["b"] - h - 0.3, o["b"] + h + 0.3))
    base = grid(a0, a1, COARSE, extra)
    pts = set(base)
    for f0, f1 in fine:
        for fa, fb in ((f0, f1), (f0 - 360, f1 - 360), (f0 + 360, f1 + 360)):
            lo, hi = max(fa, a0), min(fb, a1)
            if lo < hi:
                pts.update(grid(lo, hi, FINE))
    pts = sorted(pts)
    runs = []        # (방위 목록, 구간 목록)
    for s, e in zip(pts[:-1], pts[1:]):
        c = (s + e) / 2
        cut = []
        inside = False
        for o in openings:
            if abs(angdiff(c, o["b"])) < half_deg(o, rref):
                cut.append((o["z0"], opening_top(o, c, rref)))
                inside = inside or o.get("spring") is not None
        iv = [(z0, z1)]
        for c0, c1 in cut:
            nxt = []
            for a, b in iv:
                if c1 <= a or c0 >= b:
                    nxt.append((a, b))
                    continue
                if c0 > a:
                    nxt.append((a, c0))
                if c1 < b:
                    nxt.append((c1, b))
            iv = nxt
        key = tuple((round(a, 4), round(b, 4)) for a, b in iv if b - a > 0.01)
        if runs and runs[-1][1] == key and not inside and not runs[-1][2]:
            runs[-1][0].append(e)
        else:
            runs.append(([s, e], key, inside))
    for angles, key, _ in runs:
        for za, zb in key:
            steps = 1 if max_dz is None else max(1, int(math.ceil((zb - za) / max_dz)))
            for k in range(steps):
                ya, yb = za + (zb - za) * k / steps, za + (zb - za) * (k + 1) / steps
                kit.add(arc_block(angles, ya, yb, rin(ya), rout(ya), rin(yb), rout(yb)), mat=mat)


def slab_ring(kit, r0, r1, z_top, t, holes=(), mat="Flagstone", a0=0.0, a1=360.0):
    """층 바닥 고리(윗면 z_top, 두께 t). holes = [(ra, rb, 방위 0, 방위 1)] 뚫린 곳"""
    extra = []
    for ra, rb, h0, h1 in holes:
        extra += [h0, h1]
    pts = grid(a0, a1, COARSE, extra)
    runs = []
    for s, e in zip(pts[:-1], pts[1:]):
        c = (s + e) / 2
        iv = [(r0, r1)]
        for ra, rb, h0, h1 in holes:
            if not (angdiff(c, h0) > 0 and angdiff(h1, c) > 0 and (h1 - h0) % 360 > 1e-6 or (h1 - h0) >= 360):
                continue
            nxt = []
            for a, b in iv:
                if rb <= a or ra >= b:
                    nxt.append((a, b))
                    continue
                if ra > a:
                    nxt.append((a, ra))
                if rb < b:
                    nxt.append((rb, b))
            iv = nxt
        key = tuple((round(a, 4), round(b, 4)) for a, b in iv if b - a > 0.01)
        if runs and runs[-1][1] == key:
            runs[-1][0].append(e)
        else:
            runs.append(([s, e], key))
    for angles, key in runs:
        for ra, rb in key:
            kit.add(arc_block(angles, z_top - t, z_top, ra, rb), mat=mat)


def rail_arc(kit, r, a0, a1, z, h=RAIL_H, t=RAIL_T, mat="StoneIn", gaps=()):
    """곡선 난간(낮은 벽) — gaps = [(방위 0, 방위 1)] 비운 곳"""
    pts = grid(a0, a1, COARSE, [g for gp in gaps for g in gp])
    run = []
    for s, e in zip(pts[:-1], pts[1:]):
        c = (s + e) / 2
        if any(angdiff(c, g0) > 0 and angdiff(g1, c) > 0 for g0, g1 in gaps):
            if len(run) > 1:
                kit.add(arc_block(run, z, z + h, r - t / 2, r + t / 2), mat=mat)
            run = []
            continue
        if not run:
            run = [s]
        run.append(e)
    if len(run) > 1:
        kit.add(arc_block(run, z, z + h, r - t / 2, r + t / 2), mat=mat)


def radial_wall(kit, r0, r1, b, z0, z1, t=0.4, mat="StoneIn"):
    """방위 b 의 곧은 칸막이(r0 ~ r1)"""
    u = pol(1, b)
    v = Vector((-u.y, u.x, 0.0))
    pts = [pol(r0, b) - v * t / 2, pol(r1, b) - v * t / 2, pol(r1, b) + v * t / 2, pol(r0, b) + v * t / 2]
    bm = bmesh.new()
    lo = [bm.verts.new((p.x, p.y, z0)) for p in pts]
    hi = [bm.verts.new((p.x, p.y, z1)) for p in pts]
    bm.faces.new(lo)
    bm.faces.new(hi)
    for i in range(4):
        j = (i + 1) % 4
        bm.faces.new((lo[i], lo[j], hi[j], hi[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    kit.add(bm, mat=mat)


def helix_block(kit, r0, r1, a0, a1, zb0, zb1, h, mat="StoneIn", step=COARSE):
    """방위 a0 → a1 로 가며 밑이 zb0 → zb1 로 오르는 기운 띠(두께 h) — 계단 비탈 충돌 · 계단 난간"""
    n = max(1, int(math.ceil(abs(a1 - a0) / step)))
    for k in range(n):
        ta, tb = k / n, (k + 1) / n
        aa, ab = a0 + (a1 - a0) * ta, a0 + (a1 - a0) * tb
        za, zb = zb0 + (zb1 - zb0) * ta, zb0 + (zb1 - zb0) * tb
        b = [pol(r0, aa, za), pol(r1, aa, za), pol(r1, ab, zb), pol(r0, ab, zb)]
        t = [p + Vector((0, 0, h)) for p in b]
        bm = bmesh.new()
        vb = [bm.verts.new(p) for p in b]
        vt = [bm.verts.new(p) for p in t]
        bm.faces.new(vb)
        bm.faces.new(list(reversed(vt)))
        for i in range(4):
            j = (i + 1) % 4
            bm.faces.new((vb[j], vb[i], vt[i], vt[j]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        kit.add(bm, mat=mat)


def flight(vis, col, r0, r1, a_bot, a_top, z_bot, z_top, rails=("in", "out"), mat="StoneIn"):
    """나선 계단 한 줄: 보이는 디딤(단마다 고리 조각, 밑은 톱니) + 충돌 비탈 + 난간(안 · 밖)"""
    n = max(1, int(round(abs(z_top - z_bot) / P.STEP_RISE)))
    rise = (z_top - z_bot) / n
    for k in range(n):
        aa = a_bot + (a_top - a_bot) * k / n
        ab = a_bot + (a_top - a_bot) * (k + 1) / n
        lo, hi = min(aa, ab), max(aa, ab)
        top = z_bot + rise * (k + 1)
        vis.add(arc_block(grid(lo, hi, COARSE), top - rise - 0.35, top, r0, r1), mat=mat)
    helix_block(col, r0, r1, a_bot, a_top, z_bot + rise / 2 - 0.3, z_top - 0.3, 0.3)
    for side in rails:
        rr = r0 + RAIL_T / 2 if side == "in" else r1 - RAIL_T / 2
        for k in (vis, col):
            helix_block(k, rr - RAIL_T / 2, rr + RAIL_T / 2, a_bot, a_top, z_bot + rise, z_top, RAIL_H, mat=mat)


class Pair:
    """보이는 키트 + 충돌 키트에 같은 조각을 넣는다(조각을 두 번 만든다)"""

    def __init__(self, name):
        self.vis = Kit(f"SM_Tower3_{name}")
        self.col = Kit(f"SM_Tower3_Collision_{name}")

    def both(self, fn):
        fn(self.vis)
        fn(self.col)

    def build(self):
        v = self.vis.build_split() if self.vis.thin_faces else (self.vis.build(), None)
        return [o for o in (*v, self.col.build()) if o is not None]


def rect(b, w, z0, top):
    return dict(b=b, w=w, z0=z0, top=top)


def arch(b, w, z0, spring):
    return dict(b=b, w=w, z0=z0, spring=spring)


# ─────────────── 기단 · 밑동 · 지하 1층 ───────────────

def build_base():
    p = Pair("Base")
    g = P.GROUND_Z
    # 밑동 비탈(땅 −3 → 대홀 바닥 0, 반지름 21 → 19)
    prof = [(P.BASE_R - 0.1, g - 0.5), (P.TALUS_R0, g - 0.5), (P.TALUS_R0, g), (P.TALUS_R1, 0.0), (P.BASE_R - 0.1, 0.0)]
    p.vis.add(lathe(prof + [prof[0]], 180), mat="Stone")
    p.col.add(lathe(prof + [prof[0]], 90), mat="Stone")
    # 기단 벽(지하 1층 바닥 밑 −6.4 ~ 테라스 14) — 정문 · 큰 아치 창 셋 · 정문 옆 창 둘
    d = P.DOOR
    ops = [arch(d["bearing"], d["width"], d.get("sill", 0.0), d["top"] - d["width"] / 2)]
    ops += [arch(b, P.GRAND_WIN["width"], P.GRAND_WIN["z0"], P.GRAND_WIN["spring"]) for b in P.GRAND_WINDOWS]
    ops += [arch(b, P.SIDE_WIN["width"], P.SIDE_WIN["z0"], P.SIDE_WIN["spring"]) for b in P.SIDE_WINDOWS]
    p.both(lambda k: wall_ring(k, P.HALL_R, P.BASE_R, P.B1_Z - P.SLAB_T, P.BASE_TOP - P.SLAB_T, ops, mat="Stone"))
    # 흉벽(테라스 가장자리) — 보이는 것은 난간(받침 · 동자 · 갓돌, main 12-02 「테라스 난간」), 충돌은 막힌 벽 그대로
    wall_ring(p.col, P.BASE_R - P.PARAPET_T, P.BASE_R, P.BASE_TOP, P.BASE_TOP + P.PARAPET_H, (), mat="Stone")
    _balustrade(p.vis, P.BASE_R - P.PARAPET_T, P.BASE_R, P.BASE_TOP, P.PARAPET_H)
    # 큰 아치 창 바깥 테(밖에서도 크게 읽히게 — 테돌 두께 · 창턱) + 색유리(벽 바깥쪽 가까이)
    _window_frames(p)
    # 정문 문턱 · 앞 계단(다 안: 땅 −3 → 문턱 +1.5, 18 단, 북쪽 바깥으로)
    st = P.FRONT_STEPS
    sill = d.get("sill", 0.0)
    n = int(round((sill - g) / st["rise"]))
    for k in range(n):
        top = g + st["rise"] * (k + 1)
        x_out = P.BASE_R + st["run"] * (n - k)
        x_in = P.BASE_R - 0.2
        for kit in (p.vis,):
            kit.add(_box_x(x_in, x_out, -st["width"] / 2, st["width"] / 2, g - 0.5, top), mat="Flagstone")
    p.vis.add(_box_x(P.HALL_R - 0.05, P.BASE_R, -P.DOOR["width"] / 2, P.DOOR["width"] / 2, sill - 0.4, sill), mat="Flagstone")
    # 계단 충돌 = 비탈(코 끝을 이은 선 + 반 단)
    x_far = P.BASE_R + st["run"] * n
    _ramp_x(p.col, P.BASE_R, x_far, -st["width"] / 2, st["width"] / 2, sill, g + st["rise"] / 2)
    p.col.add(_box_x(P.HALL_R - 0.05, P.BASE_R, -P.DOOR["width"] / 2, P.DOOR["width"] / 2, sill - 0.4, sill), mat="Flagstone")
    # 계단 옆 낮은 담(비탈 위)
    for side in (-1, 1):
        y = side * (st["width"] / 2 + 0.2)
        for kit in (p.vis, p.col):
            _ramp_x(kit, P.BASE_R, x_far, y - 0.2, y + 0.2, sill + 0.9, g + 0.9, thick=1.4, mat="Stone")
    # 정문 안 문턱 단(+1.5) → 대홀로 내려가는 넓은 계단(다 안 — 원화 int-hall-r3 의 첫 장면: 단 위에서 홀 · 마법진 · 큰 창 셋이 한눈에)
    en = getattr(P, "ENTRY", None)
    if en:
        hw = en["width"] / 2
        r0, z = en["r0"], en["z"]
        ns = int(round(z / 0.25))
        x_low = r0 - ns * en["step_run"]
        for kit in (p.vis, p.col):
            kit.add(_box_x(r0, P.HALL_R + 0.05, -hw, hw, -0.4, z), mat="Flagstone")
        for k in range(ns - 1):
            top = z - 0.25 * (k + 1)
            p.vis.add(_box_x(r0 - en["step_run"] * (k + 1), r0 - en["step_run"] * k, -hw, hw, -0.4, top), mat="Flagstone")
        _ramp_x(p.col, r0, x_low, -hw, hw, z, 0.125)
        for side in (-1, 1):                          # 단 · 계단 옆 난간 담(0.9 m)
            y = side * (hw + 0.2)
            for kit in (p.vis, p.col):
                kit.add(_box_x(r0, P.HALL_R, y - 0.2, y + 0.2, z, z + 0.9), mat="Stone")
                _ramp_x(kit, r0, x_low, y - 0.2, y + 0.2, z + 0.9, 0.9, thick=0.9 + z, mat="Stone")
    return p.build()


def _balustrade(kit, r_in, r_out, z, h, pitch=1.0):
    """둥근 난간: 받침(0.25) · 동자(pitch 마다, 폭 0.2) · 갓돌(위 0.2)"""
    kit.add(ring_band(r_in, r_out, z, z + 0.25, 192), mat="Stone")
    kit.add(ring_band(r_in - 0.05, r_out + 0.05, z + h - 0.2, z + h, 192), mat="Stone")
    n = int(2 * math.pi * r_out / pitch)
    hw = math.degrees(0.1 / r_out)
    rm = (r_in + r_out) / 2
    for k in range(n):
        b = 360.0 * k / n
        kit.add(arc_block([b - hw, b + hw], z + 0.25, z + h - 0.2, rm - 0.1, rm + 0.1), mat="Stone")


def _window_frames(p):
    """큰 아치 창 셋 바깥 테돌(아치 테 · 문설주 · 창턱 — kit_stone 테돌 · tower_style.json 「frame」) + 색유리(벽 바깥에서 0.35 m 안)"""
    import random
    from kit_stone import Surface, arch_ring, block
    from kit_stone_test import glass_sheet
    rng = random.Random(20261202)
    gw = P.GRAND_WIN
    w, z0, sp = gw["width"], gw["z0"], gw["spring"]
    ring, proud = 0.9, 0.35
    for b in P.GRAND_WINDOWS:
        surf = Surface(R=P.BASE_R, b_center=b)
        arch_ring(p.vis, surf, 0.0, sp, w, rng, ring=ring, n=21, depth=0.6, proud=proud, mat="Stone")
        for side in (-1, 1):
            a0, a1 = (-w / 2 - ring, -w / 2) if side < 0 else (w / 2, w / 2 + ring)
            block(p.vis, surf, a0, a1, z0 - 0.3, sp, -0.5, proud, rng, mat="Stone", bevel=0.04)
        block(p.vis, surf, -w / 2 - ring - 0.25, w / 2 + ring + 0.25, z0 - 0.75, z0 - 0.3, -0.5, proud + 0.15, rng, mat="Stone", bevel=0.04)   # 창턱
        p.vis.thin = True
        glass_sheet(p.vis, surf, -w / 2, w / 2, z0, lambda s: sp + math.sqrt(max(0.0, (w / 2) ** 2 - s * s)), -0.35, rng,
                    ss=[-w / 2 * math.cos(math.pi * k / 48) for k in range(49)])
        p.vis.thin = False


def _box_x(x0, x1, y0, y1, z0, z1):
    """북(+X) 축 상자 — 언리얼 +Y = 블렌더 −Y"""
    bm = bmesh.new()
    pts = [(x0, -y0), (x1, -y0), (x1, -y1), (x0, -y1)]
    lo = [bm.verts.new((x, y, z0)) for x, y in pts]
    hi = [bm.verts.new((x, y, z1)) for x, y in pts]
    bm.faces.new(lo)
    bm.faces.new(hi)
    for i in range(4):
        j = (i + 1) % 4
        bm.faces.new((lo[i], lo[j], hi[j], hi[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def _ramp_x(kit, x0, x1, y0, y1, z_at_x0, z_at_x1, thick=0.3, mat="Flagstone"):
    """북 축 비탈 판(x0 에서 윗면 z_at_x0 → x1 에서 z_at_x1)"""
    bm = bmesh.new()
    top = [(x0, -y0, z_at_x0), (x1, -y0, z_at_x1), (x1, -y1, z_at_x1), (x0, -y1, z_at_x0)]
    vt = [bm.verts.new(p) for p in top]
    vb = [bm.verts.new((x, y, z - thick)) for x, y, z in top]
    bm.faces.new(vt)
    bm.faces.new(list(reversed(vb)))
    for i in range(4):
        j = (i + 1) % 4
        bm.faces.new((vb[i], vb[j], vt[j], vt[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    kit.add(bm, mat=mat)


def build_b1():
    p = Pair("B1")
    z = P.B1_Z
    p.both(lambda k: slab_ring(k, 0.0, P.BASE_R, z, P.SLAB_T, mat="Flagstone"))
    # 방 고리 안쪽 벽(r 11.5) — 방마다 문
    doors = [rect(r["door"], P.DOOR_W + 0.4, z, z + P.DOOR_H + 0.2) for r in P.B1_ROOMS]
    p.both(lambda k: wall_ring(k, P.B1_ROOM_R[0], P.B1_ROOM_R[0] + 0.4, z, -P.SLAB_T, doors, mat="StoneIn"))
    for b in sorted({r["a0"] % 360 for r in P.B1_ROOMS}):
        p.both(lambda k, b=b: radial_wall(k, P.B1_ROOM_R[0] + 0.4, P.B1_ROOM_R[1], b, z, -P.SLAB_T))
    if P.B1_ROOM_R[1] < P.HALL_R - 0.1:               # 다 안: 방 바깥벽 + 그 밖(기초)은 꽉 찬 돌
        p.both(lambda k: wall_ring(k, P.B1_ROOM_R[1], P.HALL_R, z, -P.SLAB_T, (), mat="Stone"))
    # 룬 기관(마법진 밑 — 낮은 둘레 벽 · 북 · 빛기둥 뿌리)
    p.both(lambda k: wall_ring(k, P.RUNE_ENGINE_R - 0.4, P.RUNE_ENGINE_R, z, z + 1.0, (), mat="StoneIn"))
    p.both(lambda k: k.add(cylinder(1.3, 1.6, 48), T(0, 0, z), "StoneDark"))
    p.vis.add(ring_band(1.6, 2.6, z + 0.01, z + 0.03, 96), mat="Rune")
    return p.build()


# ─────────────── 대홀 · 중이층 · 14 m 천장 ───────────────

def hall_flights():
    """[(아래 방위, 위 방위, 아래 z, 위 z, (r0, r1))] — 지하 1층 줄 · 큰 계단(대홀 → 9 m) · 위층 계단(9 → 18 m)"""
    return [(a_bot, a_top, z_bot, z_top, rr) for _, a_bot, a_top, z_bot, z_top, rr in P.hall_flights()]


def build_hall():
    """다 안 대홀(main 12-02 둘째 검토 — 「웅장한 홀」): 홀 바닥은 마법진 · 원판만 두고 비운다.
    기둥 고리는 회랑 앞 가장자리 밑(r 17.2 ~ 18.4), 천장은 갈빗대 · 둥근 구멍 테 · 몸 벽 밑 고리 보로 받친다.
    계단은 가장자리로: 큰 계단(대홀 → 9 m, 기둥 고리 안쪽을 따라 휜다) · 위층 계단(9 → 18 m, 서쪽 회랑 방 바깥벽 따라 → 테라스)"""
    p = Pair("Hall")
    vis, col = p.vis, p.col
    (b1_bot, b1_top, *_, b1_r), (g_bot, g_top, *_, g_r), (u_bot, u_top, *_, u_r) = hall_flights()
    br0, br1 = b1_r
    # 대홀 바닥(지하 1층 천장) — 지하 1층 계단 구멍
    p.both(lambda k: slab_ring(k, 0.0, P.HALL_R, 0.0, P.SLAB_T, holes=[(br0, br1, min(b1_bot, b1_top), max(b1_bot, b1_top))], mat="Flagstone"))
    # 기둥 고리(회랑 앞 가장자리 밑): 기둥 열 사이 큰 아치 — 이어진 벽에서 아치 구멍을 뺀 꼴
    pc = P.PILLARS
    bs = sorted(pc["bearings"])
    arches = []
    for k, b0 in enumerate(bs):
        b1 = bs[(k + 1) % len(bs)] + (360.0 if k == len(bs) - 1 else 0.0)
        gw = math.radians(b1 - b0) * P.PILLAR_R1 - pc["size"] * P.PILLAR_R1 / pc["r"]
        arches.append(arch(((b0 + b1) / 2) % 360.0, gw, -0.1, P.ARCADE_CROWN - gw / 2))
    p.both(lambda k: wall_ring(k, P.PILLAR_R0, P.PILLAR_R1, 0.0, P.BASE_TOP - P.SLAB_T, arches, mat="Stone"))
    # 천장 갈빗대 · 고리 보(보이는 것만 — 머리 위 18 m 근처라 걷기와 무관)
    rb = getattr(P, "RIBS", None)
    oc = getattr(P, "OCULUS_R", P.WELL_R)
    if rb:
        zt = P.BASE_TOP - P.SLAB_T
        hw = math.degrees(rb["width"] / 2 / ((oc + P.PILLAR_R0) / 2))
        for b in pc["bearings"]:
            vis.add(arc_block(grid(b - hw, b + hw, 1.0), zt - rb["depth"], zt, oc, P.PILLAR_R0 + 0.05), mat="Stone")
        vis.add(ring_band(oc, oc + 0.9, zt - rb["depth"], zt, 128), mat="Stone")                       # 둥근 구멍 테
        vis.add(ring_band(P.SHAFT_R_FOOT - 1.0, P.SHAFT_R_FOOT, zt - rb["depth"] * 0.8, zt, 128), mat="Stone")   # 몸 벽 밑 고리 보
    # 지하 1층 계단(바닥 구멍) + 둘레 난간
    flight(vis, col, br0, br1, b1_bot, b1_top, P.B1_Z, 0.0)
    lo, hi = sorted((b1_bot, b1_top))
    for k in (vis, col):
        rail_arc(k, br0 - RAIL_T / 2, lo, hi, 0.0)
        rail_arc(k, br1 + RAIL_T / 2, lo, hi, 0.0)
        radial_wall(k, br0 - RAIL_T, br1 + RAIL_T, max(b1_bot, b1_top) + 0.6, 0.0, RAIL_H, t=RAIL_T)
    # 큰 계단(대홀 → 9 m): 기둥 고리 안쪽을 따라 휘어 오른다 → 9 m 계단참 → 기둥 사이 짧은 다리 → 회랑
    g0, g1 = g_r
    flight(vis, col, g0, g1, g_bot, g_top, 0.0, P.MEZZ_Z)
    la0, la1 = P.MEZZ_LANDING
    for k in (vis, col):
        k.add(arc_block(grid(la0, la1), P.MEZZ_Z - 0.6, P.MEZZ_Z, g0, g1), mat="StoneIn")
        rail_arc(k, g0 + RAIL_T / 2, la0, la1, P.MEZZ_Z)
        rail_arc(k, g1 - RAIL_T / 2, la0, la1, P.MEZZ_Z, gaps=[P.MEZZ_BRIDGE])
        radial_wall(k, g0, g1, la0 + 0.6, P.MEZZ_Z, P.MEZZ_Z + RAIL_H, t=RAIL_T)
        k.add(arc_block(grid(*P.MEZZ_BRIDGE, 0.5), P.MEZZ_Z - 0.5, P.MEZZ_Z, g1 - 0.05, P.MEZZ_WALK_R[0] + 0.05), mat="StoneIn")
        for b in P.MEZZ_BRIDGE:
            s = 1 if b == P.MEZZ_BRIDGE[0] else -1
            radial_wall(k, g1, P.PILLAR_R0, b + s * 0.4, P.MEZZ_Z, P.MEZZ_Z + RAIL_H, t=RAIL_T)
    # 중이층(9 m): 기둥 고리 바로 뒤 회랑(r 18.4 ~ 20.1) + 방. 큰 창 앞(WINDOW_BAY)은 끊고, 정문 위는 바깥벽에 붙은 얇은 다리만
    bay0, bay1 = P.WINDOW_BAY
    w0 = P.MEZZ_WALK_R[0]
    eb = getattr(P, "ENTRY_BRIDGE", None)
    holes = [(w0 - 0.01, eb["r"][0], 360.0 - eb["half"], 360.0 + eb["half"])] if eb else []
    for k in (vis, col):
        slab_ring(k, w0, P.HALL_R, P.MEZZ_Z, P.SLAB_T, a0=bay1, a1=bay0 + 360.0, holes=holes, mat="Wood")
        gaps = [(P.MEZZ_BRIDGE[0] + 360.0, P.MEZZ_BRIDGE[1] + 360.0)]
        if eb:
            gaps.append((360.0 - eb["half"], 360.0 + eb["half"]))
            rail_arc(k, eb["r"][0] + RAIL_T / 2, 360.0 - eb["half"], 360.0 + eb["half"], P.MEZZ_Z)
            for b in (360.0 - eb["half"], 360.0 + eb["half"]):
                radial_wall(k, w0, eb["r"][0], b, P.MEZZ_Z, P.MEZZ_Z + RAIL_H, t=RAIL_T)
        rail_arc(k, w0 + RAIL_T / 2, bay1, bay0 + 360.0, P.MEZZ_Z, gaps=gaps)
        for b in (bay0, bay1):                       # 회랑 끝(큰 창 앞) 막이 난간
            radial_wall(k, w0, P.MEZZ_ROOM_R[0], b, P.MEZZ_Z, P.MEZZ_Z + RAIL_H, t=RAIL_T)
    doors = [rect(r["door"], P.DOOR_W + 0.2, P.MEZZ_Z, P.MEZZ_Z + P.DOOR_H) for r in P.MEZZ_ROOMS]
    for r in P.MEZZ_ROOMS:
        p.both(lambda k, r=r: wall_ring(k, P.MEZZ_ROOM_R[0], P.MEZZ_ROOM_R[0] + 0.3, P.MEZZ_Z, P.BASE_TOP - P.SLAB_T,
                                        [d for d in doors if r["a0"] < d["b"] < r["a1"]], mat="StoneIn", a0=r["a0"], a1=r["a1"]))
    for b in sorted({r["a0"] for r in P.MEZZ_ROOMS} | {r["a1"] for r in P.MEZZ_ROOMS}):
        p.both(lambda k, b=b: radial_wall(k, P.MEZZ_ROOM_R[0], P.HALL_R, b, P.MEZZ_Z, P.BASE_TOP - P.SLAB_T, t=0.3))
    # 위층 계단(9 → 18 m): 서쪽 회랑 방 안 바깥벽을 따라 — 머리 높이를 못 지키는 곳부터 천장(테라스 바닥)을 연다
    u0, u1 = u_r
    flight(vis, col, u0, u1, u_bot, u_top, P.MEZZ_Z, P.BASE_TOP, rails=("in",))
    u_open = u_bot + (u_top - u_bot) * (P.BASE_TOP - P.SLAB_T - 2.7 - P.MEZZ_Z) / (P.BASE_TOP - P.MEZZ_Z)   # 머리 높이 2.7 m(캡슐 + 여유)
    top_hole = (u0 - 0.05, u1 + 0.05, u_open, u_top + 0.3)
    # 기단 꼭대기: 대홀 천장 = 거실 바닥 + 테라스 — 둥근 구멍(Ø16) · 위층 계단 구멍
    p.both(lambda k: slab_ring(k, oc, P.BASE_R, P.BASE_TOP, P.SLAB_T, holes=[top_hole], mat="Flagstone"))
    for k in (vis, col):                              # 테라스 위 계단 구멍 둘레 난간(나오는 쪽 끝은 튼다)
        rail_arc(k, u0 - 0.05 - RAIL_T / 2, u_open, u_top + 0.3, P.BASE_TOP)
        rail_arc(k, u1 + 0.05 + RAIL_T / 2, u_open, u_top + 0.3, P.BASE_TOP)
        radial_wall(k, u0 - 0.2, u1 + 0.2, u_open - 0.3, P.BASE_TOP, P.BASE_TOP + RAIL_H, t=RAIL_T)
    if oc > P.WELL_R + 0.1:                           # 우물 계단참(북) → 거실 발코니 다리
        lb, _lh = P.well_landing(P.BASE_TOP)
        hd = 8.0
        for k in (vis, col):
            k.add(arc_block(grid(lb - hd, lb + hd, 1.0), P.BASE_TOP - 0.45, P.BASE_TOP, P.WELL_STAIR_R[1] - 0.05, oc + 0.05), mat="StoneIn")
            for s in (-1, 1):
                radial_wall(k, P.WELL_STAIR_R[1], oc, lb + s * (hd - 0.6), P.BASE_TOP, P.BASE_TOP + RAIL_H, t=RAIL_T)
    return p.build()


# ─────────────── 몸 층(14 ~ 64 m) ───────────────

def build_level(lid, z, rooms):
    p = Pair(f"Level_{lid}")
    zt = z + P.FLOOR_H if lid != "S64" else P.GALLERY_FLOOR
    # 바닥(우물 가장자리 ~ 바깥벽) — 14 m 는 build_hall 이 깔았다
    if lid != "S14":
        p.both(lambda k: slab_ring(k, P.WELL_R, P.r_out(z), z, P.SLAB_T, mat="Flagstone"))
    # 바깥벽 — 세로 창 · 테라스 문 · 서재 발코니 문 · 망루 문
    ops = [rect(b, P.WIN_W, z + P.WIN_Z0, z + P.WIN_Z1) for b in P.windows(lid)]
    if lid == "S14":
        ops += [arch(b, P.DOOR_W, z, z + P.DOOR_H - P.DOOR_W / 2) for b in P.TERRACE_DOORS]
    if lid == P.STUDY_BALCONY["level"]:
        ops.append(arch(P.STUDY_BALCONY["bearing"], P.DOOR_W, z, z + P.DOOR_H - P.DOOR_W / 2))
    if lid == P.BARTIZAN.get("level", "S59"):
        ops.append(arch(P.BARTIZAN["bearing"], 1.4, z, z + 2.4 - 0.7))
    curved = z < P.FLARE_TOP
    p.both(lambda k: wall_ring(k, P.r_in, P.r_out, z - P.SLAB_T, zt - P.SLAB_T, ops, mat="Stone", max_dz=1.0 if curved else None))
    # 방 벽(r 6) · 칸막이 — 거실(14 m)은 트인 한 방
    single = len(rooms) == 1
    if lid != "S14":
        if single:
            doors = [arch(b, 2.0, z, z + P.DOOR_H - 1.0) for b in (45.0, 135.0, 225.0, 315.0)]
        else:
            doors = [arch(d, P.DOOR_W, z, z + P.DOOR_H - P.DOOR_W / 2) for _, _, _, _, d in rooms]
        p.both(lambda k: wall_ring(k, P.ROOM_R0, P.ROOM_R0 + 0.3, z, zt - P.SLAB_T, doors, mat="StoneIn"))
        if not single:
            for a0, a1, *_ in rooms:
                p.both(lambda k, b=a0 % 360: radial_wall(k, P.ROOM_R0 + 0.3, P.r_in(z + 2.5) + 0.05, b, z, zt - P.SLAB_T))
    # 회랑 고리 난간(우물 가장자리) — 계단참 자리만 튼다
    lb, lh = P.well_landing(z)
    if lid == "S14" and getattr(P, "OCULUS_R", P.WELL_R) > P.WELL_R + 0.1:     # 다 안: 거실은 둥근 구멍(Ø16) 둘레 발코니 — 난간은 구멍 가장자리, 다리 자리만 튼다
        p.both(lambda k: rail_arc(k, P.OCULUS_R + RAIL_T / 2, 0.0, 360.0, z, gaps=[(lb - 8.0, lb + 8.0)]))
    else:
        p.both(lambda k: rail_arc(k, P.WELL_R + RAIL_T / 2, 0.0, 360.0, z, gaps=[(lb - lh, lb + lh)]))
    # 계단참(r 3.2 ~ 4.5) + 우물 쪽 난간(원판 빛 다리 자리 1.2 m 만 튼다 — 원판이 없을 때는 원판 액터가 막는다)
    _landing(p, z, lb, lh, first=(lid == "S14"), last=False)
    # 우물 안 계단: 이 층 → 다음 층
    for lo, hi, a0, a1 in P.well_flights():
        if abs(lo - z) < 1e-6:
            flight(p.vis, p.col, *P.WELL_STAIR_R, a0, a1, lo, hi)
    # 서재 발코니 받침 판(Q323 — 뼈대엔 하나)
    if lid == P.STUDY_BALCONY["level"]:
        sb = P.STUDY_BALCONY
        hd = math.degrees(sb["width"] / 2 / P.r_out(z))
        ro = P.r_out(z) + sb["depth"]
        for k in (p.vis, p.col):
            k.add(arc_block(grid(sb["bearing"] - hd, sb["bearing"] + hd, 1.0), z - 0.35, z, P.r_out(z) - 0.2, ro), mat="Stone")
            rail_arc(k, ro - RAIL_T / 2, sb["bearing"] - hd, sb["bearing"] + hd, z)
            for s in (-1, 1):
                radial_wall(k, P.r_out(z), ro, sb["bearing"] + s * (hd - 0.3), z, z + RAIL_H, t=RAIL_T)
    return p.build()


def _landing(p, z, lb, lh, first, last):
    r0, r1 = P.WELL_STAIR_R
    gap = math.degrees(0.6 / r0)          # 빛 다리 폭 1.2 m 의 반
    for k in (p.vis, p.col):
        k.add(arc_block(grid(lb - lh, lb + lh), z - 0.45, z, r0, r1), mat="StoneIn")
        rail_arc(k, r0 + RAIL_T / 2, lb - lh, lb + lh, z, gaps=[(lb - gap, lb + gap)])
        if first:
            radial_wall(k, r0, r1, lb - lh + 0.8, z, z + RAIL_H, t=RAIL_T)
        if last:
            radial_wall(k, r0, r1, lb + lh - 0.8, z, z + RAIL_H, t=RAIL_T)


# ─────────────── 꼭대기: 까치발 띠 · 회랑 · 등실 · 지붕 · 혼천의 · 망루 ───────────────

def build_top():
    p = Pair("Top")
    zf = P.GALLERY_FLOOR
    # 까치발 띠(66 → 68: r 11 → 13 로 내민다) + 회랑 바닥(68 ~ 70) = 등실 바닥(우물 구멍)
    prof = [(P.SHAFT_R - 0.2, P.CORBEL_Z0), (P.SHAFT_R, P.CORBEL_Z0), (P.GALLERY_R, P.CORBEL_Z1), (P.GALLERY_R, zf - P.SLAB_T), (P.SHAFT_R - 0.2, zf - P.SLAB_T)]
    p.vis.add(lathe(prof + [prof[0]], 180), mat="Stone")
    p.col.add(lathe(prof + [prof[0]], 90), mat="Stone")
    p.both(lambda k: slab_ring(k, P.WELL_R, P.GALLERY_R, zf, P.SLAB_T, mat="Flagstone"))
    p.both(lambda k: wall_ring(k, P.GALLERY_R - P.PARAPET_T, P.GALLERY_R, zf, zf + 1.1, (), mat="Stone"))
    lb, lh = P.lantern_landing()
    p.both(lambda k: rail_arc(k, P.WELL_R + RAIL_T / 2, 0.0, 360.0, zf, gaps=[(lb - lh, lb + lh)]))
    _landing(p, zf, lb, lh, first=False, last=True)
    # 유리 등실(r 8, 70 ~ 77): 돌 기둥 여덟 + 유리(가는 메시) + 문 둘(동 · 서) — 충돌은 문 구멍을 뺀 벽
    doors = [arch(b, P.DOOR_W, zf, zf + P.DOOR_H - P.DOOR_W / 2) for b in (90.0, 270.0)]
    wall_ring(p.col, P.LANTERN_R - 0.2, P.LANTERN_R, zf, P.LANTERN_Z1, doors, mat="Stone")
    for k8 in range(8):
        b = 22.5 + 45 * k8
        p.vis.add(arc_block(grid(b - 2.2, b + 2.2, 1.0), zf, P.LANTERN_Z1, P.LANTERN_R - 0.35, P.LANTERN_R + 0.1), mat="Stone")
    p.vis.thin = True
    glass_ops = [dict(b=b, w=P.DOOR_W, z0=zf, top=zf + P.DOOR_H) for b in (90.0, 270.0)]
    wall_ring(p.vis, P.LANTERN_R - 0.12, P.LANTERN_R - 0.06, zf, P.LANTERN_Z1, glass_ops, mat="GlassClear")
    p.vis.thin = False
    # 지붕(77 → 84) · 처마 고리 · 혼천의(84 ~ 92, 단순)
    p.both(lambda k: k.add(ring_band(0.0, P.LANTERN_R + 1.0, P.LANTERN_Z1, P.LANTERN_Z1 + 0.4, 96), mat="Stone"))
    p.vis.add(lathe([(P.LANTERN_R + 1.0, P.LANTERN_Z1 + 0.4), (0.0, P.ROOF_Z)], 96), mat="Slate", uv_scale=1.5)
    p.vis.add(cylinder(0.5, P.ARMIL_Z - P.ROOF_Z, 24), T(0, 0, P.ROOF_Z - 0.5), "Brass")
    for k3, (rx, ry) in enumerate(((0, 0), (90, 0), (60, 45))):
        M = T(0, 0, P.ARMIL_Z) @ Matrix.Rotation(math.radians(rx), 4, "X") @ Matrix.Rotation(math.radians(ry), 4, "Z")
        p.vis.add(torus(P.ARMIL_R * (1 - 0.07 * k3), max(0.09, P.ARMIL_R * 0.022), 128, 8), M, "Brass", smooth=True)
    p.vis.add(sphere(0.6, 24, 12), T(0, 0, P.ARMIL_Z), "Brass", smooth=True)
    # 망루(150°): 받침 원뿔(55.5 → 58) · 둥근 벽(58 → 72, 몸 안쪽 면 비움) · 바닥 59 · 원뿔 지붕(72 → 78)
    bt = P.BARTIZAN
    c = pol(P.SHAFT_R + bt["r"] - 0.6, bt["bearing"])
    C = T(c.x, c.y, 0)
    floor_z = P.LEVEL_Z[bt.get("level", "S59")]
    for k in (p.vis, p.col):
        if bt["z0"] > P.BASE_TOP + 0.5:               # 몸에 매달린 망루는 받침 원뿔(다 안은 테라스 위에 선다)
            k.add(lathe([(0.3, bt["z0"] - 2.5), (bt["r"], bt["z0"]), (0.0, bt["z0"])], 48), C, "Stone")
        k.add(cylinder(bt["r"] - 0.1, 0.4, 48), C @ T(0, 0, floor_z - 0.4), "Flagstone")
    theta_in = -math.radians(bt["bearing"] + 180.0)   # 망루 가운데에서 탑 가운데 쪽(블렌더 각 = −방위) — 그 쪽 120° 는 몸 벽이라 비운다
    for k in (p.vis, p.col):
        bm = lathe([(bt["r"] - 0.3, bt["z0"]), (bt["r"], bt["z0"]), (bt["r"], bt["z1"]), (bt["r"] - 0.3, bt["z1"]), (bt["r"] - 0.3, bt["z0"])], 40,
                   arc=math.radians(240), start=theta_in + math.radians(60))
        k.add(bm, C, "Stone")
    p.vis.add(lathe([(bt["r"] + 0.3, bt["z1"]), (0.0, bt["roof"])], 48), C, "Slate", uv_scale=1.5)
    p.col.add(lathe([(bt["r"] + 0.3, bt["z1"]), (0.0, bt["roof"])], 24), C, "Slate")
    return p.build()


# ─────────────── 떠 있는 고리 · 마법진 · 빛기둥 · 원판 ───────────────

def build_rings():
    kit = Kit("SM_Tower3_Rings")
    band = getattr(P, "RING_BAND", None)
    for z, r, tilt in P.RINGS:
        M = T(0, 0, z) @ Matrix.Rotation(math.radians(tilt), 4, "X")
        if band:                                       # 굵은 금빛 띠(두께 × 폭)
            kit.add(ring_band(r - band[0] / 2, r + band[0] / 2, -band[1] / 2, band[1] / 2, 192), M, "Brass")
        else:
            kit.add(torus(r, 0.32, 192, 12), M, "Brass", smooth=True)
    return kit.build()


def build_magic_circle():
    kit = Kit("SM_Tower3_MagicCircle")
    for r in (P.MAGIC_CIRCLE_R, P.MAGIC_CIRCLE_R - 0.5, 1.6):
        kit.add(ring_band(r - 0.12, r, 0.005, 0.02, 160), mat="Rune")
    for k in range(6):                       # 여섯 속성 원(물 · 불 · 바람 · 땅 · 빛 · 어둠) — 자리만
        c = pol(2.75, 60 * k)
        kit.add(ring_band(0.42, 0.55, 0.005, 0.02, 48), T(c.x, c.y, 0), "Rune")
    return kit.build()


def build_light_pillar():
    kit = Kit("SM_Tower3_LightPillar_Thin")
    z0, z1 = P.B1_Z + 1.6, P.ARMIL_Z
    kit.add(cylinder(P.LIGHT_PILLAR_R, z1 - z0, 32, cap=False), T(0, 0, z0), "LightShaft", color=(0.55, 0.62, 0.75))
    return kit.build()


def build_disc():
    kit = Kit("SM_Tower3_Disc")
    d = P.DISC
    kit.add(cylinder(d["radius"], d["thickness"], 96), T(0, 0, -d["thickness"]), "StoneIn")
    kit.add(ring_band(d["radius"] - 0.35, d["radius"] - 0.15, 0.0, 0.015, 96), mat="Rune")
    bridge = Kit("SM_Tower3_DiscBridge")
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=Vector((1.0, 1.2, 0.1)), verts=bm.verts)
    bmesh.ops.translate(bm, vec=Vector((0.5, 0, -0.05)), verts=bm.verts)
    bridge.add(bm, mat="Rune")
    # 계단참 문(원판이 없을 때 우물 쪽 난간 틈을 막는 가는 문 — AGrimTowerDisc 가 보였다 숨긴다). 로컬 X = 우물 바깥쪽, Y = 폭 1.5, 0 ~ 난간 높이
    gate = Kit("SM_Tower3_LandingGate")
    def gbox(x0, x1, y0, y1, z0, z1):
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.scale(bm, vec=Vector((x1 - x0, y1 - y0, z1 - z0)), verts=bm.verts)
        bmesh.ops.translate(bm, vec=Vector(((x0 + x1) / 2, -(y0 + y1) / 2, (z0 + z1) / 2)), verts=bm.verts)
        return bm
    w, h, t = 0.75, RAIL_H, 0.05
    for y in (-w, w):
        gate.add(gbox(-t, t, y - t, y + t, 0.0, h + 0.08), mat="Brass")
    for z in (0.12, h - 0.04):
        gate.add(gbox(-t / 2, t / 2, -w, w, z - t / 2, z + t / 2), mat="Brass")
    for k in range(1, 6):
        y = -w + 2 * w * k / 6
        gate.add(gbox(-t / 3, t / 3, y - t / 3, y + t / 3, 0.12, h - 0.04), mat="Brass")
    return [kit.build(), bridge.build(), gate.build()]


def build_all():
    set_stone_detail(0)
    objs = []
    objs += build_base()
    objs += build_b1()
    objs += build_hall()
    for lid, z, _ko, rooms in P.LEVELS:
        objs += build_level(lid, z, rooms)
    objs += build_top()
    objs += [build_rings(), build_magic_circle(), build_light_pillar()]
    objs += build_disc()
    return objs
