"""마법탑 돌 단계(2a 곡면 시험 조각 · Q325 잠정 방식) — 곡면 마름돌 겉켜 · 테돌 · 타일 굽기용 평면 마름돌.

docs/art/tower-architecture.md (d) · 「돌 옆면 텍스처 늘어남 막기」:
- 돌 하나 = 원통 조각(겉면은 원호, 옆면은 반지름 방향 — 쐐기꼴), 깊이 0.25 m(겉켜). 셸 면에서 1 cm 앞으로 — 줄눈이 들어가 보인다.
- 겉면은 낮은 주파수 배부름, 모서리는 둥근 깎임(꼭짓점을 겉면 가장자리에서 안으로 · 뒤로 당김). 깨짐은 구역 확률(밑동 · 모서리 · 구멍 둘레 높게).
- UV 는 면 방향별 펼침을 직접 준다: 겉면 · 속면 = 원통(U = 둘레 m, V = 높이 m), 윗면 · 밑면 = 둘레 × 반지름, 옆면 = 반지름 × 높이.
  모두 같은 밀도(1 UV = 2 m — 키트 상수)라 늘어남이 없다. 돌마다 UV 를 무작위로 어긋나게 해 무늬가 반복되지 않는다.
- 정점 색: R = 돌마다 밝기 변이, G = 돌 안 높이 0 ~ 1(아래 때), B = 돌 번호 무늬(타일 굽기의 돌 ID).

좌표: 블렌더(언리얼 Y 반대), 원통 축 = Z, 방위 b → (R cos b, −R sin b). 평면(타일)은 flat=True 로 x = 둘레 길이 · y = 깊이(앞 = −Y).
"""
import math
import random

import bmesh
from mathutils import Vector

UV_M = 2.0

# 돌 색(2a 둘째 판 — main 「돌마다 따뜻 · 차가운 색 차」): 정점 RGB = 돌 색(재질 StoneTint — 마스터 UseVertexColor 1, 텍스처 밝기 × 정점 색).
# (색, 무게). 크림이 바탕, 꿀 · 따뜻한 회색 · 차가운 회색 · 옅은 · 황토가 섞인다. 밑동은 어둡고 거친 쪽.
# 값은 tower_style.json(Q325 — 「값만 바꿔 다시 뽑는다」, docs/art/tower-redesign.md 「바꾸는 곳 표」)
import json as _json
import os as _os

STYLE = _json.load(open(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "tower_style.json"), encoding="utf-8"))


def _palette(key):
    return [(tuple(c), w) for c, w in STYLE["stone"][key]]


PALETTE_BODY = _palette("palette_body")
PALETTE_BASE = _palette("palette_base")
PALETTE_DRESSED = _palette("palette_dressed")


def pick(palette, rng):
    x = rng.random() * sum(w for _, w in palette)
    for c, w in palette:
        x -= w
        if x <= 0:
            break
    b = rng.uniform(*STYLE["stone"]["brightness"])
    return tuple(min(1.0, v * b) for v in c)


def pol(r, b, z):
    a = math.radians(b)
    return Vector((r * math.cos(a), -r * math.sin(a), z))


class Surface:
    """겉켜가 붙는 면: 원통(반지름 R(z)) 또는 평면(flat — 타일 굽기)"""

    def __init__(self, R=None, b_center=0.0, flat=False, R_of_z=None):
        self.flat = flat
        self.R = R
        self.R_of_z = R_of_z
        self.b0 = b_center

    def radius(self, z):
        return self.R_of_z(z) if self.R_of_z else self.R

    def point(self, s, z, d):
        """s = 둘레 길이(m, 가운데 0), z, d = 겉면에서 바깥으로(+) 거리"""
        if self.flat:
            return Vector((s, -d, z))
        R = self.radius(z)
        return pol(R + d, self.b0 + math.degrees(s / R), z)

    def outward(self, s, z):
        if self.flat:
            return Vector((0, -1, 0))
        b = math.radians(self.b0 + math.degrees(s / self.radius(z)))
        return Vector((math.cos(b), -math.sin(b), 0))


