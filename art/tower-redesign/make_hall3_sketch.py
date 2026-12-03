"""마법탑 다 안 — 대홀 셋째 배치 스케치(평면 0 m · 9 m + 단면) — 모델링 전에 main · 사용자 확인용.
원화 셋(int-hall-r3 · int-hall · int-mezz-r2)에서 읽은 기둥 자리 · 갈빗대 · 회랑 칸을 tower3_plan.py 치수 위에 그린다.
  python art/tower-redesign/make_hall3_sketch.py [출력.png]
"""
import math
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt                     # noqa: E402
from matplotlib.patches import Polygon, Circle, Wedge  # noqa: E402
from PIL import Image                               # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "Scripts", "Tutorial"))
import tower3_plan as P  # noqa: E402

plt.rcParams["font.family"] = "Malgun Gothic"
plt.rcParams["axes.unicode_minus"] = False
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "docs", "public", "art", "tower-redesign", "t3-hall3-sketch.png")
CON = os.path.join(ROOT, "docs", "public", "art", "tower-redesign")

# ── 셋째 배치 제안 값(모델링 때 tower3_plan.py 로 옮긴다) ──
PIERS = [20.0, 65.0, 110.0, 155.0, 195.0, 235.0, 275.0, 340.0]   # 벽 기둥: 큰 창 셋(175 · 215 · 255°) 사이 · 정문 칸(340 ~ 20°) 양옆 · 회랑 칸 45°
PIER_R = (20.0, P.HALL_R)        # 바깥벽에서 3.5 m 안으로 내민 벽 기둥(벽과 한 덩이)
PIER_W = 1.8
SPRING = 12.45                   # 갈빗대가 휘기 시작하는 높이 = 큰 창 아치 시작(GRAND_WIN spring)
CROWN_R, CROWN_Z = P.OCULUS_R, 17.4  # 갈빗대 끝: 둥근 구멍 테(r 8) 밑 — 18 m 거실 바닥 밑 0.6 m
BODY_R = (P.r_in(18.5), P.r_out(18.0))
GALLERY_R = (PIER_R[0], P.HALL_R)
NICHE_CROWN = P.MEZZ_Z - 0.6
UPPER_BAY = (275.0, 340.0)        # 위층 계단 칸(9 → 18 m)
GRAND = (17.4, 20.0)              # 큰 계단: 벽 기둥 앞면을 따라(111 → 45°)


def pol(r, b):
    a = math.radians(b)
    return (r * math.sin(a), r * math.cos(a))        # 그림: 위 = 북(0°), 오른쪽 = 동(90°)


def ring(ax, r0, r1, b0, b1, **kw):
    n = max(4, int(abs(b1 - b0) / 2))
    pts = [pol(r1, b0 + (b1 - b0) * k / n) for k in range(n + 1)] + [pol(r0, b1 - (b1 - b0) * k / n) for k in range(n + 1)]
    ax.add_patch(Polygon(pts, closed=True, **kw))


def pier(ax, b, r0, r1, w, **kw):
    hw = math.degrees(w / 2 / r1)
    hw0 = math.degrees(w / 2 / r0)
    pts = [pol(r0, b - hw0), pol(r1, b - hw), pol(r1, b + hw), pol(r0, b + hw0)]
    ax.add_patch(Polygon(pts, closed=True, **kw))


def bays():
    ps = sorted(PIERS)
    return [(ps[k], ps[(k + 1) % len(ps)] + (360.0 if k == len(ps) - 1 else 0.0)) for k in range(len(ps))]


def window_bay(b0, b1):
    return any(b0 < w % 360 < b1 or b0 < w % 360 + 360 < b1 for w in P.GRAND_WINDOWS)


