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

Kit.EVEN = ("Stone", "StoneIn")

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
    if o.get("rise") is not None:            # 타원 아치(시작 높이 + 높이 rise)
        return o["spring"] + o["rise"] * math.sqrt(max(0.0, 1.0 - (x / hw) ** 2))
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
    def cut_iv(c, at):
        """방위 c 조각의 남는 높이 구간 — 아치 위 높이는 방위 at 에서 잰다(조각 양끝에서 따로 재 아치 테가 계단 꼴이 되지 않게)"""
        iv = [(z0, z1)]
        for o in openings:
            if abs(angdiff(c, o["b"])) >= half_deg(o, rref):
                continue
            c0, c1 = o["z0"], opening_top(o, at, rref)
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
        return iv

    runs = []        # (방위 목록, 구간 목록)
    for s, e in zip(pts[:-1], pts[1:]):
        c = (s + e) / 2
        inside = any(abs(angdiff(c, o["b"])) < half_deg(o, rref) and o.get("spring") is not None for o in openings)
        iv = cut_iv(c, c)
        if inside:                                   # 아치 둘레: 조각 양끝 높이로 기운 덩이(같은 위상일 때)
            ivs, ive = cut_iv(c, s), cut_iv(c, e)
            if len(ivs) == len(ive) == len(iv):
                for (sa, sb), (ea, eb) in zip(ivs, ive):
                    if max(sb - sa, eb - ea) > 0.01:
                        m = 1 if max_dz is None else max(1, int(math.ceil(max(sb - sa, eb - ea) / max_dz)))     # 등대 곡선 벽: 옆 조각과 같은 간격으로 나눈다(안 나누면 아치 위가 얇게 벌어진다)
                        for i in range(m):
                            t0, t1 = i / m, (i + 1) / m
                            kit.add(_slant_block(s, e, sa + (sb - sa) * t0, ea + (eb - ea) * t0, sa + (sb - sa) * t1, ea + (eb - ea) * t1, rin, rout), mat=mat)
                runs.append((None, None, True))      # 끊음 표 — 구멍 양옆의 막힌 벽 조각이 구멍을 건너 한 덩이로 이어지지 않게
                continue
        key = tuple((round(a, 4), round(b, 4)) for a, b in iv if b - a > 0.01)
        if runs and runs[-1][1] == key and not inside and not runs[-1][2]:
            runs[-1][0].append(e)
        else:
            runs.append(([s, e], key, inside))
    for angles, key, _ in runs:
        if angles is None:
            continue
        for za, zb in key:
            steps = 1 if max_dz is None else max(1, int(math.ceil((zb - za) / max_dz)))
            for k in range(steps):
                ya, yb = za + (zb - za) * k / steps, za + (zb - za) * (k + 1) / steps
                kit.add(arc_block(angles, ya, yb, rin(ya), rout(ya), rin(yb), rout(yb)), mat=mat)


def _slant_block(s, e, za_s, za_e, zb_s, zb_e, rin, rout):
    """방위 s → e 한 조각: 밑 높이 za_s → za_e, 위 높이 zb_s → zb_e(아치 테를 따라 기운 벽 조각). rin · rout 은 z 의 함수"""
    bm = bmesh.new()
    ob = [bm.verts.new(pol(rout(za_s), s, za_s)), bm.verts.new(pol(rout(za_e), e, za_e))]
    ot = [bm.verts.new(pol(rout(zb_s), s, zb_s)), bm.verts.new(pol(rout(zb_e), e, zb_e))]
    ib = [bm.verts.new(pol(rin(za_s), s, za_s)), bm.verts.new(pol(rin(za_e), e, za_e))]
    it = [bm.verts.new(pol(rin(zb_s), s, zb_s)), bm.verts.new(pol(rin(zb_e), e, zb_e))]
    for q in ((ob[0], ob[1], ot[1], ot[0]), (ib[1], ib[0], it[0], it[1]), (ib[0], ib[1], ob[1], ob[0]),
              (it[0], ot[0], ot[1], it[1]), (ib[0], ob[0], ot[0], it[0]), (ib[1], it[1], ot[1], ob[1])):
        bm.faces.new(q)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def slab_ring(kit, r0, r1, z_top, t, holes=(), mat="Flagstone", a0=0.0, a1=360.0, uv_offset=None):
    """층 바닥 고리(윗면 z_top, 두께 t). holes = [(ra, rb, 방위 0, 방위 1)] 뚫린 곳. uv_offset 을 주면 조각 사이에서 줄눈이 끊기지 않는다"""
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
            kit.add(arc_block(angles, z_top - t, z_top, ra, rb), mat=mat, uv_offset=uv_offset)


def rail_arc(kit, r, a0, a1, z, h=RAIL_H, t=RAIL_T, mat="StoneIn", gaps=()):
    """곡선 난간(낮은 벽) — gaps = [(방위 0, 방위 1)] 비운 곳"""
    pts = grid(a0, a1, COARSE, [g for gp in gaps for g in gp])
    run = []
    for s, e in zip(pts[:-1], pts[1:]):
        c = (s + e) / 2
        if any(angdiff(c, g0) > 0 and angdiff(g1, c) > 0 for g0, g1 in gaps):
            if len(run) > 1:
                _rail_run(kit, run, r, z, h, t, mat)
            run = []
            continue
        if not run:
            run = [s]
        run.append(e)
    if len(run) > 1:
        _rail_run(kit, run, r, z, h, t, mat)