def stone(bm_target_kit, surf, s0, s1, z0, z1, rng, depth=0.25, proud=0.01, bevel=0.035, bulge=0.012, chip=0.0, uv_off=None, var=None, sid=0.0, mat="Stone",
          taper_in=0.0, tint=None, cell=0.12, back=True):
    """마름돌 하나(겉면 격자 + 속면 + 네 옆면). s · z 는 겉면 기준 범위(줄눈은 부르는 쪽이 뺀다). cell = 겉면 격자 한 칸(m),
    back=False = 속면을 뺀다(뼈대 벽 속이라 안 보이는 면)"""
    L, H = s1 - s0, z1 - z0
    nu = max(3, int(math.ceil(L / cell)) + 1)
    nv = max(3, int(math.ceil(H / cell)) + 1)
    bm = bmesh.new()
    uvl = bm.loops.layers.uv.new("UVMap")
    col = bm.loops.layers.color.new("Col")
    # 깨짐: 귀퉁이 하나를 노이즈 낀 비스듬한 면으로(겉면 꼭짓점을 안으로 · 뒤로)
    chip_corner = None
    if chip > 0 and rng.random() < chip:
        chip_corner = (rng.choice((0.0, 1.0)), rng.choice((0.0, 1.0)), rng.uniform(0.08, 0.18), rng.uniform(0.02, 0.05))
    ph = rng.uniform(0, 6.28)

    def outer_offset(u, v):
        # 둥근 깎임: 가장자리 bevel 폭 안에서 뒤로(원호 꼴), 배부름: sin · sin + 잔물결
        eu = min(u * L, (1 - u) * L)
        ev = min(v * H, (1 - v) * H)
        e = min(eu, ev)
        back = 0.0
        if e < bevel:
            t = 1 - e / bevel
            back = bevel * (1 - math.sqrt(max(0.0, 1 - t * t)))
        b = bulge * math.sin(math.pi * u) * math.sin(math.pi * v) + 0.002 * math.sin(7 * u + ph) * math.sin(5 * v + ph * 0.7)
        d = proud + b - back
        if chip_corner:
            cu, cv, cr, cd = chip_corner
            du, dv = (u - cu) * L, (v - cv) * H
            dist = math.hypot(du, dv)
            if dist < cr:
                d -= cd * (1 - dist / cr) * (0.7 + 0.3 * math.sin(11 * u + 13 * v))
        return d

    def inset(u, v):
        """가장자리 꼭짓점을 안쪽으로(둥근 깎임 — 겉면 윤곽이 줄눈 쪽으로 둥글게)"""
        eu = min(u * L, (1 - u) * L)
        ev = min(v * H, (1 - v) * H)
        e = min(eu, ev)
        if e >= bevel:
            return u, v
        t = 1 - e / bevel
        k = bevel * 0.35 * t * t
        uu = u + (k / L if u < 0.5 else -k / L) * (1 if eu <= ev else 0)
        vv = v + (k / H if v < 0.5 else -k / H) * (1 if ev < eu else 0)
        return uu, vv

    grid = []
    for j in range(nv):
        row = []
        for i in range(nu):
            u, v = i / (nu - 1), j / (nv - 1)
            uu, vv = inset(u, v)
            s, z = s0 + uu * L, z0 + vv * H
            row.append(bm.verts.new(surf.point(s, z, outer_offset(u, v))))
        grid.append(row)
    back_d = proud - depth
    corners = [surf.point(s0, z0, back_d), surf.point(s1, z0, back_d), surf.point(s1, z1, back_d), surf.point(s0, z1, back_d)]
    # 속면도 가장자리 격자(옆면을 겉면 가장자리 점과 잇기 위해)
    def back_pt(u, v):
        return surf.point(s0 + u * L, z0 + v * H, back_d)
    faces = []
    for j in range(nv - 1):
        for i in range(nu - 1):
            faces.append(("out", bm.faces.new((grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]))))
    # 옆면 네 개: 겉면 가장자리 점들 ↔ 속면 가장자리 점들
    edges = {
        "bottom": [(grid[0][i], (i / (nu - 1), 0.0)) for i in range(nu)],
        "right": [(grid[j][nu - 1], (1.0, j / (nv - 1))) for j in range(nv)],
        "top": [(grid[nv - 1][i], (i / (nu - 1), 1.0)) for i in reversed(range(nu))],
        "left": [(grid[j][0], (0.0, j / (nv - 1))) for j in reversed(range(nv))],
    }
    back_ring = []
    for key in ("bottom", "right", "top", "left"):
        pts = edges[key]
        bvs = [bm.verts.new(back_pt(*uv)) for _, uv in pts]
        for k in range(len(pts) - 1):
            faces.append((key, bm.faces.new((pts[k + 1][0], pts[k][0], bvs[k], bvs[k + 1]))))
        back_ring += bvs[:-1]
    try:
        faces.append(("in", bm.faces.new(list(reversed(back_ring)))))
    except ValueError:
        pass
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if not back:
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if len(f.verts) > 4], context="FACES_ONLY")
    # UV(면 방향별) · 정점 색
    off = uv_off or (rng.random() * 7.0, rng.random() * 7.0)
    k_z = _slope_len(surf, (z0 + z1) / 2)
    vr = rng.random() if var is None else var
    for f in bm.faces:
        n = f.normal
        c = f.calc_center_median()
        s_c, z_c = _sz(surf, c)
        o = surf.outward(s_c, z_c)
        radial = abs(n.dot(o))
        tang = abs(n.dot(Vector((-o.y, o.x, 0))))
        for loop in f.loops:
            p = loop.vert.co
            s, z = _sz(surf, p)
            r = _r(surf, p, z)
            if radial >= max(abs(n.z), tang):                # 가장 많이 보는 방향으로(문턱값 0.7 로 가르면 45° 깎임 면의 UV 가 선으로 접힌다)
                u, v = s / UV_M, z * k_z / UV_M
            elif abs(n.z) >= tang:
                u, v = s / UV_M, r / UV_M
            else:
                u, v = r / UV_M, z / UV_M
            loop[uvl].uv = (u + off[0], v + off[1])
            loop[col] = (*tint, 1.0) if tint else (vr, min(1.0, max(0.0, (z - z0) / max(H, 1e-3))), sid, 1.0)
    bm_target_kit.add(bm, mat=mat, keep_uv=True, color=None, raw_color=True)
    return bm


