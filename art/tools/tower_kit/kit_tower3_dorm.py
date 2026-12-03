# -*- coding: utf-8 -*-
"""23 m 기숙사층(S19) 구조 — 대홀 · 거실과 같은 말로: 홀로 선 기둥 0, 바깥벽 까치발 → 곡선 갈빗대 → 안쪽 벽.

평면 값은 tower3_plan.DORM(안 둘: DORM_DRAFTS). 없으면 kit_tower3.build_level 이 옛 뼈대(네모 창 · 평평한 천장)를 짓는다.
원화 int-dorm-r2: 굽은 바깥벽에 머리를 둔 침대 칸 · 칸마다 작은 아치 창 · 낮은 나무 칸막이와 커튼 · 아치 문 너머 우물 빛기둥.
"""
import math

import bmesh
from kit_common import ring_band
from mathutils import Vector

import kit_tower3 as K
import tower3_plan as P
from kit_tower3_lounge import arch_ring

pol, grid, prism_rz = K.pol, K.grid, K.prism_rz
Z = P.LEVEL_Z["S19"]
ZT = Z + P.FLOOR_H
RREF = P.r_out((Z - P.SLAB_T + ZT - P.SLAB_T) / 2)      # wall_ring 이 구멍 각을 재는 반지름


def wall_r(dz):
    return P.r_in(Z + dz)


def ribs():
    d = P.DORM
    return [(d["off"] + d["step"] * k) % 360.0 for k in range(int(round(360.0 / d["step"])))]


def windows():
    """칸마다 작은 아치 창 — 망루가 붙은 곳은 뺀다(망루는 밖에서 벽에 붙어 선다)"""
    w, bt = P.DORM["win"], P.BARTIZAN
    half = math.degrees((bt["r"] + w["w"] / 2 + 0.2) / bt["c"])
    out = []
    for b in ribs():
        a = (b + P.DORM["step"] / 2) % 360.0
        if abs(K.angdiff(a, bt["bearing"])) > half:
            out.append(dict(b=a, w=w["w"], z0=Z + w["z0"], spring=Z + w["spring"], rise=w["rise"]))
    return out


def doors():
    d = P.DORM["door"]
    return [dict(b=b % 360.0, w=d["w"] if rid.startswith("Dorm") else P.DOOR_W, z0=Z - 0.2, spring=Z + d["spring"], rise=d["rise"] if rid.startswith("Dorm") else P.DOOR_W / 2)
            for rid, (_a0, _a1, b) in P.DORM["rooms"].items()]


def profile(t):
    """천장 단면: 바깥벽(spring) → 안쪽 벽(crown) 1/4 타원. (r, z, 방 쪽 법선 r, z)"""
    d = P.DORM
    a, h = wall_r(d["spring"]) + 0.03 - d["ring_r"], d["crown"] - d["spring"]
    r, z = d["ring_r"] + a * math.cos(t), d["spring"] + h * math.sin(t)
    tr, tz = -a * math.sin(t), h * math.cos(t)
    n = math.hypot(tr, tz) or 1.0
    return r, Z + z, -tz / n, tr / n


def ceiling(vis):
    """굽은 천장(한 겹 — 위는 연금실 바닥이라 안 보인다) · 바깥벽 띠돌림 · 안쪽 벽 띠돌림"""
    d = P.DORM
    ts = [math.pi / 2 * i / 14 for i in range(15)]
    angs = [2.5 * i for i in range(145)]
    bm = bmesh.new()
    rows = [[bm.verts.new(pol(r, a, z)) for r, z, _, _ in (profile(t) for t in ts)] for a in angs]
    for i in range(len(angs) - 1):
        for j in range(len(ts) - 1):
            q = (rows[i][j], rows[i + 1][j], rows[i + 1][j + 1], rows[i][j + 1])
            nrm = (q[2].co - q[0].co).cross(q[3].co - q[1].co)
            bm.faces.new(q if nrm.z < 0 else tuple(reversed(q)))
    vis.add(bm, mat="Stone")
    R = wall_r(d["spring"])
    vis.add(ring_band(R - 0.13, R + 0.25, Z + d["spring"] - d["cornice"], Z + d["spring"], 144), mat="Stone")
    vis.add(ring_band(R - 0.07, R + 0.25, Z + d["spring"] - d["cornice"] - 0.09, Z + d["spring"] - d["cornice"], 144), mat="Stone")
    vis.add(ring_band(P.ROOM_R0 + 0.2, d["ring_r"] + 0.22, Z + d["crown"] - 0.25, ZT - P.SLAB_T - 0.02, 96), mat="Stone")


