# -*- coding: utf-8 -*-
"""18 m 거실층(S14) 구조 — 대홀과 같은 말로: 홀로 선 기둥 0, 벽 기둥 → 곡선 갈빗대 → 우물 테, 칸마다 둥근 천장.

평면 값은 tower3_plan.LOUNGE. 없으면 kit_tower3.build_level 이 옛 뼈대(문 넷 · 네모 창 · 평평한 천장)를 짓는다.
원화 int-s14: 바다 쪽 큰 아치 문 · 벽난로 덩이 · 회랑 난간 너머 빛기둥 · 갈빗대가 모이는 둥근 천장.
"""
import math

from kit_common import ring_band

import kit_tower3 as K
import tower3_plan as P

pol, grid, prism_rz = K.pol, K.grid, K.prism_rz


def _L():
    return P.LOUNGE


def openings():
    """바깥벽 구멍 — 바다 쪽 큰 아치 문 · 작은 문 · 세로 아치 창 · 망루 문"""
    L, z = _L(), P.BASE_TOP
    ops = []
    for b, o in [(L["sea"]["b"], L["sea"])] + [(b, L["door"]) for b in L["doors"]] + [(b, L["window"]) for b in L["windows"]]:
        ops.append(dict(b=float(b), w=o["w"], z0=z + o.get("z0", -0.2), spring=z + o["spring"], rise=o["rise"]))
    ops.append(dict(b=P.BARTIZAN["bearing"], w=1.6, z0=z - 0.2, spring=z + 1.7, rise=0.8))
    return ops


def wall_r(dz):
    """벽 안쪽 면(바닥에서 dz 위) — 몸이 위로 좁아져 조금 안으로 기운다"""
    return P.r_in(P.BASE_TOP + dz)


def pier_front():
    return wall_r(_L()["vault"]["spring"]) - _L()["pier"]["proud"]


def bay_spring(a):
    """방위 a 의 천장 시작 높이(바닥 기준) — 벽 기둥 위 = 머리, 칸 가운데 = 둥근 천장 꼭대기"""
    v, pr = _L()["vault"], _L()["pier"]
    n = len(_L()["piers"])
    step = 360.0 / n
    u0 = (a - _L()["piers"][0]) % step - step / 2
    half = step / 2 - math.degrees(pr["w"] / 2 / pier_front())
    u = abs(u0) / half
    return v["spring"] if u >= 1.0 else v["spring"] + (v["bay"] - v["spring"]) * math.sqrt(1.0 - u * u)


def profile(zs, t):
    """천장 단면: 벽 기둥 앞면(높이 zs) → 우물 테(crown) 1/4 타원. (r, z, 방 쪽 법선 r, z)"""
    v = _L()["vault"]
    a, h = pier_front() - v["ring_r"], v["crown"] - zs
    r, z = v["ring_r"] + a * math.cos(t), zs + h * math.sin(t)
    tr, tz = -a * math.sin(t), h * math.cos(t)
    n = math.hypot(tr, tz) or 1.0
    return r, z, -tz / n, tr / n


