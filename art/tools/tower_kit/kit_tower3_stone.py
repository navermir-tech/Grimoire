"""마법탑 2b — 탑 전체에 돌 입히기(docs/art/tower-redesign.md 「2b」). 차례 1: 기단 바깥 띠(밑동 비탈 ~ 층 띠 13.6 m).

- 2a 시험 조각에서 확정한 방식 그대로: 곡면 마름돌 겉켜(kit_stone.stone) + 두 겹 아치 테 · 문설주 · 받침돌 · 붙임 기둥 · 창턱 띠 · 층 띠. 값은 모두 tower_style.json.
- 뼈대 벽(SM_Tower3_Base, 바깥면 r 25)은 그대로 두고 돌을 그 앞 3.5 cm 에 세운다 — 뼈대 면이 줄눈 바탕이 된다. 충돌 메시도 그대로.
- 입히는 방위는 tower3_plan.STONE_BAND 의 a0 ~ a1 하나다. 정문 칸(340 ~ 20°)은 아직 뺐다 → a0 · a1 을 0 · 360 으로 바꾸고 정문 테를 더하면 된다.
- 돌마다 제 방위를 가운데로 한 Surface 를 쓴다(한 바퀴를 한 Surface 로 펴면 ±180° 에서 UV 가 튄다).
"""
import math
import random

from kit_common import Kit
from kit_stone import (PALETTE_BASE, PALETTE_BODY, PALETTE_DRESSED, STYLE, Surface, arch_ring, block, course_heights, pick, stone,
                       string_course)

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


def skin(kit, s0, s1, zs, rng, length, palette, chip_of, holes=(), long_p=0.0, long_len=(2.0, 2.8), depth=0.25, joint=0.012, r_of_z=None, min_len=0.22):
    """켜 목록 zs 사이를 마름돌로 — s 는 겉면 기준 둘레(m). 막돌(min_len 보다 짧은 조각)은 옆 돌에 붙인다"""
    n = 0
    for k in range(len(zs) - 1):
        za, zb = zs[k], zs[k + 1]
        row, s = [], s0 - (rng.uniform(0.2, 0.8) * length[0] if k % 2 else 0.0)
        while s < s1 - 1e-6:
            ln = rng.uniform(*long_len) if rng.random() < long_p else rng.uniform(*length)
            if s1 - (s + ln) < length[0] * 0.5:
                ln = s1 - s
            row.append((max(s, s0), min(s + ln, s1)))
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
    """큰 창 · 옆 창 둘레 테돌 한 벌(2a 다 안 맞춤 값 × k)"""

    def __init__(self, b, w, z0, spring, k):
        self.b, self.w, self.z0, self.spring, self.k = b, w - 0.06, z0, spring, k     # 테 안쪽은 뼈대 구멍보다 3 cm 안(면이 겹치지 않게)
        self.sc = s_of(b)
        self.ring_in, self.ring_out = FR["ring_in"] * k, FR["ring_out"] * k
        self.pil, self.pil_out = (v * k for v in FR["pilaster"])
        self.jl = ST["jamb_lengths"] if k > 0.9 else [self.pil + 0.05] * 2             # 작은 창은 문설주를 붙임 기둥 밑까지(사이에 막돌이 끼지 않게)

    def holes(self, zc):
        out = []
        for i in range(len(zc) - 1):
            if zc[i + 1] > self.z0 and zc[i] < self.spring:
                h = self.w / 2 + self.jl[i % 2] - 0.004
                out.append((self.sc - h, self.sc + h, zc[i] + 0.02, zc[i + 1] - 0.02))
        rr = self.w / 2 + 0.06                               # 구멍만 비운다 — 테가 돌 앞에 나와 있어 돌은 테 뒤로 들어간다(켜 높이만큼 벌어지는 세모 틈이 안 생기게)
        z = self.spring
        while z < self.spring + rr:
            q = rr * rr - (z - self.spring) ** 2
            if q > 0:
                out.append((self.sc - math.sqrt(q), self.sc + math.sqrt(q), z, z + 0.1))
            z += 0.1
        return out

    def build(self, kit, zc, rng):
        k, w, z0, sp = self.k, self.w, self.z0, self.spring
        surf = Surface(R=FACE, b_center=self.b)

        def put(a, b, za, zb, d0, d1, bevel=0.02):
            block(kit, surf, a, b, za, zb, d0, d1, rng, mat="StoneTint", tint=pick(PALETTE_DRESSED, rng), bevel=bevel)
        imp = FR["impost_height"] * k
        for i in range(len(zc) - 1):                       # 문설주
            za, zb = max(zc[i], z0), min(zc[i + 1], sp - imp)
            if zb - za < 0.1:
                continue
            for side in (-1, 1):
                a, b = sorted((side * w / 2, side * (w / 2 + self.jl[i % 2])))
                put(a + 0.006, b - 0.006, za + 0.006, zb - 0.006, -0.45, 0.03)
        i1 = next(i for i in range(len(zc) - 1) if zc[i] < z0 <= zc[i + 1])
        h = w / 2 + self.jl[i1 % 2]
        put(-h + 0.01, h - 0.01, zc[i1] + 0.006, z0 + 0.02, -0.75, 0.0)                              # 문지방
        arch_ring(kit, surf, 0.0, sp, w, rng, ring=self.ring_in, n=odd(FR["ring_in_count"] * k), proud=FR["ring_in_proud"], key_extra=FR["keystone_extra"] * k,
                  mat="StoneTint", palette=PALETTE_DRESSED)
        arch_ring(kit, surf, 0.0, sp, w + 2 * (self.ring_in + 0.015), rng, ring=self.ring_out, n=odd(FR["ring_out_count"] * k), proud=FR["ring_out_proud"],
                  key_extra=0.0, mat="StoneTint", palette=PALETTE_DRESSED)
        sill = z0 - 0.29
        for side in (-1, 1):
            def span(a, b):
                return sorted((side * (w / 2 + a), side * (w / 2 + b)))
            put(*span(-0.02, self.pil_out + 0.12 * k), sp - imp, sp, -0.45, FR["impost_proud"], 0.03)         # 홍예 받침돌
            pa, pb = span(self.pil, self.pil_out)
            put(pa - 0.09 * k, pb + 0.09 * k, sill + 0.29, sill + 0.65, -0.2, 0.19, 0.03)                        # 붙임 기둥 받침 · 북 돌 · 머리
            zp, zcap = sill + 0.65, sp - imp - 0.32
            nd = max(1, round((zcap - zp) / FR["pilaster_drum"]))
            for j in range(nd):
                put(pa, pb, zp + (zcap - zp) * j / nd + 0.006, zp + (zcap - zp) * (j + 1) / nd - 0.006, -0.2, FR["pilaster_proud"], 0.04)
            put(pa - 0.09 * k, pb + 0.09 * k, zcap, sp - imp, -0.2, 0.19, 0.03)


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