def _rail_run(kit, run, r, z, h, t, mat):
    """난간 한 줄. 충돌 키트는 통 벽, 보이는 키트는 원화 난간 비례(BALUSTRADE — 받침 · 갓돌 · 기둥머리, 사이 얇은 판 = 꾸밈 단계 난간동자 자리)"""
    if "Collision" in kit.name or not hasattr(P, "BALUSTRADE"):
        kit.add(arc_block(run, z, z + h, r - t / 2, r + t / 2), mat=mat)
        return
    bd = P.BALUSTRADE
    w, ph, ch = bd["w"], bd["plinth_h"], bd["coping_h"]
    kit.add(arc_block(run, z, z + ph, r - w / 2, r + w / 2), mat=mat)
    kit.add(arc_block(run, z + h - ch, z + h, r - w / 2, r + w / 2), mat=mat)
    a_s, a_e = run[0], run[-1]
    hd = math.degrees(bd["post_w"] / 2 / r)
    posts = []
    if a_e - a_s >= 2 * hd:
        n = max(1, int(round(math.radians(a_e - a_s) * r / bd["pitch"])))
        for i in range(n + 1):
            ac = min(max(a_s + (a_e - a_s) * i / n, a_s + hd), a_e - hd)
            posts.append(ac)
            kit.add(arc_block(grid(ac - hd, ac + hd, COARSE), z + ph, z + h - ch, r - bd["post_w"] / 2, r + bd["post_w"] / 2), mat=mat)
    # 사이: 네모 막대(자리 — 깎은 난간동자는 꾸밈 단계). 막대 사이가 비어 통 벽으로 읽히지 않는다
    hb = math.degrees(bd["bar"] / 2 / r)
    m = max(1, int(round(math.radians(a_e - a_s) * r / bd["bar_pitch"])))
    for i in range(1, m):
        ac = a_s + (a_e - a_s) * i / m
        if any(abs(ac - q) < hd + hb for q in posts):
            continue
        kit.add(arc_block([ac - hb, ac + hb], z + ph, z + h - ch, r - bd["bar"] / 2, r + bd["bar"] / 2), mat=mat)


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


def flight(vis, col, r0, r1, a_bot, a_top, z_bot, z_top, rails=("in", "out"), mat="StoneIn", z_floor=None):
    """나선 계단 한 줄: 보이는 디딤(단마다 고리 조각) + 충돌 비탈 + 난간(안 · 밖).
    z_floor 를 주면 계단 덩어리(STAIR_MASS — main 12-03 「얇은 판으로 떠 있다」): 디딤 밑 매끈한 두꺼운 밑면 + 양 옆판,
    밑면이 바닥 위 clear 안인 낮은 쪽은 바닥까지 채운다(충돌도)"""
    n = max(1, int(round(abs(z_top - z_bot) / P.STEP_RISE)))
    rise = (z_top - z_bot) / n
    for k in range(n):
        aa = a_bot + (a_top - a_bot) * k / n
        ab = a_bot + (a_top - a_bot) * (k + 1) / n
        lo, hi = min(aa, ab), max(aa, ab)
        top = z_bot + rise * (k + 1)
        vis.add(arc_block(grid(lo, hi, COARSE), top - rise - 0.35, top, r0, r1), mat=mat)
    helix_block(col, r0, r1, a_bot, a_top, z_bot + rise / 2 - 0.3, z_top - 0.3, 0.3)
    if z_floor is not None:
        _stair_mass(vis, col, r0, r1, a_bot, a_top, z_bot, z_top, z_floor, mat)
    for side in rails:
        rr = r0 + RAIL_T / 2 if side == "in" else r1 - RAIL_T / 2
        helix_block(col, rr - RAIL_T / 2, rr + RAIL_T / 2, a_bot, a_top, z_bot + rise, z_top, RAIL_H, mat=mat)
        if hasattr(P, "BALUSTRADE"):                  # 보이는 난간: 받침 · 갓돌 · 사이 얇은 판(평지 난간과 같은 비례)
            bd = P.BALUSTRADE
            w = bd["w"]
            helix_block(vis, rr - w / 2, rr + w / 2, a_bot, a_top, z_bot + rise, z_top, bd["plinth_h"], mat=mat)
            helix_block(vis, rr - w / 2, rr + w / 2, a_bot, a_top, z_bot + rise + RAIL_H - bd["coping_h"], z_top + RAIL_H - bd["coping_h"], bd["coping_h"], mat=mat)
            hb = math.degrees(bd["bar"] / 2 / rr)
            m = max(1, int(round(math.radians(abs(a_top - a_bot)) * rr / bd["bar_pitch"])))
            for i in range(1, m):                     # 네모 막대(받침 → 갓돌, 계단 기울기 따라)
                t = i / m
                ac = a_bot + (a_top - a_bot) * t
                zb_ = z_bot + rise + (z_top - z_bot - rise) * t + bd["plinth_h"] - 0.05
                vis.add(arc_block([ac - hb, ac + hb], zb_, zb_ + RAIL_H - bd["plinth_h"] - bd["coping_h"] + 0.1, rr - bd["bar"] / 2, rr + bd["bar"] / 2), mat=mat)
        else:
            helix_block(vis, rr - RAIL_T / 2, rr + RAIL_T / 2, a_bot, a_top, z_bot + rise, z_top, RAIL_H, mat=mat)