def ceiling(vis):
    """칸 둥근 천장 + 우물 쪽으로 모이는 돔(한 겹, 위는 기숙사 바닥이라 안 보인다)"""
    import bmesh
    z0 = P.BASE_TOP
    v, pr = _L()["vault"], _L()["pier"]
    step = 360.0 / len(_L()["piers"])
    hw = math.degrees(pr["w"] / 2 / pier_front())
    angs = []
    for q in _L()["piers"]:
        mid, half = q + step / 2, step / 2 - hw
        angs += [q - hw, q] + [mid + half * math.sin(-math.pi / 2 + math.pi * i / 20) for i in range(20)]
    angs = sorted(set(round(a % 360.0, 5) for a in angs))
    angs.append(angs[0] + 360.0)
    ts = [math.pi / 2 * i / 14 for i in range(15)]
    bm = bmesh.new()
    rows = []
    for a in angs:
        zs = bay_spring(a % 360.0)
        rows.append([bm.verts.new(pol(wall_r(zs) + 0.3, a, z0 + zs))] + [bm.verts.new(pol(*(lambda q: (q[0], a, z0 + q[1]))(profile(zs, t)))) for t in ts])
    for i in range(len(angs) - 1):
        for j in range(len(ts)):
            q = (rows[i][j], rows[i + 1][j], rows[i + 1][j + 1], rows[i][j + 1])
            nrm = (q[2].co - q[0].co).cross(q[3].co - q[1].co)
            bm.faces.new(q if nrm.z < 0 else tuple(reversed(q)))
    vis.add(bm, mat="Stone")
    # 우물 테 — 갈빗대가 닿는 둥근 고리(기숙사 바닥 끝)
    vis.add(ring_band(P.WELL_R, v["ring_r"] + 0.35, z0 + v["crown"] - 0.4, z0 + P.FLOOR_H - P.SLAB_T, 96), mat="Stone")


def piers(p):
    """벽 기둥 열둘(벽과 한 덩이) + 같은 폭으로 이어지는 갈빗대"""
    z0 = P.BASE_TOP
    v, pr = _L()["vault"], _L()["pier"]
    R0 = pier_front()
    sp = v["spring"]
    for b in _L()["piers"]:
        R1 = wall_r(sp) + 0.3                          # 기운 벽 속까지(밑동은 벽이 더 밖이라 받침 뒤를 벽까지 잇는다)

        def body(k, b=b):
            prism_rz(k, b, pr["w"] / 2, [(R0, z0), (wall_r(0.0) + 0.3, z0), (R1, z0 + sp), (R0, z0 + sp)])
            prism_rz(k, b, pr["shaft_w"] / 2, [(R0 - pr["shaft"], z0 + pr["base_h"]), (R0, z0 + pr["base_h"]), (R0, z0 + sp - pr["cap_h"]), (R0 - pr["shaft"], z0 + sp - pr["cap_h"])])
            f = R0 - pr["shaft"] - 0.1
            prism_rz(k, b, pr["w"] / 2 + 0.1, [(f, z0), (R0 + 0.2, z0), (R0 + 0.2, z0 + pr["base_h"]), (f, z0 + pr["base_h"])])
        p.both(body)
        f = R0 - pr["shaft"] - 0.12
        prism_rz(p.vis, b, pr["w"] / 2 + 0.12, [(f, z0 + sp - pr["cap_h"]), (R0 + 0.2, z0 + sp - pr["cap_h"]), (R0 + 0.2, z0 + sp), (f, z0 + sp)])
        n = 18
        prof = [profile(sp, math.pi / 2 * i / n) for i in range(n + 1)]
        for hw, pp, bk in ((pr["shaft_w"] / 2, pr["shaft"], -0.04), (pr["w"] / 2, 0.1, 0.1)):     # 안 켜는 바깥 켜 속에서 시작(뒷면이 겹치지 않게)
            for (r0, za, nr0, nz0), (r1, zb, nr1, nz1) in zip(prof[:-1], prof[1:]):
                prism_rz(p.vis, b, hw if r1 > 6.2 else hw * max(0.55, r1 / 6.2),
                         [(r0 + nr0 * pp, z0 + za + nz0 * pp), (r1 + nr1 * pp, z0 + zb + nz1 * pp), (r1 - nr1 * bk, z0 + zb - nz1 * bk), (r0 - nr0 * bk, z0 + za - nz0 * bk)])


