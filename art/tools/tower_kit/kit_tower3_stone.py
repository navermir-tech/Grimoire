"""마법탑 2b — 탑 전체에 돌 입히기(docs/art/tower-redesign.md 「2b」). 차례 1: 기단 바깥(밑동 비탈 ~ 테라스 바닥 밑 17.6 m).

- 2a 시험 조각에서 확정한 돌(kit_stone.stone) + 원화 ext-a2 의 큰 창 둘레: 세 겹 아치 테 · 문설주 두 단 · 밑으로 갈수록 나오는 버팀 기둥 · 받침돌 · 창턱 띠 · 아치 시작 높이의 층 띠. 값은 모두 tower_style.json.
- 뼈대 벽(SM_Tower3_Base, 바깥면 r 25)은 그대로 두고 돌을 그 앞 3.5 cm 에 세운다 — 뼈대 면이 줄눈 바탕이 된다. 충돌 메시도 그대로.
- 정문 칸(340 ~ 20°)은 문과 윗창을 함께 두르는 큰 테(창과 같은 값) 안에 작은 문 테 · 창턱 선반 · 깃발 자리가 든다.
- 돌마다 제 방위를 가운데로 한 Surface 를 쓴다(한 바퀴를 한 Surface 로 펴면 ±180° 에서 UV 가 튄다).
"""
import math
import random

import bmesh

from kit_common import Kit, T, lathe
from kit_stone import (PALETTE_BASE, PALETTE_BODY, PALETTE_DRESSED, STYLE, Surface, arch_ring, block, course_heights, pick, stone,
                       string_course)

from kit_stone_test import bar

import tower3_plan as P

ST, FR = STYLE["stone"], STYLE["frame"]
SEED = 20261204
FACE = P.BASE_R + P.STONE_BAND["shell_gap"]          # 돌 겉면 기준 반지름(뼈대 면 + 줄눈 깊이)


def talus_r(z):
    """밑동 비탈의 돌 겉면 기준 반지름(땅 −3 → 대홀 바닥 0)"""
    t = min(1.0, max(0.0, -z / -P.GROUND_Z))
    return FACE + (P.TALUS_R0 - P.TALUS_R1) * t


def s_of(b):
    return math.radians(b) * FACE


def b_of(s):
    return math.degrees(s / FACE)


def cut_spans(spans, za, zb, holes):
    for h0, h1, z0, z1 in holes:
        if zb <= z0 or za >= z1:
            continue
        nxt = []
        for a, b in spans:
            if b <= h0 or a >= h1:
                nxt.append((a, b))
                continue
            if a < h0:
                nxt.append((a, h0))
            if b > h1:
                nxt.append((h1, b))
        spans = nxt
    return spans


def skin(kit, s0, s1, zs, rng, length, palette, chip_of, holes=(), long_p=0.0, long_len=(2.0, 2.8), depth=0.25, joint=0.012, r_of_z=None, min_len=0.22):     # s1 - s0 = 한 바퀴
    """켜 목록 zs 사이를 마름돌로 — s 는 겉면 기준 둘레(m). 막돌(min_len 보다 짧은 조각)은 옆 돌에 붙인다"""
    n = 0
    for k in range(len(zs) - 1):
        za, zb = zs[k], zs[k + 1]
        s = s0 + rng.uniform(0.0, 1.2)                    # 켜마다 이음을 밀어 한 줄로 서지 않게
        row, e = [], s + s1 - s0
        while s < e - 1e-6:
            ln = rng.uniform(*long_len) if rng.random() < long_p else rng.uniform(*length)
            if e - (s + ln) < length[0] * 0.5:
                ln = e - s
            row.append((s, s + ln))
            s += ln
        pieces = []
        for a, b in row:
            for pa, pb in cut_spans([(a, b)], za, zb, holes):
                if pieces and pb - pa < min_len and abs(pieces[-1][1] - pa) < 1e-4:
                    pieces[-1] = (pieces[-1][0], pb)
                elif pieces and abs(pieces[-1][1] - pa) < 1e-4 and pieces[-1][1] - pieces[-1][0] < min_len:
                    pieces[-1] = (pieces[-1][0], pb)
                else:
                    pieces.append((pa, pb))
        for a, b in pieces:
            if b - a < 0.05:
                continue
            c = (a + b) / 2
            f = 1.0
            chipped = rng.random() < chip_of(a, b, za)
            if r_of_z:
                f = r_of_z((za + zb) / 2) / FACE
                surf = Surface(b_center=b_of(c), R_of_z=r_of_z)
            else:
                surf = Surface(R=FACE, b_center=b_of(c))
            stone(kit, surf, (a - c) * f + joint / 2, (b - c) * f - joint / 2, za + joint / 2, zb - joint / 2, rng, depth=depth, chip=float(chipped),
                  mat="StoneTint", tint=pick(palette, rng), cell=0.12 if chipped else 0.2, back=False)       # 깨진 돌만 고운 격자
            n += 1
    return n