def _stair_mass(vis, col, r0, r1, a_bot, a_top, z_bot, z_top, z_floor, mat):
    sm = P.STAIR_MASS
    so, st, drop, clear = sm["soffit"], sm["stringer_t"], sm["stringer_drop"], sm["clear"]
    dz = z_top - z_bot

    def ang(t):
        return a_bot + (a_top - a_bot) * t

    def zl(t):                                         # 디딤 앞 끝 선
        return z_bot + dz * t

    def tz(z):
        return min(1.0, max(0.0, (z - z_bot) / dz))
    ri, ro = r0 - (st - 0.2), r1 + (st - 0.2)          # 옆판 바깥 면(디딤 끝보다 0.12 밖)
    # 밑면(밑이 바닥 위에 있는 곳부터)
    t0 = tz(z_floor + so)
    if t0 < 1.0:
        helix_block(vis, r0, r1, ang(t0), a_top, zl(t0) - so, z_top - so, so - 0.3, mat=mat)
    # 양 옆판
    t1 = tz(z_floor + so + drop)
    if t1 < 1.0:
        for a_, b_ in ((ri, r0 + 0.2), (r1 - 0.2, ro)):
            helix_block(vis, a_, b_, ang(t1), a_top, zl(t1) - so - drop, z_top - so - drop, so + drop - 0.02, mat=mat)
    # 낮은 쪽: 바닥까지 채움(밑면이 바닥 위 clear 안)
    tf = tz(z_floor + so + drop + clear)
    if tf > 0.0:
        m = max(1, int(math.ceil(abs(ang(tf) - a_bot) / COARSE)))
        for i in range(m):
            ta, tb = tf * i / m, tf * (i + 1) / m
            for k in (vis, col):
                k.add(_slant_block(ang(ta), ang(tb), z_floor - 0.02, z_floor - 0.02, max(z_floor, zl(ta) - 0.3), max(z_floor, zl(tb) - 0.3),
                                   lambda z: ri, lambda z: ro), mat=mat)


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
    ops = [arch(d["bearing"], d["width"], d.get("sill", 0.0) - 0.2, d["top"] - d["width"] / 2)]
    ops += [arch(b, P.GRAND_WIN["width"], P.GRAND_WIN["z0"], P.GRAND_WIN["spring"]) for b in P.GRAND_WINDOWS]
    ops += [arch(b, P.SIDE_WIN["width"], P.SIDE_WIN["z0"], P.SIDE_WIN["spring"]) for b in P.SIDE_WINDOWS]
    gw = P.GATE_WINDOW
    ops.append(arch(d["bearing"], gw["width"], gw["z0"], gw["spring"]))       # 정문 발코니 위 큰 창
    p.both(lambda k: wall_ring(k, P.HALL_R, P.BASE_R, P.B1_Z - P.SLAB_T, P.BASE_TOP - P.SLAB_T, ops, mat="Stone"))
    for o in ops[1:]:                                 # 창 유리 자리 충돌(뛰어넘어 나가지 못하게 — 특히 10 m 발코니 윗창). 구멍보다 조금 넓게, 벽 속으로
        hd = half_deg(o, P.BASE_R) + 0.4
        p.col.add(arc_block(grid(o["b"] - hd, o["b"] + hd), o["z0"] - 0.1, o["spring"] + o["w"] / 2 + 0.1, P.BASE_R - 0.45, P.BASE_R - 0.25), mat="Stone")
    for sd in (-1, 1):                                # 정문 테 기둥(kit_tower3_stone — 앞 계단참에서 손이 닿는다): 기둥을 뚫고 지나가지 않게
        a0, a1 = sorted(d["bearing"] + sd * math.degrees(v / P.BASE_R) for v in (d["width"] / 2 + 0.3, d["width"] / 2 + 1.28))
        p.col.add(arc_block(grid(a0, a1), d["sill"] - 0.3, d["top"] - d["width"] / 2, P.BASE_R - 0.1, P.BASE_R + 0.8), mat="Stone")
    # 흉벽(테라스 가장자리) — 보이는 것은 난간(받침 · 동자 · 갓돌, main 12-02 「테라스 난간」), 충돌은 막힌 벽 그대로
    wall_ring(p.col, P.BASE_R - P.PARAPET_T, P.BASE_R, P.BASE_TOP, P.BASE_TOP + P.PARAPET_H, (), mat="Stone")
    _balustrade(p.vis, P.BASE_R - P.PARAPET_T, P.BASE_R, P.BASE_TOP, P.PARAPET_VIS)
    # 큰 아치 창 색유리(벽 바깥쪽 가까이) — 바깥 테돌은 SM_Tower3_BaseStone
    _window_frames(p)
    _gate_frames(p)
    # 정문 문턱 · 앞 계단(다 안: 땅 −3 → 문턱 +1.5, 18 단, 북쪽 바깥으로)
    st = P.FRONT_STEPS
    sill = d.get("sill", 0.0)
    n = int(round((sill - g) / st["rise"]))
    for k in range(n):
        top = g + st["rise"] * (k + 1)
        x_out = P.BASE_R + st["run"] * (n - k)
        x_in = P.BASE_R - 0.2 if k == n - 1 else x_out - st["run"]      # 단마다 제 디딤판만 — 겹쳐 쌓으면 옆면이 한 평면에서 지글거린다(12-03)
        for kit in (p.vis,):
            kit.add(_box_x(x_in, x_out, -st["width"] / 2, st["width"] / 2, g - 0.5, top), mat="Flagstone", uv_offset=(0.0, 0.0), variation=0.5)    # 옆면 무늬가 단마다 끊기지 않게
    p.vis.add(_box_x(P.HALL_R + 0.05, P.BASE_R - 0.2, -P.DOOR["width"] / 2, P.DOOR["width"] / 2, sill - 0.4, sill), mat="Flagstone")
    # 계단 충돌 = 비탈(코 끝을 이은 선 + 반 단)
    x_far = P.BASE_R + st["run"] * n
    _ramp_x(p.col, P.BASE_R, x_far, -st["width"] / 2, st["width"] / 2, sill, g + st["rise"] / 2)
    p.col.add(_box_x(P.HALL_R + 0.05, P.BASE_R - 0.2, -P.DOOR["width"] / 2, P.DOOR["width"] / 2, sill - 0.4, sill), mat="Flagstone")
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
    """큰 아치 창 셋 · 정문 옆 창 둘 색유리(벽 바깥에서 0.35 m 안). 바깥 테돌은 kit_tower3_stone(2b)"""
    import random
    from kit_stone import Surface
    from kit_stone_test import glass_sheet
    rng = random.Random(20261202)
    for b, gw in [(b, P.GRAND_WIN) for b in P.GRAND_WINDOWS] + [(b, P.SIDE_WIN) for b in P.SIDE_WINDOWS]:
        w, z0, sp = gw["width"], gw["z0"], gw["spring"]
        surf = Surface(R=P.BASE_R, b_center=b)
        p.vis.thin = True
        glass_sheet(p.vis, surf, -w / 2, w / 2, z0, lambda s: sp + math.sqrt(max(0.0, (w / 2) ** 2 - s * s)), -0.35, rng,
                    mat="GlassClear", ss=[-w / 2 * math.cos(math.pi * k / 48) for k in range(49)])
        p.vis.thin = False


def _arch_band(kit, b, w, z0, spring, ring, r0, r1, mat="Stone"):
    """아치 구멍 둘레 테(문설주 + 아치 띠, 폭 ring) — 벽면에서 r0 ~ r1. 각은 구멍과 같이 바깥면(BASE_R) 호 길이로 잰다"""
    R = P.BASE_R
    hi, ho = w / 2 - 0.03, w / 2 + ring           # 구멍 옆면보다 3 cm 안 — 벽과 같은 평면이 되지 않게
    xs = {round(-ho * math.cos(math.pi * i / 40), 5) for i in range(41)} | {-hi, hi}
    xs = sorted(xs)
    for a, c in zip(xs[:-1], xs[1:]):
        out = abs((a + c) / 2) >= hi

        def lo(x):
            return z0 if out else spring + math.sqrt(max(0.0, hi * hi - x * x))

        def up(x):
            return spring + math.sqrt(max(0.0, ho * ho - x * x))
        kit.add(_slant_block(b + math.degrees(a / R), b + math.degrees(c / R), lo(a), lo(c), up(a), up(c), lambda z: r0, lambda z: r1), mat=mat)