def plan(ax, level):
    ax.set_aspect("equal")
    ax.set_xlim(-27, 27)
    ax.set_ylim(-27, 27)
    ax.axis("off")
    ring(ax, P.HALL_R, P.BASE_R, 0, 360, fc="#b9ab92", ec="#5a4c36", lw=0.6)
    # 문 · 창(바깥벽 구멍)
    for b, w in [(0.0, P.DOOR["width"])] + [(b, P.GRAND_WIN["width"]) for b in P.GRAND_WINDOWS] + ([(b, P.SIDE_WIN["width"]) for b in P.SIDE_WINDOWS] if level == 0 else []):
        if level == 9 and b == 0.0:
            continue
        hw = math.degrees(w / 2 / P.HALL_R)
        ring(ax, P.HALL_R - 0.05, P.BASE_R + 0.05, b - hw, b + hw, fc="#bfe3ff" if b else "#ffffff", ec="#3a6ea5", lw=0.8)
    # 옛 기둥 고리(겹쳐 보임 — 왜 틀렸나)
    for b in range(0, 360, 36):
        x, y = pol(12.0, b + 18)
        ax.plot(x, y, marker="s", ms=5, mfc="none", mec="#999999", mew=0.8)
    for b in (17.0, 50.0, 84.0, 118.0, 151.0, 197.0, 243.0, 289.0, 316.0, 343.0):    # 둘째 판 기둥 열(r 17.8) — tower3_plan 은 이제 벽 기둥이라 여기 적어 둔다
        x, y = pol(17.8, b)
        ax.plot(x, y, marker="x", ms=8, color="#d0342c", mew=1.6)
    # 벽 기둥
    for b in PIERS:
        pier(ax, b, PIER_R[0], PIER_R[1] + 0.1, PIER_W, fc="#8a7556", ec="#3b2f1e", lw=0.8)
    if level == 0:
        for b0, b1 in bays():
            if not window_bay(b0, b1) and not (b1 - b0 < 45 and (b0 > 300 or b1 > 360)):
                hw = math.degrees(PIER_W / 2 / PIER_R[0])
                ring(ax, PIER_R[0], P.HALL_R, b0 + hw, b1 - hw, fc="#eadfc9", ec="#9c8a6a", lw=0.4, ls="--")
        ax.add_patch(Circle((0, 0), P.MAGIC_CIRCLE_R, fc="#cfe0ff", ec="#3a6ea5", lw=0.6))
        ring(ax, P.HALL_STAIR_R[0], P.HALL_STAIR_R[1], P.B1_STAIR["top"], P.B1_STAIR["bottom"], fc="#d9d9d9", ec="#555", lw=0.6)
        ring(ax, GRAND[0], GRAND[1], 45.0, 111.0, fc="#c9b99b", ec="#5a4c36", lw=0.8)
        hw = math.degrees(P.ENTRY["width"] / 2 / P.HALL_R)
        ring(ax, P.ENTRY["r0"], P.HALL_R, -hw, hw, fc="#e3d6bb", ec="#5a4c36", lw=0.6)
        ax.add_patch(Circle((0, 0), P.OCULUS_R, fc="none", ec="#3a6ea5", lw=0.8, ls=":"))
        ax.add_patch(Circle((0, 0), BODY_R[1], fc="none", ec="#7a5f3a", lw=0.8, ls=":"))
        ax.set_title("평면 0 m — 대홀 바닥", fontsize=12)
        tx = [(pol(21.8, 87.5), "벽 기둥 사이\n아치 칸(밑)"), (pol(15.2, 78), "큰 계단\n(벽 기둥 앞면 따라)"), (pol(3, 150), "마법진"),
              (pol(9.8, 188), "지하 계단"), (pol(13.3, 140), "몸 벽 밑\n(r 12.5)"), (pol(19.3, 2), "문턱 단")]
    else:
        for b0, b1 in bays():
            if window_bay(b0, b1):
                continue
            hw = math.degrees(PIER_W / 2 / PIER_R[0])
            if (b0, b1) == UPPER_BAY:
                ring(ax, GALLERY_R[0], GALLERY_R[0] + 1.7, b0 + hw, b1 - hw, fc="#f1e7d2", ec="#5a4c36", lw=0.6)
                ring(ax, 21.0, P.HALL_R, b0 + 6, b1 - 6, fc="#c9b99b", ec="#5a4c36", lw=0.8)
                continue
            if b1 - b0 <= 40 and b0 > 300:
                ring(ax, 21.8, P.HALL_R, b0 + hw, b1 - hw, fc="#f1e7d2", ec="#5a4c36", lw=0.6)
                continue
            ring(ax, GALLERY_R[0], GALLERY_R[1], b0 + hw, b1 - hw, fc="#f1e7d2", ec="#5a4c36", lw=0.6)
            ring(ax, GALLERY_R[0], GALLERY_R[0] + 0.25, b0 + hw, b1 - hw, fc="#5a4c36", ec="none")
        for b in PIERS:
            if 155 <= b <= 275:
                continue
            x, y = pol(sum(PIER_R) / 2 - 0.9, b)
            ax.plot(x, y, marker="o", ms=4, color="#f1e7d2", mec="#3b2f1e")
        ring(ax, GRAND[0], GRAND[1], 28.0, 45.0, fc="#c9b99b", ec="#5a4c36", lw=0.8)
        ax.add_patch(Circle((0, 0), P.OCULUS_R, fc="none", ec="#3a6ea5", lw=0.8, ls=":"))
        ax.set_title("평면 9 m — 회랑(벽 기둥 사이 발코니)", fontsize=12)
        tx = [(pol(22.2, 88), "회랑 칸\n(상점 · 고치기 —\n벽 쪽 열린 칸)"), (pol(16.0, 36), "큰 계단 계단참"), (pol(21.6, 307), "위층 계단\n9 → 18 m"),
              (pol(18.0, 352), "정문 위\n얇은 다리"), (pol(17.5, 215), "큰 창 칸 — 두 층 트임\n(회랑 없음)")]
    for (x, y), s in tx:
        ax.text(x, y, s, fontsize=7.5, ha="center", va="center", color="#222")
    for b, s in ((0, "N 정문"), (90, "E"), (180, "S 바다"), (270, "W")):
        x, y = pol(26.3, b)
        ax.text(x, y, s, fontsize=8, ha="center", va="center", color="#555")