def rib_arcs(vis):
    """벽 까치발에서 일어나 안쪽 벽 띠돌림으로 휘는 갈빗대 — 바닥에 닿는 기둥이 없어 침대 칸이 좁아지지 않는다"""
    d = P.DORM
    R, sp, n = wall_r(d["spring"]), Z + d["spring"], 16
    hw, pp = d["rib_w"] / 2, d["rib"]
    prof = [profile(math.pi / 2 * i / n) for i in range(n + 1)]
    for b in ribs():
        prism_rz(vis, b, hw + 0.06, [(R - pp - 0.1, sp - 0.14), (R + 0.2, sp - 0.14), (R + 0.2, sp + 0.04), (R - pp - 0.1, sp + 0.04)])
        prism_rz(vis, b, hw, [(R - pp - 0.02, sp - 0.14), (R + 0.2, sp - 0.14), (R + 0.2, sp - d["corbel"]), (R - 0.04, sp - d["corbel"]), (R - pp * 0.7, sp - d["corbel"] * 0.62)])
        for (r0, za, nr0, nz0), (r1, zb, nr1, nz1) in zip(prof[:-1], prof[1:]):
            prism_rz(vis, b, hw, [(r0 + nr0 * pp, za + nz0 * pp), (r1 + nr1 * pp, zb + nz1 * pp), (r1 - nr1 * 0.08, zb - nz1 * 0.08), (r0 - nr0 * 0.08, za - nz0 * 0.08)])


def frames(vis):
    for o in windows():
        arch_ring(vis, o, 0.24, lambda z: P.r_out(z) - 0.1, lambda z: P.r_out(z) + 0.08, R=RREF, floor=Z)
        arch_ring(vis, o, 0.2, lambda z: P.r_in(z) - 0.07, lambda z: P.r_in(z) + 0.1, R=RREF, floor=Z)
        h = math.degrees((o["w"] / 2 + 0.28) / RREF)                 # 창턱(안 · 밖)
        vis.add(K.arc_block(grid(o["b"] - h, o["b"] + h, 1.0), o["z0"] - 0.1, o["z0"] + 0.02, P.r_in(o["z0"]) - 0.12, P.r_in(o["z0"]) + 0.3), mat="Stone")
        vis.add(K.arc_block(grid(o["b"] - h, o["b"] + h, 1.0), o["z0"] - 0.12, o["z0"] + 0.02, P.r_out(o["z0"]) - 0.3, P.r_out(o["z0"]) + 0.14), mat="Stone")
    r0, r1 = P.ROOM_R0, P.ROOM_R0 + 0.3
    for o in doors():
        arch_ring(vis, o, 0.26, lambda z: r1 - 0.08, lambda z: r1 + 0.09, R=r1, floor=Z)
        arch_ring(vis, o, 0.26, lambda z: r0 - 0.09, lambda z: r0 + 0.08, R=r1, floor=Z)