def _gate_frames(p):
    """정문 칸(사용자 12-03 안 2): 홀 쪽 문 테 + 발코니 위 큰 창(안 테 · 유리 · 창턱 띠). 바깥 테돌은 kit_tower3_stone"""
    import random
    from kit_stone import Surface
    from kit_stone_test import glass_sheet
    d, gw = P.DOOR, P.GATE_WINDOW
    b, w, f = d["bearing"], gw["width"], d["frame"]
    inner = (P.HALL_R - 0.2, P.HALL_R + 0.1)
    _arch_band(p.vis, b, d["width"], d["sill"], d["top"] - d["width"] / 2, f, *inner)
    _arch_band(p.vis, b, w, gw["z0"], gw["spring"], f, *inner)
    hd = math.degrees(w / 2 / P.BASE_R)
    p.vis.add(arc_block(grid(b - hd, b + hd), gw["z0"] - 0.45, gw["z0"], *inner), mat="Stone")      # 창턱 띠
    p.vis.thin = True
    glass_sheet(p.vis, Surface(R=P.BASE_R, b_center=b), -w / 2, w / 2, gw["z0"], lambda s: gw["spring"] + math.sqrt(max(0.0, (w / 2) ** 2 - s * s)),
                -0.35, random.Random(20261203), mat="GlassClear", ss=[-w / 2 * math.cos(math.pi * k / 48) for k in range(49)])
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
    # 가운데는 원판이 앉는 자리(Q387) — 둘레 벽은 방 문 쪽 넷을 1.6 m 씩 튼다
    gaps = sorted(r["door"] % 360 for r in P.B1_ROOMS)
    half = math.degrees(0.8 / P.RUNE_ENGINE_R)
    for i, g in enumerate(gaps):
        nxt = gaps[(i + 1) % len(gaps)] + (360.0 if i == len(gaps) - 1 else 0.0)
        p.both(lambda k, a0=g + half, a1=nxt - half: wall_ring(k, P.RUNE_ENGINE_R - 0.4, P.RUNE_ENGINE_R, z, z + 1.0, (), mat="StoneIn", a0=a0, a1=a1))
    p.vis.add(ring_band(2.75, 3.1, z + 0.01, z + 0.03, 96), mat="Rune")
    return p.build()


# ─────────────── 대홀 · 중이층 · 14 m 천장 ───────────────

def hall_flights():
    """[(아래 방위, 위 방위, 아래 z, 위 z, (r0, r1))] — 지하 1층 줄 · 큰 계단(대홀 → 9 m) · 위층 계단(9 → 18 m)"""
    return [(a_bot, a_top, z_bot, z_top, rr) for _, a_bot, a_top, z_bot, z_top, rr in P.hall_flights()]