def section(ax):
    ax.set_xlim(-1, 27)
    ax.set_ylim(-1, 22)
    ax.set_aspect("equal")
    ax.set_xlabel("탑 가운데에서 거리 r (m)")
    ax.set_ylabel("높이 (m, 대홀 바닥 0)")
    ax.grid(True, lw=0.3, alpha=0.5)
    # 바깥벽 · 기단 지붕(테라스)
    ax.add_patch(Polygon([(P.HALL_R, 0), (P.BASE_R, 0), (P.BASE_R, P.BASE_TOP), (P.HALL_R, P.BASE_TOP)], fc="#b9ab92", ec="#5a4c36"))
    gw = P.GRAND_WIN
    ax.plot([P.HALL_R + 0.75] * 2, [gw["z0"], gw["spring"] + gw["width"] / 2], color="#3a6ea5", lw=4, alpha=0.6)
    ax.text(P.HALL_R + 0.75, 6.0, "큰 창\n(창 칸)", fontsize=7, rotation=90, ha="center", va="center", color="#1d3f66")
    # 벽 기둥(옆에서 본 면 — 바닥부터 갈빗대 시작까지)
    ax.add_patch(Polygon([(PIER_R[0], 0), (P.HALL_R, 0), (P.HALL_R, SPRING), (PIER_R[0], SPRING)], fc="#8a7556", ec="#3b2f1e", alpha=0.35))
    ax.text(21.75, 4.0, "벽 기둥\n(바깥벽에서\n3.5 m 내밂)", fontsize=7.5, ha="center")
    # 회랑 바닥 · 난간 · 밑 아치(회랑 칸)
    ax.add_patch(Polygon([(GALLERY_R[0], P.MEZZ_Z - 0.6), (P.HALL_R, P.MEZZ_Z - 0.6), (P.HALL_R, P.MEZZ_Z), (GALLERY_R[0], P.MEZZ_Z)], fc="#f1e7d2", ec="#5a4c36"))
    ax.plot([GALLERY_R[0], GALLERY_R[0]], [P.MEZZ_Z, P.MEZZ_Z + 1.1], color="#5a4c36", lw=2)
    ax.text(21.7, P.MEZZ_Z + 0.25, "회랑 9 m", fontsize=7.5, ha="center")
    ax.plot([GALLERY_R[0], GALLERY_R[0]], [0, NICHE_CROWN], color="#9c8a6a", lw=1, ls="--")
    ax.text(19.2, 3.0, "밑 = 벽 기둥 사이\n아치(한 층) — 난간\n위로 안 올라옴", fontsize=7, ha="right", color="#5a4c36")
    # 갈빗대 — 벽 기둥 머리(r 20, 12.45)에서 둥근 구멍 테(r 8, 17.4)까지 1/4 타원
    n = 40
    rib = [(CROWN_R + (PIER_R[0] - CROWN_R) * math.cos(math.pi / 2 * k / n), SPRING + (CROWN_Z - SPRING) * math.sin(math.pi / 2 * k / n)) for k in range(n + 1)]
    ax.plot([p[0] for p in rib], [p[1] for p in rib], color="#3b2f1e", lw=3)
    rib_o = [(r, z + 0.7) for r, z in rib]
    ax.plot([p[0] for p in rib_o], [p[1] for p in rib_o], color="#3b2f1e", lw=1)
    ax.text(14.5, 15.2, "곡선 갈빗대(볼트)\n벽 기둥 → 둥근 구멍 테", fontsize=8, ha="center")
    # 바깥벽 쪽 칸 천장(루넷) — 회랑 칸 위 둥근 천장(사용자 동그라미)
    lun = [(PIER_R[0] + (P.HALL_R - PIER_R[0]) * k / 20, SPRING + (17.0 - SPRING) * math.sin(math.pi / 2 * k / 20)) for k in range(21)]
    ax.plot([p[0] for p in lun], [p[1] for p in lun], color="#7a5f3a", lw=2, ls="-")
    ax.text(22.0, 15.6, "칸 둥근 천장\n(회랑 위)", fontsize=7.5, ha="center", color="#7a5f3a")
    # 둥근 구멍 테 · 18 m 거실 · 몸 벽
    ax.add_patch(Polygon([(CROWN_R, CROWN_Z), (BODY_R[1] + 0.5, CROWN_Z), (BODY_R[1] + 0.5, 18.0), (CROWN_R, 18.0)], fc="#8a7556", ec="#3b2f1e"))
    ax.add_patch(Polygon([(CROWN_R, 18.0), (P.BASE_R, 18.0), (P.BASE_R, 18.4), (CROWN_R, 18.4)], fc="#d8ccb4", ec="#5a4c36"))
    ax.add_patch(Polygon([(BODY_R[0], 18.4), (BODY_R[1], 18.4), (BODY_R[1] - 0.3, 22), (BODY_R[0] - 0.3, 22)], fc="#b9ab92", ec="#5a4c36"))
    ax.text(10.2, 19.0, "거실 18 m", fontsize=7.5)
    ax.text(BODY_R[1] + 0.6, 20.5, "탑 몸 벽", fontsize=7.5)
    ax.annotate("둥근 구멍 테(고리 보)\n= 몸을 받는다", xy=(10.5, 17.7), xytext=(2.0, 13.5), fontsize=8, color="#3b2f1e", arrowprops=dict(arrowstyle="->", color="#3b2f1e"))
    # 홀 바닥 · 마법진 · 빛기둥 · 사람
    ax.plot([0, P.HALL_R], [0, 0], color="#333", lw=1.5)
    ax.plot([0, 0], [0, 21], color="#2bb5d8", lw=3, alpha=0.5)
    ax.text(0.4, 2.0, "빛기둥", fontsize=7.5, color="#1a7f99")
    ax.plot([16.0, 16.0], [0, 1.8], color="#d0342c", lw=3)
    ax.text(16.0, -0.8, "1.8 m 사람", fontsize=7, ha="center", color="#d0342c")
    # 옛 기둥(겹쳐 보임)
    ax.add_patch(Polygon([(17.2, 0), (18.4, 0), (18.4, 17.0), (17.2, 17.0)], fc="none", ec="#d0342c", lw=1.2, ls="--"))
    ax.text(17.8, 10.5, "둘째 판\n기둥 ×", fontsize=7, ha="center", color="#d0342c", rotation=90)
    ax.add_patch(Polygon([(11.5, 0), (12.5, 0), (12.5, 17.0), (11.5, 17.0)], fc="none", ec="#999", lw=1.0, ls="--"))
    ax.text(12.0, 8.0, "첫 판\n기둥 ×", fontsize=7, ha="center", color="#888", rotation=90)
    ax.set_title("단면(회랑 칸을 지나 — 가운데 → 바깥벽)", fontsize=12)


