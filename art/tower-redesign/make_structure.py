"""마법탑 리디자인 A — 구조도(단면 · 층별 평면) 두 안. 순수 파이썬 SVG.

python -X utf8 art/tower-redesign/make_structure.py
→ docs/public/art/tower-redesign/struct-section.svg · struct-plans-1.svg · struct-plans-2.svg, 표준 출력에 층별 면적 표(문서용)

단위 m. 각도 = 나침반 방위(0° = 북 = 정문 · 큰길, 90° = 동, 180° = 남 = 바다, 270° = 서). Scripts/Tutorial/tower2_plan.py 의 각도와 같다 —
L_OpenBeta 는 월드 +X = 북 · +Y = 동이고 탑 Yaw 0 이라, tower2_plan 주석의 「+X = 동쪽」은 실제로는 북이다(2026-12-01 확인, art/tower-redesign/make_views.py).
평면은 위가 북, 오른쪽이 동이다.
외형 치수는 건축 조사 A 안(docs/art/tower-architecture.md (d))과 리디자인 1판 A 원화를 맞춘 것.
"""
import math
from pathlib import Path

OUT = Path(__file__).resolve().parents[2] / "docs/public/art/tower-redesign"
FONT = "Malgun Gothic, 'Apple SD Gothic Neo', sans-serif"

# ─── 외형(두 안 공통) ───
TALUS_R0, TALUS_R1, TALUS_H = 21.0, 19.0, 3.0   # 밑동 비탈 지름 42 → 38
BASE_R, BASE_WALL, BASE_TOP = 19.0, 1.5, 14.0    # 기단 지름 38, 지붕 테라스 14 m
PARAPET = 1.2
SHAFT_R_FOOT, SHAFT_R, SHAFT_WALL = 12.5, 11.0, 1.0   # 몸 지름 25 → 22(등대 곡선, 14 → 24 m)
FLARE_TOP = 24.0
CORBEL_Z, GALLERY_Z, GALLERY_R = 66.0, 68.0, 13.0      # 까치발 띠 66 ~ 68, 회랑 68 ~ 70(지름 26)
LANTERN_Z0, LANTERN_Z1, LANTERN_R = 70.0, 77.0, 8.0     # 유리 등실
ROOF_Z = 84.0
ARMIL_Z, ARMIL_R = 88.0, 4.0                           # 혼천의 84 ~ 92
RINGS = [(30.0, 17.0, 8), (44.0, 15.5, -6), (56.0, 14.5, 5)]   # 떠 있는 고리(높이, 반지름, 기울기°)
BARTIZAN = dict(angle=150.0, z0=58.0, z1=72.0, cone=78.0, r=2.6)
WINDOWS = [(185.0, "남 — 곶 끝 · 바다"), (215.0, "남서 — 해안 · 바다"), (245.0, "서남서 — 해안 · 서쪽 들")]
WIN_W, WIN_Z0, WIN_Z1 = 4.2, 1.0, 12.0
GATE = 0.0
SHAFT_FLOORS = [14.0 + 5.0 * k for k in range(11)]   # 14, 19, … 64
MEZ_R0 = 13.7   # 중이층 방 안쪽 벽 — 기둥 고리(12.5) ~ 13.7 은 대홀을 내려다보는 회랑 길

# ─── 두 안 ───
# 방: (r0, r1, a0, a1, 이름, 종류)  종류 → 색
OPT1 = dict(
    key="1", title="안 1 — 끝까지 뚫린 우물(큰 대홀 · 1층 방은 지하 · 중이층)",
    well_r=4.5, stair=(3.2, 4.5), gallery=(4.5, 6.0), room_r0=6.0,   # 계단은 우물 안쪽 가장자리, 회랑 고리는 우물 둘레(3.5판)
    levels=[
        ("B1", -6.0, "지하 1층", [
            (4.0, 17.5, -40, 50, "주방 · 식당", "life"), (4.0, 17.5, 50, 120, "저장고", "store"),
            (4.0, 17.5, 120, 200, "사육실", "life"), (4.0, 17.5, 200, 320, "수련실 · 시험의 방", "combat"),
            (0.0, 4.0, 0, 360, "마법진 밑 룬 기관(꾸밈)", "magic"),
        ]),
        ("F1", 0.0, "1층 대홀(0 ~ 14 m, 높이 14)", [
            (0.0, 17.5, 0, 360, "대홀", "hall"),
        ]),
        ("M1", 7.0, "대홀 중이층(7 m) — 침실 없음", [
            (MEZ_R0, 17.5, 260, 340, "서고 회랑", "learn"), (MEZ_R0, 17.5, 20, 62, "촛불 공부방", "learn"),
            (MEZ_R0, 17.5, 62, 113, "상점 자리(물약 · 씨앗, Q239)", "shop"),
            (MEZ_R0, 17.5, 113, 164, "고치기 자리(수리 작업대)", "make"),
        ]),
        ("S0", 14.0, "몸 14 m — 테라스층", [(6.0, 10.0, 0, 360, "전망 휴게실 · 테라스 문 넷", "life")]),
        ("S1", 19.0, "몸 19 m", [(6.0, 10.0, 0, 180, "공부방", "learn"), (6.0, 10.0, 180, 360, "기록실", "learn")]),
        ("S2", 24.0, "몸 24 m", [(6.0, 10.0, 0, 360, "연금실", "make")]),
        ("S3", 29.0, "몸 29 m", [(6.0, 10.0, 0, 360, "온실", "make")]),
        ("S4", 34.0, "몸 34 m — 내 방 층", [(6.0, 10.0, a, a + 90, n, "mine") for a, n in
                                         ((-45, "내 방(첫 스폰)"), (45, "견습생 방 2"), (135, "견습생 방 3"), (225, "견습생 방 4"))]),
        ("S5", 39.0, "몸 39 m", [(6.0, 10.0, a, a + 90, f"견습생 방 {k}", "mine") for k, a in zip(range(5, 9), (-45, 45, 135, 225))]),
        ("S6", 44.0, "몸 44 m", [(6.0, 10.0, 0, 200, "벽난로 거실", "life"), (6.0, 10.0, 200, 360, "옛 스승들의 방", "story")]),
        ("S7", 49.0, "몸 49 m", [(6.0, 10.0, 0, 360, "서고 위층", "learn")]),
        ("S8", 54.0, "몸 54 m", [(6.0, 10.0, 0, 360, "스승의 서재", "master")]),
        ("S9", 59.0, "몸 59 m — 망루 입구", [(6.0, 10.0, 0, 200, "스승의 방", "master"), (6.0, 10.0, 200, 360, "봉인실", "story")]),
        ("S10", 64.0, "몸 64 m", [(6.0, 10.0, 0, 360, "공방", "make")]),
        ("TOP", 68.0, "회랑 68 · 등실 70 ~ 77", [(0.0, 8.0, 0, 360, "관측실(등실) · 혼천의 밑", "master")]),
    ],
    plans=["B1", "F1+M1", "S0", "S4", "TOP"],
)