def _sz(surf, p):
    if surf.flat:
        return p.x, p.z
    b = -math.degrees(math.atan2(p.y, p.x))
    R = surf.radius(p.z)
    return math.radians(((b - surf.b0 + 180) % 360) - 180) * R, p.z


def _r(surf, p, z):
    if surf.flat:
        return -p.y
    return math.hypot(p.x, p.y) - (0.0 if surf.R_of_z else surf.radius(z))      # 비탈은 진짜 반지름(높이마다 바뀌는 R 을 빼면 옆면이 기운다)


def _slope_len(surf, z):
    """비탈(R 이 높이에 따라 바뀜)에서 높이 1 m 가 면을 따라 몇 m 인지 — 펼친 질감이 비탈 길이대로 놓인다"""
    if surf.flat or not surf.R_of_z:
        return 1.0
    return math.hypot(1.0, (surf.R_of_z(z + 0.05) - surf.R_of_z(z - 0.05)) / 0.1)


def course_heights(z0, z1, h_bottom, h_top, rng):
    """z0 ~ z1 을 켜 높이로 나눈다 — 아래 h_bottom 에서 위 h_top 으로(켜가 위로 갈수록 낮아짐), 마지막은 꼭 z1 에 맞춘다"""
    zs = [z0]
    while zs[-1] < z1 - 1e-6:
        t = (zs[-1] - z0) / max(z1 - z0, 1e-6)
        h = (h_bottom + (h_top - h_bottom) * t) * rng.uniform(0.94, 1.06)
        zs.append(min(z1, zs[-1] + h))
    # 마지막 켜가 너무 얇으면 앞 켜와 나눠 가진다
    if len(zs) > 2 and zs[-1] - zs[-2] < h_top * 0.5:
        zs.pop(-2)
    return zs