class Window:
    """아치 구멍 둘레 돌 한 벌(큰 창 · 옆 창 · 정문) — 안에서 밖으로 문설주 두 단 · 버팀 기둥, 위는 세 겹 아치 테. 치수는 tower_style.json frame.base_* × k"""

    def __init__(self, b, w, z0, spring, k, foot=None, rings=None, pier=None):
        self.b, self.w, self.z0, self.spring, self.k = b, w - 0.06, z0, spring, k     # 테 안쪽은 뼈대 구멍보다 3 cm 안(면이 겹치지 않게)
        self.sc = s_of(b)
        self.rings = rings or [(a * k, n, p * k) for a, n, p in FR["base_rings"]]
        self.pier = pier or [v * k for v in FR["base_pier"]]
        self.foot = foot                                     # 버팀 기둥 밑(None = 밑동 비탈 속까지)
        self.out = sum(r[0] + 0.015 for r in self.rings)     # 아치 테 바깥 가장자리

    def holes(self, zc):
        out = []
        h = self.w / 2 + self.pier[0] + 0.1 * self.k         # 벽 돌은 버팀 기둥 속에서 끝난다
        for i in range(len(zc) - 1):
            if zc[i + 1] > self.z0 and zc[i] < self.spring:
                out.append((self.sc - h, self.sc + h, zc[i] + 0.02, zc[i + 1] - 0.02))
        rr = self.w / 2 + 0.35 * self.out                    # 돌은 테 뒤로 들어간다(켜 높이만큼 벌어지는 세모 틈이 안 보이게)
        z = self.spring
        while z < self.spring + rr:
            q = rr * rr - (z - self.spring) ** 2
            if q > 0:
                out.append((self.sc - math.sqrt(q), self.sc + math.sqrt(q), z, z + 0.1))
            z += 0.1
        return out

    def build(self, kit, zc, rng, sill=True):
        k, w, z0, sp = self.k, self.w, self.z0, self.spring
        surf = Surface(R=FACE, b_center=self.b)

        def put(a, b, za, zb, d0, d1, bevel=0.02, **kw):
            block(kit, surf, min(a, b), max(a, b), za, zb, d0, d1, rng, mat="StoneTint", tint=pick(PALETTE_DRESSED, rng), bevel=bevel, **kw)
        imp = FR["impost_height"] * max(k, 0.75)
        top = sp - imp
        p0, p1, d_top, d_bot, drum = self.pier
        (r0, _n0, d0), (_r1, _n1, d1) = self.rings[:2]
        if sill:
            i1 = next(i for i in range(len(zc) - 1) if zc[i] < z0 <= zc[i + 1])
            put(-w / 2 - p0, w / 2 + p0, zc[i1] + 0.006, z0 + 0.02, -0.75, 0.0)                          # 문지방
        # 문설주 두 단(안쪽은 벽보다 조금, 둘째는 더 나온다) — 켜마다 한 돌, 두 단의 줄눈은 엇갈린다
        for side in (-1, 1):
            for a, b, d, off in ((0.0, r0 + 0.006, d0, 0.0), (r0 + 0.006, p0 + 0.02, d1, 0.5)):
                n = max(2, int(round((top - z0) / (drum * 0.75))))
                cuts = [z0] + [z0 + (top - z0) * (i + off) / n for i in range(1 if off == 0 else 0, n) if (i + off) > 0] + [top]
                for za, zb in zip(cuts[:-1], cuts[1:]):
                    put(side * (w / 2 + a), side * (w / 2 + b - 0.006), za + 0.005, zb - 0.005, -0.45, d, 0.015)
        # 버팀 기둥: 밑동 → 받침돌로 갈수록 들어간다. 홀수 켜는 두 돌로 나눈다
            z_lo = self.foot - 0.7 if self.foot is not None else -1.6          # 정문 기둥은 앞 계단 속까지
            plinth = (0.35 if self.foot is None else self.foot + 0.45 * k)
            pa, pb = side * (w / 2 + p0), side * (w / 2 + p1)
            e = side * 0.07 * k
            put(pa - e, pb + e, z_lo, plinth, -0.3, d_bot + 0.08 * k, 0.04)
            n = max(2, int(round((top - plinth) / drum)))
            for i in range(n):
                za, zb = plinth + (top - plinth) * i / n, plinth + (top - plinth) * (i + 1) / n
                ta, tb = ((1 - t) ** 1.6 * (d_bot - d_top) + d_top for t in (i / n, (i + 1) / n))     # 밑에서 빨리 벌어지는 곡선
                mid = pa + (pb - pa) * (0.42 if i % 4 == 1 else 0.58)
                for a, b in ([(pa, pb)] if i % 2 == 0 else [(pa, mid), (mid, pb)]):
                    g = 0.005 * side
                    put(a + g, b - g, za + 0.006, zb - 0.006, -0.3, ta, 0.03, d1_top=tb)
            # 홍예 받침돌 두 켜(아래 켜 낮고 덜, 위 켜 높고 더 나온다) — 문설주부터 기둥 바깥까지
            lo, hi = side * (w / 2 - 0.03), side * (w / 2 + p1 + 0.08 * k)
            put(lo, side * (w / 2 + p0), top, sp - imp * 0.45, -0.45, d1 + 0.05, 0.02)
            put(side * (w / 2 + p0), hi, top, sp - imp * 0.45, -0.3, d_top + 0.05, 0.02)
            put(lo - side * 0.03, hi + side * 0.06 * k, sp - imp * 0.45, sp, -0.45, d_top + 0.14, 0.03)
        ww = w
        for i, (r, n, d) in enumerate(self.rings):
            arch_ring(kit, surf, 0.0, sp, ww, rng, ring=r, n=odd(n * k), proud=d, depth=0.5 + d, key_extra=0.0, mat="StoneTint", palette=PALETTE_DRESSED)
            ww += 2 * (r + 0.015)
        zk = sp + w / 2
        put(-0.34 * k, 0.34 * k, zk + 0.12 * k, zk + self.out + 0.02, -0.2, self.rings[-1][2] + 0.1, 0.03)          # 머릿돌