def arch_ring(kit, o, ring, r0, r1, mat="Stone", R=None, floor=None):
    """구멍 둘레 테(타원 아치 + 옆기둥) — r0 · r1 은 z 의 함수. R = wall_ring 이 구멍 각을 잰 반지름 · floor = 층 바닥(비우면 거실)"""
    hw, sp, z0, rise, b = o["w"] / 2, o["spring"], o["z0"], o["rise"], o["b"]
    R = R or P.r_out(P.BASE_TOP + (P.FLOOR_H - P.SLAB_T - 0.05) / 2)     # 벽 구멍과 같은 반지름으로 잰다(wall_ring) — 다르면 테와 구멍 사이 단이 위로 갈수록 가늘어진다
    g = 0.05                                               # 테가 구멍보다 고르게 5 cm 물러난다(같은 면이면 지글거린다)
    deg = lambda x: math.degrees(x / R)
    for s in (-1, 1):
        a = sorted((b + s * deg(hw + g), b + s * deg(hw + ring)))
        m = max(1, int(math.ceil((sp - z0) / 0.6)))
        base = max(z0, P.BASE_TOP if floor is None else floor)
        for i in range(m):
            za, zb = base + (sp - base) * i / m, base + (sp - base) * (i + 1) / m
            kit.add(K._slant_block(a[0], a[1], za, za, zb, zb, r0, r1), mat=mat)
    n = 36 if o["w"] > 4.0 else 24
    for i in range(n):
        t0, t1 = math.pi * i / n, math.pi * (i + 1) / n
        q = [(b - deg(math.cos(t) * (hw + e)), sp + math.sin(t) * (rise + e)) for t in (t0, t1) for e in (g, ring)]
        import bmesh
        bm = bmesh.new()
        order = [q[0], q[1], q[3], q[2]]
        ins = [bm.verts.new(pol(r0(z), a, z)) for a, z in order]
        out = [bm.verts.new(pol(r1(z), a, z)) for a, z in order]
        bm.faces.new(ins)
        bm.faces.new(list(reversed(out)))
        for k in range(4):
            m = (k + 1) % 4
            bm.faces.new((ins[k], ins[m], out[m], out[k]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        kit.add(bm, mat=mat)


def frames(vis):
    """문 · 창 테 — 밖으로 12 cm, 안으로 8 cm"""
    for o in openings()[:-1]:
        big = o["w"] > 4.0
        ring = 0.55 if big else 0.3
        arch_ring(vis, o, ring, lambda z: P.r_out(z) - 0.1, lambda z: P.r_out(z) + (0.16 if big else 0.1))
        arch_ring(vis, o, 0.28 if big else 0.21, lambda z: P.r_in(z) - 0.1, lambda z: P.r_in(z) + 0.1)


def glass(vis):
    """창 여섯에 맑은 유리 한 장과 놋쇠 살(가운데 세로 하나 · 아치 시작 높이 가로 하나) — 벽 바깥면에서 0.35 m 안, 기운 벽을 따라 기운다"""
    import bmesh
    R = P.r_out(P.BASE_TOP + (P.FLOOR_H - P.SLAB_T - 0.05) / 2)
    vis.thin = True
    for o in openings()[1 + len(_L()["doors"]):-1]:
        hw, n = o["w"] / 2, 24
        xs = [-hw * math.cos(math.pi * i / n) for i in range(n + 1)]
        top = lambda x: o["spring"] + o["rise"] * math.sqrt(max(0.0, 1.0 - (x / hw) ** 2))
        at = lambda x, z: pol(P.r_out(z) - 0.35, o["b"] + math.degrees(x / R), z)
        bm = bmesh.new()
        rows = [[bm.verts.new(at(x, z)) for x in xs] for z in (o["z0"], o["spring"])] + [[bm.verts.new(at(x, max(top(x), o["spring"] + 0.005))) for x in xs]]
        for lo, up in zip(rows[:-1], rows[1:]):
            for i in range(n):
                bm.faces.new((lo[i], lo[i + 1], up[i + 1], up[i]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        vis.add(bm, mat="GlassClear")
        d = math.degrees(0.025 / R)
        r0, r1 = (lambda z: P.r_out(z) - 0.38), (lambda z: P.r_out(z) - 0.32)
        vis.add(K._slant_block(o["b"] - d, o["b"] + d, o["z0"], o["z0"], top(0.0), top(0.0), r0, r1), mat="Brass")
        for i in range(8):
            q = [o["b"] + math.degrees(hw * (-1 + 2 * k / 8) / R) for k in (i, i + 1)]
            vis.add(K._slant_block(q[0], q[1], o["spring"] - 0.025, o["spring"] - 0.025, o["spring"] + 0.025, o["spring"] + 0.025, r0, r1), mat="Brass")
    vis.thin = False


def prism_xz(kit, b, pts, r0, r1, mat="Stone"):
    """방위 b 에서 벽을 마주 본 (가로 x, 높이 z) 볼록 다각형을 r0 ~ r1 로 민 덩이. r1 은 z 의 함수여도 된다(기운 벽 속까지)"""
    import bmesh
    from mathutils import Vector
    u = pol(1.0, b)
    v = Vector((-u.y, u.x, 0.0))
    f = r1 if callable(r1) else (lambda z: r1)
    bm = bmesh.new()
    a = [bm.verts.new(u * r0 + v * x + Vector((0, 0, z))) for x, z in pts]
    c = [bm.verts.new(u * f(z) + v * x + Vector((0, 0, z))) for x, z in pts]
    bm.faces.new(a)
    bm.faces.new(list(reversed(c)))
    for k in range(len(pts)):
        m = (k + 1) % len(pts)
        bm.faces.new((a[k], a[m], c[m], c[k]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    kit.add(bm, mat=mat)


def fireplace(p):
    """벽난로 덩이(벽에 붙은 굴뚝) — 불은 게임 액터 T3_Fireplace"""
    f = _L()["fire"]
    z0, b, hw, hh, H = P.BASE_TOP, f["b"], f["w"] / 2, f["hole"] / 2, f["h"]
    R0 = wall_r(0.0) - f["d"]
    back = lambda z: P.r_in(z) + 0.25

    def body(k):
        for s in (-1, 1):
            prism_xz(k, b, [(s * hh, z0), (s * hw, z0), (s * hw, z0 + H), (s * hh, z0 + H)], R0, back)
        n = 14                                   # 아치 이맛돌
        zz = lambda x: z0 + H - 0.85 + 0.5 * math.sqrt(max(0.0, 1 - (x / hh) ** 2))
        for i in range(n):
            x0, x1 = -hh * math.cos(math.pi * i / n), -hh * math.cos(math.pi * (i + 1) / n)
            prism_xz(k, b, [(x0, zz(x0)), (x1, zz(x1)), (x1, z0 + H), (x0, z0 + H)], R0 + 0.06, back)
        prism_xz(k, b, [(-hw - 0.15, z0 + H), (hw + 0.15, z0 + H), (hw + 0.15, z0 + H + 0.18), (-hw - 0.15, z0 + H + 0.18)], R0 - 0.2, back)    # 선반
        zt = z0 + _L()["vault"]["crown"] + 0.1    # 위로 좁아지는 굴뚝 — 가장 높은 천장 속까지(모자라면 끝에 검은 틈)
        for i in range(4):
            t0, t1 = i / 4, (i + 1) / 4
            za, zb = z0 + H + 0.18 + (zt - z0 - H - 0.18) * t0, z0 + H + 0.18 + (zt - z0 - H - 0.18) * t1
            wa, wb = hw * (0.86 - 0.26 * t0), hw * (0.86 - 0.26 * t1)
            prism_xz(k, b, [(-wa, za), (wa, za), (wb, zb), (-wb, zb)], R0 + 0.12, back)
        prism_xz(k, b, [(-hw - 0.1, z0), (hw + 0.1, z0), (hw + 0.1, z0 + 0.12), (-hw - 0.1, z0 + 0.12)], R0 - 0.55, R0)     # 화덕 앞 돌(낮은 단)
    p.both(body)


def rail_line(k, b, off, r0, r1, z, h=K.RAIL_H):
    """곧은 난간(다리 옆) — 충돌은 통 벽, 보이는 것은 대홀 난간 비례"""
    bd = P.BALUSTRADE
    if "Collision" in k.name:
        return prism_rz(k, b, K.RAIL_T / 2, [(r0, z), (r1, z), (r1, z + h), (r0, z + h)], shift=off)
    w = bd["w"] / 2
    prism_rz(k, b, w, [(r0, z), (r1, z), (r1, z + bd["plinth_h"]), (r0, z + bd["plinth_h"])], mat="StoneIn", shift=off)
    prism_rz(k, b, w, [(r0, z + h - bd["coping_h"]), (r1, z + h - bd["coping_h"]), (r1, z + h), (r0, z + h)], mat="StoneIn", shift=off)
    n = max(2, int((r1 - r0) / bd["bar_pitch"]))
    for i in range(n + 1):
        r, half = r0 + 0.12 + (r1 - r0 - 0.24) * i / n, bd["bar"] / 2 if 0 < i < n else 0.12
        prism_rz(k, b, half, [(r - half, z + bd["plinth_h"]), (r + half, z + bd["plinth_h"]), (r + half, z + h - bd["coping_h"]), (r - half, z + h - bd["coping_h"])], mat="StoneIn", shift=off)


def bridge(p):
    """우물 계단참(북) ↔ 거실 다리 — 폭이 고른 돌다리, 밑은 구멍 테에서 휘어 나온 까치발"""
    z, L = P.BASE_TOP, _L()["bridge"]
    b = P.well_landing(z)[0]
    r0, r1, hw = P.WELL_STAIR_R[1] - 0.2, P.OCULUS_R + 0.02, L["w"] / 2
    n = 12
    for k in (p.vis, p.col):
        for i in range(n):
            ra, rb = r0 + (r1 - r0) * i / n, r0 + (r1 - r0) * (i + 1) / n
            zb = [z - 0.4 - L["drop"] * ((r - r0) / (r1 - r0)) ** 2 for r in (ra, rb)]
            prism_rz(k, b, hw, [(ra, zb[0]), (rb, zb[1]), (rb, z - 0.004), (ra, z - 0.004)], mat="StoneIn")
        for s in (-1, 1):
            rail_line(k, b, s * (hw - 0.17), P.WELL_STAIR_R[1] - 0.05, P.OCULUS_R + 0.1, z)


def rail(p):
    """둥근 구멍 둘레 난간 + 벽 기둥 줄에 맞춘 굵은 기둥머리"""
    z = P.BASE_TOP
    lb = P.well_landing(z)[0]
    r = P.OCULUS_R + K.RAIL_T / 2 + 0.1
    g = math.degrees((_L()["bridge"]["w"] / 2 - 0.1) / r)
    p.both(lambda k: K.rail_arc(k, r, 0.0, 360.0, z, gaps=[(lb - g, lb + g)]))
    for b in _L()["piers"]:
        prism_rz(p.vis, b, 0.27, [(r - 0.27, z), (r + 0.27, z), (r + 0.27, z + 1.25), (r - 0.27, z + 1.25)], mat="StoneIn")
        prism_rz(p.vis, b, 0.33, [(r - 0.33, z + 1.25), (r + 0.33, z + 1.25), (r + 0.33, z + 1.37), (r - 0.33, z + 1.37)], mat="StoneIn")


def build(p):
    """build_level("S14") 이 부른다 — 바깥벽 · 벽 기둥 · 천장 · 테 · 벽난로 · 다리 · 난간"""
    z, zt = P.BASE_TOP, P.BASE_TOP + P.FLOOR_H
    p.both(lambda k: K.wall_ring(k, P.r_in, P.r_out, z - 0.05, zt - P.SLAB_T, openings(), mat="Stone", max_dz=None if P.TAPER == "linear" else 1.0))
    piers(p)
    ceiling(p.vis)
    frames(p.vis)
    glass(p.vis)
    fireplace(p)
    bridge(p)
    rail(p)
