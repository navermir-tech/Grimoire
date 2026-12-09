# 유적 신전(다시 짜기 안)의 위에서 본 배치도를 그린다 — 설계 문서 docs/dev/ruin-temple.md 에 붙는 그림.
#   python Scripts/Dungeon/draw_temple_plan.py      → docs/public/ruin/temple-layout.png
# 좌표는 m, +X = 들어온 사람이 보는 쪽(던전 규칙과 같다). 높이(m)는 색으로.
import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, FancyArrowPatch, Polygon, Rectangle

plt.rcParams["font.family"] = "Malgun Gothic"
plt.rcParams["axes.unicode_minus"] = False

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.abspath(os.path.join(HERE, "..", "..", "docs", "public", "ruin", "temple-layout.png"))

# 높이 → 색 (낮을수록 푸르게, 높을수록 금빛)
def height_color(h):
    stops = [(-10, (0.33, 0.47, 0.62)), (0, (0.62, 0.60, 0.55)), (8, (0.80, 0.70, 0.45)), (16, (0.90, 0.78, 0.40))]
    for (h0, c0), (h1, c1) in zip(stops, stops[1:]):
        if h <= h1:
            t = max(0.0, min(1.0, (h - h0) / (h1 - h0)))
            return tuple(a + (b - a) * t for a, b in zip(c0, c1))
    return stops[-1][1]


# 구역: (글자, 이름, 꼴, 높이 m, 한 줄)
ZONES = [
    ("A", "동굴 들머리", ("rect", -8, -7, 16, 14), 0, "사냥꾼 천막 · 진짜 세계"),
    ("A2", "어두운 회랑", ("rect", 9, -2.5, 16, 5), 0, "등잔 넷 — 첫 불 놀이"),
    ("B", "별빛 테라스", ("poly", [(29, -10), (44, -12), (47, 0), (44, 12), (29, 10)]), 0, "하늘 · 가운데 성소가 보인다"),
    ("C", "불 — 무너진 열주", ("poly", [(44, 22), (70, 20), (74, 32), (66, 44), (46, 42)]), -4, "옛 서고 · 사냥꾼 둘 · 불의 인장"),
    ("D", "물 — 잠긴 정원", ("poly", [(44, -22), (70, -20), (74, -32), (66, -46), (46, -42)]), -8, "젖은 등잔 · 물이 빠짐 · 검은 개"),
    ("W", "아래 물길", ("rect", 51, -15, 7, 30), -10, "숨은 상자"),
    ("E", "바람 — 부서진 탑", ("circle", 100, 36, 11), 14, "잠기는 싸움 방 · 원판 · 바람의 인장"),
    ("F", "가운데 성소", ("circle", 86, 0, 9), 8, "쉼터 모닥불 · 유니콘이 보인다"),
    ("G", "수호자의 섬", ("circle", 125, 0, 18), 8, "지붕 없는 둥근 열주 · 보스"),
]

fig, ax = plt.subplots(figsize=(15, 10), dpi=110)
ax.set_facecolor((0.10, 0.12, 0.20))  # 구름 바다(떨어지면 테라스로 돌아온다)
for gx in range(-10, 150, 10):
    ax.axvline(gx, color=(1, 1, 1, 0.04), lw=0.6)
for gy in range(-50, 60, 10):
    ax.axhline(gy, color=(1, 1, 1, 0.04), lw=0.6)

centers = {}
for key, name, shape, h, line in ZONES:
    col = height_color(h)
    if shape[0] == "rect":
        _, x, y, w, d = shape
        patch = Rectangle((x, y), w, d, fc=col, ec="white", lw=1.2)
        cx, cy = x + w / 2, y + d / 2
    elif shape[0] == "poly":
        pts = shape[1]
        patch = Polygon(pts, closed=True, fc=col, ec="white", lw=1.2)
        cx, cy = sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)
    else:
        _, cx, cy, r = shape
        patch = Circle((cx, cy), r, fc=col, ec="white", lw=1.2)
    ax.add_patch(patch)
    centers[key] = (cx, cy)
    label_y = cy + (0.5 if key != "W" else -8)
    ax.text(cx, label_y + 1.6, f"{key}  {name}", ha="center", va="center", fontsize=10.5, weight="bold", color="black")
    ax.text(cx, label_y - 0.6, f"높이 {h:+d} m", ha="center", va="center", fontsize=8.5, color=(0.15, 0.15, 0.15))
    ax.text(cx, label_y - 2.5, line, ha="center", va="center", fontsize=8, color=(0.12, 0.12, 0.12))

# 다리 · 길: (from, to, 꼴, 글)
def link(p, q, style="solid", color="white", text=None, rad=0.0, lw=2.4, arrow="-"):
    patch = FancyArrowPatch(p, q, arrowstyle=arrow, mutation_scale=16, color=color, lw=lw, linestyle=style,
                            connectionstyle=f"arc3,rad={rad}")
    ax.add_patch(patch)
    if text:
        mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
        ax.text(mx, my, text, ha="center", va="center", fontsize=8, color="white",
                bbox=dict(boxstyle="round,pad=0.25", fc=(0, 0, 0, 0.55), ec="none"))