def odd(x):
    n = max(9, int(round(x)))
    return n if n % 2 else n + 1


def moulding(kit, s0, s1, z, rng, seg, holes=(), **kw):
    """돌림띠(창턱 띠 · 층 띠) — seg 마다 제 방위 Surface 로. holes = 비울 둘레"""
    for a, b in cut_spans([(s0, s1)], z, z + 0.3, holes):
        n = max(1, int(round((b - a) / seg)))
        for i in range(n):
            p, q = a + (b - a) * i / n, a + (b - a) * (i + 1) / n
            c = (p + q) / 2
            string_course(kit, Surface(R=FACE, b_center=b_of(c)), p - c, q - c, z, rng, mat="StoneTint", palette=PALETTE_DRESSED, seg_len=seg * 2, **kw)


def bars(kit, b, w, z0, spring, rng):
    """놋쇠 창살(2a 다 안 맞춤 무늬): 세로 살 셋 · 가로 살 · 아치 테두리 · 반쪽 아치 둘 · 장미 — 유리(뼈대 면에서 0.35 안) 바로 앞"""
    surf = Surface(R=FACE, b_center=b)
    bw, d0, d1 = FR["bar_width"] * min(1.0, 0.6 + w / 18.0), -0.375, -0.30
    sub = w / 4

    def line(sa, za, sb, zb, f=1.0):
        bar(kit, surf, sa, za, sb, zb, bw * f, d0, d1, rng, mat="Gilt")

    def arc(cx, cz, r, t0, t1, n, f=1.0):
        for k in range(n):
            a, c = t0 + (t1 - t0) * k / n, t0 + (t1 - t0) * (k + 1) / n
            line(cx + r * math.cos(a), cz + r * math.sin(a), cx + r * math.cos(c), cz + r * math.sin(c), f)
    for k in (-1, 0, 1):
        line(k * sub, z0, k * sub, spring + (sub - 0.03 if k else 0.0))
    step = FR["transom_step"]
    for z in [spring] + [z0 + step * k for k in range(1, 12) if z0 + step * k < spring - 1.0]:
        line(-w / 2, z, w / 2, z)
    arc(0.0, spring, w / 2 - 0.06, 0.0, math.pi, 32)
    for s in (-1, 1):
        line(s * (w / 2 - 0.06), z0, s * (w / 2 - 0.06), spring)
    for cx in (-sub, sub):
        arc(cx, spring, sub, 0.0, math.pi, 16, 0.85)
    rr = FR["rosette_ratio"] * w
    rz = spring + sub + 0.1 + rr
    arc(0.0, rz, rr, 0.0, 2 * math.pi, 24)
    for k in range(8):
        a = math.pi / 8 + math.pi / 4 * k
        line(0.18 * rr * math.cos(a), rz + 0.18 * rr * math.sin(a), rr * math.cos(a), rz + rr * math.sin(a), 0.6)
        a = math.pi / 4 * k
        for q in (0.35, -0.35):
            line(0.22 * rr * math.cos(a + q), rz + 0.22 * rr * math.sin(a + q), 0.72 * rr * math.cos(a), rz + 0.72 * rr * math.sin(a), 0.5)