OPT2 = dict(
    key="2", title="안 2 — 기단까지만 뚫린 우물(1·2층 방은 기단 고리 · 몸은 빛 관 둘레 계단)",
    well_r=None, tube_r=1.5, stair=(1.5, 3.2), room_r0=3.2, hall_r=11.5,
    levels=[
        ("F1", 0.0, "1층(0 ~ 9 m)", [
            (0.0, 11.5, 0, 360, "대홀", "hall"), (12.5, 17.5, 170, 260, "대홀 창가(큰 아치 창 셋)", "hall"),
            (12.5, 17.5, -15, 15, "현관", "life"), (12.5, 17.5, 15, 70, "주방 · 식당", "life"),
            (12.5, 17.5, 70, 110, "촛불 공부방", "learn"), (12.5, 17.5, 110, 170, "견습생 침실", "life"),
            (12.5, 17.5, 260, 300, "서고", "learn"), (12.5, 17.5, 300, 345, "수련실 · 시험의 방", "combat"),
        ]),
        ("F2", 9.0, "2층(9 ~ 14 m) — 복도 12.5 ~ 14, 대홀은 14 m 까지 뚫림", [
            (14.0, 17.5, -15, 50, "저장고", "store"), (14.0, 17.5, 50, 120, "공부방", "learn"),
            (14.0, 17.5, 120, 170, "서고 위층", "learn"), (14.0, 17.5, 260, 345, "사육실", "life"),
        ]),
        ("S0", 14.0, "몸 14 m — 테라스층(가운데 유리 천장)", [(3.2, 10.0, 0, 360, "전망 휴게실 · 테라스 문 넷", "life")]),
        ("S1", 19.0, "몸 19 m", [(3.2, 10.0, 0, 360, "공방", "make")]),
        ("S2", 24.0, "몸 24 m", [(3.2, 10.0, 0, 360, "연금실", "make")]),
        ("S3", 29.0, "몸 29 m", [(3.2, 10.0, 0, 360, "온실", "make")]),
        ("S4", 34.0, "몸 34 m — 내 방 층", [(3.2, 10.0, a, a + 90, n, "mine") for a, n in
                                         ((-45, "내 방(첫 스폰)"), (45, "견습생 방 2"), (135, "견습생 방 3"), (225, "견습생 방 4"))]),
        ("S5", 39.0, "몸 39 m", [(3.2, 10.0, a, a + 90, f"견습생 방 {k}", "mine") for k, a in zip(range(5, 9), (-45, 45, 135, 225))]),
        ("S6", 44.0, "몸 44 m", [(3.2, 10.0, 0, 200, "벽난로 거실", "life"), (3.2, 10.0, 200, 360, "기록실", "learn")]),
        ("S7", 49.0, "몸 49 m", [(3.2, 10.0, 0, 360, "옛 스승들의 방", "story")]),
        ("S8", 54.0, "몸 54 m", [(3.2, 10.0, 0, 360, "스승의 서재", "master")]),
        ("S9", 59.0, "몸 59 m — 망루 입구", [(3.2, 10.0, 0, 200, "스승의 방", "master"), (3.2, 10.0, 200, 360, "봉인실", "story")]),
        ("S10", 64.0, "몸 64 m", [(3.2, 10.0, 0, 360, "빈 방(나중 스승 연구실, Q235)", "spare")]),
        ("TOP", 68.0, "회랑 68 · 등실 70 ~ 77", [(0.0, 8.0, 0, 360, "관측실(등실) · 혼천의 밑", "master")]),
    ],
    plans=["F1", "F2", "S0", "S4", "TOP"],
)

DORM_BEDS = 4          # 기숙사 하나의 침대 — 둘 × 4 = 8 = 최대 동시 접속(Q11)
DORM_Z = 19.0          # 기숙사 층 — 대홀 층(지하 · 1층 · 중이층)에는 잠자리를 두지 않는다(사용자 12-01)
DORMS = [(20.0, 160.0, "기숙사 1", 1), (200.0, 340.0, "기숙사 2", 5)]   # (각, 이름, 첫 침대 번호)


def _opt1b():
    import copy
    o = copy.deepcopy(OPT1)
    o["key"] = "1b"
    o["title"] = "안 1-나 — 기숙사(몸 19 m 기숙사 둘 × 침대 4)"
    lv = []
    for lid, z, name, rooms in o["levels"]:
        if lid == "S0":
            rooms = [(6.0, 10.0, 0, 360, "견습생 거실 · 전망 휴게실(벽난로 · 공용 보관함)", "life")]
        elif lid == "S1":
            rooms = [(6.0, 10.0, a0, a1, f"{n}(침대 {DORM_BEDS})", "dorm") for a0, a1, n, _ in DORMS]
            rooms += [(6.0, 10.0, 160, 200, "씻는 곳", "life"), (6.0, 10.0, -20, 20, "공용 보관함", "store")]
            name = "몸 19 m — 기숙사 층"
        elif lid == "S4":
            rooms, name = [(6.0, 10.0, 0, 180, "공부방", "learn"), (6.0, 10.0, 180, 360, "기록실", "learn")], "몸 34 m"
        elif lid == "S5":
            rooms, name = [(6.0, 10.0, 0, 360, "빈 층(나중 스승 연구실, Q235)", "spare")], "몸 39 m"
        elif lid == "S6":
            rooms = [(6.0, 10.0, 0, 360, "옛 스승들의 방", "story")]
        lv.append((lid, z, name, rooms))
    o["levels"] = lv
    o["plans"] = ["F1+M1", "S0", "DORM", "S4", "S5"]
    return o


COLORS = dict(hall="#f3dfa6", life="#e9c9a0", learn="#b9cde8", make="#c6e0b4", mine="#f2b8b0",
              store="#d8d2c4", combat="#e8a98f", story="#cdbfe3", master="#a9c7c3", magic="#9fe3df", spare="#eeeeee", dorm="#f6a8c8", shop="#f2d49b")
KIND_KO = dict(hall="대홀", life="생활", learn="배움", make="만들기 · 기르기", mine="견습생 방", store="보관",
               combat="수련(전투)", story="이야기 · 꾸밈", master="스승 · 관측", magic="마법 장치", spare="빈 방", dorm="기숙사", shop="상점 · 응접")
INK, STONE, GOLD, MANA, GLASS = "#2b2f3a", "#d9cdb4", "#c9a227", "#2bb3c0", "#bfe6ee"


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


