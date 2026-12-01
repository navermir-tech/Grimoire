# -*- coding: utf-8 -*-
"""마법탑 건축 조사 문서(docs/art/tower-architecture.md)의 도해를 만든다.

python docs/public/art/tower-architecture/make_figures.py
→ 같은 폴더에 fig-*.svg 일곱 장 + diag-board.jpg(지금 탑 스샷 · 콘셉트 모음, 스샷 폴더가 있을 때만)

외부 라이브러리 없이 SVG 를 글자로 쓴다(진단 모음만 Pillow). 수치는 문서 본문과 같다.
"""
import math
import os
import random

OUT = os.path.dirname(os.path.abspath(__file__))
FONT = "'Pretendard','Noto Sans KR','Malgun Gothic','Apple SD Gothic Neo',sans-serif"
C = dict(
    bg="#fbf8f1", ink="#2f2a25", sub="#6b6258", stone="#eadfc6", stone2="#dfd0ae", stone3="#d2c09b",
    mortar="#b3a68f", core="#c4b8a2", dark="#5e564c", bad="#c0392b", good="#2e7d4f", light="#e8a317",
    water="#3b6ea8", moss="#6f8f3a", slate="#43527a", brass="#b8892f", glass="#a9cde0", grid="#e3dccd",
    rough="#cdbb95", ground="#a7b98a", sea="#8fb3cf", ivy="#4f7d32",
)


def f(v):
    return f"{v:.1f}"


class SVG:
    def __init__(self, w, h):
        self.w, self.h, self.items = w, h, []

    def raw(self, s):
        self.items.append(s)

    def rect(self, x, y, w, h, fill="none", stroke="none", sw=1, extra=""):
        self.raw(f'<rect x="{f(x)}" y="{f(y)}" width="{f(w)}" height="{f(h)}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}" {extra}/>')

    def poly(self, pts, fill="none", stroke="none", sw=1, extra=""):
        p = " ".join(f"{f(x)},{f(y)}" for x, y in pts)
        self.raw(f'<polygon points="{p}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}" stroke-linejoin="round" {extra}/>')

    def pline(self, pts, stroke=C["ink"], sw=1, extra=""):
        p = " ".join(f"{f(x)},{f(y)}" for x, y in pts)
        self.raw(f'<polyline points="{p}" fill="none" stroke="{stroke}" stroke-width="{sw}" stroke-linejoin="round" stroke-linecap="round" {extra}/>')

    def line(self, x1, y1, x2, y2, stroke=C["ink"], sw=1, extra=""):
        self.raw(f'<line x1="{f(x1)}" y1="{f(y1)}" x2="{f(x2)}" y2="{f(y2)}" stroke="{stroke}" stroke-width="{sw}" stroke-linecap="round" {extra}/>')

    def circle(self, x, y, r, fill="none", stroke="none", sw=1, extra=""):
        self.raw(f'<circle cx="{f(x)}" cy="{f(y)}" r="{f(r)}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}" {extra}/>')

    def path(self, d, fill="none", stroke=C["ink"], sw=1, extra=""):
        self.raw(f'<path d="{d}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}" stroke-linejoin="round" {extra}/>')

    def text(self, x, y, t, size=14, anchor="start", fill=C["ink"], weight="normal", extra=""):
        t = t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
        self.raw(f'<text x="{f(x)}" y="{f(y)}" font-size="{size}" text-anchor="{anchor}" fill="{fill}" font-weight="{weight}" {extra}>{t}</text>')

    def arrow(self, x1, y1, x2, y2, color, sw=2.0, head=8):
        self.line(x1, y1, x2, y2, color, sw)
        a = math.atan2(y2 - y1, x2 - x1)
        p1 = (x2 - head * math.cos(a - 0.45), y2 - head * math.sin(a - 0.45))
        p2 = (x2 - head * math.cos(a + 0.45), y2 - head * math.sin(a + 0.45))
        self.poly([(x2, y2), p1, p2], fill=color)

    def badge(self, x, y, n, color=C["ink"]):
        self.circle(x, y, 11, fill=color)
        self.text(x, y + 4.5, str(n), 12, "middle", "#ffffff", "bold")

    def save(self, name):
        head = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.w} {self.h}" width="{self.w}" height="{self.h}" '
                f'font-family="{FONT}">\n<rect width="100%" height="100%" fill="{C["bg"]}"/>\n')
        with open(os.path.join(OUT, name), "w", encoding="utf-8") as fp:
            fp.write(head + "\n".join(self.items) + "\n</svg>\n")
        print("wrote", name)


def arc_pts(cx, cy, r, a0, a1, n=40):
    """a = 위(북)에서 시계 방향 각(rad). SVG 좌표"""
    return [(cx + r * math.sin(a0 + (a1 - a0) * k / n), cy - r * math.cos(a0 + (a1 - a0) * k / n)) for k in range(n + 1)]


def ring_seg(cx, cy, r0, r1, a0, a1, n=12):
    return arc_pts(cx, cy, r1, a0, a1, n) + arc_pts(cx, cy, r0, a1, a0, n)


# ───────────────────────── 1. 벽 평면 단면 ─────────────────────────