fig = plt.figure(figsize=(22, 15), dpi=90)
gs = fig.add_gridspec(2, 4, height_ratios=[1.0, 0.82])
plan(fig.add_subplot(gs[0, 0:2]), 0)
plan(fig.add_subplot(gs[0, 2:4]), 9)
section(fig.add_subplot(gs[1, 0:2]))
for k, (name, cap) in enumerate((("int-hall-r3.jpg", "int-hall-r3 — 정문 계단 위\n· 기둥 = 창 칸 사이 벽 기둥(두 층) · 앞에 홀로 선 기둥 없음\n· 기둥 머리 → 곡선 갈빗대 → 둥근 구멍 테\n· 옆 칸: 밑 아치 줄 + 위 회랑 발코니"),
                                 ("int-mezz-r2.jpg", "int-mezz-r2 — 중이층\n· 회랑 위 = 둥근 천장 칸(동그라미)\n· 난간 앞에 기둥 없음\n· 건너편: 밑 아치 줄 · 위 칸 아치"))):
    ax = fig.add_subplot(gs[1, 2 + k])
    ax.imshow(Image.open(os.path.join(CON, name)).convert("RGB"))
    ax.axis("off")
    ax.set_title(cap, fontsize=9, loc="left")
fig.suptitle("마법탑 다 안 — 대홀 셋째 배치 스케치: 벽 기둥 8 · 곡선 갈빗대 볼트 · 벽 기둥 사이 회랑(홀로 선 기둥 0)   × 빨강 = 둘째 판 홀로 선 기둥, □ 회색 = 첫 판",
             fontsize=14)
fig.text(0.01, 0.005, "원화끼리 다른 곳: 큰 계단 — int-hall 은 서쪽(오른쪽), 우리는 동쪽(45 ~ 111°, 정해 둔 동선) 그대로 · 둥근 구멍 — 원화는 홀 지름의 약 반, 우리는 Ø16(r 8, 18 m 거실 고리 때문) 그대로 · "
         "벽 기둥 수 — 원화에 보이는 반쪽에 다섯 → 한 바퀴 여덟(창 칸 40°, 회랑 칸 45°, 정문 칸 40°, 위층 계단 칸 65°)", fontsize=9)
plt.tight_layout(rect=(0, 0.02, 1, 0.96))
fig.savefig(OUT)
print(OUT)