class Svg:
    def __init__(self, w, h):
        self.w, self.h, self.items = w, h, []

    def add(self, s):
        self.items.append(s)

    def text(self, x, y, s, size=13, anchor="start", fill=INK, weight="normal", italic=False):
        st = ' font-style="italic"' if italic else ""
        self.add(f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" text-anchor="{anchor}" fill="{fill}" '
                 f'font-weight="{weight}"{st}>{esc(s)}</text>')

    def line(self, x1, y1, x2, y2, stroke=INK, w=1.0, dash=None):
        d = f' stroke-dasharray="{dash}"' if dash else ""
        self.add(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{stroke}" stroke-width="{w}"{d}/>')

    def rect(self, x, y, w, h, fill, stroke="none", sw=1.0, op=1.0, dash=None):
        d = f' stroke-dasharray="{dash}"' if dash else ""
        self.add(f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" fill="{fill}" stroke="{stroke}" '
                 f'stroke-width="{sw}" opacity="{op}"{d}/>')

    def poly(self, pts, fill, stroke="none", sw=1.0, op=1.0):
        p = " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
        self.add(f'<polygon points="{p}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}" opacity="{op}"/>')

    def path(self, d, fill="none", stroke=INK, sw=1.0, op=1.0, dash=None):
        dd = f' stroke-dasharray="{dash}"' if dash else ""
        self.add(f'<path d="{d}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}" opacity="{op}"{dd}/>')

    def circle(self, cx, cy, r, fill="none", stroke=INK, sw=1.0, dash=None, op=1.0):
        d = f' stroke-dasharray="{dash}"' if dash else ""
        self.add(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r:.1f}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}" opacity="{op}"{d}/>')

    def save(self, path):
        body = "\n".join(self.items)
        path.write_text(
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.w} {self.h}" width="{self.w}" height="{self.h}" '
            f'font-family="{FONT}">\n<rect width="100%" height="100%" fill="#fbf8f1"/>\n{body}\n</svg>\n', encoding="utf-8")
        print("wrote", path.name)


# ─────────────── 단면(남 ← → 북) ───────────────
def shaft_r(z):
    if z <= BASE_TOP:
        return SHAFT_R_FOOT
    if z >= FLARE_TOP:
        return SHAFT_R
    t = (z - BASE_TOP) / (FLARE_TOP - BASE_TOP)
    return SHAFT_R + (SHAFT_R_FOOT - SHAFT_R) * (1 - t) ** 2   # 등대 곡선(밑이 오목하게 벌어짐)