def fig_wall_plan():
    W, H = 1200, 450
    s = SVG(W, H)
    rng = random.Random(3)
    s.text(W / 2, 34, "바깥벽 평면 단면 — 지금 키트와 실제 마름돌 벽 (반지름을 줄여 틈을 과장해 그림)", 19, "middle", weight="bold")
    S = 62.0          # px/m
    R, D = 5.0, 1.1   # 그림용 반지름 · 벽 두께(m)
    for pi, (title, ok) in enumerate([("지금(3판) — 곧은 상자 돌을 원 둘레에 놓음", False), ("실제 — 겉켜 마름돌 + 속채움 + 안켜, 줄눈은 모르타르", True)]):
        cx = 300 + pi * 600
        cy = 165 + R * S
        s.text(cx, 72, title, 16, "middle", C["bad"] if not ok else C["good"], "bold")
        win_half = math.radians(7.5)
        if not ok:
            # 뒤 막이 띠(안쪽 면에서 25~45 cm) — 창 둘레에서 통째로 빠짐
            leak_half = math.radians(19)
            for a0, a1 in [(-0.8, -leak_half), (leak_half, 0.8)]:
                s.poly(ring_seg(cx, cy, (R - D + 0.25) * S, (R - D + 0.45) * S, a0, a1, 30), fill=C["dark"])
            # 상자 돌
            a = -0.78
            bounds = []
            while a < 0.78:
                bounds.append(a)
                L = rng.uniform(0.8, 1.3)
                da = L / R
                mid = a + da / 2
                if abs(mid) < win_half + da / 2 - 0.02:
                    a += da
                    continue
                chord = 2 * (R - D / 2) * math.sin(da / 2) - 0.08
                t = (math.cos(mid), math.sin(mid))      # 접선(SVG)
                nrm = (math.sin(mid), -math.cos(mid))   # 바깥(SVG)
                c = (cx + (R - D / 2) * S * nrm[0], cy + (R - D / 2) * S * nrm[1])
                pts = []
                for sn, st in [(1, -1), (1, 1), (-1, 1), (-1, -1)]:
                    pts.append((c[0] + sn * D / 2 * S * nrm[0] + st * chord / 2 * S * t[0], c[1] + sn * D / 2 * S * nrm[1] + st * chord / 2 * S * t[1]))
                s.poly(pts, fill=C["stone2"], stroke=C["ink"], sw=1.2)
                a += da
            for a0, a1 in [(-0.8, -leak_half), (leak_half, 0.8)]:      # 돌 속에 숨긴 막이 띠(틈 사이로만 보인다)
                s.poly(ring_seg(cx, cy, (R - D + 0.25) * S, (R - D + 0.45) * S, a0, a1, 30), fill=C["dark"], extra='fill-opacity="0.8"')
            s.pline(arc_pts(cx, cy, R * S, -0.8, 0.8, 60), C["sub"], 1, 'stroke-dasharray="5 4"')
            s.text(cx + 250, cy - R * S + 40, "원래 원(바깥 면)", 12, "middle", C["sub"])
            # 새는 빛
            for a_ in [b for b in bounds if win_half + 0.02 < abs(b) < leak_half]:
                if True:
                    x0, y0 = cx + (R - D - 0.5) * S * math.sin(a_), cy - (R - D - 0.5) * S * math.cos(a_)
                    x1, y1 = cx + (R + 0.7) * S * math.sin(a_), cy - (R + 0.7) * S * math.cos(a_)
                    s.arrow(x0, y0, x1, y1, C["light"], 3, 10)
            s.text(cx, cy - (R + 0.95) * S, "밤에 빛이 샌다 — 창 옆 30~80 cm 띠에 뒤 막이가 없다", 13, "middle", C["bad"], "bold")
            s.badge(cx - 230, 345, 1, C["bad"])
            s.text(cx - 215, 349, "V 자 틈: 바깥 면에서 벌어짐", 12.5, fill=C["bad"])
            s.badge(cx - 230, 372, 2, C["bad"])
            s.text(cx - 215, 376, "줄눈 2.4 cm 가 벽을 꿰뚫음", 12.5, fill=C["bad"])
            s.badge(cx - 230, 399, 3, C["bad"])
            s.text(cx - 215, 403, "막이 띠 하나가 전부(검은 띠)", 12.5, fill=C["bad"])
        else:
            # 모르타르 바탕(속이 꽉 찬 벽)
            for a0, a1 in [(-0.8, -win_half), (win_half, 0.8)]:
                s.poly(ring_seg(cx, cy, (R - D) * S, R * S, a0, a1, 40), fill=C["mortar"])
            # 속채움 막돌
            for k in range(170):
                a_ = rng.uniform(-0.78, 0.78)
                if abs(a_) < win_half + 0.12:
                    continue
                rr = rng.uniform(R - D + 0.33, R - 0.5)
                sz = rng.uniform(0.06, 0.13) * S
                x0, y0 = cx + rr * S * math.sin(a_), cy - rr * S * math.cos(a_)
                pts = [(x0 + sz * math.cos(t) * rng.uniform(0.6, 1.0), y0 + sz * math.sin(t) * rng.uniform(0.6, 1.0)) for t in [k2 * 2 * math.pi / 6 + rng.uniform(-0.3, 0.3) for k2 in range(6)]]
                s.poly(pts, fill=C["core"], stroke=C["sub"], sw=0.6)
            # 겉켜(쐐기 · 곡면) · 안켜
            for (r0, r1, lo, hi, fill) in [(R - 0.45, R, 0.7, 1.1, C["stone2"]), (R - D, R - D + 0.28, 0.35, 0.55, C["stone"])]:
                for side in (-1, 1):
                    a = win_half + (0.03 if r0 > R - 0.5 else 0.1)
                    while a < 0.78:
                        L = rng.uniform(lo, hi)
                        da = L / r1
                        a1 = min(a + da, 0.79)
                        aa0, aa1 = (a, a1) if side > 0 else (-a1, -a)
                        gap = 0.012 / r1
                        s.poly(ring_seg(cx, cy, r0 * S, r1 * S, aa0 + gap, aa1 - gap, 10), fill=fill, stroke=C["ink"], sw=0.8)
                        a = a1
            # 벌어진 창(안쪽이 넓다)
            o, i = 0.55, 1.15
            for sgn in (-1, 1):
                ao, ai = sgn * o / R, sgn * i / (R - D)
                s.line(cx + R * S * math.sin(ao), cy - R * S * math.cos(ao), cx + (R - D) * S * math.sin(ai), cy - (R - D) * S * math.cos(ai), C["ink"], 1.6)
            for k in range(-3, 4):
                a_o, a_i = k * 0.09 / R, k * 0.3 / (R - D)
                s.arrow(cx + (R + 0.6) * S * math.sin(a_o), cy - (R + 0.6) * S * math.cos(a_o), cx + (R - D - 0.35) * S * math.sin(a_i), cy - (R - D - 0.35) * S * math.cos(a_i), C["light"], 1.6, 7)
            s.text(cx, cy - (R + 0.95) * S, "창 안쪽을 벌려(splay) 두꺼운 벽에서도 빛이 넓게 든다", 13, "middle", C["good"], "bold")
            s.badge(cx - 230, 345, 1, C["good"])
            s.text(cx - 215, 349, "겉켜: 겉면이 원을 따라 굽고 줄눈은 반지름 방향", 12.5, fill=C["good"])
            s.badge(cx - 230, 372, 2, C["good"])
            s.text(cx - 215, 376, "줄눈 3~13 mm 를 모르타르가 채운다", 12.5, fill=C["good"])
            s.badge(cx - 230, 399, 3, C["good"])
            s.text(cx - 215, 403, "속은 막돌 + 모르타르로 꽉 참 → 빛이 지날 길이 없다", 12.5, fill=C["good"])
        s.text(cx, cy - (R - D) * S + 30, "실내", 14, "middle", C["sub"])
        s.text(cx, cy - (R + 0.3) * S - 6, "바깥", 14, "middle", C["sub"])
    s.text(W / 2, H - 18, "왼쪽 수치는 키트 코드(kit_common.ashlar_ring · kit_tower2.backing), 오른쪽은 조사 요약(줄눈 폭 · 속채움 벽) — 본문 「조사 요약」 출처", 12, "middle", C["sub"])
    s.save("fig-wall-plan.svg")


# ───────────────────────── 2. 입면 쌓기 패턴 ─────────────────────────

def pointed_arch(cx, base_y, w, spring, S, n=14, offset=0.0):
    """두 중심 뾰족 아치 윤곽(SVG). offset > 0 이면 바깥으로 넓힌 윤곽"""
    R = w * 0.8 + offset
    hw = w / 2 + offset
    pts_l, pts_r = [], []
    top_h = math.sqrt(R * R - (R - hw) ** 2)
    for k in range(n + 1):
        h = top_h * k / n
        x = (hw - R) + math.sqrt(max(R * R - h * h, 0))
        pts_r.append((cx + x * S, base_y - (spring + h) * S))
        pts_l.append((cx - x * S, base_y - (spring + h) * S))
    return pts_l, pts_r, top_h