def build_hall():
    """다 안 대홀 셋째 배치(main 12-03 — 사용자 「기둥은 벽면을 따라 · 천장과 기둥이 곡선으로 이어지는 아치형」, 원화 int-hall-r3 · int-mezz-r2):
    홀로 선 기둥 0. 벽 기둥 여덟(바깥벽에서 3.5 m 내민 묶음 기둥 — 받침 · 앞 붙임 기둥 · 모서리 붙임 기둥 · 머리)이 볼트를 받는다:
    기둥 머리(12.45 m)에서 곡선 갈빗대(폭 = 앞 붙임 기둥 폭)가 둥근 구멍 테(r 8, 17 m)로, 기둥 사이 칸마다 둥근 천장(회랑 위 · 큰 창 위).
    회랑(9 m)은 벽 기둥 사이 발코니(난간 = 기둥 앞면 줄), 밑은 기둥 사이 아치(한 칸 한 아치). 회랑 길은 벽 기둥 아치 통로로 잇는다.
    큰 계단은 벽 기둥 앞면을 따라(밑 기둥 없음), 위층 계단은 서쪽 칸 바깥벽을 따라 남쪽으로 → 테라스."""
    p = Pair("Hall")
    vis, col = p.vis, p.col
    (b1_bot, b1_top, *_, b1_r), (g_bot, g_top, *_, g_r), (u_bot, u_top, *_, u_r) = hall_flights()
    br0, br1 = b1_r
    pc, pr, vt = P.PILLARS, P.PIER, P.VAULT
    piers = sorted(pc["bearings"])
    R0, R1 = P.PILLAR_R0, P.PILLAR_R1
    mz = P.MEZZ_Z
    oc = getattr(P, "OCULUS_R", P.WELL_R)
    # 대홀 바닥(지하 1층 천장) — 지하 1층 계단 구멍
    p.both(lambda k: slab_ring(k, P.DISC_HOLE_R, P.HALL_R, 0.0, P.SLAB_T, holes=[(br0, br1, min(b1_bot, b1_top), max(b1_bot, b1_top))], mat="Flagstone"))

    # ── 벽 기둥 ──
    hw_body = pc["size"] / 2
    gallery_bays = [(20.0, 155.0), P.STAIR_BAY]                       # 회랑이 걸린 칸 범위(동 · 서)
    def walk_through(b):                                               # 회랑 길이 지나는 벽 기둥(아치 통로)
        return any(abs(angdiff(b, e)) < 1.0 for e in (20.0, 65.0, 110.0, 340.0))
    ps = pr["passage"]
    sp, cap_h = vt["spring"], pr["cap_h"]
    for b in piers:
        def body(k, b=b):
            if walk_through(b):
                zt_ = mz - 0.02 if k is vis else mz                    # 회랑 나무 바닥과 같은 평면이면 통로 바닥이 지글거린다(12-03)
                prism_rz(k, b, hw_body, [(R0, 0.0), (R1 + 0.05, 0.0), (R1 + 0.05, zt_), (R0, zt_)])
                prism_rz(k, b, hw_body, [(R0, mz), (ps["r"][0], mz), (ps["r"][0], sp), (R0, sp)])          # 앞
                prism_rz(k, b, hw_body, [(ps["r"][1], mz), (R1 + 0.05, mz), (R1 + 0.05, sp), (ps["r"][1], sp)])   # 벽 쪽
                rc, rad = sum(ps["r"]) / 2, (ps["r"][1] - ps["r"][0]) / 2
                zc = mz + ps["spring"]
                n = 12
                for i in range(n):                                     # 통로 반원 위 · 머리까지
                    t0, t1 = math.pi * i / n, math.pi * (i + 1) / n
                    a0 = (rc - rad * math.cos(t0), zc + rad * math.sin(t0))
                    a1 = (rc - rad * math.cos(t1), zc + rad * math.sin(t1))
                    prism_rz(k, b, hw_body, [a0, a1, (a1[0], sp), (a0[0], sp)])
            else:
                prism_rz(k, b, hw_body, [(R0, 0.0), (R1 + 0.05, 0.0), (R1 + 0.05, sp), (R0, sp)])
            # 앞 붙임 기둥(받침 위 ~ 머리 밑) — 갈빗대와 같은 폭 · 같은 내밂
            prism_rz(k, b, pr["shaft_w"] / 2, [(R0 - pr["shaft_proud"], pr["base_h"]), (R0, pr["base_h"]), (R0, sp - cap_h), (R0 - pr["shaft_proud"], sp - cap_h)])
            # 받침
            prism_rz(k, b, hw_body + pr["base_proud"], [(R0 - pr["shaft_proud"] - pr["base_proud"], 0.0), (R0 + 0.3, 0.0), (R0 + 0.3, pr["base_h"]),
                                                        (R0 - pr["shaft_proud"] - pr["base_proud"], pr["base_h"])])
        p.both(body)
        # 모서리 붙임 기둥 · 머리(보이는 것만)
        c = pr["corner"]
        for s in (-1, 1):
            prism_rz(vis, b, c / 2, [(R0 - c * 0.6, pr["base_h"]), (R0 + 0.05, pr["base_h"]), (R0 + 0.05, sp - cap_h), (R0 - c * 0.6, sp - cap_h)],
                     shift=s * (hw_body - c / 2 + 0.02))          # 몸 옆면보다 2 cm 밖(같은 평면이 겹치지 않게)
        prism_rz(vis, b, pr["cap_w"] / 2, [(R0 - pr["cap_proud"], sp - cap_h), (R0 + 0.3, sp - cap_h), (R0 + 0.3, sp), (R0 - pr["cap_proud"], sp)])

    # ── 회랑 밑 아치(벽 기둥 사이, 한 칸 한 아치) ──
    r_ar = R0 + P.ARCADE_T
    hw_deg = math.degrees(hw_body / r_ar)
    for a0, a1 in gallery_bays:
        ops = []
        for k in range(len(piers)):
            q0, q1 = piers[k], piers[(k + 1) % len(piers)] + (360.0 if k == len(piers) - 1 else 0.0)
            if q0 >= a0 - 0.1 and q1 <= a1 + 0.1:
                w = math.radians(q1 - q0 - 2 * hw_deg) * r_ar
                sp_a = P.ARCADE_SPRING          # 타원 아치(넓은 칸도 꼭대기 · 시작 높이가 같다 — 한 칸 한 아치)
                ops.append(dict(b=(q0 + q1) / 2, w=w, z0=-0.1, spring=sp_a, rise=P.ARCADE_CROWN - sp_a))
        p.both(lambda k, a0=a0, a1=a1, ops=ops: wall_ring(k, R0, r_ar, 0.0, mz - P.SLAB_T, ops, mat="Stone", a0=a0, a1=a1))

    # ── 볼트(보이는 것만 — 머리 위 12.45 m 넘어 걷기와 무관) ──
    u_open = u_bot + (u_top - u_bot) * (P.BASE_TOP - P.SLAB_T - 2.7 - mz) / (P.BASE_TOP - mz)     # 머리 높이 2.7 m(캡슐 + 여유) — 테라스 바닥을 여는 곳
    vh = tuple(sorted((u_top + (-0.3 if u_top < u_bot else 0.3), u_open + (1.5 if u_top < u_bot else -1.5))))   # 볼트 구멍(바닥 구멍보다 1.5° 더 — 볼트 밑 머리 높이)
    _vault(vis, piers, vh, u_r)
    # 갈빗대: 벽 기둥 머리 → 둥근 구멍 테 — 앞 붙임 기둥 앞면(r 20 − 0.35)에서 접선이 이어진다
    # 두 켜(main 12-03 「갈빗대가 약하다 — 기둥과 같은 급으로」): 안 켜 = 앞 붙임 기둥 폭 · 내밂, 바깥 켜 = 벽 기둥 몸 폭
    n = 24
    rb = P.RIBS
    for b in piers:
        prof = [_vault_profile(sp, th) for th in [math.pi / 2 * i / n for i in range(n + 1)]]
        for hw_, pp in ((rb["width"] / 2, pr["shaft_proud"]), (rb["outer_w"] / 2, rb["outer_proud"])):
            dd = vt["rib_depth"] - pr["shaft_proud"]
            for i in range(n):
                (r0_, z0_, nr0, nz0), (r1_, z1_, nr1, nz1) = prof[i], prof[i + 1]
                prism_rz(vis, b, hw_, [(r0_ + nr0 * pp, z0_ + nz0 * pp), (r1_ + nr1 * pp, z1_ + nz1 * pp),
                                       (r1_ - nr1 * dd, z1_ - nz1 * dd), (r0_ - nr0 * dd, z0_ - nz0 * dd)])
    _bay_arches(vis, piers)
    zt = P.BASE_TOP - P.SLAB_T
    vis.add(ring_band(oc, oc + 1.4, vt["crown"] - pr["shaft_proud"] - 0.3, zt, 128), mat="Stone")       # 둥근 구멍 테(갈빗대가 닿는다)

    # ── 지하 1층 계단(바닥 구멍) + 둘레 난간 ──
    flight(vis, col, br0, br1, b1_bot, b1_top, P.B1_Z, 0.0)
    lo, hi = sorted((b1_bot, b1_top))
    for k in (vis, col):
        rail_arc(k, br0 - RAIL_T / 2, lo, hi, 0.0)
        rail_arc(k, br1 + RAIL_T / 2, lo, hi, 0.0)
        radial_wall(k, br0 - RAIL_T, br1 + RAIL_T, max(b1_bot, b1_top) + 0.6, 0.0, RAIL_H, t=RAIL_T)
    # ── 큰 계단(대홀 → 9 m): 벽 기둥 앞면을 따라 → 계단참이 회랑 난간 틈에 붙는다 ──
    g0, g1 = g_r
    flight(vis, col, g0, g1, g_bot, g_top, 0.0, mz, z_floor=0.0)
    la0, la1 = P.MEZZ_LANDING
    for k in (vis, col):
        k.add(arc_block(grid(la0, la1), mz - P.STAIR_MASS["soffit"], mz, g0 - 0.12, g1 + 0.12), mat="StoneIn")    # 계단참도 계단과 같은 두께
        rail_arc(k, g0 + RAIL_T / 2, la0, la1, mz, gaps=[P.DISC_GALLERY_GAP])      # 원판의 긴 빛 다리가 걸리는 틈(Q387)
        rail_arc(k, g1 - RAIL_T / 2, la0, la1, mz, gaps=[P.MEZZ_BRIDGE])
        radial_wall(k, g0, g1, la0 + 0.6, mz, mz + RAIL_H, t=RAIL_T)
        k.add(arc_block(grid(*P.MEZZ_BRIDGE, 0.5), mz - 0.5, mz, g1 - 0.05, R0 + 0.05), mat="StoneIn")
        for b in P.MEZZ_BRIDGE:
            s = 1 if b == P.MEZZ_BRIDGE[0] else -1
            radial_wall(k, g1 - 0.1, R0 + 0.1, b + s * 0.4, mz, mz + RAIL_H, t=RAIL_T)
    # ── 회랑(9 m): 동쪽 칸(20 ~ 155°) · 서쪽 칸(275 ~ 340°) · 정문 칸 위 얇은 다리 ──
    eb = P.ENTRY_BRIDGE
    hw_pier_deg = math.degrees(hw_body / R0)
    door_hole = (R0 - 0.01, eb["r"][0], 340.0 + hw_pier_deg, 380.0 - hw_pier_deg)
    for k in (vis, col):
        slab_ring(k, R0, P.HALL_R, mz, P.SLAB_T, a0=P.STAIR_BAY[0], a1=155.0 + 360.0, holes=[door_hole], mat="Wood")
        rail_arc(k, R0 + RAIL_T / 2, 20.0, 155.0, mz, gaps=[P.MEZZ_BRIDGE])
        rail_arc(k, R0 + RAIL_T / 2, P.STAIR_BAY[0], P.STAIR_BAY[1], mz)
        rail_arc(k, eb["r"][0] + RAIL_T / 2, 340.0 + hw_pier_deg - 0.5, 380.0 - hw_pier_deg + 0.5, mz)
    # ── 위층 계단(9 → 18 m): 서쪽 칸 바깥벽을 따라 남쪽으로 — 머리 높이를 못 지키는 곳부터 천장(테라스 바닥)을 연다 ──
    u0, u1 = u_r
    flight(vis, col, u0, u1, u_bot, u_top, mz, P.BASE_TOP, rails=("in",), z_floor=mz)
    h_lo, h_hi = sorted((u_open, u_top + (0.3 if u_top > u_bot else -0.3)))
    top_hole = (u0 - 0.05, u1 + 0.05, h_lo, h_hi)
    # 거실과 테라스가 한 바닥 — 줄눈 있는 판석(민무늬 회색 판은 하늘빛만 받는 그늘에서 푸른 카펫처럼 보였다)
    p.both(lambda k: slab_ring(k, oc, P.BASE_R, P.BASE_TOP, P.SLAB_T, holes=[top_hole], mat="TerracePave", uv_offset=(0.0, 0.0)))
    for k in (vis, col):                              # 테라스 위 계단 구멍 둘레 난간(나오는 쪽 끝은 튼다)
        rail_arc(k, u0 - 0.05 - RAIL_T / 2, h_lo, h_hi, P.BASE_TOP)
        rail_arc(k, u1 + 0.05 + RAIL_T / 2, h_lo, h_hi, P.BASE_TOP)
        radial_wall(k, u0 - 0.2, u1 + 0.2, u_open + (-0.3 if u_top > u_bot else 0.3), P.BASE_TOP, P.BASE_TOP + RAIL_H, t=RAIL_T)
    if oc > P.WELL_R + 0.1 and not getattr(P, "LOUNGE", None):     # 우물 계단참(북) → 거실 발코니 다리(LOUNGE 가 있으면 kit_tower3_lounge 가 짓는다)
        lb, _lh = P.well_landing(P.BASE_TOP)
        hd = 8.0
        for k in (vis, col):
            k.add(arc_block(grid(lb - hd, lb + hd, 1.0), P.BASE_TOP - 0.45, P.BASE_TOP, P.WELL_STAIR_R[1] - 0.05, oc + 0.05), mat="StoneIn")
            for s in (-1, 1):
                radial_wall(k, P.WELL_STAIR_R[1], oc, lb + s * (hd - 0.6), P.BASE_TOP, P.BASE_TOP + RAIL_H, t=RAIL_T)
    return p.build()