def section(svg, ox, opt, s=7.6, zmin=-9.0, zmax=100.0, top=70):
    """ox = 탑 축의 x(px). 왼쪽 = 남(바다 · 큰 아치 창 쪽), 오른쪽 = 북(정문 · 큰길)."""
    Y = lambda z: top + (zmax - z) * s
    X = lambda r: ox + r * s          # r < 0 = 남쪽
    # 땅(남쪽 = 바다 쪽으로 조금 낮아짐)
    svg.poly([(X(-40), Y(-1.5)), (X(-TALUS_R0), Y(0)), (X(TALUS_R0), Y(0)), (X(40), Y(0.3)), (X(40), Y(zmin)), (X(-40), Y(zmin))],
             "#d6cfb8")
    svg.line(X(-40), Y(-1.5), X(-TALUS_R0), Y(0), "#8a7f63", 1.2)
    svg.line(X(TALUS_R0), Y(0), X(40), Y(0.3), "#8a7f63", 1.2)
    # 바깥 덩어리(돌 색) — 오른쪽 · 왼쪽 벽을 다각형으로
    zs = [BASE_TOP + i * 0.5 for i in range(int((CORBEL_Z - BASE_TOP) / 0.5) + 1)]
    for side in (-1, 1):
        # 밑동 비탈 + 기단 벽
        svg.poly([(X(side * TALUS_R0), Y(0)), (X(side * TALUS_R1), Y(TALUS_H)), (X(side * BASE_R), Y(BASE_TOP + PARAPET)),
                  (X(side * (BASE_R - 0.5)), Y(BASE_TOP + PARAPET)), (X(side * (BASE_R - 0.5)), Y(BASE_TOP)),
                  (X(side * (BASE_R - BASE_WALL)), Y(BASE_TOP)), (X(side * (BASE_R - BASE_WALL)), Y(0))], STONE, INK, 1.2)
        # 몸 벽(등대 곡선)
        outer = [(X(side * shaft_r(z)), Y(z)) for z in zs]
        inner = [(X(side * (shaft_r(z) - SHAFT_WALL - (0.8 if z < FLARE_TOP else 0) * (1 - min(1, (z - BASE_TOP) / 10)))), Y(z)) for z in reversed(zs)]
        svg.poly(outer + inner, STONE, INK, 1.2)
        # 까치발 띠 · 회랑 · 난간
        svg.poly([(X(side * SHAFT_R), Y(CORBEL_Z)), (X(side * GALLERY_R), Y(GALLERY_Z)), (X(side * GALLERY_R), Y(GALLERY_Z + 0.4)),
                  (X(side * (SHAFT_R - SHAFT_WALL)), Y(GALLERY_Z + 0.4)), (X(side * (SHAFT_R - SHAFT_WALL)), Y(CORBEL_Z))], STONE, INK, 1.2)
        for k in range(4):
            z0 = CORBEL_Z + k * 0.5
            svg.line(X(side * SHAFT_R), Y(z0), X(side * (SHAFT_R + (GALLERY_R - SHAFT_R) * (k + 1) / 4)), Y(z0), INK, 0.6)
        svg.rect(min(X(side * GALLERY_R), X(side * (GALLERY_R - 0.4))), Y(GALLERY_Z + 1.6), 0.4 * s, 1.2 * s, GOLD, INK, 0.6)
        # 등실 유리 · 기둥
        svg.rect(min(X(side * LANTERN_R), X(side * (LANTERN_R - 0.4))), Y(LANTERN_Z1), 0.4 * s, (LANTERN_Z1 - LANTERN_Z0) * s, GOLD, INK, 0.8)
    svg.rect(X(-LANTERN_R + 0.4), Y(LANTERN_Z1), (2 * LANTERN_R - 0.8) * s, (LANTERN_Z1 - LANTERN_Z0) * s, GLASS, "none", op=0.7)
    # 지붕 · 혼천의
    svg.poly([(X(-LANTERN_R - 1.2), Y(LANTERN_Z1)), (X(LANTERN_R + 1.2), Y(LANTERN_Z1)), (X(0), Y(ROOF_Z))], "#3d4a78", INK, 1.2)
    svg.circle(X(0), Y(ARMIL_Z), ARMIL_R * s, "none", GOLD, 2.2)
    svg.path(f"M {X(-ARMIL_R):.1f} {Y(ARMIL_Z):.1f} A {ARMIL_R * s:.1f} {ARMIL_R * s * 0.35:.1f} 0 0 0 {X(ARMIL_R):.1f} {Y(ARMIL_Z):.1f}", stroke=GOLD, sw=1.6)
    svg.path(f"M {X(-ARMIL_R * 0.9):.1f} {Y(ARMIL_Z + 1.6):.1f} A {ARMIL_R * s:.1f} {ARMIL_R * s * 0.5:.1f} 20 0 1 {X(ARMIL_R * 0.9):.1f} {Y(ARMIL_Z - 1.6):.1f}", stroke=GOLD, sw=1.4)
    # 망루(남남동 150° → 단면 왼쪽 = 남에 투영)
    bx = -SHAFT_R - BARTIZAN["r"] + 0.6
    svg.poly([(X(-SHAFT_R), Y(BARTIZAN["z0"] - 3)), (X(bx - BARTIZAN["r"]), Y(BARTIZAN["z0"])), (X(bx - BARTIZAN["r"]), Y(BARTIZAN["z1"])),
              (X(-SHAFT_R), Y(BARTIZAN["z1"]))], STONE, INK, 1.0)
    svg.poly([(X(bx - BARTIZAN["r"] - 0.5), Y(BARTIZAN["z1"])), (X(-SHAFT_R + 0.3), Y(BARTIZAN["z1"])), (X(bx - 0.4), Y(BARTIZAN["cone"]))], "#3d4a78", INK, 1.0)
    for k in range(3):
        svg.line(X(-SHAFT_R), Y(BARTIZAN["z0"] - 3 + k), X(-SHAFT_R - (k + 1) * 1.1), Y(BARTIZAN["z0"] - 3 + k), INK, 0.6)
    # 큰 아치 창(남쪽 벽) · 정문(북쪽 벽)
    wx0, wx1 = X(-BASE_R - 0.1), X(-BASE_R + BASE_WALL + 0.1)
    svg.rect(wx0, Y(WIN_Z1 - 1.2), wx1 - wx0, (WIN_Z1 - 1.2 - WIN_Z0) * s, GLASS, MANA, 1.0)
    svg.text(X(-BASE_R) - 6, Y(7.5), "큰 아치 창", 11, "end", MANA, "bold")
    svg.text(X(-BASE_R) - 6, Y(5.6), "1 ~ 12 m", 10, "end", MANA)
    gx0, gx1 = X(BASE_R - BASE_WALL - 0.1), X(BASE_R + 0.1)
    svg.rect(gx0, Y(6.0), gx1 - gx0, 6.0 * s, "#fbf8f1", INK, 0.8)
    svg.text(X(BASE_R) + 6, Y(3.2), "정문(북)", 11, "start", INK, "bold")
    # 몸 세로 유리창 줄(빛기둥 빛이 비침)
    for side in (-1, 1):
        for z in SHAFT_FLOORS[1:-1]:
            yy = Y(z + 3.8)
            xx = X(side * (SHAFT_R - 0.5))
            svg.rect(xx - 0.25 * s, yy, 0.5 * s, 2.6 * s, GLASS, MANA, 0.6)

    # 안: 바닥 · 우물 · 계단
    def slab(z, r0, r1, glass=False):
        for side in (-1, 1):
            a, b = sorted((X(side * r0), X(side * r1)))
            svg.rect(a, Y(z), b - a, 0.5 * s, "#9a8f78" if not glass else GLASS, INK if not glass else MANA, 0.5)

    def stairs(z0, z1, r0, r1, side):
        a, b = sorted((X(side * r0), X(side * r1)))
        n = 6
        for k in range(n):
            zz = z0 + (z1 - z0) * k / n
            svg.line(a, Y(zz), b, Y(zz + (z1 - z0) / n * 0.6), "#6d5f45", 0.8)

    if opt["key"].startswith("1"):
        # 지하
        svg.rect(X(-BASE_R + BASE_WALL), Y(0), (2 * (BASE_R - BASE_WALL)) * s, 6 * s, "#e9e1cf", INK, 1.0)
        slab(0, 0, BASE_R - BASE_WALL)
        svg.text(X(0), Y(-3.4), "지하 1층 −6 ~ 0 m: 주방 · 식당 · 저장고 · 사육실 · 수련실", 11, "middle")
        # 기둥 · 아치 고리(Ø23): 몸 벽을 받친다 — 단면은 아치 구멍을 지나므로 아치 머리만 잘리고 기둥은 뒤에(점선)
        for side in (-1, 1):
            a, b = sorted((X(side * 11.5), X(side * 12.5)))
            svg.rect(a, Y(BASE_TOP), b - a, 4.5 * s, STONE, INK, 1.0)
            svg.rect(a, Y(9.5), b - a, 9.5 * s, "none", INK, 0.7, dash="3 2")
        svg.text(X(0), Y(12.6), "기둥 · 아치 고리 Ø23 — 몸 벽을 받친다", 9.5, "middle", "#6d5f45")
        # 중이층(북 · 동 · 서 — 남 ~ 남서는 큰 창) · 둘레 복도 지붕
        slab(7.0, 12.5, BASE_R - BASE_WALL)
        slab(BASE_TOP, 12.5, BASE_R - BASE_WALL)
        slab(BASE_TOP, opt["well_r"], 11.5)
        for z in SHAFT_FLOORS[1:]:
            rin = shaft_r(z + 0.1) - SHAFT_WALL - (0.8 if z < FLARE_TOP else 0)
            slab(z, opt["well_r"], rin)
        stairs(0, BASE_TOP, 9.5, 11.0, -1)
        for z0, z1 in zip(SHAFT_FLOORS[:-1], SHAFT_FLOORS):
            stairs(z0, z1, *opt["stair"], 1 if (int(z0) // 5) % 2 else -1)
        slab(GALLERY_Z + 2, opt["well_r"], LANTERN_R - 0.4, glass=False)
        svg.rect(X(-opt["well_r"]), Y(LANTERN_Z0 + 0.5), 2 * opt["well_r"] * s, 0.5 * s, GLASS, MANA, 0.8)
        svg.text(X(0), Y(10.5), "대홀 0 ~ 14 m", 12, "middle", INK, "bold")
        # 떠오르는 원판(Q347) — 우물 안, 빛기둥을 가운데 두고 고리 꼴 룬 돌 원판(층마다 선다)
        for side in (-1, 1):
            a_, b_ = sorted((X(side * 0.8), X(side * 2.8)))
            svg.rect(a_, Y(26.6), b_ - a_, 0.6 * s, "#8f8170", GOLD, 1.2)
        svg.text(X(-3.2), Y(27.4), "떠오르는 원판", 9.5, "end", "#8a6d12", "bold")
        svg.text(X(-3.2), Y(25.9), "(Q347)", 9, "end", "#8a6d12")
        svg.text(X(0.8), Y(38.6), "우물 Ø9 m", 11, "start", MANA, "bold")
        svg.text(X(0.8), Y(37.0), "14 → 70 m", 10, "start", MANA)
        pillar_z0 = 0.0
    else:
        # 대홀 둘레 벽(Ø23) = 몸 벽이 땅까지 내려온 것. 남서쪽은 큰 아치 셋으로 터서 창가와 잇는다
        a, b = sorted((X(11.5), X(12.5)))
        svg.rect(a, Y(BASE_TOP), b - a, BASE_TOP * s, STONE, INK, 1.0)
        a, b = sorted((X(-11.5), X(-12.5)))
        svg.rect(a, Y(BASE_TOP), b - a, 2.0 * s, STONE, INK, 1.0)
        svg.text(X(0), Y(12.6), "대홀 벽 Ø23 = 몸 벽이 땅까지", 9.5, "middle", "#6d5f45")
        slab(9.0, 12.5, BASE_R - BASE_WALL)       # 2층(북쪽) — 남쪽은 큰 창
        stairs(0, BASE_TOP, 9.5, 11.0, -1)
        slab(BASE_TOP, opt["tube_r"], BASE_R - BASE_WALL)
        svg.rect(X(-opt["tube_r"] - 2.5), Y(BASE_TOP), (2 * opt["tube_r"] + 5) * s, 0.5 * s, GLASS, MANA, 0.8)
        for z in SHAFT_FLOORS[1:]:
            rin = shaft_r(z + 0.1) - SHAFT_WALL - (0.8 if z < FLARE_TOP else 0)
            slab(z, opt["tube_r"], rin)
        for z0, z1 in zip(SHAFT_FLOORS[:-1], SHAFT_FLOORS):
            stairs(z0, z1, *opt["stair"], 1 if (int(z0) // 5) % 2 else -1)
        slab(GALLERY_Z + 2, opt["tube_r"], LANTERN_R - 0.4)
        svg.rect(X(-opt["tube_r"]), Y(LANTERN_Z0 + 0.5), 2 * opt["tube_r"] * s, (LANTERN_Z0 + 0.5 - BASE_TOP) * s, GLASS, MANA, 0.6, op=0.55)
        svg.text(X(0), Y(5.0), "대홀 Ø23 · 0 ~ 14 m", 11, "middle", INK, "bold")
        svg.text(X(3.6), Y(38.6), "빛 관 Ø3 m", 10, "start", MANA, "bold")
        svg.text(X(3.6), Y(37.0), "+ 둘레 나선 계단", 10, "start", MANA)
        pillar_z0 = 0.0
    # 빛기둥 · 마법진
    svg.rect(X(-0.35), Y(100), 0.7 * s, (100 - pillar_z0) * s, MANA, op=0.85)
    svg.rect(X(-5), Y(0.25), 10 * s, 0.25 * s, "#e7a33a")
    # 떠 있는 고리
    for z, r, tilt in RINGS:
        svg.add(f'<ellipse cx="{X(0):.1f}" cy="{Y(z):.1f}" rx="{r * s:.1f}" ry="{1.6 * s:.1f}" fill="none" stroke="{GOLD}" '
                f'stroke-width="2.4" transform="rotate({tilt} {X(0):.1f} {Y(z):.1f})"/>')
    # 높이 눈금
    for z, lab in ((GALLERY_Z, "68 m 회랑 · 등실 70 ~ 77"), (ROOF_Z, "84 m 지붕"), (92, "≈ 92 m 혼천의 꼭대기")):
        svg.line(X(21.5), Y(z), X(23.5), Y(z), INK, 0.8)
        svg.text(X(24), Y(z) + 4, lab, 10)
    # 층 표(오른쪽)
    lx = X(31)
    for lid, z, name, _ in opt["levels"]:
        if lid == "TOP":
            continue
        if z == 7.0 and lid == "M1":
            name = "중이층 7 m"
        svg.line(X(BASE_R if z < BASE_TOP else shaft_r(z) + 0.3), Y(z + 0.2), lx - 4, Y(z + 0.2), "#b9ad93", 0.5, "2 3")
        names = list(dict.fromkeys(r[4] for r in _ if r[5] != "hall" or r[0] > 0))
        rooms = " · ".join(names[:4]) + (" …" if len(names) > 4 else "")
        if lid == "F1":
            rooms = "대홀" + (" · " + rooms if rooms else "")
        svg.text(lx, Y(z + 0.2) + 4, f"{z:g} m  {rooms}", 10)
    # 지름 치수
    def dim(z, r, lab):
        svg.line(X(-r), Y(z), X(r), Y(z), "#7a6f58", 0.7, "3 2")
        if z > 0:
            svg.text(X(r) + 4, Y(z) + 4, lab, 10, "start", "#7a6f58")
        else:
            svg.text(X(0), Y(z) - 3, lab, 10, "middle", "#7a6f58")
    dim(-8.4, BASE_R, "기단 Ø38 (밑동 비탈 Ø42)")
    dim(GALLERY_Z + 3.6, GALLERY_R, "회랑 Ø26")
    svg.text(X(0), top - 30, opt["title"], 15, "middle", INK, "bold")
    svg.text(X(-27), Y(-7.6), "남(바다) ←", 11, "middle")
    svg.text(X(27), Y(-7.6), "→ 북(정문 · 큰길)", 11, "middle")
    svg.text(X(-SHAFT_R) - 4, Y(36), "몸 Ø22", 10, "end", "#7a6f58")
    svg.text(X(-SHAFT_R_FOOT) - 4, Y(16), "밑 Ø25", 10, "end", "#7a6f58")
    svg.text(X(-17.5), Y(31.8), "떠 있는 룬 고리", 10, "end", GOLD, "bold")
    svg.text(X(-17.2), Y(66), "망루 58 ~ 78", 10, "end", INK)


def draw_section_dorm():
    svg = Svg(1720, 1000)
    o1 = dict(OPT1, title="안 1-가 — 개인 방 여덟(몸 34 · 39 m)")
    section(svg, 250, o1)
    section(svg, 1090, OPT1B)
    svg.text(24, 990, "Q346 — 같은 안 1(끝까지 뚫린 우물 · 지하 1층 · 중이층)에서 견습생 방만 다르다. 왼쪽 개인 방 여덟(몸 34 · 39 m), 오른쪽 몸 19 m 기숙사 둘 × 침대 4. 대홀 층(지하 · 1층 · 중이층)에는 두 쪽 모두 침실이 없다. 우물 안 떠오르는 원판(Q347)은 두 쪽 같다.", 12)
    svg.save(OUT / "struct-section-dorm.svg")


def draw_section():
    svg = Svg(1720, 1000)
    section(svg, 250, OPT1)
    section(svg, 1090, OPT2)
    svg.text(24, 990, "단면 — 남(큰 아치 창 · 바다) ↔ 북(정문 · 큰길). 단위 m. 외형은 두 안 같다(1판 A 원화 · 건축 조사 A 안 치수). 금빛 타원 = 떠 있는 룬 고리, 청록 = 빛기둥 · 유리.", 12)
    svg.save(OUT / "struct-section.svg")


# ─────────────── 평면 ───────────────
def P(cx, cy, s, r, a):
    """나침반 방위 a(0 = 북 = 위, 90 = 동 = 오른쪽, 시계 방향)."""
    t = math.radians(a)
    return cx + r * s * math.sin(t), cy - r * s * math.cos(t)


def sector(svg, cx, cy, s, r0, r1, a0, a1, fill, stroke=INK, sw=0.8):
    if a1 - a0 >= 359.9:
        svg.circle(cx, cy, r1 * s, fill, stroke, sw)
        if r0 > 0:
            svg.circle(cx, cy, r0 * s, "#fbf8f1", stroke, sw)
        return
    large = 1 if a1 - a0 > 180 else 0
    x0, y0 = P(cx, cy, s, r1, a0)
    x1, y1 = P(cx, cy, s, r1, a1)
    if r0 > 0:
        x2, y2 = P(cx, cy, s, r0, a1)
        x3, y3 = P(cx, cy, s, r0, a0)
        d = (f"M {x0:.1f} {y0:.1f} A {r1 * s:.1f} {r1 * s:.1f} 0 {large} 1 {x1:.1f} {y1:.1f} L {x2:.1f} {y2:.1f} "
             f"A {r0 * s:.1f} {r0 * s:.1f} 0 {large} 0 {x3:.1f} {y3:.1f} Z")
    else:
        d = f"M {cx:.1f} {cy:.1f} L {x0:.1f} {y0:.1f} A {r1 * s:.1f} {r1 * s:.1f} 0 {large} 1 {x1:.1f} {y1:.1f} Z"
    svg.path(d, fill, stroke, sw)


LANDING_DEG = 31.0     # 몸 계단참(우물 안 계단이 층에 닿는 평평한 자리) — 걷는 선 r 3.85 에서 2 m
FLIGHT_DEG = 149.0     # 한 층(5 m)을 오르는 계단 — 경사 0.5, 걷는 선 10 m


def landing_angle(z):
    """몸 층 z 의 계단참 시작 방위 — 14 m = 북(0°)에서 시작해 층마다 반 바퀴(180°)씩 돈다: 14 · 24 · … 북, 19 · 29 · … 남."""
    k = int(round((z - 14.0) / 5.0))
    return 0.0 if k % 2 == 0 else 180.0


def well_ring(svg, cx, cy, s, z, detail=False):
    """안 1 몸 한 층의 가운데: 빛기둥 · 떠오르는 원판 · 우물 안 나선 계단 · 계단참 · 회랑 고리."""
    g0, g1 = 4.5, 6.0
    st0, st1 = 3.2, 4.5
    sector(svg, cx, cy, s, g0, g1, 0, 360, "#f7f1e3", INK, 0.8)                # 회랑 고리
    svg.circle(cx, cy, st1 * s, "#dff4f6", MANA, 1.0, "4 2")                    # 우물 Ø9
    sector(svg, cx, cy, s, st0, st1, 0, 360, "#efe7d6", "#8a7a5a", 0.6)       # 나선 계단(우물 안쪽 가장자리)
    for a in range(0, 360, 8 if detail else 12):
        x0, y0 = P(cx, cy, s, st0, a)
        x1, y1 = P(cx, cy, s, st1, a)
        svg.line(x0, y0, x1, y1, "#8a7a5a", 0.5)
    svg.circle(cx, cy, st0 * s, "#e8f8f9", MANA, 0.8)
    la = landing_angle(z)
    sector(svg, cx, cy, s, st0, st1, la, la + LANDING_DEG, "#f6d48a", "#b8860b", 1.2)   # 계단참
    svg.circle(cx, cy, 2.6 * s, "none", GOLD, 2.2)                              # 떠오르는 원판(고리 꼴)
    svg.circle(cx, cy, 0.8 * s, "none", GOLD, 1.2)
    svg.circle(cx, cy, 0.5 * s, MANA, MANA, 1)                                  # 빛기둥
    x0, y0 = P(cx, cy, s, 2.6, la + LANDING_DEG / 2)                            # 원판 → 계단참 빛 다리
    x1, y1 = P(cx, cy, s, st0, la + LANDING_DEG / 2)
    svg.line(x0, y0, x1, y1, GOLD, 4 if detail else 2.5)
    return la


def area(r0, r1, a0, a1):
    return math.pi * (r1 ** 2 - r0 ** 2) * (a1 - a0) / 360.0


def plan(svg, cx, cy, s, opt, lids, caption):
    lv = {l[0]: l for l in opt["levels"]}
    rooms = []
    for lid in lids.split("+"):
        rooms += lv[lid][3]
    top = lids == "TOP"
    base = lids in ("B1", "F1", "F2", "F1+M1")
    r_wall_out = BASE_R if base else (GALLERY_R if top else SHAFT_R)
    r_wall_in = BASE_R - BASE_WALL if base else (LANTERN_R if top else SHAFT_R - SHAFT_WALL)
    r_frame = r_wall_out
    if lids == "S0":
        r_frame = BASE_R
        svg.circle(cx, cy, BASE_R * s, STONE, INK, 1.2)
        svg.circle(cx, cy, (BASE_R - 0.5) * s, "#e3ecd2", INK, 0.6)
        svg.text(cx, cy - (BASE_R - 2.6) * s, "기단 지붕 테라스(난간 Ø38)", 9.5, "middle", "#4f6b3a", "bold")
        r_wall_out, r_wall_in = SHAFT_R_FOOT, SHAFT_R_FOOT - SHAFT_WALL - 0.8
        svg.circle(cx, cy, r_wall_out * s, STONE, INK, 1.4)
        for a in (20, 110, 200, 290):
            x, y = P(cx, cy, s, SHAFT_R_FOOT - 0.9, a)
            svg.rect(x - 0.9 * s, y - 0.9 * s, 1.8 * s, 1.8 * s, "#fbf8f1", INK, 0.6)
        x, y = P(cx, cy, s, SHAFT_R_FOOT + 1.2, 20)
        svg.text(x, y, "문 넷", 9, "start")
    elif top:
        svg.circle(cx, cy, GALLERY_R * s, "#ece4d2", INK, 1.0)
        svg.circle(cx, cy, SHAFT_R * s, "none", INK, 0.6, "3 3")
        svg.text(cx, cy - (GALLERY_R - 1.2) * s, "회랑(바깥 고리 발코니)", 10, "middle")
    else:
        svg.circle(cx, cy, r_wall_out * s, STONE, INK, 1.4)
    if base and lids != "B1":
        # 밑동 비탈
        svg.circle(cx, cy, TALUS_R0 * s, "none", "#8a7f63", 0.8, "4 3")
    svg.circle(cx, cy, r_wall_in * s, "#fbf8f1", INK, 1.0)
    for r0, r1, a0, a1, name, kind in rooms:
        sector(svg, cx, cy, s, r0, r1, a0, a1, COLORS[kind], INK, 0.8)
    # 우물 · 계단 · 빛 관
    if not top:
        if opt["key"].startswith("1") and lids not in ("B1",):
            if lids == "F1+M1":
                pass
            else:
                la = well_ring(svg, cx, cy, s, lv[lids.split("+")[0]][1])
                xl, yl = P(cx, cy, s, 3.85, la + LANDING_DEG / 2)
                svg.text(xl, yl + 3, "참", 8.5, "middle", "#8a5a00", "bold")
        if opt["key"] == "2" and lids not in ("F1", "F2"):
            sector(svg, cx, cy, s, opt["stair"][0], opt["stair"][1], 0, 360, "#efe7d6")
            for a in range(0, 360, 15):
                x0, y0 = P(cx, cy, s, opt["stair"][0], a)
                x1, y1 = P(cx, cy, s, opt["stair"][1], a)
                svg.line(x0, y0, x1, y1, "#8a7a5a", 0.5)
            svg.circle(cx, cy, opt["tube_r"] * s, "#bfeef2", MANA, 1.4)
            svg.text(cx, cy + 3, "빛 관", 8.5, "middle", "#1d7f89", "bold")
    if lids in ("F1", "F1+M1"):
        # 대홀 계단 · 마법진
        sector(svg, cx, cy, s, 0, 5.0, 0, 360, "#f6d48a", "#c98a1c", 1.2)
        for k, col in enumerate(("#3A7BD5", "#E0582B", "#7CC9A6", "#A0773F", "#F2D06B", "#6B4FA0")):
            sector(svg, cx, cy, s, 2.2, 4.6, 90 + k * 60 + 4, 90 + k * 60 + 56, col, "none", 0)
        svg.circle(cx, cy, 0.7 * s, MANA, MANA, 1)
        if opt["key"].startswith("1"):
            # 대홀에서 오르는 나선 계단(벽을 따라 중이층 → 몸 우물)
            for a in range(0, 360, 30):
                if 170 < a % 360 < 260:
                    continue
                x, y = P(cx, cy, s, 12.0, a + 15)
                svg.rect(x - 0.6 * s, y - 0.6 * s, 1.2 * s, 1.2 * s, STONE, INK, 0.8)
            svg.circle(cx, cy, 12.0 * s, "none", INK, 0.5, "2 3")
            svg.circle(cx, cy, opt["well_r"] * s, "none", MANA, 1.2, "4 2")
            svg.text(cx, cy + 7.0 * s, "천장 구멍 → 우물 Ø9", 9, "middle", "#1d7f89", "bold")
        else:
            sector(svg, cx, cy, s, 11.5, 12.5, 260, 530, STONE, INK, 0.8)
            for a in (185, 215, 245):
                sector(svg, cx, cy, s, 11.5, 12.5, a - 9, a + 9, "none", INK, 0.4)
            sector(svg, cx, cy, s, 11.5, 12.5, 170, 176, STONE, INK, 0.8)
            sector(svg, cx, cy, s, 11.5, 12.5, 194, 206, STONE, INK, 0.8)
            sector(svg, cx, cy, s, 11.5, 12.5, 224, 236, STONE, INK, 0.8)
            sector(svg, cx, cy, s, 11.5, 12.5, 254, 260, STONE, INK, 0.8)
        if opt["key"].startswith("1"):
            # 3.5판 제안: 0 → 7 m 는 120 → 42°(동), 7 m 계단참에서 중이층, 7 → 14 m 는 30 → 312°(정문 위 약 10 m 를 지나 북서)
            sector(svg, cx, cy, s, 9.5, 11.0, 41.7, 120, "#efe7d6", "#8a7a5a", 0.8)
            sector(svg, cx, cy, s, 9.5, 11.0, 30.5, 41.7, "#f6d48a", "#b8860b", 1.0)
            sector(svg, cx, cy, s, 9.5, 11.0, -47.8, 30.5, "#f3ede0", "#8a7a5a", 0.8)
            svg.text(*P(cx, cy, s, 6.4, 100), "계단 0→7", 8.5, "middle")
            svg.text(*P(cx, cy, s, 7.6, -12), "7→14", 8.5, "middle")
        else:
            sector(svg, cx, cy, s, 9.5, 11.0, 120, 175, "#efe7d6", "#8a7a5a", 0.8)
            svg.text(*P(cx, cy, s, 10.25, 147), "계단", 9, "middle")
    if lids == "F2":
        svg.circle(cx, cy, opt["hall_r"] * s, "#e8f6f7", MANA, 1.0, "4 2")
        sector(svg, cx, cy, s, 11.5, 12.5, 0, 360, STONE, INK, 0.8)
        sector(svg, cx, cy, s, 12.5, 14.0, 0, 360, "#efe7d6", INK, 0.5)
        svg.text(cx, cy + 4, "대홀 위 빈 우물", 10, "middle", MANA, "bold")
    if lids == "B1":
        svg.text(cx, cy + 5.5 * s, "(대홀 바닥 밑)", 9, "middle")
    if top:
        svg.circle(cx, cy, 1.2 * s, MANA, MANA, 1, op=0.8)
        svg.text(cx, cy + 2.6 * s, "빛기둥 → 혼천의", 9, "middle", "#1d7f89", "bold")
    # 이름
    seen = set()
    for r0, r1, a0, a1, name, kind in rooms:
        if kind == "hall" and lids in ("F1", "F1+M1") and r0 == 0:
            continue
        key = (name, r0)
        am = (a0 + a1) / 2
        rm = (r0 + r1) / 2 if r0 > 0 else (r1 * 0.55 if a1 - a0 < 359 else r1 * 0.62)
        if a1 - a0 >= 359.9:
            am = 90
        x, y = P(cx, cy, s, rm, am)
        lines = name.replace("(", "\n(").split("\n") if len(name) > 7 else [name]
        for k, ln in enumerate(lines):
            svg.text(x, y + 4 + (k - (len(lines) - 1) / 2) * 11, ln, 9.5, "middle")
        seen.add(key)
    # 창 · 정문
    if base and lids != "B1" and lids != "F2":
        for a, lab in WINDOWS:
            half = math.degrees(WIN_W / 2 / BASE_R)
            for r in (BASE_R - BASE_WALL, BASE_R):
                pass
            x0, y0 = P(cx, cy, s, BASE_R + 0.3, a - half)
            x1, y1 = P(cx, cy, s, BASE_R + 0.3, a + half)
            svg.line(x0, y0, x1, y1, MANA, 4)
            xl, yl = P(cx, cy, s, BASE_R + 3.5, a)
            svg.text(xl, yl + 4, lab, 9.5, "end" if math.sin(math.radians(a)) < 0 else "start", MANA, "bold")
        xg, yg = P(cx, cy, s, BASE_R + 0.3, GATE)
        svg.rect(xg - 3, yg - 1.6 * s, 6, 3.2 * s, INK)
        svg.text(xg + 8, yg + 4, "정문", 10, "start", INK, "bold")
    if lids == "S0" or (base and lids != "B1"):
        pass
    # 나침반 · 축척
    nx, ny = cx + (r_frame + 2) * s, cy - (r_frame) * s + 6
    svg.line(nx, ny + 18, nx, ny, INK, 1.2)
    svg.poly([(nx - 4, ny + 6), (nx + 4, ny + 6), (nx, ny - 2)], INK)
    svg.text(nx, ny - 6, "N", 10, "middle", INK, "bold")
    bx, by = cx - r_frame * s, cy + (r_frame + 2.4) * s
    svg.rect(bx, by, 5 * s, 3, INK)
    svg.text(bx + 5 * s + 4, by + 4, "5 m", 9)
    svg.text(cx, cy - (r_frame + 2.6) * s - (12 if base else 4), caption, 12, "middle", INK, "bold")


def dorm_floor(svg, cx, cy, s):
    """몸 19 m 기숙사 층 전체를 크게 — 우물(원판 · 계단 · 계단참) · 회랑 고리 · 기숙사 둘(침대 칸) · 씻는 곳 · 공용 보관함."""
    r_well, r_st, r_in, r_out = 4.5, 6.0, 6.0, 10.0
    r_cur = 7.7
    svg.circle(cx, cy, SHAFT_R * s, STONE, INK, 1.4)
    svg.circle(cx, cy, r_out * s, "#fbf8f1", INK, 1.0)
    for a0, a1, name, first in DORMS:
        sector(svg, cx, cy, s, r_in, r_out, a0, a1, "#fbe3ee", INK, 1.0)
    sector(svg, cx, cy, s, r_in, r_out, 160, 200, COLORS["life"], INK, 1.0)
    sector(svg, cx, cy, s, r_in, r_out, -20, 20, COLORS["store"], INK, 1.0)
    la = well_ring(svg, cx, cy, s, DORM_Z, detail=True)
    svg.text(cx, cy - 1.1 * s, "원판", 10, "middle", "#8a6d12", "bold")
    svg.text(cx, cy + 1.6 * s, "빛기둥", 9, "middle", "#1d7f89")
    xl, yl = P(cx, cy, s, 3.85, la + LANDING_DEG / 2)
    svg.text(xl + 4, yl + 16, "계단참", 9.5, "middle", "#8a5a00", "bold")
    for a0, a1, name, first in DORMS:
        step = (a1 - a0) / DORM_BEDS
        for k in range(DORM_BEDS):
            b0, b1 = a0 + k * step, a0 + (k + 1) * step
            am = (b0 + b1) / 2
            if k:
                x0, y0 = P(cx, cy, s, r_cur, b0)
                x1, y1 = P(cx, cy, s, r_out, b0)
                svg.line(x0, y0, x1, y1, "#7a6f58", 2.2)          # 낮은 나무 칸막이
            rr = r_out - 1.0
            bw = math.degrees(0.95 / rr)
            pts = [P(cx, cy, s, r, a) for r, a in ((r_out - 0.1, am - bw / 2), (r_out - 0.1, am + bw / 2), (r_out - 2.1, am + bw / 2), (r_out - 2.1, am - bw / 2))]
            svg.poly(pts, "#ffffff", INK, 0.9)
            pil = [P(cx, cy, s, r, a) for r, a in ((r_out - 0.15, am - bw / 2.6), (r_out - 0.15, am + bw / 2.6), (r_out - 0.6, am + bw / 2.6), (r_out - 0.6, am - bw / 2.6))]
            svg.poly(pil, "#e9e1cf", INK, 0.5)
            cw = math.degrees(0.55 / rr)
            off = bw / 2 + cw / 2 + math.degrees(0.35 / rr)
            box = [P(cx, cy, s, r, a) for r, a in ((r_out - 1.4, am + off - cw / 2), (r_out - 1.4, am + off + cw / 2), (r_out - 2.1, am + off + cw / 2), (r_out - 2.1, am + off - cw / 2))]
            svg.poly(box, "#c9a46a", INK, 0.8)
            sh = [P(cx, cy, s, r, a) for r, a in ((r_out - 0.05, am - off - cw / 2), (r_out - 0.05, am - off + cw / 2), (r_out - 0.45, am - off + cw / 2), (r_out - 0.45, am - off - cw / 2))]
            svg.poly(sh, "#a07a4a", INK, 0.6)
            x0, y0 = P(cx, cy, s, SHAFT_R - 0.5, am - bw)
            x1, y1 = P(cx, cy, s, SHAFT_R - 0.5, am + bw)
            svg.line(x0, y0, x1, y1, MANA, 4)
            c0, c1 = P(cx, cy, s, r_cur, b0 + 1.5), P(cx, cy, s, r_cur, b1 - 1.5)
            svg.path(f"M {c0[0]:.1f} {c0[1]:.1f} A {r_cur * s:.1f} {r_cur * s:.1f} 0 0 1 {c1[0]:.1f} {c1[1]:.1f}", stroke="#8d4f9e", sw=2.0, dash="5 3")
            xs_, ys_ = P(cx, cy, s, r_out - 1.1, am)
            svg.text(xs_, ys_ + 4, f"{first + k}", 11, "middle", "#b0306e", "bold")
        # 문(회랑 고리 쪽)
        x0, y0 = P(cx, cy, s, r_in, (a0 + a1) / 2 - 4)
        x1, y1 = P(cx, cy, s, r_in, (a0 + a1) / 2 + 4)
        svg.line(x0, y0, x1, y1, "#fbf8f1", 5)
        xn, yn = P(cx, cy, s, 6.85, (a0 + a1) / 2)
        svg.text(xn, yn + 4, f"{name} · 문", 10, "middle", INK, "bold")
    for a, t in ((180, "씻는 곳"), (0, "공용 보관함")):
        x, y = P(cx, cy, s, 8.0, a)
        svg.text(x, y + 4, t, 10, "middle", INK)
    svg.text(cx, cy - (SHAFT_R + 1.6) * s, f"몸 19 m 기숙사 층 확대 — 기숙사 둘 × 침대 {DORM_BEDS}(각 약 {area(r_in, r_out, 20, 160):.0f} m²)", 12, "middle", INK, "bold")
    ly = cy + (SHAFT_R + 1.0) * s
    items = [("#ffffff", "침대 2.0 × 0.95"), ("#c9a46a", "개인 상자"), ("#a07a4a", "창가 선반"), ("#7a6f58", "낮은 칸막이"), ("#8d4f9e", "커튼(점선)"), (MANA, "창")]
    for k, (c, t) in enumerate(items):
        x = cx - 250 + k * 84
        svg.rect(x, ly, 12, 11, c, INK, 0.6)
        svg.text(x + 15, ly + 10, t, 9)
    svg.text(cx, ly + 26, "번호 = 첫 스폰 · 부활 침대(태그 TowerDorm1 ~ 8)", 10, "middle", "#b0306e")


def draw_plans(opt):
    lv = {l[0]: l for l in opt["levels"]}
    wide = opt["key"] == "2"
    svg = Svg(1700 if wide else (1790 if opt["key"] == "1b" else 1640), 560)
    svg.text(24, 30, opt["title"] + " — 층별 평면(위가 북, 바다는 남 · 남서)", 15, "start", INK, "bold")
    xs = [265, 620, 930, 1235, 1530] if wide else ([275, 610, 980, 1350, 1610] if opt["key"] == "1b" else [150, 530, 880, 1190, 1480])
    for x, lids in zip(xs, opt["plans"]):
        if lids == "DORM":
            dorm_floor(svg, x, 275, 17)
            continue
        first = lids.split("+")[0]
        base = first in ("B1", "F1", "F2", "S0")
        s = 6.2 if base else (10.5 if lids != "TOP" else 9.0)
        cap = " + ".join(lv[l][2] for l in lids.split("+"))
        plan(svg, x, 285, s, opt, lids, cap)
    # 범례
    lx, ly = 24, 520
    used = []
    for l in opt["levels"]:
        for r in l[3]:
            if r[5] not in used:
                used.append(r[5])
    for k, kind in enumerate(used):
        x = lx + k * 128
        svg.rect(x, ly, 14, 14, COLORS[kind], INK, 0.6)
        svg.text(x + 20, ly + 12, KIND_KO[kind], 11)
    svg.text(lx, ly + 32, "청록 점선 = 위로 뚫린 우물 · 빛 관, 빗금 고리 = 나선 계단(안 1 은 우물 안쪽 가장자리), 노란 칸(참) = 계단참, 금빛 고리 = 떠오르는 원판, 청록 굵은 선 = 큰 아치 창. 몸 평면은 확대.", 11)
    svg.save(OUT / f"struct-plans-{opt['key']}.svg")


def table(opt):
    print(f"\n### {opt['title']}\n\n| 높이 | 층 | 방(면적 m²) |\n|---|---|---|")
    for lid, z, name, rooms in opt["levels"]:
        if lid == "F1" and opt["key"].startswith("1"):
            txt = f"대홀 {area(0, 17.5, 0, 360):.0f}(Ø35, 높이 14)"
        else:
            txt = " · ".join(f"{n} {area(r0, r1, a0, a1):.0f}" for r0, r1, a0, a1, n, k in rooms)
        print(f"| {z:g} m | {name} | {txt} |")


OPT1B = _opt1b()

if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    draw_section()
    draw_section_dorm()
    draw_plans(OPT1)
    draw_plans(OPT2)
    draw_plans(OPT1B)
    table(OPT1)
    table(OPT2)
    table(OPT1B)