def fig_courses():
    W, H = 1200, 900
    s = SVG(W, H)
    rng = random.Random(7)
    S = 52.0
    s.text(W / 2, 34, "입면 — 돌 쌓기 패턴 (같은 배율, 가로 10 m × 높이 11 m)", 19, "middle", weight="bold")
    # 왼쪽: 지금
    x0, y0 = 60, 650
    s.text(x0 + 260, 72, "지금 — 같은 무작위 하나(단 0.40~0.52 m · 돌 0.8~1.4 m)", 15.5, "middle", C["bad"], "bold")
    s.rect(x0, y0 - 11 * S, 10 * S, 11 * S, fill=C["dark"])
    z = 0.0
    win = (5.0, 3.2, 1.2, 5.6)   # 가운데 x, 아래, 폭, 위
    while z < 11 - 0.3:
        h = min(rng.uniform(0.40, 0.52), 11 - z)
        x = rng.uniform(-0.6, 0)
        while x < 10:
            L = rng.uniform(0.8, 1.4)
            a, b = max(x, 0), min(x + L, 10)
            cut = win[1] - 0.2 < z + h / 2 < win[3] + 0.3
            if cut and a < win[0] + win[2] / 2 + 0.25 and b > win[0] - win[2] / 2 - 0.25:
                if a < win[0] - win[2] / 2 - 0.25:
                    b = win[0] - win[2] / 2 - 0.25
                elif b > win[0] + win[2] / 2 + 0.25:
                    a = win[0] + win[2] / 2 + 0.25
                else:
                    x += L
                    continue
            g = 0.024 + 0.05
            sh = rng.choice([C["stone"], C["stone2"], C["stone3"], C["stone"]])
            px, py, pw, ph = x0 + (a + g / 2) * S, y0 - (z + h - g / 2) * S, (b - a - g) * S, (h - g) * S
            if pw > 2:
                off = rng.uniform(-3, 3)          # 돌마다 다른 면 깊이
                s.rect(px + 2, py + 2, pw, ph, fill="#00000033")
                s.rect(px + off * 0.3, py, pw, ph, fill=sh, stroke=C["ink"], sw=0.7)
                if rng.random() < 0.6:            # 평면 하나로 벤 귀퉁이
                    cx_, cy_ = (px, py) if rng.random() < 0.5 else (px + pw, py + ph)
                    dx, dy = rng.uniform(6, 16) * (1 if cx_ == px else -1), rng.uniform(5, 12) * (1 if cy_ == py else -1)
                    s.poly([(cx_, cy_), (cx_ + dx, cy_), (cx_, cy_ + dy)], fill=C["rough"], stroke=C["ink"], sw=1.1)
            x += L
        z += h
    s.rect(x0 + (win[0] - win[2] / 2) * S, y0 - win[3] * S, win[2] * S, (win[3] - win[1]) * S, fill=C["glass"], stroke=C["ink"], sw=1.5)
    for i, t in enumerate(["큰 돌 · 작은 돌 · 테돌의 위계가 없다 — 어디나 같은 무늬",
                           "귀퉁이를 평면 하나로 벰(60 %) + 40° 하드 엣지 — 칼자국",
                           "돌마다 면 깊이가 달라 이음매가 어긋나 보인다(그림자)",
                           "창 둘레에서 줄이 그냥 끊기고 테만 붙인다",
                           "줄눈 2.4 cm + V 틈 — 뒤의 검은 막이가 줄로 보인다"]):
        s.badge(x0 + 12, 690 + i * 24, i + 1, C["bad"])
        s.text(x0 + 30, 694 + i * 24, t, 12.5)

    # 오른쪽: 제안
    x0 = 640
    s.text(x0 + 260, 72, "제안 — 밑동 · 몸 · 테돌을 나눈 마름돌", 15.5, "middle", C["good"], "bold")
    s.rect(x0, y0 - 11 * S, 10 * S, 11 * S, fill=C["mortar"])
    # 밑동(비탈 — 입면에선 아래가 조금 넓다) : 큰 거친 돌 두 켜 + 비탈 갓돌
    courses = [(0.0, 0.85, "plinth"), (0.85, 1.65, "plinth"), (1.65, 1.95, "skew")]
    z = 1.95
    hts = [0.66, 0.64, 0.62, 0.6, 0.58, 0.58, 0.56]
    k = 0
    while z < 11 - 0.2:
        if abs(z - 8.2) < 0.32 and not any(c[2] == "string" for c in courses):
            courses.append((z, z + 0.32, "string"))
            z += 0.32
            continue
        h = hts[min(k, len(hts) - 1)]
        courses.append((z, min(z + h, 11), "ashlar"))
        z += h
        k += 1
    win = (5.0, 3.15, 1.3, 2.3)   # 가운데 · 문지방 높이 · 폭 · 아치 시작 높이(문지방 위)
    sill_z = win[1]
    jamb_hw = win[2] / 2
    prev = []
    for ci, (za, zb, kind) in enumerate(courses):
        h = zb - za
        if kind == "string":
            s.rect(x0 - 6, y0 - zb * S, 10 * S + 12, h * S, fill=C["stone"], stroke=C["ink"], sw=1)
            s.rect(x0 - 6, y0 - (za + 0.08) * S, 10 * S + 12, 0.08 * S, fill=C["stone3"], stroke=C["ink"], sw=0.6)
            continue
        if kind == "skew":
            s.poly([(x0 - 14, y0 - za * S), (x0 + 10 * S + 14, y0 - za * S), (x0 + 10 * S, y0 - zb * S), (x0, y0 - zb * S)], fill=C["stone2"], stroke=C["ink"], sw=1)
            continue
        lo, hi = (1.4, 2.3) if kind == "plinth" else (0.9, 1.6)
        ext = 14 if kind == "plinth" else 0
        cuts = []
        in_win = sill_z - 0.05 < (za + zb) / 2 < sill_z + win[3] + 1.3
        joints = []
        x = -rng.uniform(0.2, 0.9)
        while x < 10:
            L = rng.uniform(lo, hi)
            joints.append(x + L)
            x += L
        # 이전 켜와 겹치는 세로 줄눈은 1/3 이상 엇갈리게 옮긴다
        fixed = []
        for j in joints:
            for p in prev:
                if abs(j - p) < 0.3:
                    j = p + (0.35 if j >= p else -0.35)
            fixed.append(j)
        prev = fixed
        edges = [-0.5] + fixed
        for a, b in zip(edges[:-1], edges[1:]):
            a2, b2 = max(a, 0), min(b, 10)
            if b2 - a2 < 0.05:
                continue
            if in_win:
                wl, wr = win[0] - jamb_hw - 0.28, win[0] + jamb_hw + 0.28
                if b2 > wl and a2 < wr:
                    if a2 < wl:
                        b2 = wl
                    elif b2 > wr:
                        a2 = wr
                    else:
                        continue
            g = 0.014
            shade = C["stone2"] if kind == "ashlar" else C["rough"]
            if kind == "ashlar" and rng.random() < 0.18:
                shade = rng.choice([C["stone"], C["stone3"]])
            px = x0 + (a2 + g) * S - (ext if a2 <= 0 else 0)
            pw = (b2 - a2 - 2 * g) * S + (ext if a2 <= 0 else 0) + (ext if b2 >= 10 else 0)
            s.rect(px, y0 - (zb - g) * S, pw, (h - 2 * g) * S, fill=shade, stroke=C["ink"], sw=0.6, extra='rx="3"')
    # 창: 긴 돌 · 짧은 돌이 번갈아 벽에 물린 문설주 · 문지방 · 쐐기돌 아치 · 비 막이 테
    cx = x0 + win[0] * S
    base = y0 - sill_z * S
    z = 0.0
    k = 0
    while z < win[3] - 0.05:
        h = min(0.56, win[3] - z)
        L = 0.55 if k % 2 == 0 else 0.32
        for sgn in (-1, 1):
            xa = win[0] + sgn * jamb_hw
            xb = xa + sgn * L
            s.rect(x0 + min(xa, xb) * S, base - (z + h - 0.014) * S, abs(xb - xa) * S, (h - 0.028) * S, fill=C["stone"], stroke=C["ink"], sw=0.8, extra='rx="2"')
        z += h
        k += 1
    pl, pr, top_h = pointed_arch(cx, base, win[2], win[3], S, 30)
    s.poly(pl + pr[::-1] + [(cx + jamb_hw * S, base), (cx - jamb_hw * S, base)], fill=C["glass"], stroke=C["ink"], sw=1.2)
    # 쐐기돌
    n = 7
    for side in (-1, 1):
        cxx = cx + side * (-(win[2] * 0.8 - jamb_hw)) * S
        R0, R1 = win[2] * 0.8 * S, (win[2] * 0.8 + 0.42) * S
        ang_top = math.asin(min(top_h * S / R0, 1))
        for kk in range(n):
            t0, t1 = ang_top * kk / n, ang_top * (kk + 1) / n
            if side < 0:
                q = [(cxx - R0 * math.cos(t0), base - win[3] * S - R0 * math.sin(t0)), (cxx - R1 * math.cos(t0), base - win[3] * S - R1 * math.sin(t0)),
                     (cxx - R1 * math.cos(t1), base - win[3] * S - R1 * math.sin(t1)), (cxx - R0 * math.cos(t1), base - win[3] * S - R0 * math.sin(t1))]
            else:
                q = [(cxx + R0 * math.cos(t0), base - win[3] * S - R0 * math.sin(t0)), (cxx + R1 * math.cos(t0), base - win[3] * S - R1 * math.sin(t0)),
                     (cxx + R1 * math.cos(t1), base - win[3] * S - R1 * math.sin(t1)), (cxx + R0 * math.cos(t1), base - win[3] * S - R0 * math.sin(t1))]
            s.poly(q, fill=C["stone"], stroke=C["ink"], sw=0.8)
    ky = base - (win[3] + top_h) * S
    s.poly([(cx - 9, ky + 6), (cx + 9, ky + 6), (cx + 13, ky - 22), (cx - 13, ky - 22)], fill=C["stone"], stroke=C["ink"], sw=1)
    # 비 막이 테(hood mould)
    hl, hr, _ = pointed_arch(cx, base, win[2], win[3], S, 30, offset=0.5)
    s.pline(hl[::-1] + hr, C["ink"], 4.5)
    s.pline(hl[::-1] + hr, C["stone"], 2.5)
    # 문지방 + 물 끊기
    s.rect(cx - (jamb_hw + 0.35) * S, base - 2, (win[2] + 0.7) * S, 0.17 * S, fill=C["stone"], stroke=C["ink"], sw=1)
    labels = [
        (1, x0 + 10, y0 - 0.5 * S, "밑동: 큰 거친 돌 두 켜 + 비탈 갓돌(물을 밖으로)"),
        (2, x0 + 10, y0 - 2.6 * S, "몸: 켜마다 높이 하나, 위로 갈수록 낮아짐(0.66 → 0.56 m)"),
        (3, x0 + 10, y0 - 8.4 * S, "층 띠: 아래에 물 끊기 홈 — 빗물이 벽을 타지 않게"),
        (4, x0 + 10, y0 - 10.2 * S, "세로 줄눈은 아래 켜와 1/3 이상 엇갈림"),
    ]
    for n_, lx, ly, t in labels:
        s.badge(lx + 10, ly, n_, C["good"])
    s.badge(cx + (jamb_hw + 0.75) * S, base - 1.2 * S, 5, C["good"])
    s.badge(cx + 0.9 * S, base - (win[3] + top_h + 0.2) * S, 6, C["good"])
    s.badge(cx - (jamb_hw + 0.75) * S, base + 0.5 * S, 7, C["good"])
    extra = [
        (5, "창: 긴 돌 · 짧은 돌이 번갈아 벽 속으로 물린 문설주"),
        (6, "쐐기돌은 아치 중심을 향해 부채꼴, 맨 위 이맛돌"),
        (7, "비 막이 테 · 문지방 물 끊기"),
        (8, "줄눈 1~1.5 cm, 모르타르는 돌 면보다 0.5~1 cm 들어감"),
    ]
    for i, (n_, _, _, t) in enumerate(labels):
        s.badge(x0 + 12, 690 + i * 24, n_, C["good"])
        s.text(x0 + 30, 694 + i * 24, t, 12.5)
    for i, (n_, t) in enumerate(extra):
        s.badge(x0 + 12, 690 + (i + 4) * 24, n_, C["good"])
        s.text(x0 + 30, 694 + (i + 4) * 24, t, 12.5)
    s.save("fig-courses.svg")