def build_base_stone():
    """기단 바깥 띠 한 벌 → SM_Tower3_BaseStone"""
    sb = P.STONE_BAND
    rng = random.Random(SEED)
    kit = Kit("SM_Tower3_BaseStone", seed=SEED)
    s0, s1, top = s_of(sb["a0"]), s_of(sb["a1"]), sb["z1"]
    full = sb["a1"] - sb["a0"] >= 360.0 - 1e-6
    gw, sw = P.GRAND_WIN, P.SIDE_WIN
    wins = [Window(b, gw["width"], gw["z0"], gw["spring"], 1.0) for b in P.GRAND_WINDOWS]
    wins += [Window(b, sw["width"], sw["z0"], sw["spring"], sb["side_k"]) for b in P.SIDE_WINDOWS]
    # ── 밑동 비탈(어둡고 거친 큰 돌) — 땅 밑 0.35 m 까지 ──
    zt = course_heights(P.GROUND_Z - 0.35, 0.0, ST["base_course"], ST["base_course"], rng)
    zc = course_heights(0.0, top, *ST["band_course_bottom_top"], rng)
    # ── 정문 칸과 만나는 끝: 귀돌(길고 짧은 테돌이 번갈아 물린다) ──
    ends = [] if full else [(s0, 1), (s1, -1)]
    q_holes, jl = [], ST["jamb_lengths"]
    for e, d in ends:
        for zs_ in (zt, zc):
            for i in range(len(zs_) - 1):
                a, b = sorted((e, e + d * jl[i % 2] * 1.6))
                q_holes.append((a - 0.001, b + 0.001, zs_[i] + 0.02, zs_[i + 1] - 0.02))
                f = talus_r((zs_[i] + zs_[i + 1]) / 2) / FACE if zs_ is zt else 1.0
                c = (a + b) / 2
                surf = Surface(b_center=b_of(c), R_of_z=talus_r) if zs_ is zt else Surface(R=FACE, b_center=b_of(c))
                block(kit, surf, (a - c) * f + 0.006, (b - c) * f - 0.006, zs_[i] + 0.006, zs_[i + 1] - 0.006, -0.3, 0.035, rng, mat="StoneTint",
                      tint=pick(PALETTE_BASE if zs_ is zt else PALETTE_DRESSED, rng), bevel=0.03)
    n = skin(kit, s0, s1, zt, rng, tuple(ST["base_length"]), PALETTE_BASE, lambda a, b, za: ST["base_chip"], holes=q_holes, depth=0.3, joint=0.02, r_of_z=talus_r)
    # ── 기단 띠 ──
    holes = list(q_holes)
    for w in wins:
        holes += w.holes(zc)
    n += skin(kit, s0, s1, zc, rng, tuple(ST["band_length"]), PALETTE_BODY, lambda a, b, za: 0.1 + (0.3 if za < 1.2 else 0.0), holes=holes,
              long_p=ST["long_p"], long_len=tuple(ST["long_len"]))
    for w in wins:
        w.build(kit, zc, rng)
    # ── 창턱 띠(창 밑 한 바퀴) · 층 띠(아치 테를 비켜) ──
    moulding(kit, s0, s1, gw["z0"] - 0.29, rng, 1.4, profile=tuple(tuple(v) for v in FR["sill_profile"]))
    arch_holes = []
    for w in wins:
        rr = w.w / 2 + w.ring_in + w.ring_out + 0.02
        dz = top - w.spring
        if 0 <= dz < rr:
            h = math.sqrt(rr * rr - dz * dz)
            arch_holes.append((w.sc - h, w.sc + h, top - 1, top + 1))
    moulding(kit, s0, s1, top, rng, 1.6, holes=arch_holes)
    print(f"[tower3 돌] 기단 마름돌 {n}")
    return [kit.build(smooth_angle=30.0)]
