"""마법탑 리디자인 안 1-나 — 층 이동 동선도(대홀 → 14 m → 19 m 기숙사 → … → 70 m 등실).

python -X utf8 art/tower-redesign/make_circulation.py
→ docs/public/art/tower-redesign/struct-circulation.svg, 표준 출력에 걷는 거리 · 시간 표(문서용)

치수 · 방위는 make_structure.py 를 읽는다(방위 = 나침반, 0° = 북 = 정문).
- 대홀 계단: 기둥 고리 안쪽(r 9.5 ~ 11)을 따라 0 → 7 m(120 → 42°), 7 m 계단참에서 중이층, 7 → 14 m(30 → 312°, 정문 위를 지난다)
- 몸 계단: 14 m 부터 우물 안쪽 가장자리(r 3.2 ~ 4.5, 걷는 선 r 3.85)를 돈다. 한 층 = 계단 149°(걷는 선 10 m, 경사 0.5) + 계단참 31°(2 m)
  = 반 바퀴. 계단참은 14 · 24 · … m 북, 19 · 29 · … m 남. 64 → 70 m 등실은 6 m 를 179° 로 오른다
- 회랑 고리: 층마다 우물 둘레(r 4.5 ~ 6)를 한 바퀴 — 계단참 · 방 문을 잇는다
- 떠오르는 원판(Q347): 빛기둥 둘레 고리(r 0.8 ~ 2.6), 대홀 마법진 가운데 ~ 등실, 층마다 계단참 옆에 선다(빛 다리)
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import make_structure as ms  # noqa: E402
from make_structure import INK, GOLD, MANA, STONE, Svg, P, sector, well_ring, landing_angle, LANDING_DEG, FLIGHT_DEG  # noqa: E402

WALK, SPRINT = 5.0, 8.0          # m/s — GrimPlayerCharacter MaxWalkSpeed 500, 달리기 × 1.6
DISC_SPEED, DISC_STOP = 6.0, 3.0  # 원판 제안: 초당 6 m, 타고 내리기 · 서기 합 3 s
SLOPE, LAND = 0.5, 2.0
HALL_R, R_ST = 10.25, 3.85
H_LOW = (120.0, 120.0 - math.degrees(14.0 / HALL_R))           # 0 → 7 m
H_LAND = (H_LOW[1], H_LOW[1] - math.degrees(LAND / HALL_R))   # 7 m 계단참
H_UP = (H_LAND[1], H_LAND[1] - math.degrees(14.0 / HALL_R))    # 7 → 14 m
STAIR_COL = "#7a5a2a"


def hall_path():
    """대홀 계단 점(방위, 높이) — 0 → 14 m."""
    pts = []
    for k in range(41):
        t = k / 40
        pts.append((H_LOW[0] + (H_LOW[1] - H_LOW[0]) * t, 7.0 * t))
    pts.append((H_LAND[1], 7.0))
    for k in range(41):
        t = k / 40
        pts.append((H_UP[0] + (H_UP[1] - H_UP[0]) * t, 7.0 + 7.0 * t))
    return pts


def shaft_path():
    """몸 계단 점(방위, 높이) — 14 → 70 m. 각 층: 계단참(평평) → 계단."""
    pts = []
    for z in ms.SHAFT_FLOORS:
        la = landing_angle(z)
        pts += [(la, z), (la + LANDING_DEG, z)]
        rise = 5.0 if z < ms.SHAFT_FLOORS[-1] else 6.0
        sweep = FLIGHT_DEG if rise == 5.0 else math.degrees(rise / SLOPE / R_ST)
        for k in range(1, 31):
            t = k / 30
            pts.append((la + LANDING_DEG + sweep * t, z + rise * t))
    return pts


def distances():
    """대홀 계단 밑에서 각 층 계단참까지 걷는 거리(m, 수평)."""
    hall = 14.0 + LAND + 14.0
    top = (HALL_R * math.sin(math.radians(H_UP[1])), HALL_R * math.cos(math.radians(H_UP[1])))
    la14 = landing_angle(14.0) + LANDING_DEG / 2
    land = (R_ST * math.sin(math.radians(la14)), R_ST * math.cos(math.radians(la14)))
    transfer = math.dist(top, land)
    out = {0.0: 0.0, 7.0: 14.0 + LAND / 2, 14.0: hall}   # 14 m 층에는 대홀 계단으로 바로 닿는다
    d = hall + transfer
    for z in ms.SHAFT_FLOORS[:-1]:
        d += 10.0 + LAND
        out[z + 5.0] = d
    d += 6.0 / SLOPE + LAND
    out[70.0] = d
    return out, transfer


def section_panel(svg, cx, top):
    sv, sh = 10.6, 14.0
    zmax = 79.0
    Y = lambda z: top + (zmax - z) * sv
    X = lambda x: cx + x * sh     # x = 북 성분(m) — 오른쪽 = 북(정문), 왼쪽 = 남(바다)
    svg.text(cx - 280, top - 34, "① 동선 단면 — 남(바다) ← → 북(정문). 계단 선은 나선을 남북 면에 비춘 것", 14, "start", INK, "bold")
    # 땅 · 외곽
    svg.rect(X(-22), Y(0), 44 * sh, 6.5 * sv, "#e3dccb")
    svg.line(X(-22), Y(0), X(22), Y(0), "#8a7f63", 1.2)
    for side in (-1, 1):
        svg.line(X(side * 19), Y(0), X(side * 19), Y(14), INK, 2)
        svg.line(X(side * 19), Y(14), X(side * 12.5), Y(14), INK, 2)
        svg.line(X(side * 12.5), Y(14), X(side * 11), Y(24), INK, 2)
        svg.line(X(side * 11), Y(24), X(side * 11), Y(66), INK, 2)
        svg.line(X(side * 11), Y(66), X(side * 13), Y(68), INK, 1.5)
        svg.line(X(side * 8), Y(70), X(side * 8), Y(77), MANA, 2)
        svg.line(X(side * 11.5), Y(0), X(side * 11.5), Y(14), "#9a8f78", 1, "3 3")   # 기둥 고리
    svg.line(X(-9), Y(77), X(9), Y(77), INK, 1.5)
    # 바닥들
    def slab(z, a, b, col="#9a8f78"):
        svg.rect(X(a), Y(z), (b - a) * sh, 0.45 * sv, col)
    slab(-6, -17.5, 17.5)
    slab(0, -17.5, 17.5)
    slab(7, 12.5, 17.5)
    svg.text(X(15), Y(7) - 4, "중이층 7 m", 9.5, "middle")
    for side in (-1, 1):
        a, b = sorted((side * 4.5, side * 12.5))
        slab(14, a, b)
        for z in ms.SHAFT_FLOORS[1:]:
            a, b = sorted((side * 4.5, side * 10.0))
            slab(z, a, b)
            a, b = sorted((side * 4.5, side * 6.0))
            svg.rect(X(a), Y(z) - 1, (b - a) * sh, 2.2, "#e9dcb6")
    slab(70, -8, 8, "#b8d9de")
    # 빛기둥 · 원판 서는 곳
    svg.rect(X(-0.3), Y(77), 0.6 * sh, 77 * sv, MANA, op=0.8)
    stops = [0.0] + ms.SHAFT_FLOORS + [70.0]
    for z in stops:
        for side in (-1, 1):
            a, b = sorted((side * 0.8, side * 2.6))
            svg.rect(X(a), Y(z) - 1.5, (b - a) * sh, 3, GOLD, op=0.45)
    for side in (-1, 1):
        a, b = sorted((side * 0.8, side * 2.6))
        svg.rect(X(a), Y(19.0) - 3.5, (b - a) * sh, 5, GOLD, INK, 0.8)
    svg.text(X(-3.0), Y(21.2), "원판(19 m 에 선 모습)", 9.5, "end", "#8a6d12", "bold")
    svg.text(X(-3.0), Y(2.0), "원판 집 = 마법진 가운데", 9.5, "end", "#8a6d12", "bold")
    # 계단
    def poly(pts, r, col, w, dash=None):
        d = "M " + " L ".join(f"{X(r * math.cos(math.radians(b))):.1f} {Y(z):.1f}" for b, z in pts)
        svg.path(d, stroke=col, sw=w, dash=dash)
    poly(hall_path(), HALL_R, STAIR_COL, 2.4)
    poly(shaft_path(), R_ST, STAIR_COL, 2.0)
    # 14 m 갈아타기
    x0 = HALL_R * math.cos(math.radians(H_UP[1]))
    svg.line(X(x0), Y(14) - 4, X(R_ST + 0.4), Y(14) - 4, "#b0306e", 2.2, "4 3")
    svg.text(X(x0) + 6, Y(14) - 8, "14 m 에서 갈아타기(약 9 m)", 9.5, "start", "#b0306e", "bold")
    # 계단참 표시
    for z in ms.SHAFT_FLOORS + [70.0]:
        la = landing_angle(z) if z < 70 else 180.0
        x = R_ST * math.cos(math.radians(la + LANDING_DEG / 2))
        svg.rect(X(x) - 5, Y(z) - 5, 10, 6, "#f6d48a", "#b8860b", 1)
    svg.rect(X(HALL_R * math.cos(math.radians((H_LAND[0] + H_LAND[1]) / 2))) - 5, Y(7) - 5, 10, 6, "#f6d48a", "#b8860b", 1)
    # 층 이름(오른쪽) · 걷는 거리(왼쪽)
    dist, _ = distances()
    names = {lid: (z, rooms) for lid, z, _n, rooms in ms.OPT1B["levels"]}
    rows = [(0.0, "대홀 · 정문"), (7.0, "중이층(서고 · 상점 · 고치기)")]
    for lid, z, _n, rooms in ms.OPT1B["levels"]:
        if z >= 14 and lid != "TOP":
            nm = " · ".join(list(dict.fromkeys(r[4].split("(")[0] for r in rooms))[:2])
            rows.append((z, nm))
    rows.append((70.0, "유리 등실 · 혼천의 밑"))
    for z, nm in rows:
        svg.line(X(11.6 if z >= 14 else 19.3), Y(z), X(21), Y(z), "#b9ad93", 0.5, "2 3")
        svg.text(X(21.3), Y(z) + 4, f"{z:g} m  {nm}", 10)
        if z in dist and z >= 14:
            dd = dist[z]
            svg.text(X(-12.2 if z >= 14 else -19.6), Y(z) + 4, f"{dd:.0f} m · {dd / WALK:.0f} s", 9.5, "end", STAIR_COL)
    svg.text(X(-12.2), Y(77.2), "계단 걷는 거리 · 걷기 시간", 10, "end", STAIR_COL, "bold")
    svg.text(X(-12.2), Y(75.6), "(대홀 계단 밑에서)", 9, "end", STAIR_COL)


def floor_panel(svg, cx, cy, s):
    z = ms.DORM_Z
    svg.text(cx - 300, cy - 11 * s - 40, "② 한 층 확대 — 몸 19 m 기숙사 층(위 = 북)", 14, "start", INK, "bold")
    svg.circle(cx, cy, 11 * s, STONE, INK, 1.4)
    svg.circle(cx, cy, 10 * s, "#fbf8f1", INK, 1.0)
    for a0, a1, name, first in ms.DORMS:
        sector(svg, cx, cy, s, 6.0, 10.0, a0, a1, "#fbe3ee", INK, 1.0)
        x, y = P(cx, cy, s, 8.2, (a0 + a1) / 2)
        svg.text(x, y + 4, name, 11, "middle", INK, "bold")
        x0, y0 = P(cx, cy, s, 6.0, (a0 + a1) / 2 - 5)
        x1, y1 = P(cx, cy, s, 6.0, (a0 + a1) / 2 + 5)
        svg.line(x0, y0, x1, y1, "#fbf8f1", 6)
        x, y = P(cx, cy, s, 6.6, (a0 + a1) / 2)
        svg.text(x, y + 4, "문", 9.5, "middle", "#b0306e", "bold")
    sector(svg, cx, cy, s, 6.0, 10.0, 160, 200, ms.COLORS["life"], INK, 1.0)
    sector(svg, cx, cy, s, 6.0, 10.0, -20, 20, ms.COLORS["store"], INK, 1.0)
    for a, t in ((180, "씻는 곳"), (0, "공용 보관함")):
        x, y = P(cx, cy, s, 8.2, a)
        svg.text(x, y + 4, t, 10.5, "middle", INK, "bold")
        x0, y0 = P(cx, cy, s, 6.0, a - 6)
        x1, y1 = P(cx, cy, s, 6.0, a + 6)
        svg.line(x0, y0, x1, y1, "#fbf8f1", 5)
    la = well_ring(svg, cx, cy, s, z, detail=True)
    # 오름 · 내림 화살표(계단 위)
    def arc_arrow(a0, a1, r, col, lab, lab_a, lab_r):
        x0, y0 = P(cx, cy, s, r, a0)
        x1, y1 = P(cx, cy, s, r, a1)
        large = 1 if abs(a1 - a0) > 180 else 0
        svg.path(f"M {x0:.1f} {y0:.1f} A {r * s:.1f} {r * s:.1f} 0 {large} 1 {x1:.1f} {y1:.1f}", stroke=col, sw=2.6)
        xa, ya = P(cx, cy, s, r, a1 - 4)
        svg.circle(x1, y1, 4.5, col, col, 1)
        xl, yl = P(cx, cy, s, lab_r, lab_a)
        svg.text(xl, yl, lab, 10, "middle", col, "bold")
    arc_arrow(la + LANDING_DEG + 4, la + 176, R_ST, "#2e7d32", "", 0, 0)
    arc_arrow(la - FLIGHT_DEG + 4, la - 4, R_ST, "#c0392b", "", 0, 0)
    # 이름표(밖으로 끌어낸 선)
    def callout(r, a, tx, ty, lines, col=INK):
        x, y = P(cx, cy, s, r, a)
        svg.line(x, y, tx, ty, "#7a6f58", 0.8)
        svg.circle(x, y, 2.5, "#7a6f58", "#7a6f58", 1)
        anchor = "start" if tx > x else "end"
        for k, ln in enumerate(lines):
            svg.text(tx + (4 if anchor == "start" else -4), ty + 4 + k * 13, ln, 10, anchor, col, "bold" if k == 0 else "normal")
    R = 11 * s
    callout(3.85, la + LANDING_DEG / 2, cx - R - 30, cy + R - 30, ["계단참(19 m) — 남", "계단이 이 층에 닿는 평평한 자리.", "원판도 여기 선다(빛 다리)."], "#8a5a00")
    callout(3.85, 280, cx - R - 30, cy - 40, ["↑ 24 m 로 오르는 계단", "(211 → 360°, 걷는 선 10 m)"], "#2e7d32")
    callout(3.85, 100, cx + R + 30, cy - 60, ["↓ 14 m 로 내려가는 계단", "(180 → 31°)"], "#c0392b")
    callout(5.25, 60, cx + R + 30, cy - R + 20, ["회랑 고리(폭 1.5 m)", "층마다 우물을 한 바퀴 —", "계단참과 방 문을 잇는다"])
    callout(2.6, 330, cx - R - 30, cy - R + 10, ["떠오르는 원판(Q347)", "빛기둥 둘레 고리 꼴, 층마다 선다"], "#8a6d12")
    callout(8.2, 10, cx + R + 30, cy - R - 20, ["공용 보관함", "(물건 두는 칸 — 계단과 상관없음)"])
    svg.text(cx, cy + R + 26, "위 · 아래 층 계단참(14 · 24 m)은 북쪽(0 ~ 31°) — 이 층에서는 머리 위 · 발밑이다.", 10, "middle")


def hall_panel(svg, cx, cy, s):
    svg.text(cx - 180, cy - 19 * s - 34, "③ 대홀(0 m) — 정문에서 계단 · 원판까지", 14, "start", INK, "bold")
    svg.circle(cx, cy, ms.TALUS_R0 * s, "none", "#8a7f63", 0.8, "4 3")
    svg.circle(cx, cy, 19 * s, STONE, INK, 1.4)
    svg.circle(cx, cy, 17.5 * s, "#f3dfa6", INK, 1.0)
    sector(svg, cx, cy, s, 12.5, 13.7, 260, 525, "none", "#8a7a5a", 0.6)
    for a in range(0, 360, 30):
        if 170 < a % 360 < 260:
            continue
        x, y = P(cx, cy, s, 12.0, a + 15)
        svg.rect(x - 0.6 * s, y - 0.6 * s, 1.2 * s, 1.2 * s, STONE, INK, 0.8)
    sector(svg, cx, cy, s, 9.5, 11.0, H_LOW[1], H_LOW[0], "#e7dcc3", STAIR_COL, 1.0)
    sector(svg, cx, cy, s, 9.5, 11.0, H_LAND[1], H_LAND[0], "#f6d48a", "#b8860b", 1.0)
    sector(svg, cx, cy, s, 9.5, 11.0, H_UP[1], H_UP[0], "#f3ede0", STAIR_COL, 0.8)
    sector(svg, cx, cy, s, 0, 5.0, 0, 360, "#f6d48a", "#c98a1c", 1.2)
    for k, col in enumerate(("#3A7BD5", "#E0582B", "#7CC9A6", "#A0773F", "#F2D06B", "#6B4FA0")):
        sector(svg, cx, cy, s, 2.9, 4.7, k * 60 + 4, k * 60 + 56, col, "none", 0)
    svg.circle(cx, cy, 2.6 * s, "none", GOLD, 2.4)
    svg.circle(cx, cy, 0.5 * s, MANA, MANA, 1)
    for a, _lab in ms.WINDOWS:
        half = math.degrees(ms.WIN_W / 2 / 19)
        x0, y0 = P(cx, cy, s, 19.3, a - half)
        x1, y1 = P(cx, cy, s, 19.3, a + half)
        svg.line(x0, y0, x1, y1, MANA, 4)
    xg, yg = P(cx, cy, s, 19.3, 0)
    svg.rect(xg - 1.6 * s, yg - 3, 3.2 * s, 6, INK)
    svg.text(xg, yg - 8, "정문(북)", 10.5, "middle", INK, "bold")
    # 동선
    g = P(cx, cy, s, 17.0, 0)
    foot = P(cx, cy, s, HALL_R, H_LOW[0])
    mid = P(cx, cy, s, 13.0, 70)
    svg.path(f"M {g[0]:.1f} {g[1]:.1f} Q {mid[0]:.1f} {mid[1]:.1f} {foot[0]:.1f} {foot[1]:.1f}", stroke="#b0306e", sw=2.2, dash="5 3")
    svg.circle(foot[0], foot[1], 4, "#b0306e", "#b0306e", 1)
    svg.path(f"M {g[0]:.1f} {g[1]:.1f} L {cx:.1f} {cy - 2.8 * s:.1f}", stroke="#8a6d12", sw=2.2, dash="5 3")
    lab = [(P(cx, cy, s, 7.2, 86), "계단 0 → 7 m", STAIR_COL), (P(cx, cy, s, 7.6, 30), "7 m 참 → 중이층", "#8a5a00"),
           (P(cx, cy, s, 7.0, -18), "7 → 14 m", STAIR_COL), (P(cx, cy, s, 6.6, 205), "원판 타는 곳", "#8a6d12")]
    for (x, y), t, col in lab:
        svg.text(x, y + 4, t, 9.5, "middle", col, "bold")
    svg.text(cx, cy + 19 * s + 22, "자주색 점선 = 정문 → 계단 밑(약 26 m), 금색 점선 = 정문 → 원판(약 14 m). 청록 = 큰 아치 창.", 10, "middle")
    svg.text(cx, cy + 19 * s + 38, "7 → 14 m 계단은 정문 안쪽 약 10 m 높이를 지난다(머리 위).", 10, "middle")


def table_panel(svg, x, y):
    dist, transfer = distances()
    svg.text(x, y, "④ 걸리는 시간 — 걷기 5 m/s · 달리기 8 m/s(지금 캐릭터), 원판 초당 6 m + 타고 서기 3 s(제안)", 14, "start", INK, "bold")
    cols = [0, 270, 400, 500, 600]
    heads = ["가는 곳(대홀 바닥에서)", "계단 거리", "걷기", "달리기", "원판"]
    y += 28
    for c, h in zip(cols, heads):
        svg.text(x + c, y, h, 11, "start", INK, "bold")
    svg.line(x, y + 6, x + 720, y + 6, INK, 0.8)
    names = {14.0: "14 m 견습생 거실 · 테라스", 19.0: "19 m 기숙사", 24.0: "24 m 연금실", 29.0: "29 m 온실", 34.0: "34 m 공부방 · 기록실",
             44.0: "44 m 옛 스승들의 방", 49.0: "49 m 서고 위층", 54.0: "54 m 스승의 서재", 64.0: "64 m 공방", 70.0: "70 m 유리 등실(꼭대기)"}
    rows = []
    for z, nm in names.items():
        d = dist[z]
        rows.append((nm, d, d / WALK, d / SPRINT, z / DISC_SPEED + DISC_STOP))
    for nm, d, w, r, disc in rows:
        y += 20
        for c, t in zip(cols, (nm, f"{d:.0f} m", f"{w:.0f} s", f"{r:.0f} s", f"{disc:.0f} s")):
            svg.text(x + c, y, t, 11)
    y += 26
    notes = [f"계단 거리 = 대홀 계단 밑부터 그 층 계단참까지(수평). 대홀 0 → 14 m 30 m, 14 m 갈아타기 {transfer:.0f} m, 몸 한 층 12 m(계단 10 + 참 2), 64 → 70 m 14 m.",
             "정문 → 대홀 계단 밑은 약 26 m(5 s) 더, 정문 → 원판(마법진 가운데)은 약 14 m(3 s) 더.",
             "원판이 다른 층에 있으면 부르는 데 최대 약 15 s 더 걸린다(등실 → 대홀). 계단은 기다림이 없다.",
             "말: 「계단참」 = 계단이 층에 닿는 평평한 자리(층마다 하나, 우물 가장자리 — 원판도 여기 선다). 「회랑 고리」 = 층마다 우물을 두른 복도.",
             "      「공용 보관함」 = 물건 두는 칸(3판 그림의 「보관 · 층참」을 이름만 바꿈 — 계단 자리가 아니다)."]
    for n in notes:
        svg.text(x, y, n, 10.5)
        y += 17
    return rows


def main():
    svg = Svg(1900, 1470)
    svg.text(24, 32, "마법탑 리디자인 안 1-나 — 층 이동 동선도(계단 · 계단참 · 회랑 고리 · 떠오르는 원판)", 18, "start", INK, "bold")
    svg.text(24, 54, "계단은 대홀 바닥에서 등실(70 m)까지 끊기지 않는다: 대홀 안 나선 계단(0 → 14 m) → 14 m 에서 우물 가장자리로 갈아타기 → 우물 안 나선 계단(14 → 70 m, 층마다 반 바퀴).", 12)
    section_panel(svg, 300, 130)
    floor_panel(svg, 1260, 400, 20)
    hall_panel(svg, 1580, 900, 7.4)
    rows = table_panel(svg, 830, 1110)
    svg.save(ms.OUT / "struct-circulation.svg")
    dist, transfer = distances()
    print(f"\n갈아타기 {transfer:.1f} m, 대홀 계단 {H_LOW} {H_LAND} {H_UP}")
    print("\n| 가는 곳 | 계단 거리 | 걷기 | 달리기 | 원판 |\n|---|---|---|---|---|")
    for nm, d, w, r, disc in rows:
        print(f"| {nm} | {d:.0f} m | {w:.0f} s | {r:.0f} s | {disc:.0f} s |")


if __name__ == "__main__":
    main()