def build_base_stone():
    """기단 바깥 한 벌 → SM_Tower3_BaseStone(돌) + SM_Tower3_BaseStone_Thin(놋쇠 창살 — 나나이트 끔)"""
    sb = P.STONE_BAND
    rng = random.Random(SEED)
    kit = Kit("SM_Tower3_BaseStone", seed=SEED)
    s0, s1, top = s_of(sb["seam"]), s_of(sb["seam"] + 360.0), sb["top"]
    gw, sw, d, gate = P.GRAND_WIN, P.SIDE_WIN, P.DOOR, P.GATE_WINDOW
    wins = [Window(b, gw["width"], gw["z0"], gw["spring"], 1.0) for b in P.GRAND_WINDOWS]
    wins += [Window(b if b > sb["seam"] else b + 360.0, sw["width"], sw["z0"], sw["spring"], sb["side_k"]) for b in P.SIDE_WINDOWS]
    gb = d["bearing"] + 360.0
    outer = Window(gb, gate["width"], d["sill"] - 0.5, gate["spring"], 1.0)                     # 문과 윗창을 함께 두르는 큰 테
    door = Window(gb, d["width"], d["sill"], d["top"] - d["width"] / 2, sb["door_k"], foot=d["sill"], rings=[tuple(r) for r in FR["door_rings"]], pier=FR["door_pier"])
    gs, st = s_of(gb), P.FRONT_STEPS
    steps = (gs - st["width"] / 2 + 0.3, gs + st["width"] / 2 - 0.3)                      # 앞 계단 속은 비운다
    zt = course_heights(P.GROUND_Z - 0.35, 0.0, ST["base_course"], ST["base_course"], rng)
    zc = course_heights(0.0, top, *ST["band_course_bottom_top"], rng)
    n = skin(kit, s0, s1, zt, rng, tuple(ST["base_length"]), PALETTE_BASE, lambda a, b, za: ST["base_chip"], holes=[(*steps, -9.0, 0.0)], depth=0.3, joint=0.02, r_of_z=talus_r)
    holes = [(*steps, 0.0, d["sill"] - 0.45)]
    for w in wins + [outer]:
        holes += w.holes(zc)
    n += skin(kit, s0, s1, zc, rng, tuple(ST["band_length"]), PALETTE_BODY, lambda a, b, za: 0.1 + (0.3 if za < 1.2 else 0.0), holes=holes,
              long_p=ST["long_p"], long_len=tuple(ST["long_len"]))
    for w in wins:
        w.build(kit, zc, rng)
    outer.build(kit, zc, rng, sill=False)
    # ── 정문 칸 안: 문 둘레 벽(큰 테 안, 벽면 그대로) · 문 테 · 창턱 선반(윗창 밑) · 깃발 자리 ──
    hw = outer.w / 2
    zp = course_heights(d["sill"], gate["z0"] - 0.45, ST["band_course_bottom_top"][1], ST["band_course_bottom_top"][1], rng)
    n += panel(kit, gb, hw, zp, rng, door.holes(zp))
    door.build(kit, zp, rng, sill=False)
    surf = Surface(R=FACE, b_center=gb)

    def put(a, b, za, zb, d0, d1, bevel=0.03, **kw):
        block(kit, surf, a, b, za, zb, d0, d1, rng, mat="StoneTint", tint=pick(PALETTE_DRESSED, rng), bevel=bevel, **kw)
    zs = gate["z0"]
    for i in range(5):                                                                    # 창턱 선반 두 켜
        a, b = -hw + 2 * hw * i / 5, -hw + 2 * hw * (i + 1) / 5
        put(a + 0.004, b - 0.004, zs - 0.45, zs - 0.2, -0.5, 0.18)
        put(a + 0.004, b - 0.004, zs - 0.2, zs + 0.01, -0.5, 0.34)
    for s in (-1.15, 1.15):                                                               # 까치발 둘 — 깃대를 문다
        put(s - 0.17, s + 0.17, zs - 1.0, zs - 0.45, -0.2, 0.16, d1_top=FR["door_banner"][2] + 0.1)
    gate_lamps(kit, gb, d["width"] / 2 + (FR["door_pier"][0] + FR["door_pier"][1]) / 2, FR["door_pier"][2])
    # ── 띠: 창턱 띠(창 밑) · 층 띠(윗면 = 아치 시작) · 처마 띠(테라스 바닥 밑) ──
    def spans(ws, pad):
        return [(w.sc - w.w / 2 - w.pier[1] + pad, w.sc + w.w / 2 + w.pier[1] - pad, -99.0, 99.0) for w in ws]
    moulding(kit, s0, s1, gw["z0"] - 0.29, rng, 1.4, holes=[(*steps, -99.0, 99.0)] + spans([outer], 0.2), profile=tuple(tuple(v) for v in FR["sill_profile"]))
    moulding(kit, s0, s1, sb["string"] - 0.30, rng, 1.6, holes=spans([w for w in wins if w.spring > 10.0] + [outer], 0.2))
    moulding(kit, s0, s1, top, rng, 1.6, profile=((0.0, 0.0), (0.10, 0.02), (0.16, 0.12), (0.30, 0.18), (0.34, 0.26), (0.34, 0.38), (0.0, 0.41)))
    # ── 놋쇠 창살 · 깃대(가는 것) ──
    kit.thin = True
    for w in wins:
        bars(kit, w.b, w.w, w.z0, w.spring, rng)
    bars(kit, gb, gate["width"] - 0.06, gate["z0"], gate["spring"], rng)
    bw, bl, bd = FR["door_banner"]
    bar(kit, surf, -1.35, zs - 0.62, 1.35, zs - 0.62, 0.07, bd, bd + 0.07, rng, mat="Gilt")
    gate_banner(kit, surf, bw, bl, zs - 0.6, bd + 0.035)
    kit.thin = False
    print(f"[tower3 돌] 기단 마름돌 {n}")
    return [m for m in kit.build_split(smooth_angle=30.0) if m]