def ashlar(kit, surf, s0, s1, zs, rng, holes=(), length=(0.9, 1.6), joint=0.012, chip_of=None, depth=0.25, mat="Stone", periodic=None, sid_base=0,
           palette=None, long_p=0.0, long_len=(2.0, 2.8)):
    """켜 목록 zs 사이를 마름돌로. holes = [(s0, s1, z0, z1)] 비울 곳(테돌 · 구멍). periodic = 타일 폭(평면 굽기 — 왼 · 오 이어짐)"""
    count = 0
    for k in range(len(zs) - 1):
        za, zb = zs[k], zs[k + 1]
        if periodic:
            # 타일: 이 켜를 −어긋남 ~ −어긋남 + periodic 로 꼭 채우고(마지막 돌 길이를 맞춤) 왼 · 오로 한 벌씩 더 — 이음 없이 이어진다
            start = -rng.uniform(0.3, 0.9) * length[0] if k % 2 else -rng.uniform(0.0, 0.2) * length[0]
            row, s = [], start
            while s < start + periodic - 1e-6:
                L = rng.uniform(*long_len) if rng.random() < long_p else rng.uniform(*length)
                if start + periodic - (s + L) < length[0] * 0.6:
                    L = start + periodic - s
                row.append((s, s + L))
                s += L
            spans = [(a + dx, b + dx) for a, b in row for dx in (-periodic, 0.0, periodic)]
        else:
            spans, s = [], s0 - (rng.uniform(0.2, 0.8) * length[0] if k % 2 else 0.0)
            while s < s1 - 1e-6:
                L = rng.uniform(*long_len) if rng.random() < long_p else rng.uniform(*length)
                if s1 - (s + L) < length[0] * 0.5:
                    L = s1 - s
                spans.append((max(s, s0), min(s + L, s1)))
                s += L
        for a, b in spans:
            # 구멍 · 테돌 자리와 겹치면 그 앞뒤로 잘라 남은 조각만
            pieces = [(a, b)]
            for h0, h1, hz0, hz1 in holes:
                if zb <= hz0 or za >= hz1:
                    continue
                nxt = []
                for p0, p1 in pieces:
                    if p1 <= h0 or p0 >= h1:
                        nxt.append((p0, p1))
                        continue
                    if p0 < h0:
                        nxt.append((p0, h0))
                    if p1 > h1:
                        nxt.append((h1, p1))
                pieces = nxt
            for p0, p1 in pieces:
                if p1 - p0 < 0.12:
                    continue
                chip = chip_of(p0, p1, za, zb) if chip_of else 0.0
                # 돌 ID = (켜, 타일 안 자리) 해시 — 타일 왼 · 오 복사본도 같은 값(이음에서 색 변이가 끊기지 않게)
                key = (k, round((p0 % periodic) if periodic else p0, 3))
                sid = (random.Random(hash(key) ^ (sid_base * 7919)).random())
                st_rng = random.Random(hash(key) ^ 0x5bd1e995) if periodic else rng
                tint = pick(palette, random.Random(hash(key) ^ 0x2545F491)) if palette else None
                stone(kit, surf, p0 + joint / 2, p1 - joint / 2, za + joint / 2, zb - joint / 2, st_rng, depth=depth, chip=chip, mat=mat, sid=sid, tint=tint)
                count += 1
    return count