# ───────────────────────── 3. 실루엣 비교 ─────────────────────────

def fig_silhouette():
    W, H = 1260, 800
    s = SVG(W, H)
    S = 6.6
    gy = 690
    s.text(W / 2, 34, "실루엣 · 비례 — 같은 배율(1 m = 6.6 px)", 19, "middle", weight="bold")
    for m in range(0, 101, 10):
        y = gy - m * S
        s.line(40, y, W - 30, y, C["grid"], 1)
        s.text(34, y + 4, f"{m}", 11, "end", C["sub"])
    s.text(34, gy - 101 * S, "m", 11, "end", C["sub"])
    for hgt, name in [(87, "토레 델 만자(시에나) 87 m — 피뢰침 빼고"), (97.2, "아시넬리 탑(볼로냐) 97.2 m")]:
        y = gy - hgt * S
        s.line(40, y, W - 30, y, C["water"], 1.2, 'stroke-dasharray="7 5"')
        s.text(W - 34, y - 5, name, 12, "end", C["water"])
    s.line(40, gy, W - 30, gy, C["ink"], 1.5)

    def tower(cx, prof, fill=C["stone2"], sw=1.2):
        """prof = [(z, 반지름)] 아래에서 위로"""
        right = [(cx + r * S, gy - z * S) for z, r in prof]
        left = [(cx - r * S, gy - z * S) for z, r in prof[::-1]]
        s.poly(right + left, fill=fill, stroke=C["ink"], sw=sw)

    def label(cx, t1, t2, color=C["ink"], dy=0):
        s.text(cx, gy + 22 + dy, t1, 13, "middle", color, "bold")
        s.text(cx, gy + 40 + dy, t2, 12, "middle", C["sub"])

    # 사람
    px = 58
    s.line(px, gy, px, gy - 1.8 * S, C["ink"], 2)
    s.circle(px, gy - 1.8 * S - 2, 2, fill=C["ink"])
    s.text(px, gy + 22, "사람", 12, "middle")
    # 아일랜드 원형탑(킬마크두아)
    cx = 135
    tower(cx, [(0, 2.85), (31, 2.7), (31, 2.9), (34.8, 0.0)])
    label(cx, "킬마크두아 원형탑", "34.8 m · 지름 5.7 m")
    # 벨록 등대
    cx = 250
    prof = [(z, 6.4 - (6.4 - 2.3) * (1 - (1 - z / 35) ** 2.2)) for z in [0, 3, 7, 12, 18, 25, 31, 35]]
    tower(cx, prof + [(35, 2.6), (38.5, 2.6), (40.5, 0.4)], C["stone"])
    label(cx, "벨록 등대", "35 m · 지름 12.8 → 4.6 m", dy=40)
    # 콘셉트(문 3.4 m 로 잰 크기 — tower-art.md)
    cx = 370
    s.poly([(cx - 5.9 * S, gy), (cx - 3.9 * S, gy), (cx - 3.6 * S, gy - 8 * S)], fill=C["stone3"], stroke=C["ink"], sw=1)
    tower(cx, [(0, 3.9), (20, 3.3), (24, 3.1), (24, 4.0), (26, 4.0), (26, 2.8), (29, 0.2)], C["stone"])
    s.circle(cx, gy - 30.2 * S, 1.4 * S, stroke=C["brass"], sw=2)
    label(cx, "콘셉트(추정)", "약 27 m · 지름 6~8 m")
    s.text(cx, gy + 58, "높이 : 지름 ≈ 4", 12, "middle", C["good"])
    # 지금 3판
    cx = 650
    prof = [(0, 19), (14, 19), (14, 18), (24, 18), (24, 17), (34, 17), (34, 10.5), (58, 10.5), (58, 12.2), (59.2, 12.2), (59.2, 9.0), (64, 9.0), (66, 7.5), (68, 4.5), (69, 0.5)]
    tower(cx, prof, C["stone2"])
    for z, r in [(14, 19), (24, 18), (34, 17)]:
        s.line(cx - r * S, gy - z * S, cx + r * S, gy - z * S, C["slate"], 3)
    for a_ in (-1, 1):                         # 큰 버팀벽
        s.poly([(cx + a_ * 19 * S, gy), (cx + a_ * 22.8 * S, gy), (cx + a_ * 19 * S, gy - 11.5 * S)], fill=C["stone3"], stroke=C["bad"], sw=1.5)
    s.circle(cx, gy - 71 * S, 4 * S, stroke=C["brass"], sw=2)
    label(cx, "지금 3판", "처마 64 m · 꼭대기 약 75 m · 지름 38 m", C["bad"])
    s.text(cx, gy + 58, "높이 : 지름 ≈ 2 — 「사일로」 · 층층 케이크", 12, "middle", C["bad"])
    # 제안 A
    cx = 1030
    s.poly([(cx - 21 * S, gy), (cx + 21 * S, gy), (cx + 19 * S, gy - 3 * S), (cx - 19 * S, gy - 3 * S)], fill=C["rough"], stroke=C["ink"], sw=1.2)
    s.rect(cx - 19 * S, gy - 14 * S, 38 * S, 11 * S, fill=C["stone2"], stroke=C["ink"], sw=1.2)
    s.rect(cx - 19.3 * S, gy - 15.2 * S, 38.6 * S, 1.2 * S, fill=C["stone"], stroke=C["ink"], sw=1)
    for a_ in (-1, 1):                         # 박차(spur)
        s.poly([(cx + a_ * 19 * S, gy - 3 * S), (cx + a_ * 23 * S, gy), (cx + a_ * 21 * S, gy), (cx + a_ * 19 * S, gy - 8 * S)], fill=C["rough"], stroke=C["ink"], sw=1)
    shaft = [(15.2, 12.6), (17, 11.6), (20, 11.1), (24, 11.0), (68, 10.5)]
    tower(cx, shaft + [(68, 13.0), (70.5, 13.0), (70.5, 7.0), (77, 7.0), (78, 7.6), (83, 0.6)], C["stone"])
    s.rect(cx - 13 * S, gy - 70.5 * S, 26 * S, 0.6 * S, fill=C["dark"])
    s.rect(cx - 7 * S, gy - 77 * S, 14 * S, 6.5 * S, fill=C["glass"], stroke=C["ink"], sw=1)
    s.poly([(cx - 7.6 * S, gy - 77.5 * S), (cx + 7.6 * S, gy - 77.5 * S), (cx, gy - 84 * S)], fill=C["slate"], stroke=C["ink"], sw=1)
    s.circle(cx, gy - 87 * S, 3 * S, stroke=C["brass"], sw=2.2)
    s.line(cx, gy - 90 * S, cx, gy - 101 * S, "#5ab0ff", 3, 'stroke-dasharray="2 3"')
    bx = cx - 12.4 * S                         # 망루(까치발로 내민)
    s.poly([(bx, gy - 60 * S), (bx - 2.2 * S, gy - 63.5 * S), (bx - 2.2 * S, gy - 69 * S), (bx + 1.0 * S, gy - 69 * S), (bx + 1.0 * S, gy - 60 * S)], fill=C["stone"], stroke=C["ink"], sw=1)
    s.poly([(bx - 2.5 * S, gy - 69 * S), (bx + 1.3 * S, gy - 69 * S), (bx - 0.6 * S, gy - 75 * S)], fill=C["slate"], stroke=C["ink"], sw=1)
    label(cx, "제안 A — 기단 + 가는 몸", "기단 지름 38 m · 14 m / 몸 지름 22 m · 꼭대기 약 90 m", C["good"])
    s.text(cx, gy + 58, "기단 위 76 m : 몸 지름 22 m ≈ 3.5 — 멀리서 콘셉트 비례로 읽힌다", 12, "middle", C["good"])
    s.save("fig-silhouette.svg")