def gate_banner(kit, surf, w, h, z, d):
    """정문 깃발(원화 ext-a2-land): 깃대에서 쐐기돌 앞으로 내려와 문 아치 머리를 조금 덮는 뾰족 끝 — 그림은 SM_Tower_Banner 와 같은 한 장(폭 : 길이 = 1 : 2)"""
    bm = bmesh.new()
    uvl = bm.loops.layers.uv.new("UVMap")
    nx, nz = 8, 20
    g = {}
    for i in range(nx + 1):
        for j in range(nz + 1):
            u, v = i / nx, j / nz
            vz = v * (1.0 - 0.18 * abs(u - 0.5) * 2)                                    # 옆이 짧고 가운데가 뾰족
            g[i, j] = (bm.verts.new(surf.point((u - 0.5) * w, z - vz * h, d + 0.05 * math.sin(u * 2 * math.pi + v * 2.2) * v)), (u, 1 - vz))
    for i in range(nx):
        for j in range(nz):
            q = [g[i, j], g[i, j + 1], g[i + 1, j + 1], g[i + 1, j]]
            f = bm.faces.new([p[0] for p in q])
            for loop, p in zip(f.loops, q):
                loop[uvl].uv = p[1]
    out = (surf.point(0.0, z, 1.0) - surf.point(0.0, z, 0.0)).normalized()
    bm.normal_update()
    if sum((f.normal.dot(out) for f in bm.faces)) < 0:
        for f in bm.faces:
            f.normal_flip()
    back = bm.copy()
    for f in back.faces:
        f.normal_flip()
    bmesh.ops.translate(back, verts=back.verts, vec=-0.02 * out)
    kit.add(bm, mat="Banner", keep_uv=True, smooth=True)
    kit.add(back, mat="Banner", keep_uv=True, smooth=True)