def prism_rz(kit, b, half_w, pts, mat="Stone", shift=0.0):
    """방위 b 의 (r, z) 평면 볼록 다각형을 그 방위에 수직(가로)으로 ±half_w 밀어 낸 덩이(벽 기둥 · 갈빗대 · 통로 아치). shift = 가로로 옮김"""
    u = pol(1.0, b)
    v = Vector((-u.y, u.x, 0.0))
    bm = bmesh.new()
    lo = [bm.verts.new(pol(r, b, z) + v * (shift - half_w)) for r, z in pts]
    hi = [bm.verts.new(pol(r, b, z) + v * (shift + half_w)) for r, z in pts]
    n = len(pts)
    bm.faces.new(lo)
    bm.faces.new(list(reversed(hi)))
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((lo[i], lo[j], hi[j], hi[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    kit.add(bm, mat=mat)


def _vault_profile(zs, th):
    """볼트 단면(방위 하나): 벽 기둥 앞면(r 20, 높이 zs)에서 둥근 구멍 테(r 8, crown)까지 1/4 타원. th = 0(시작) ~ π/2(테).
    (r, z, 홀 쪽 아래로 향한 법선 r, z)"""
    vt = P.VAULT
    a, h = P.PILLAR_R0 - P.OCULUS_R, vt["crown"] - zs
    r = P.OCULUS_R + a * math.cos(th)
    z = zs + h * math.sin(th)
    tr, tz = -a * math.sin(th), h * math.cos(th)
    L = math.hypot(tr, tz) or 1.0
    nr, nz = -tz / L, tr / L                 # 접선을 돌린 것 — 시작에서 (−1, 0) = 홀 쪽, 테에서 (0, −1) = 아래
    return r, z, nr, nz


def _bay_spring(a, piers):
    """방위 a 의 볼트 시작 높이 — 벽 기둥 위는 머리 높이, 칸 안은 칸 둥근 천장(반 타원)"""
    vt = P.VAULT
    hw = math.degrees(P.PILLARS["size"] / 2 / P.PILLAR_R0)
    for k in range(len(piers)):
        q0, q1 = piers[k], piers[(k + 1) % len(piers)] + (360.0 if k == len(piers) - 1 else 0.0)
        for aa in (a, a + 360.0):
            if q0 <= aa <= q1:
                half = (q1 - q0) / 2 - hw
                u = (aa - (q0 + q1) / 2) / half
                if abs(u) >= 1.0:
                    return vt["spring"]
                return vt["spring"] + (vt["bay_crown"] - vt["spring"]) * math.sqrt(1.0 - u * u)
    return vt["spring"]


def _bay_arches(kit, piers):
    """칸 사이 가로 아치(벽 기둥 머리 ↔ 다음 벽 기둥 머리): 칸 둥근 천장 앞 가장자리를 따라 도는 띠 — 앞면 = 붙임 기둥 앞면 줄,
    밑(속 테)은 기둥 머리 12.45 → 칸 꼭대기 − 깊이. 갈빗대와 같은 무게로(main 12-03)"""
    vt, ba = P.VAULT, P.BAY_ARCH
    hw = math.degrees(P.PILLARS["size"] / 2 / P.PILLAR_R0)
    for k in range(len(piers)):
        q0, q1 = piers[k], piers[(k + 1) % len(piers)] + (360.0 if k == len(piers) - 1 else 0.0)
        mid, half = (q0 + q1) / 2, (q1 - q0) / 2 - hw
        m = 32
        us = [math.sin(-math.pi / 2 + math.pi * i / m) for i in range(m + 1)]
        for ua, ub in zip(us[:-1], us[1:]):
            zi_a = vt["spring"] + (vt["bay_crown"] - ba["depth"] - vt["spring"]) * math.sqrt(max(0.0, 1 - ua * ua))
            zi_b = vt["spring"] + (vt["bay_crown"] - ba["depth"] - vt["spring"]) * math.sqrt(max(0.0, 1 - ub * ub))
            aa, ab = mid + half * ua, mid + half * ub
            kit.add(_slant_block(aa, ab, zi_a, zi_b, _bay_spring(aa % 360.0, piers) + 0.3, _bay_spring(ab % 360.0, piers) + 0.3,
                                 lambda z: ba["front"], lambda z: ba["back"]), mat="Stone")


def _vault(kit, piers, vh, u_r):
    """볼트 밑면(한 겹 — 위는 거실 바닥이라 보이지 않는다): 칸 둥근 천장(r 20 ~ 23.5) + 기둥 머리 → 둥근 구멍 테 돔.
    방위는 칸마다 사인 간격(벽 기둥 곁 세운 곡면에 촘촘), 위층 계단이 지나는 곳은 뚫는다"""
    vt = P.VAULT
    hw = math.degrees(P.PILLARS["size"] / 2 / P.PILLAR_R0)
    angs = []
    for k in range(len(piers)):
        q0, q1 = piers[k], piers[(k + 1) % len(piers)] + (360.0 if k == len(piers) - 1 else 0.0)
        mid, half = (q0 + q1) / 2, (q1 - q0) / 2 - hw
        angs += [q0 - hw + 2 * hw * i / 3 for i in range(3)]
        m = 28
        angs += [mid + half * math.sin(-math.pi / 2 + math.pi * i / m) for i in range(m)]
    angs += list(vh)
    angs = sorted(set(round(a % 360.0, 5) for a in angs))
    angs.append(angs[0] + 360.0)
    rs = [P.HALL_R + 0.05, 22.6, 21.6, P.PILLAR_R0 + 0.3]
    ths = [math.pi / 2 * i / 20 for i in range(21)]
    h_r0 = u_r[0] - 0.3                       # 볼트 구멍 안쪽 가장자리(rs 의 마지막 = 20.3)

    def hole(a, r):
        return vh[0] <= a % 360.0 <= vh[1] and r >= h_r0
    def pt(a, j):
        zs = _bay_spring(a, piers)
        if j < len(rs):
            return pol(rs[j], a, zs)
        r, z, _, _ = _vault_profile(zs, ths[j - len(rs) + 1])
        return pol(r, a, z)

    nj = len(rs) + len(ths) - 1
    bm = bmesh.new()
    grid_v = [[bm.verts.new(pt(a, j)) for j in range(nj)] for a in angs]
    for i in range(len(angs) - 1):
        for j in range(nj - 1):
            q = (grid_v[i][j], grid_v[i + 1][j], grid_v[i + 1][j + 1], grid_v[i][j + 1])
            c = sum((v.co for v in q), Vector()) / 4
            rc = math.hypot(c.x, c.y)
            ac = math.degrees(math.atan2(-c.y, c.x)) % 360.0
            if hole(ac, rc):
                continue
            nrm = (q[1].co - q[0].co).cross(q[3].co - q[0].co)
            bm.faces.new(q if nrm.z < 0 else tuple(reversed(q)))
    loose = [v for v in bm.verts if not v.link_faces]
    bmesh.ops.delete(bm, geom=loose, context="VERTS")
    kit.add(bm, mat="Stone")
    # 구멍 둘레 막이(볼트 면 → 테라스 바닥 밑 17.6) — 위층 계단에서 올려다볼 때 볼트 뒤가 비어 보이지 않게
    zt = P.BASE_TOP - P.SLAB_T
    a_steps = grid(vh[0], vh[1], 1.0)
    for s, e in zip(a_steps[:-1], a_steps[1:]):
        zs_s, zs_e = _bay_spring(s, piers), _bay_spring(e, piers)
        kit.add(_slant_block(s, e, zs_s - 0.05, zs_e - 0.05, zt, zt, lambda z: h_r0 - 0.15, lambda z: h_r0), mat="Stone")
    for b in vh:
        zs = _bay_spring(b, piers)
        radial_wall(kit, h_r0 - 0.15, P.HALL_R + 0.05, b, zs - 0.05, zt, t=0.15, mat="Stone")


# ─────────────── 몸 층(14 ~ 64 m) ───────────────

def build_level(lid, z, rooms):
    p = Pair(f"Level_{lid}")
    zt = z + P.FLOOR_H if lid != "S64" else P.GALLERY_FLOOR
    if lid == "S14" and getattr(P, "LOUNGE", None):    # 거실층은 구조가 따로(벽 기둥 · 곡선 천장 · 큰 아치 문 · 다리)
        import kit_tower3_lounge
        kit_tower3_lounge.build(p)
        lb, lh = P.well_landing(z)
        _landing(p, z, lb, lh, first=True, last=False)
        _well_stairs(p, z)
        return p.build()
    if lid == "S19" and getattr(P, "DORM", None):      # 기숙사층도 구조가 따로(갈빗대 천장 · 침대 칸)
        import kit_tower3_dorm
        p.both(lambda k: slab_ring(k, P.WELL_R, P.r_in(z) + 0.3, z, P.SLAB_T - 0.01, mat="Flagstone"))      # 벽 속까지만(벽 바깥면 · 밑면과 겹치지 않게)
        kit_tower3_dorm.build(p)
        lb, lh = P.well_landing(z)
        p.both(lambda k: rail_arc(k, P.WELL_R + RAIL_T / 2, 0.0, 360.0, z, gaps=[(lb - lh, lb + lh)]))
        _landing(p, z, lb, lh, first=False, last=False)
        _well_stairs(p, z)
        return p.build()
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
    curved = z < P.FLARE_TOP and P.TAPER != "linear"     # 곧은 빗면은 한 조각으로 정확하다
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
    _well_stairs(p, z)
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


def _well_stairs(p, z):
    """우물 안 계단: 이 층 → 다음 층"""
    for lo, hi, a0, a1 in P.well_flights():
        if abs(lo - z) < 1e-6:
            flight(p.vis, p.col, *P.WELL_STAIR_R, a0, a1, lo, hi)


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
    c = pol(bt["c"], bt["bearing"])
    C = T(c.x, c.y, 0)
    floor_z = P.LEVEL_Z[bt.get("level", "S59")]
    for k in (p.vis, p.col):
        if bt["z0"] > P.BASE_TOP + 0.5:               # 몸에 매달린 망루는 받침 원뿔 · 바닥(다 안은 테라스 위에 서고 바닥도 테라스 바닥 그대로 — 따로 깔면 같은 높이에서 지글거린다)
            k.add(lathe([(0.3, bt["z0"] - 2.5), (bt["r"], bt["z0"]), (0.0, bt["z0"])], 48), C, "Stone")
            k.add(cylinder(bt["r"] - 0.1, 0.4, 48), C @ T(0, 0, floor_z - 0.4), "Flagstone")
    # 둥근 벽: 몸 벽 속에서 시작해 몸 벽 속에서 끝난다 — 몸이 위로 가늘어지는 만큼 높이마다 더 감싼다(한 각으로 두면 위쪽에서 몸과 벌어진다, 12-03)
    theta_in = -math.radians(bt["bearing"] + 180.0)   # 망루 가운데에서 탑 가운데 쪽(블렌더 각 = −방위)
    cr = bt["c"]
    zt = min(P.FLARE_TOP, bt["z1"] - 1.0)
    zs = [bt["z0"] + 1.0 * i for i in range(int(zt - bt["z0"]) + 1)] + [bt["z1"]]
    for za, zb in zip(zs[:-1], zs[1:]):
        body = P.r_out(za) - 0.45
        ph = math.acos(max(-1.0, min(1.0, (cr * cr + bt["r"] ** 2 - body * body) / (2 * cr * bt["r"]))))
        for k in (p.vis, p.col):
            k.add(lathe([(bt["r"] - 0.3, za), (bt["r"], za), (bt["r"], zb), (bt["r"] - 0.3, zb), (bt["r"] - 0.3, za)], 40, arc=2 * (math.pi - ph), start=theta_in + ph), C, "Stone")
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
    z0, z1 = P.B1_Z, P.ARMIL_Z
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
    # 대홀 바닥 구멍 덮개(원판이 다른 층에 있을 때) — 윗면 0
    cover = Kit("SM_Tower3_DiscCover")
    cover.add(cylinder(P.DISC_HOLE_R - 0.01, 0.1, 96), T(0, 0, -0.1), "Flagstone")
    # 위 · 아래 버튼(Q387): 놋쇠 기둥 + 둥근 돌 판 + 빛나는 ▲ / ▼. 로컬 −X = 원판 가운데 쪽
    def button(name, up):
        b = Kit(name)
        b.add(cylinder(0.14, 0.05, 24), T(0, 0, 0), "Brass")
        b.add(cylinder(0.045, 1.0, 16), T(0, 0, 0.04), "Brass")
        face = T(0, 0, 1.2) @ Matrix.Rotation(math.radians(90), 4, "Y")
        b.add(cylinder(0.22, 0.06, 40, center_z=True), face, "Brass")
        b.add(cylinder(0.19, 0.08, 40, center_z=True), face, "StoneDark")
        s = 1 if up else -1
        bm = bmesh.new()
        tri = [(-0.12, -0.08 * s), (0.12, -0.08 * s), (0.0, 0.13 * s)]
        lo = [bm.verts.new((-0.055, y, 1.2 + z)) for y, z in tri]
        hi = [bm.verts.new((0.055, y, 1.2 + z)) for y, z in tri]
        bm.faces.new(lo)
        bm.faces.new(list(reversed(hi)))
        for i in range(3):
            j = (i + 1) % 3
            bm.faces.new((lo[i], lo[j], hi[j], hi[i]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        b.add(bm, mat="Rune")
        return b.build()
    return [kit.build(), bridge.build(), gate.build(), cover.build(), button("SM_Tower3_DiscButtonUp", True), button("SM_Tower3_DiscButtonDown", False)]


def build_all():
    set_stone_detail(0)
    objs = []
    objs += build_base()
    from kit_tower3_stone import build_base_stone
    objs += build_base_stone()                        # 2b 차례 1 — 기단 바깥 돌(보이는 것만)
    objs += build_b1()
    objs += build_hall()
    for lid, z, _ko, rooms in P.LEVELS:
        objs += build_level(lid, z, rooms)
    objs += build_top()
    objs += [build_rings(), build_magic_circle(), build_light_pillar()]
    objs += build_disc()
    return objs