# ───────────────────────── 4. 제안 입면 ─────────────────────────

def fig_elevation():
    W, H = 1180, 1080
    s = SVG(W, H)
    S = 10.0
    cx, gy = 430, 1000
    s.text(W / 2, 34, "제안 입면(정면 · 동쪽) — 무엇이 무엇을 받치나", 19, "middle", weight="bold")

    def Y(z):
        return gy - z * S

    # 땅 · 곶 비탈 · 바다
    s.poly([(0, Y(0)), (cx + 26 * S, Y(0)), (cx + 34 * S, Y(-3)), (cx + 40 * S, Y(-7)), (0, Y(-7))], fill=C["ground"])
    s.poly([(cx + 34 * S, Y(-3)), (cx + 40 * S, Y(-7)), (cx + 48 * S, Y(-7)), (cx + 48 * S, Y(-4.5))], fill=C["sea"])
    # 밑동 비탈(talus) — 거친 큰 돌
    s.poly([(cx - 21 * S, Y(0)), (cx + 21 * S, Y(0)), (cx + 19 * S, Y(3)), (cx - 19 * S, Y(3))], fill=C["rough"], stroke=C["ink"], sw=1.4)
    for z in (1.0, 2.0):
        w_ = 21 - z * 2 / 3
        s.line(cx - w_ * S, Y(z), cx + w_ * S, Y(z), C["sub"], 0.8)
    # 박차(spur) — 좌우
    for a_ in (-1, 1):
        s.poly([(cx + a_ * 19 * S, Y(3)), (cx + a_ * 26.5 * S, Y(0)), (cx + a_ * 21 * S, Y(0)), (cx + a_ * 19 * S, Y(10.5))], fill=C["rough"], stroke=C["ink"], sw=1.2)
        for z in (2, 4, 6):
            s.line(cx + a_ * 19 * S, Y(z), cx + a_ * (19 + (9 - z) * 6 / 9 * 0.68) * S, Y(z), C["sub"], 0.7)
    # 기단(1 · 2층)
    s.rect(cx - 19 * S, Y(14), 38 * S, 11 * S, fill=C["stone2"], stroke=C["ink"], sw=1.4)
    s.rect(cx - 19.4 * S, Y(9.25), 38.8 * S, 0.3 * S, fill=C["stone"], stroke=C["ink"], sw=0.8)          # 층 띠
    s.rect(cx - 19.6 * S, Y(14.0), 39.2 * S, 0.35 * S, fill=C["stone"], stroke=C["ink"], sw=0.8)         # 처마 띠
    s.rect(cx - 19.2 * S, Y(15.3), 38.4 * S, 1.3 * S, fill=C["stone"], stroke=C["ink"], sw=1)            # 난간
    for z0, h in [(4.0, 3.6), (10.6, 2.5)]:
        for xx in (-14, -8, 8, 14):
            pl, pr, th = pointed_arch(cx + xx * S, Y(z0), 1.6, h - 1.0, S, 10)
            s.poly(pl + pr[::-1] + [(cx + (xx + 0.8) * S, Y(z0)), (cx + (xx - 0.8) * S, Y(z0))], fill=C["glass"], stroke=C["ink"], sw=1)
            s.rect(cx + (xx - 1.05) * S, Y(z0) - 1, 2.1 * S, 0.22 * S, fill=C["stone"], stroke=C["ink"], sw=0.6)
    # 현관(앞 건물)
    s.rect(cx - 5.5 * S, Y(8), 11 * S, 8 * S, fill=C["stone"], stroke=C["ink"], sw=1.4)
    s.poly([(cx - 6.4 * S, Y(8)), (cx + 6.4 * S, Y(8)), (cx, Y(12.6))], fill=C["slate"], stroke=C["ink"], sw=1.4)
    pl, pr, th = pointed_arch(cx, Y(0.3), 3.2, 2.6, S, 14)
    s.poly(pl + pr[::-1] + [(cx + 1.6 * S, Y(0.3)), (cx - 1.6 * S, Y(0.3))], fill=C["dark"], stroke=C["ink"], sw=1.2)
    s.circle(cx, Y(6.7), 0.6 * S, fill=C["glass"], stroke=C["brass"], sw=2)
    # 몸(가는 탑) — 밑이 살짝 벌어짐(등대 곡선)
    prof = [(15.3, 12.8), (16.5, 11.9), (18.5, 11.3), (22, 11.05), (68, 10.5)]
    right = [(cx + r * S, Y(z)) for z, r in prof]
    left = [(cx - r * S, Y(z)) for z, r in prof[::-1]]
    s.poly(right + left, fill=C["stone"], stroke=C["ink"], sw=1.4)
    # 켜 무늬(멀리서 보이는 굵기만)
    z = 15.8
    while z < 67.5:
        r = 11.05 - (z - 22) * 0.55 / 46 if z > 22 else 11.3
        s.line(cx - r * S, Y(z), cx + r * S, Y(z), C["stone3"], 0.6)
        z += 0.62
    # 층 띠 · 창(세로로 쌓임)
    for k, z in enumerate(range(19, 66, 5)):
        r = 11.05 - (z - 22) * 0.55 / 46 if z > 22 else 11.3
        s.rect(cx - (r + 0.25) * S, Y(z + 0.15), (2 * r + 0.5) * S, 0.3 * S, fill=C["stone"], stroke=C["ink"], sw=0.7)
        for xx in (-6.0, 0.0, 6.0):
            zz = z + 1.1
            if (k + int(xx)) % 3 == 1 and xx != 0:
                s.circle(cx + xx * S, Y(zz + 1.3), 0.6 * S, fill=C["glass"], stroke=C["ink"], sw=1)
                s.circle(cx + xx * S, Y(zz + 1.3), 0.85 * S, stroke=C["stone3"], sw=2.5)
            else:
                pl, pr, th = pointed_arch(cx + xx * S, Y(zz), 1.2, 1.6, S, 10)
                s.poly(pl + pr[::-1] + [(cx + (xx + 0.6) * S, Y(zz)), (cx + (xx - 0.6) * S, Y(zz))], fill=C["glass"], stroke=C["ink"], sw=1)
                s.rect(cx + (xx - 0.8) * S, Y(zz) - 1, 1.6 * S, 0.2 * S, fill=C["stone"], stroke=C["ink"], sw=0.5)
    # 까치발 발코니(쓰는 방 앞만)
    for z, xx in [(29, 6.0), (44, -6.0), (54, 6.0)]:
        bx0, bx1 = cx + (xx - 1.9) * S, cx + (xx + 1.9) * S
        for step, (dz, ext) in enumerate([(-1.5, 0.4), (-1.0, 0.8), (-0.5, 1.2)]):
            s.rect(bx0 + (0.2 + step * 0.0) * S, Y(z + dz + 0.5), (3.4) * S, 0.5 * S, fill=C["stone3"] if step % 2 else C["stone2"], stroke=C["ink"], sw=0.6)
        s.rect(bx0 - 0.1 * S, Y(z + 0.1), 4.0 * S, 0.35 * S, fill=C["stone"], stroke=C["ink"], sw=0.8)
        for k2 in range(9):
            xk = bx0 + k2 * 0.47 * S
            s.line(xk, Y(z + 0.1), xk, Y(z + 1.2), C["dark"], 1)
        s.line(bx0 - 0.1 * S, Y(z + 1.2), bx1 + 0.1 * S, Y(z + 1.2), C["dark"], 2)
        s.rect(bx0, Y(z + 0.55), 4.0 * S - 2, 0.4 * S, fill="#c2569b")
    # 덩굴(바다 반대 쪽 그늘 한 줄)
    pts = [(cx - 9.6 * S + 8 * math.sin(z * 0.7), Y(z)) for z in [x * 0.5 for x in range(30, 92)]]
    s.pline(pts, C["ivy"], 5)
    for z in range(16, 46, 2):
        s.circle(cx - 9.6 * S + 8 * math.sin(z * 0.7) + (5 if z % 4 else -5), Y(z), 4, fill=C["ivy"])
    # 꼭대기: 까치발 띠 → 회랑 → 관측 유리등실 → 원뿔 지붕 → 혼천의
    for k in range(-12, 13):
        x = cx + k * 1.0 * S
        if abs(k) <= 11:
            s.poly([(x - 0.3 * S, Y(68)), (x + 0.3 * S, Y(68)), (x + 0.3 * S, Y(67.2)), (x, Y(66.2)), (x - 0.3 * S, Y(66.6))], fill=C["stone2"], stroke=C["ink"], sw=0.6)
    s.rect(cx - 13 * S, Y(68.8), 26 * S, 0.8 * S, fill=C["stone"], stroke=C["ink"], sw=1)
    s.rect(cx - 13 * S, Y(70.2), 26 * S, 1.4 * S, fill=C["stone2"], stroke=C["ink"], sw=1)
    s.rect(cx - 7 * S, Y(77), 14 * S, 6.8 * S, fill=C["glass"], stroke=C["ink"], sw=1.2)
    for k in range(-6, 7, 2):
        s.line(cx + k * S, Y(70.2), cx + k * S, Y(77), C["brass"], 2)
    s.rect(cx - 7.4 * S, Y(77.4), 14.8 * S, 0.4 * S, fill=C["brass"])
    s.path(f"M {f(cx - 8 * S)} {f(Y(77.4))} Q {f(cx - 4 * S)} {f(Y(79))} {f(cx)} {f(Y(84.5))} Q {f(cx + 4 * S)} {f(Y(79))} {f(cx + 8 * S)} {f(Y(77.4))} Z", fill=C["slate"], stroke=C["ink"], sw=1.2)
    for rr, sk in [(3.0, 1.0), (2.4, 0.35), (3.0, 0.15)]:
        s.raw(f'<ellipse cx="{f(cx)}" cy="{f(Y(87.5))}" rx="{f(rr * S)}" ry="{f(rr * S * sk)}" fill="none" stroke="{C["brass"]}" stroke-width="2.4"/>')
    s.line(cx, Y(84.5), cx, Y(91), C["brass"], 2)
    s.line(cx, Y(91), cx, Y(97), "#5ab0ff", 5, 'stroke-opacity="0.6"')
    # 망루(왼쪽 위, 까치발 원뿔로 내민)
    bx = cx - 11.0 * S
    s.poly([(bx + 0.6 * S, Y(58)), (bx - 2.6 * S, Y(62.5)), (bx - 2.6 * S, Y(69.5)), (bx + 0.6 * S, Y(69.5))], fill=C["stone"], stroke=C["ink"], sw=1.2)
    for z in (59.2, 60.4, 61.6):
        s.line(bx + 0.6 * S, Y(z), bx - (z - 58) * 0.72 * S, Y(z), C["sub"], 0.7)
    s.rect(bx - 1.9 * S, Y(66.6), 0.9 * S, 1.6 * S, fill=C["glass"], stroke=C["ink"], sw=0.8)
    s.poly([(bx - 3.0 * S, Y(69.5)), (bx + 1.0 * S, Y(69.5)), (bx - 1.0 * S, Y(76.5))], fill=C["slate"], stroke=C["ink"], sw=1.2)
    # 치수
    dx = cx + 30 * S
    for z, t in [(0, "0"), (3, "3 비탈 끝"), (14, "14 기단 지붕(테라스)"), (68, "68 까치발 띠"), (77, "77 처마"), (90, "약 90 혼천의")]:
        s.line(dx - 8, Y(z), dx + 8, Y(z), C["ink"], 1)
        s.text(dx + 14, Y(z) + 4, t + " m", 12, fill=C["sub"])
    s.line(dx, Y(0), dx, Y(90), C["ink"], 1)
    s.line(cx - 19 * S, Y(-1.5), cx + 19 * S, Y(-1.5), C["ink"], 1)
    s.text(cx, Y(-1.5) + 16, "기단 지름 38 m (비탈 밑 42 m)", 12, "middle", C["sub"])
    s.line(cx - 11 * S, Y(47.6), cx + 11 * S, Y(47.6), C["sub"], 0.8, 'stroke-dasharray="4 3"')
    s.text(cx - 3 * S, Y(47.6) - 5, "몸 지름 22 m", 11.5, "middle", C["sub"])
    # 번호 · 설명
    notes = [
        (cx + 15 * S, Y(1.5), "밑동 비탈(talus): 아래가 두껍다 — 무게를 넓게 · 물 · 파도 튀김"),
        (cx + 22.5 * S, Y(4.5), "박차(spur): 네모 밑 → 둥근 몸. 곶 비탈 쪽 받침"),
        (cx + 19 * S, Y(9.25), "층 띠 · 처마 띠: 물 끊기, 층의 높이를 밖에 보인다"),
        (cx + 19 * S, Y(15), "기단 지붕 = 테라스(난간). 큰 방은 기단에"),
        (cx + 12.6 * S, Y(16.4), "몸 밑이 살짝 벌어짐(등대 곡선) — 버팀벽 대신"),
        (cx + 7.5 * S, Y(29.5), "발코니: 3켜 까치발이 받친다(쓰는 방 앞만)"),
        (cx + 6.5 * S, Y(40.8), "창은 세로로 쌓는다(위 무게가 창을 비켜 내려감)"),
        (cx + 12 * S, Y(67.4), "까치발 띠(돌출 총안식): 회랑을 받친다"),
        (cx + 7.2 * S, Y(74), "관측 유리등실 — 「마법 등대」"),
        (cx - 13.5 * S, Y(73), "망루(bartizan): 까치발 원뿔로 내민 작은 탑"),
    ]
    tx = 930
    for i, (px, py, t) in enumerate(notes):
        ty = 120 + i * 52
        s.badge(px, py, i + 1)
        s.badge(tx - 6, ty - 4, i + 1)
        words = t.split(" — ") if " — " in t else [t]
        lines = []
        for wds in t.split(": "):
            lines.append(wds)
        s.text(tx + 10, ty, lines[0] + (":" if len(lines) > 1 else ""), 12.5, weight="bold")
        if len(lines) > 1:
            s.text(tx + 10, ty + 17, lines[1], 12)
    s.save("fig-elevation.svg")