def gate_lamps(kit, b, s, d):
    """정문 양옆 등 자리(회색 덩이 — 벽등 메시가 아직 없다): 바깥 기둥 앞, 여섯모 등 + 벽에 문 팔"""
    w, h, zc = FR["door_lamp"]
    r = w / 2
    for q in (-s, s):
        surf = Surface(R=FACE, b_center=b + b_of(q))
        c = surf.point(0.0, zc, d + r + 0.08)
        prof = [(0.0, -h / 2), (0.05, -h * 0.42), (r * 0.55, -h * 0.3), (r * 0.72, -h * 0.26), (r * 0.85, h * 0.16), (r, h * 0.18), (r * 0.5, h * 0.32), (0.05, h * 0.4), (0.0, h / 2)]
        kit.add(lathe(prof, 6), T(*c), "StoneDark")
        block(kit, surf, -0.04, 0.04, zc + h * 0.36, zc + h * 0.42, d - 0.1, d + r + 0.12, random.Random(1), mat="StoneDark", bevel=0.005)


def panel(kit, b, hw, zs, rng, holes):
    """큰 테 안 벽(둘레 ±hw) — 켜마다 끝을 맞춘 마름돌"""
    surf, n, sc = Surface(R=FACE, b_center=b), 0, s_of(b)
    for k in range(len(zs) - 1):
        za, zb = zs[k], zs[k + 1]
        m = 7 if k % 2 else 6
        cuts = [-hw + 2 * hw * (i + rng.uniform(-0.12, 0.12) * (0 < i < m)) / m for i in range(m + 1)]
        for p, q in zip(cuts[:-1], cuts[1:]):
            for a, c in cut_spans([(sc + p, sc + q)], za, zb, holes):
                if c - a < 0.08:
                    continue
                stone(kit, surf, a - sc + 0.006, c - sc - 0.006, za + 0.006, zb - 0.006, rng, depth=0.25, mat="StoneTint", tint=pick(PALETTE_BODY, rng), cell=0.2, back=False)
                n += 1
    return n