def arch_ring(kit, surf, s_c, z_spring, width, rng, ring=0.55, n=13, depth=0.45, joint=0.012, key_extra=0.14, mat="Stone", proud=0.015, palette=None):
    """반원 아치 테(쐐기돌 n, 가운데 쐐기돌은 크고 조금 나옴) — 곡면 위 (s, z) 에서 아치 가운데 (s_c, z_spring)"""
    r0 = width / 2
    for k in range(n):
        t0, t1 = math.pi * k / n, math.pi * (k + 1) / n
        r1 = r0 + ring + (key_extra if k == n // 2 else 0.0)
        pr = proud + (0.02 if k == n // 2 else 0.0)
        bm = bmesh.new()
        uvl = bm.loops.layers.uv.new("UVMap")
        colr = bm.loops.layers.color.new("Col")
        m = 6
        a0, a1 = t0 + joint / 2 / r0, t1 - joint / 2 / r0
        inner = [(s_c + r0 * math.cos(a0 + (a1 - a0) * i / m), z_spring + r0 * math.sin(a0 + (a1 - a0) * i / m)) for i in range(m + 1)]
        b0, b1 = t0 + joint / 2 / r1, t1 - joint / 2 / r1
        outer = [(s_c + r1 * math.cos(b0 + (b1 - b0) * i / m), z_spring + r1 * math.sin(b0 + (b1 - b0) * i / m)) for i in range(m + 1)]
        ring_pts = outer + list(reversed(inner))     # (s, z) 윤곽
        front = [bm.verts.new(surf.point(s, z, pr)) for s, z in ring_pts]
        back = [bm.verts.new(surf.point(s, z, pr - depth)) for s, z in ring_pts]
        bm.faces.new(front)
        bm.faces.new(list(reversed(back)))
        N = len(ring_pts)
        for i in range(N):
            j = (i + 1) % N
            bm.faces.new((front[j], front[i], back[i], back[j]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        _uv_by_direction(bm, surf, uvl, colr, rng, pick(palette, rng) if palette else None)
        kit.add(bm, mat=mat, keep_uv=True, raw_color=True)


def block(kit, surf, s0, s1, z0, z1, d0, d1, rng, mat="Stone", tint=None, bevel=0.02, d1_top=None):
    """곧은 테돌(문지방 · 문설주 · 이맛돌 · 까치발 한 켜): 둘레 s0 ~ s1, 높이 z0 ~ z1, 겉면에서 d0(속) ~ d1(겉)"""
    bm = bmesh.new()
    uvl = bm.loops.layers.uv.new("UVMap")
    colr = bm.loops.layers.color.new("Col")
    n = max(2, int(math.ceil((s1 - s0) / 0.2)))
    ss = [s0 + (s1 - s0) * i / n for i in range(n + 1)]
    fb = [bm.verts.new(surf.point(s, z0, d1)) for s in ss]
    ft = [bm.verts.new(surf.point(s, z1, d1 if d1_top is None else d1_top)) for s in ss]     # d1_top: 위로 갈수록 들어가는 버팀 기둥
    bb = [bm.verts.new(surf.point(s, z0, d0)) for s in ss]
    bt = [bm.verts.new(surf.point(s, z1, d0)) for s in ss]
    for i in range(n):
        bm.faces.new((fb[i], fb[i + 1], ft[i + 1], ft[i]))
        bm.faces.new((bb[i + 1], bb[i], bt[i], bt[i + 1]))
        bm.faces.new((ft[i], ft[i + 1], bt[i + 1], bt[i]))
        bm.faces.new((bb[i], bb[i + 1], fb[i + 1], fb[i]))
    bm.faces.new((fb[0], ft[0], bt[0], bb[0]))
    bm.faces.new((fb[-1], bb[-1], bt[-1], ft[-1]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    # 모서리만 깎는다 — 곡면을 따르는 0.2 m 이음매(거의 평평한 모서리)까지 깎으면 모양은 같고 세모만 배로 는다
    sharp = [e for e in bm.edges if len(e.link_faces) == 2 and e.calc_face_angle(0.0) > 0.35]
    bmesh.ops.bevel(bm, geom=sharp, offset=bevel, segments=2, profile=0.5, affect="EDGES", clamp_overlap=True)
    _uv_by_direction(bm, surf, uvl, colr, rng, tint)
    kit.add(bm, mat=mat, keep_uv=True, raw_color=True)


def string_course(kit, surf, s0, s1, z0, rng, profile=((0.0, 0.0), (0.07, 0.02), (0.11, 0.09), (0.10, 0.19), (0.04, 0.27), (0.0, 0.30)), mat="Stone", palette=None, seg_len=1.6):
    """층 띠(돌림띠) — 프로필(겉면에서 내민 거리, 높이)을 둘레로 쓸어 만든다. 1.6 m 마다 줄눈"""
    s = s0
    while s < s1 - 1e-6:
        e = min(s + seg_len, s1)
        bm = bmesh.new()
        uvl = bm.loops.layers.uv.new("UVMap")
        colr = bm.loops.layers.color.new("Col")
        n = max(2, int(math.ceil((e - s) / 0.2)))
        cols = []
        for i in range(n + 1):
            ss = s + 0.006 + (e - s - 0.012) * i / n
            cols.append([bm.verts.new(surf.point(ss, z0 + h, d)) for d, h in profile] + [bm.verts.new(surf.point(ss, z0 + profile[-1][1], -0.2)), bm.verts.new(surf.point(ss, z0, -0.2))])
        P = len(cols[0])
        for i in range(n):
            for k in range(P):
                kk = (k + 1) % P
                bm.faces.new((cols[i][k], cols[i + 1][k], cols[i + 1][kk], cols[i][kk]))
        bm.faces.new(cols[0])
        bm.faces.new(list(reversed(cols[-1])))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        _uv_by_direction(bm, surf, uvl, colr, rng, pick(palette, rng) if palette else None)
        kit.add(bm, mat=mat, keep_uv=True, raw_color=True)
        s = e


def _uv_by_direction(bm, surf, uvl, colr, rng, tint=None):
    off = (rng.random() * 7.0, rng.random() * 7.0)
    var = rng.random()
    zs = [v.co.z for v in bm.verts]
    z_lo, z_hi = min(zs), max(zs)
    k_z = _slope_len(surf, (z_lo + z_hi) / 2)
    for f in bm.faces:
        n = f.normal
        c = f.calc_center_median()
        s_c, z_c = _sz(surf, c)
        o = surf.outward(s_c, z_c)
        radial = abs(n.dot(o))
        tang = abs(n.dot(Vector((-o.y, o.x, 0))))
        for loop in f.loops:
            p = loop.vert.co
            s, z = _sz(surf, p)
            r = _r(surf, p, z)
            if radial >= max(abs(n.z), tang):
                u, v = s / UV_M, z * k_z / UV_M
            elif abs(n.z) >= tang:
                u, v = s / UV_M, r / UV_M
            else:
                u, v = r / UV_M, z / UV_M
            loop[uvl].uv = (u + off[0], v + off[1])
            loop[colr] = (*tint, 1.0) if tint else (var, (z - z_lo) / max(z_hi - z_lo, 1e-3), 0.0, 1.0)