# ───────────────────────── 5. 구조 넷 ─────────────────────────

def fig_structure():
    W, H = 1240, 560
    s = SVG(W, H)
    s.text(W / 2, 32, "구조 — 버팀벽은 왜 · 어디에, 그리고 내미는 것은 무엇이 받치나", 19, "middle", weight="bold")
    # (a) 볼트 추력 → 버팀벽
    ox, oy = 30, 470
    s.text(ox + 135, 70, "① 버팀벽: 볼트가 옆으로 미는 곳", 14.5, "middle", weight="bold")
    s.rect(ox + 40, oy - 230, 24, 230, fill=C["stone2"], stroke=C["ink"])
    s.rect(ox + 206, oy - 230, 24, 230, fill=C["stone2"], stroke=C["ink"])
    s.path(f"M {ox + 52} {oy - 230} A 83 83 0 0 1 {ox + 218} {oy - 230} L {ox + 206} {oy - 230} A 71 71 0 0 0 {ox + 64} {oy - 230} Z", fill=C["stone"], stroke=C["ink"])
    for sx_, sgn in [(ox + 40, -1), (ox + 230, 1)]:
        s.poly([(sx_, oy), (sx_ + sgn * 42, oy), (sx_ + sgn * 42, oy - 90), (sx_ + sgn * 26, oy - 150), (sx_ + sgn * 26, oy - 200), (sx_, oy - 228)], fill=C["stone3"], stroke=C["ink"])
        s.arrow(sx_ - sgn * 8, oy - 236, sx_ + sgn * 30, oy - 214, C["bad"], 2.5)
        s.arrow(sx_ + sgn * 30, oy - 150, sx_ + sgn * 30, oy - 20, C["good"], 2)
    s.text(ox + 135, oy + 26, "볼트 · 아치가 벽을 밖으로 민다 →", 12.5, "middle")
    s.text(ox + 135, oy + 44, "그 자리에만, 아래로 갈수록 두껍게", 12.5, "middle")
    # (b) 원통 — 고리 힘, 밑동 비탈 · 박차
    ox = 330
    s.text(ox + 140, 70, "② 둥근 탑: 버팀벽이 필요 없다", 14.5, "middle", weight="bold")
    s.circle(ox + 140, 190, 70, fill=C["stone2"], stroke=C["ink"], sw=1.5)
    s.circle(ox + 140, 190, 52, fill=C["bg"], stroke=C["ink"], sw=1.2)
    for k in range(8):
        a = k * math.pi / 4
        x0, y0 = ox + 140 + 61 * math.cos(a), 190 + 61 * math.sin(a)
        s.arrow(x0 - 14 * math.sin(a), y0 + 14 * math.cos(a), x0 + 14 * math.sin(a), y0 - 14 * math.cos(a), C["good"], 1.8, 6)
    s.text(ox + 140, 280, "둥근 벽은 힘을 둘레(고리)로 나눠 받는다", 12.5, "middle")
    # 박차 입면
    bx = ox + 140
    s.rect(bx - 40, oy - 150, 80, 150, fill=C["stone"], stroke=C["ink"])
    s.poly([(bx - 40, oy), (bx + 40, oy), (bx + 40, oy - 2), (bx - 40, oy - 2)], fill=C["ink"])
    s.poly([(bx - 52, oy), (bx + 52, oy), (bx + 40, oy - 26), (bx - 40, oy - 26)], fill=C["rough"], stroke=C["ink"])
    for sg in (-1, 1):
        s.poly([(bx + sg * 40, oy - 26), (bx + sg * 66, oy), (bx + sg * 52, oy), (bx + sg * 40, oy - 75)], fill=C["rough"], stroke=C["ink"])
    s.text(bx, oy + 26, "실제 예: 밑동 비탈 · 박차(굿리치 성)", 12.5, "middle")
    s.text(bx, oy + 44, "= 네모 밑에서 둥근 몸으로, 땅 쪽만", 12.5, "middle")
    # (c) 까치발 발코니 단면
    ox = 640
    s.text(ox + 140, 70, "③ 발코니 · 회랑: 까치발이 받친다", 14.5, "middle", weight="bold")
    wx = ox + 80
    s.rect(wx, 100, 60, 370, fill=C["stone2"], stroke=C["ink"])
    for k, (y0, ext) in enumerate([(312, 18), (284, 36), (256, 56)]):
        s.rect(wx + 60 - 0, y0, ext, 28, fill=C["stone"], stroke=C["ink"])
        s.rect(wx + 4, y0, 56, 28, fill=C["stone"], stroke=C["ink"], extra='stroke-dasharray="3 2"')
        s.text(wx + 60 + ext + 6, y0 + 18, f"{k + 1}켜", 11, fill=C["sub"])
    s.rect(wx + 4, 240, 116, 16, fill=C["stone3"], stroke=C["ink"])
    for k in range(5):
        s.line(wx + 68 + k * 12, 240, wx + 68 + k * 12, 196, C["dark"], 1.5)
    s.line(wx + 64, 196, wx + 118, 196, C["dark"], 2.5)
    s.arrow(wx + 96, 206, wx + 96, 236, C["bad"], 2)
    s.arrow(wx + 50, 330, wx + 50, 420, C["good"], 2)
    s.text(ox + 140, oy + 0, "켜마다 조금씩 내밀고(벽돌 규정: 한 켜 ≤ 높이 ½),", 12.5, "middle")
    s.text(ox + 140, oy + 18, "꼬리(점선)는 내민 길이보다 길게 벽 속에 —", 12.5, "middle")
    s.text(ox + 140, oy + 36, "위 벽의 무게가 꼬리를 눌러 버틴다", 12.5, "middle")
    # (d) 벌어진 창 평면
    ox = 950
    s.text(ox + 130, 70, "④ 두꺼운 벽의 창: 안쪽을 벌린다", 14.5, "middle", weight="bold")
    s.poly([(ox + 20, 180), (ox + 110, 180), (ox + 80, 290), (ox + 20, 290)], fill=C["stone2"], stroke=C["ink"])
    s.poly([(ox + 150, 180), (ox + 240, 180), (ox + 240, 290), (ox + 180, 290)], fill=C["stone2"], stroke=C["ink"])
    s.line(ox + 110, 186, ox + 150, 186, C["water"], 3)
    for k in range(-2, 3):
        s.arrow(ox + 130 + k * 4, 150, ox + 130 + k * 30, 330, C["light"], 1.6, 6)
    s.text(ox + 130, 132, "바깥 — 좁은 구멍(비 · 바람 · 방어)", 12, "middle", C["sub"])
    s.text(ox + 130, 352, "안 — 넓게(빛이 퍼짐)", 12, "middle", C["sub"])
    s.text(ox + 130, oy + 0, "벽 두께가 창마다 드러나 「두꺼운 돌탑」", 12.5, "middle")
    s.text(ox + 130, oy + 18, "으로 읽힌다 — 지금은 창이 벽 겉에 붙은", 12.5, "middle")
    s.text(ox + 130, oy + 36, "테처럼 보인다", 12.5, "middle")
    s.save("fig-structure.svg")