link((8, 0), (9, 0), text=None)
link((25, 0), (29, 0))
ax.text(19, 5.2, "① 별문 — 등잔 넷이 켜지면 열림", ha="center", fontsize=8, color="white", bbox=dict(boxstyle="round,pad=0.25", fc=(0, 0, 0, 0.55), ec="none"))
link((40, 9), (50, 23), text="계단 ↓", rad=0.1)
link((40, -9), (50, -23), text="계단 ↓", rad=-0.1)
link((70, 34), (90, 36), color=(1.0, 0.6, 0.3), text="② 불의 다리가 솟음", lw=3)
link((47, 0), (77, 0), color=(1.0, 0.85, 0.4), lw=3.4)
ax.text(67, 3.2, "④ 인장 셋 → 가운데 다리가 솟음", ha="center", fontsize=8, color="white", bbox=dict(boxstyle="round,pad=0.25", fc=(0, 0, 0, 0.55), ec="none"))
link((95, 0), (107, 0), text="긴 다리")
link((54.5, -21), (54.5, 21), style=(0, (1, 2)), color=(0.6, 0.8, 1.0), lw=2)
ax.text(62, 12, "③ 물이 빠지면 · 아래 물길로 고리", ha="center", fontsize=8, color="white", bbox=dict(boxstyle="round,pad=0.25", fc=(0, 0, 0, 0.55), ec="none"))
# 지름길(한쪽에서만 여는 문)
link((60, 41), (36, 10), style="--", color=(0.6, 1.0, 0.6), text="지름길", rad=0.25, lw=1.8, arrow="->")
link((60, -43), (36, -10), style="--", color=(0.6, 1.0, 0.6), text="지름길", rad=-0.25, lw=1.8, arrow="->")
link((92, 27), (88, 9), style="--", color=(0.6, 1.0, 0.6), text="떨어지는 지름길", lw=1.8, arrow="->")

# 기호
def mark(x, y, text, fc):
    ax.text(x, y, text, ha="center", va="center", fontsize=9, color="black", weight="bold",
            bbox=dict(boxstyle="round,pad=0.3", fc=fc, ec="black", lw=0.8))


FIGHT = (0.95, 0.45, 0.45)
REVEAL = (1.0, 0.85, 0.35)
CHEST = (0.75, 0.6, 1.0)
SEAL = (1.0, 1.0, 1.0)
mark(63, 26, "싸움 · 사냥꾼 추적자 둘", FIGHT)
mark(62, -26, "싸움 · 검은 개 셋", FIGHT)
mark(100, 30, "잠기는 싸움 방 · 대장 + 추적자", FIGHT)
mark(125, -6, "보스 · 유니콘", FIGHT)
mark(50, 38, "옛 서고(쪽지 · 상자)", CHEST)
mark(54.5, -17.5, "숨은 상자", CHEST)
mark(70, 38, "불의 인장", SEAL)
mark(68, -43, "물의 인장", SEAL)
mark(100, 44, "바람의 인장(탑 꼭대기 +14)", SEAL)
mark(53, -39, "물이 빠짐 ③", REVEAL)
mark(100, 22, "원판이 오름", REVEAL)
mark(37, 7.5, "목표가 보임 →", REVEAL)

# 시선: 테라스에서 성소 · 수호자의 섬이 보인다
ax.plot([44, 120], [0.8, 0.8], color=(1, 1, 1, 0.25), lw=1, linestyle=(0, (4, 4)))

# 범례
legend = [
    (FIGHT, "싸움"), (REVEAL, "퍼즐로 새 길이 나타나는 곳"), (CHEST, "보상"), (SEAL, "인장(가운데 다리 조건)"),
]
for i, (c, t) in enumerate(legend):
    ax.add_patch(Rectangle((100, -50 + i * 4.2), 3, 3, fc=c, ec="black"))
    ax.text(104, -48.5 + i * 4.2, t, va="center", fontsize=9, color="white")
ax.plot([100, 106], [-32, -32], color=(0.6, 1.0, 0.6), lw=1.8, linestyle="--")
ax.text(107, -32, "지름길(안쪽에서 등잔을 켜 여는 문)", va="center", fontsize=9, color="white")
for i, h in enumerate((-10, -4, 0, 8, 14)):
    ax.add_patch(Rectangle((-8 + i * 7, -50), 6, 3, fc=height_color(h), ec="white"))
    ax.text(-5 + i * 7, -51.5, f"{h:+d} m", ha="center", va="top", fontsize=8, color="white")
ax.text(-8, -45.5, "높이", fontsize=9, color="white")

ax.set_xlim(-10, 146)
ax.set_ylim(-54, 52)
ax.set_aspect("equal")
ax.set_xlabel("+X (m) — 들어온 쪽에서 앞으로", color="white")
ax.tick_params(colors="white")
fig.patch.set_facecolor((0.10, 0.12, 0.20))
ax.set_title("옛 마법사 유적 — 별빛 신전 배치 안 (위에서 본 그림, 짓기 전 설계 · 12-09)", color="white", fontsize=14, pad=12)
os.makedirs(os.path.dirname(OUT), exist_ok=True)
fig.tight_layout()
fig.savefig(OUT, facecolor=fig.get_facecolor())
print(OUT)