def glass(vis):
    """맑은 유리 한 장 · 놋쇠 살(세로 하나 · 가로 둘)"""
    vis.thin = True
    for o in windows():
        hw, n, b = o["w"] / 2, 16, o["b"]
        xs = [-hw * math.cos(math.pi * i / n) for i in range(n + 1)]
        top = lambda x: o["spring"] + o["rise"] * math.sqrt(max(0.0, 1.0 - (x / hw) ** 2))
        at = lambda x, z: pol(P.r_out(z) - 0.4, b + math.degrees(x / RREF), z)
        bm = bmesh.new()
        rows = [[bm.verts.new(at(x, z)) for x in xs] for z in (o["z0"], o["spring"])] + [[bm.verts.new(at(x, max(top(x), o["spring"] + 0.005))) for x in xs]]
        for lo, up in zip(rows[:-1], rows[1:]):
            for i in range(n):
                bm.faces.new((lo[i], lo[i + 1], up[i + 1], up[i]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        vis.add(bm, mat="GlassClear")
        q0, q1 = (lambda z: P.r_out(z) - 0.425), (lambda z: P.r_out(z) - 0.375)
        dg = lambda x: math.degrees(x / RREF)
        vis.add(K._slant_block(b - dg(0.02), b + dg(0.02), o["z0"], o["z0"], top(0.0), top(0.0), q0, q1), mat="Brass")
        for z in (o["spring"], (o["z0"] + o["spring"]) / 2):
            vis.add(K._slant_block(b - dg(hw), b + dg(hw), z - 0.018, z - 0.018, z + 0.018, z + 0.018, q0, q1), mat="Brass")
    vis.thin = False


def walls(p):
    """바깥벽(작은 창) · 안쪽 벽(아치 문) · 방 사이 벽 · 열어 둔 문짝"""
    p.both(lambda k: K.wall_ring(k, P.r_in, P.r_out, Z - P.SLAB_T, ZT - P.SLAB_T, windows(), mat="Stone"))
    p.both(lambda k: K.wall_ring(k, P.ROOM_R0, P.ROOM_R0 + 0.3, Z, ZT - P.SLAB_T, doors(), mat="StoneIn"))
    for _rid, (a0, _a1, _b) in P.DORM["rooms"].items():
        p.both(lambda k, b=a0 % 360: K.radial_wall(k, P.ROOM_R0 + 0.25, wall_r(2.5) + 0.08, b, Z, ZT - P.SLAB_T, t=0.3))
    d = P.DORM["door"]
    r1 = P.ROOM_R0 + 0.3
    for rid, s in (("Dorm1", 1), ("Dorm2", -1)):                    # 문짝은 침대 반대쪽으로 활짝 열려 안쪽 벽 곁에 선다
        b = P.DORM["rooms"][rid][2] + s * math.degrees((d["w"] / 2 + 0.2) / r1)
        h, u = pol(r1 + 0.1, b, Z + 0.02), pol(1.0, b)
        v = Vector((-u.y, u.x, 0.0)) * -s                           # 벽을 따라 침대 반대쪽(블렌더 y 는 방위와 반대로 돈다)
        dr, w = (v * math.cos(math.radians(22)) + u * math.sin(math.radians(22))), d["w"] - 0.05
        nrm = Vector((-dr.y, dr.x, 0.0))

        def leaf(k, pts, t, mat):
            bm = bmesh.new()
            f = [[bm.verts.new(h + dr * x + Vector((0, 0, zz)) + nrm * o) for x, zz in pts] for o in (-t / 2, t / 2)]
            bm.faces.new(f[0])
            bm.faces.new(list(reversed(f[1])))
            for i in range(len(pts)):
                m = (i + 1) % len(pts)
                bm.faces.new((f[0][i], f[0][m], f[1][m], f[1][i]))
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
            k.add(bm, mat=mat)
        arc = [(w / 2 + w / 2 * math.cos(t), d["spring"] + d["rise"] * 0.97 * math.sin(t)) for t in [math.pi * i / 16 for i in range(17)]]
        p.both(lambda k: leaf(k, [(0.0, 0.0), (w, 0.0)] + arc, 0.07, "Wood"))
        for zz in (0.45, 1.75):
            leaf(p.vis, [(0.0, zz), (w * 0.8, zz), (w * 0.8, zz + 0.07), (0.0, zz + 0.07)], 0.1, "Brass")


def bed_edges():
    """침대 칸 양옆 방위 묶음 [(기숙사 1 의 칸막이들), (기숙사 2)]"""
    st = P.DORM["step"]
    out = []
    for grp in (P.DORM["beds"][:4], P.DORM["beds"][4:]):
        lo, hi = min(grp), max(grp)
        out.append([lo - st / 2 + st * k for k in range(int(round((hi - lo) / st)) + 2)])
    return out


def curtain(vis, r, b, h0, h1):
    """한쪽으로 묶어 둔 커튼 — 위는 레일에 주름으로 걸리고 허리에서 묶인다"""
    c, rows = pol(r, b), []
    u = pol(1.0, b)
    v = (-u.y, u.x)
    n = 28
    bm = bmesh.new()
    for i in range(13):
        t = i / 12
        z = h1 + (h0 - h1) * t
        tie = math.exp(-((t - 0.56) / 0.16) ** 2)
        w = 0.36 * (1 - 0.62 * tie) * (1.0 + 0.12 * t)
        dpt = 0.09 * (1 - 0.35 * tie)
        ring = []
        for k in range(n):
            a = 2 * math.pi * k / n
            f = 1.0 + 0.2 * math.sin(7 * a + 0.8 * t)
            x, y = w * 0.5 * math.cos(a) * (1 + 0.05 * math.sin(5 * a)), dpt * math.sin(a) * f
            ring.append(bm.verts.new((c.x + u.x * y + v[0] * x, c.y + u.y * y + v[1] * x, z)))
        rows.append(ring)
    for lo, up in zip(rows[:-1], rows[1:]):
        for k in range(n):
            m = (k + 1) % n
            bm.faces.new((lo[k], lo[m], up[m], up[k]))
    bm.faces.new(rows[0])
    bm.faces.new(list(reversed(rows[-1])))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    vis.add(bm, mat="Banner", smooth=True)


def bays(p):
    """침대 칸: 나무 기둥(침대 발치 줄) · 휘어 내려오는 버팀목 · 낮은 판벽 · 놋쇠 커튼 레일 · 커튼 · 벽 선반"""
    d = P.DORM
    f = wall_r(0.0) - d["post"]                                      # 기둥 줄(침대 발치)
    H, RH = d["post_h"], Z + d["rail_h"]
    for edges in bed_edges():
        for b in edges:
            def post(k, b=b):
                prism_rz(k, b, 0.08, [(f - 0.08, Z), (f + 0.08, Z), (f + 0.08, Z + H), (f - 0.08, Z + H)], mat="Wood")
                prism_rz(k, b, 0.035, [(f + 0.07, Z), (wall_r(0.0) + 0.05, Z), (wall_r(1.15) + 0.05, Z + 1.15), (f + 0.07, Z + 1.15)], mat="Wood")     # 낮은 판벽
            p.both(post)
            prism_rz(p.vis, b, 0.12, [(f - 0.12, Z + H), (f + 0.12, Z + H), (f + 0.12, Z + H + 0.09), (f - 0.12, Z + H + 0.09)], mat="Wood")
            prism_rz(p.vis, b, 0.11, [(f - 0.11, Z), (f + 0.11, Z), (f + 0.11, Z + 0.16), (f - 0.11, Z + 0.16)], mat="Wood")
            prism_rz(p.vis, b, 0.055, [(f + 0.07, Z + 1.15), (wall_r(1.15) + 0.02, Z + 1.15), (wall_r(1.22) + 0.02, Z + 1.22), (f + 0.07, Z + 1.22)], mat="Wood")
            n = 8                                                    # 기둥 위에서 판벽 위로 휘어 내려오는 버팀목
            q = [(f + 0.05 + 1.15 * t, Z + H - 0.1 - (H - 1.32) * (1 - (1 - t) ** 2.2)) for t in [i / n for i in range(n + 1)]]
            for (ra, za), (rb, zb) in zip(q[:-1], q[1:]):
                prism_rz(p.vis, b, 0.045, [(ra, za), (rb, zb), (rb, zb - 0.16), (ra, za - 0.16)], mat="Wood")
        vis = p.vis
        vis.thin = True
        vis.add(K.arc_block(grid(edges[0], edges[-1], 1.0), RH, RH + 0.035, f - 0.0175, f + 0.0175), mat="Brass")
        vis.thin = False
        for b in edges[:-1]:
            curtain(vis, f, b + math.degrees(0.34 / f), Z + 0.05, RH + 0.01)
            m = b + d["step"] / 2
            off = math.degrees((d["win"]["w"] / 2 + 0.62) / wall_r(1.6))
            for s in (-1, 1):                                        # 창 양옆 선반
                h, R = math.degrees(0.36 / wall_r(1.6)), wall_r(1.7)
                vis.add(K.arc_block(grid(m + s * off - h, m + s * off + h, 1.0), Z + 1.62, Z + 1.66, R - 0.22, R + 0.06), mat="Wood")
                for g in (-0.7, 0.7):
                    prism_rz(vis, m + s * off + g * h, 0.025, [(R - 0.18, Z + 1.62), (R + 0.05, Z + 1.62), (R + 0.05, Z + 1.42)], mat="Wood")


def common(p):
    """방 나머지: 창가 긴 의자(침대 없는 칸) · 굽은 깔개"""
    d = P.DORM
    for (rid, edges) in zip(("Dorm1", "Dorm2"), bed_edges()):
        a0, a1, door = d["rooms"][rid]
        lo, hi = (a0 + 1.2, edges[0] - 1.2) if rid == "Dorm1" else (edges[-1] + 1.2, a1 - 1.2)      # 문에서 먼 쪽 끝
        if hi - lo > 12.0:
            R = wall_r(0.0)
            p.both(lambda k: k.add(K.arc_block(grid(lo, hi, 2.5), Z, Z + 0.38, R - 0.5, R + 0.05), mat="StoneIn"))
            p.both(lambda k: k.add(K.arc_block(grid(lo, hi, 2.5), Z + 0.38, Z + 0.45, R - 0.56, R + 0.05), mat="Wood"))
        p.vis.add(K.arc_block(grid(a0 + 3.0, a1 - 3.0, 1.5), Z + 0.001, Z + 0.014, 7.75, 9.15), mat="Rug")


def build(p):
    """build_level("S19") 이 부른다 — 바닥 판 · 우물 난간 · 계단은 다른 층과 같다"""
    walls(p)
    ceiling(p.vis)
    rib_arcs(p.vis)
    frames(p.vis)
    glass(p.vis)
    bays(p)
    common(p)