# ───────────────────────── 6. 풍화가 붙는 곳 ─────────────────────────

def fig_weathering():
    W, H = 1100, 620
    s = SVG(W, H)
    rng = random.Random(11)
    S = 48.0
    x0, y0 = 50, 580
    s.text(W / 2, 34, "풍화 · 이끼가 붙는 곳 — 「원인이 있는 자리」에만", 19, "middle", weight="bold")
    s.rect(x0, y0 - 10.5 * S, 12 * S, 10.5 * S, fill=C["mortar"])
    z = 0
    while z < 10.4:
        h = 0.62 if z > 1.6 else 0.8
        x = -rng.uniform(0, 1)
        while x < 12:
            L = rng.uniform(1.0, 1.7)
            a, b = max(x, 0), min(x + L, 12)
            s.rect(x0 + (a + 0.015) * S, y0 - (z + h - 0.015) * S, (b - a - 0.03) * S, (h - 0.03) * S, fill=C["stone2"], extra='rx="3"')
            x += L
        z += h
    # 층 띠 6.0 m · 창(3.0 ~ 5.4) · 까치발
    s.rect(x0 - 8, y0 - 6.3 * S, 12 * S + 16, 0.3 * S, fill=C["stone"], stroke=C["ink"], sw=1)
    s.rect(x0 + 3.4 * S, y0 - 5.4 * S, 1.3 * S, 2.4 * S, fill=C["glass"], stroke=C["ink"], sw=1)
    s.rect(x0 + 3.2 * S, y0 - 3.0 * S, 1.7 * S, 0.16 * S, fill=C["stone"], stroke=C["ink"], sw=1)
    s.rect(x0 + 8.4 * S, y0 - 9.0 * S, 1.6 * S, 0.5 * S, fill=C["stone"], stroke=C["ink"], sw=1)
    s.rect(x0 + 8.7 * S, y0 - 8.5 * S, 1.0 * S, 0.4 * S, fill=C["stone3"], stroke=C["ink"], sw=1)
    # 1) 물 자국: 문지방 양 끝 · 까치발 아래
    for xx, ztop, L in [(3.25, 3.0, 2.2), (4.85, 3.0, 2.0), (8.8, 8.1, 2.6), (9.6, 8.1, 2.2)]:
        s.raw(f'<rect x="{f(x0 + xx * S - 5)}" y="{f(y0 - ztop * S)}" width="10" height="{f(L * S)}" fill="url(#streak)"/>')
    s.raw('<defs><linearGradient id="streak" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#3b352e" stop-opacity="0.55"/>'
          '<stop offset="1" stop-color="#3b352e" stop-opacity="0"/></linearGradient>'
          '<linearGradient id="damp" x1="0" y1="1" x2="0" y2="0"><stop offset="0" stop-color="#4a5a35" stop-opacity="0.75"/>'
          '<stop offset="1" stop-color="#4a5a35" stop-opacity="0"/></linearGradient></defs>')
    # 2) 이끼: 위를 보는 면(층 띠 위 · 문지방 위 · 비탈 위)
    for xx0, xx1, zz in [(0, 12, 6.0), (3.2, 4.9, 3.0), (0, 12, 0.0)]:
        for k in range(int((xx1 - xx0) * 6)):
            xm = xx0 + rng.uniform(0, xx1 - xx0)
            s.circle(x0 + xm * S, y0 - zz * S - rng.uniform(0, 4), rng.uniform(2.5, 6), fill=C["moss"], extra='fill-opacity="0.85"')
    # 3) 밑동 젖음 띠
    s.rect(x0, y0 - 1.0 * S, 12 * S, 1.0 * S, fill="url(#damp)")
    # 4) 손 닿는 높이 모서리 닳음(창 문설주)
    for zz in [x * 0.1 for x in range(30, 54)]:
        pass
    s.rect(x0 + 3.2 * S, y0 - 5.4 * S, 0.2 * S, 2.4 * S, fill="#f6efdf")
    s.rect(x0 + 4.7 * S, y0 - 5.4 * S, 0.2 * S, 2.4 * S, fill="#f6efdf")
    # 5) 지의류 점(위쪽 · 볕 드는 면)
    for k in range(60):
        s.circle(x0 + rng.uniform(5.5, 12) * S, y0 - rng.uniform(6.6, 10.3) * S, rng.uniform(1.5, 3.5), fill=rng.choice(["#c9b24a", "#9aa39a", "#b9b9a8"]), extra='fill-opacity="0.8"')
    # 6) 층 띠 바로 아래는 깨끗(물 끊기)
    s.rect(x0, y0 - 6.0 * S, 12 * S, 0.9 * S, fill="#ffffff", extra='fill-opacity="0.18"')
    notes = [
        (C["dark"], "물 자국", "문지방 양 끝 · 까치발 · 돌출부 아래로 흘러내린 세로 줄"),
        (C["moss"], "이끼", "위를 보는 면(층 띠 · 문지방 · 비탈 위), 바다 · 그늘 쪽에 더"),
        ("#4a5a35", "젖음 띠", "땅에서 0.5~1 m — 튀는 빗물 · 땅 습기. 바닷가면 소금 얼룩"),
        ("#f6efdf", "모서리 닳음", "손 닿는 높이의 문 · 창 모서리, 바람 받는 쪽 귀퉁이"),
        ("#c9b24a", "지의류 점", "높고 볕 드는 면에 드문드문"),
        ("#ffffff", "깨끗한 띠", "물 끊기 홈 바로 아래 — 빗물이 벽을 타지 않는 곳"),
    ]
    nx = x0 + 12 * S + 40
    for i, (col, t1, t2) in enumerate(notes):
        y = 110 + i * 74
        s.rect(nx, y - 14, 22, 22, fill=col, stroke=C["ink"], sw=0.8)
        s.text(nx + 32, y + 2, t1, 14, weight="bold")
        s.text(nx + 32, y + 22, t2, 12, fill=C["sub"])
    s.text(nx, 110 + 6 * 74 + 4, "지금 키트: 깨짐 · 흔들림이 모든 돌에 같은 확률 →", 12.5, fill=C["bad"])
    s.text(nx, 110 + 6 * 74 + 24, "까닭 없는 고른 소음 = 「자동 생성」 느낌", 12.5, fill=C["bad"])
    s.save("fig-weathering.svg")


# ───────────────────────── 7. 제작 방식 ─────────────────────────

def fig_production():
    W, H = 1200, 640
    s = SVG(W, H)
    s.text(W / 2, 34, "다시 만드는 방식 — 벽은 이어진 껍데기, 돌은 그 위의 겉켜", 19, "middle", weight="bold")
    # 왼쪽: 높이 구역
    x0, gy, S = 120, 600, 6.2
    zones = [(0, 3, C["rough"], "밑동 0~3 m", "돌 메시(큰 거친 돌) — 손 닿는 곳"),
             (3, 12, C["stone2"], "눈높이 띠 3~12 m", "돌 메시(곡면 마름돌) · 줄눈 1 cm 들어감"),
             (12, 68, C["stone"], "몸 12~68 m", "타일 마름돌 재질 + 변위(높이 맵)"),
             (68, 90, C["glass"], "꼭대기 68~90 m", "키트 조각(까치발 · 회랑 · 유리등실 · 지붕)")]
    for z0, z1, col, t1, t2 in zones:
        s.rect(x0, gy - z1 * S, 90, (z1 - z0) * S, fill=col, stroke=C["ink"], sw=1)
        ly = gy - (z0 + z1) / 2 * S + (16 if z0 == 0 else (-12 if z0 == 3 else 0))
        s.line(x0 + 90, gy - (z0 + z1) / 2 * S, x0 + 120, ly, C["sub"], 0.8)
        s.text(x0 + 126, ly - 2, t1, 13, weight="bold")
        s.text(x0 + 126, ly + 15, t2, 12, fill=C["sub"])
    for z in range(0, 91, 10):
        s.text(x0 - 8, gy - z * S + 4, f"{z}", 11, "end", C["sub"])
    s.text(x0 + 45, gy + 24, "높이별로 다른 방법", 13, "middle", weight="bold")
    # 오른쪽: 겹 분해
    ox, oy = 640, 120
    layers = [
        (C["mortar"], "① 이어진 껍데기(셸)", "속이 꽉 찬 벽 한 덩이 · 창 벌어짐 · 문지방까지. 줄눈 색. 틈이 생길 수 없다", C["good"]),
        (C["stone2"], "② 겉켜 돌", "아래: 곡면 마름돌 메시를 껍데기에 박음 / 위: 높이 맵 변위", C["good"]),
        (C["stone"], "③ 테돌 · 띠 키트", "쐐기돌 · 문설주 · 문지방 · 층 띠 · 까치발 — 손질한 조각 몇 개를 되풀어 씀", C["good"]),
        ("#7d8b5a", "④ 풍화 마스크", "블렌더가 구움: 위 면 · 돌출 아래 물길 · 땅 높이 · 바다 방향 → 정점 색 · 마스크", C["good"]),
        ("#9aa0a6", "⑤ 스캔 표면", "Fab 무료 스캔 돌(허용됨) — 돌 속 잔결만. 모양 · 색 묶기는 우리 것", C["good"]),
    ]
    for i, (col, t1, t2, tc) in enumerate(layers):
        y = oy + i * 82
        s.poly([(ox, y + 40), (ox + 70, y + 10), (ox + 150, y + 10), (ox + 80, y + 40)], fill=col, stroke=C["ink"], sw=1)
        s.text(ox + 170, y + 22, t1, 14, weight="bold", fill=tc)
        s.text(ox + 170, y + 42, t2, 12, fill=C["sub"])
    s.text(ox, oy + 5 * 82 + 30, "버림: 상자 돌 수천 개 · 뒤 막이 띠 · 평면 귀퉁이 깨기 · 버팀벽 통돌 · 64 개 등간격 받침돌", 12.5, fill=C["bad"])
    s.text(ox, oy + 5 * 82 + 52, "살림: 방 자료 → 창 · 문 자리, 충돌 전용 메시, 현관 · 깃발 · 혼천의 · 유리, 마스터 재질 손잡이", 12.5, fill=C["good"])
    s.save("fig-production.svg")


# ───────────────────────── 진단 모음(스샷) ─────────────────────────

def diag_board():
    try:
        from PIL import Image, ImageDraw, ImageFont
    except ImportError:
        print("Pillow 없음 — diag-board 건너뜀")
        return
    root = os.path.abspath(os.path.join(OUT, "..", "..", "..", ".."))
    shots = os.path.join(root, ".claude", "worktrees", "tower-artstyle-3be908", "Saved", "Gallery", "tower-1201")
    concept = os.path.join(root, "docs", "public", "art", "region1", "tower-exterior.jpg")
    if not os.path.isdir(shots):
        print("스샷 폴더 없음 — diag-board 건너뜀")
        return
    font = ImageFont.truetype("C:/Windows/Fonts/malgunbd.ttf", 26)
    cw, ch = 800, 480
    cells = [
        (concept, (640, 20, 1160, 760), "콘셉트 — 가는 탑 · 밑이 벌어진 몸 · 층마다 띠와 발코니"),
        (os.path.join(shots, "02-far-overlook.jpg"), (520, 0, 1400, 600), "지금 ① 비례 — 넓은 원통이 층층이 들어간 케이크"),
        (os.path.join(shots, "12-close-stonewall.jpg"), (0, 0, 1920, 1080), "지금 ② 돌 — V 틈 · 들쭉날쭉한 면 · 평면으로 벤 귀퉁이"),
        (os.path.join(shots, "10-mid-base.jpg"), (420, 0, 1700, 1000), "지금 ③ 버팀벽 — 통돌 상자를 계단처럼 붙인 「다리」"),
    ]
    board = Image.new("RGB", (cw * 2, (ch + 44) * 2), (24, 22, 20))
    d = ImageDraw.Draw(board)
    for i, (path, box, cap) in enumerate(cells):
        im = Image.open(path).convert("RGB").crop(box)
        im.thumbnail((cw, ch))
        x, y = (i % 2) * cw, (i // 2) * (ch + 44)
        board.paste(im, (x + (cw - im.width) // 2, y + (ch - im.height) // 2))
        d.text((x + 14, y + ch + 6), cap, font=font, fill=(240, 232, 214))
    board.save(os.path.join(OUT, "diag-board.jpg"), quality=84)
    print("wrote diag-board.jpg")


if __name__ == "__main__":
    fig_wall_plan()
    fig_courses()
    fig_silhouette()
    fig_elevation()
    fig_structure()
    fig_weathering()
    fig_production()
    diag_board()
