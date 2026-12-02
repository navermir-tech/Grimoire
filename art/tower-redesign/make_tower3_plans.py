"""마법탑 리디자인 1 단계 뼈대 — 층별 평면(구현 자료 Scripts/Tutorial/tower3_plan.py 에서 바로 그림).

python -X utf8 art/tower-redesign/make_tower3_plans.py
→ docs/public/art/tower-redesign/t3-plans.jpg(층 15 — 지하 1층 · 대홀 · 중이층 · 몸 14 ~ 64 m · 등실), 위 = 북, 오른쪽 = 동.

그리는 것: 바깥벽(창 = 파랑 눈금, 문 = 틈) · 방(색 = 쓰임, 이름) · 방 벽 문 구멍 · 칸막이 · 회랑 고리 · 우물 난간 · 계단참(노랑) ·
우물 안 계단(오름 화살표) · 원판 서는 곳(점선 원) · 대홀 기둥 고리 · 대홀 계단 · 마법진 · 지하 1층 계단 구멍. 북 표시 · 축척 5 m · 범례.
"""
import math
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "Scripts" / "Tutorial"))
import tower3_plan as P  # noqa: E402

OUT = ROOT / "docs/public/art/tower-redesign/t3-plans.jpg"
FONT = "C:/Windows/Fonts/malgun.ttf"
FONT_B = "C:/Windows/Fonts/malgunbd.ttf"
CELL, SCALE = 620, 14.0           # 칸 픽셀 · 1 m 픽셀
COL = dict(wall=(120, 112, 100), wallin=(170, 160, 145), floor=(246, 242, 232), life=(233, 201, 160), learn=(185, 205, 232), make=(198, 224, 180),
           store=(216, 210, 196), combat=(232, 169, 143), story=(205, 191, 227), master=(169, 199, 195), dorm=(246, 168, 200), shop=(242, 212, 155),
           spare=(236, 236, 236), hall=(243, 223, 166), well=(255, 255, 255), landing=(250, 214, 90), stair=(200, 190, 175), win=(60, 120, 200),
           rail=(90, 80, 70), text=(40, 44, 58), disc=(43, 179, 192), rune=(201, 162, 39))
KIND = {"Lounge": "life", "Dorm1": "dorm", "Dorm2": "dorm", "Wash": "life", "Locker": "store", "Alchemy": "make", "Greenhouse": "make", "Study": "learn",
        "Archive": "learn", "Spare": "spare", "Gallery": "story", "LibraryUpper": "learn", "MasterStudy": "master", "MasterBed": "master", "Relic": "story",
        "Workshop": "make", "Kitchen": "life", "Storage": "store", "CreatureRoom": "life", "TrialRoom": "combat", "CandleRoom": "learn", "Shop": "shop",
        "Repair": "make", "LibraryGallery": "learn"}
KIND_KO = dict(life="생활", dorm="기숙사", store="보관", make="만들기 · 기르기", learn="배움", spare="빈 방", story="이야기", master="스승", combat="수련(전투)", shop="상점", hall="대홀")


def font(sz, bold=False):
    return ImageFont.truetype(FONT_B if bold else FONT, sz)


class Plan:
    def __init__(self, title):
        self.im = Image.new("RGB", (CELL, CELL), (252, 251, 247))
        self.d = ImageDraw.Draw(self.im)
        self.cx, self.cy = CELL / 2, CELL / 2 + 18
        self.d.text((12, 8), title, fill=COL["text"], font=font(20, True))

    def xy(self, r, b):
        a = math.radians(b)
        return self.cx + r * math.sin(a) * SCALE, self.cy - r * math.cos(a) * SCALE

    def band(self, r0, r1, b0, b1, fill, outline=None, step=2.0):
        n = max(2, int(abs(b1 - b0) / step) + 1)
        outer = [self.xy(r1, b0 + (b1 - b0) * k / (n - 1)) for k in range(n)]
        inner = [self.xy(r0, b1 - (b1 - b0) * k / (n - 1)) for k in range(n)] if r0 > 0.01 else [(self.cx, self.cy)]
        self.d.polygon(outer + inner, fill=fill, outline=outline)

    def ring_wall(self, r0, r1, openings=(), fill=COL["wall"]):
        """openings = [(방위, 폭 m)] 틈"""
        cuts = sorted((b - math.degrees(w / 2 / r1), b + math.degrees(w / 2 / r1)) for b, w in openings)
        segs, start = [], 0.0
        for c0, c1 in cuts:
            c0, c1 = c0 % 360, c1 % 360
            if c1 < c0:          # 0° 를 넘는 틈
                start = c1
                continue
        # 간단히: 1° 마다 틈이 아닌 곳만 칠한다
        b = 0.0
        while b < 360:
            mid = b + 0.5
            if not any(abs(((mid - ob) + 180) % 360 - 180) < math.degrees(w / 2 / r1) for ob, w in openings):
                self.band(r0, r1, b, b + 1.0, fill, step=1.0)
            b += 1.0

    def windows(self, r, bearings, w=1.1):
        for b in bearings:
            hd = math.degrees(w / 2 / r)
            self.band(r - 0.15, r + 0.15, b - hd, b + hd, COL["win"], step=0.5)

    def radial(self, r0, r1, b, color=COL["wallin"], width=3):
        self.d.line([self.xy(r0, b), self.xy(r1, b)], fill=color, width=width)

    def label(self, r, b, text, sz=13, color=COL["text"]):
        x, y = self.xy(r, b)
        f = font(sz)
        w = self.d.textlength(text, font=f)
        self.d.text((x - w / 2, y - sz / 2 - 1), text, fill=color, font=f)

    def arrow_arc(self, r, b0, b1, color=(150, 60, 40)):
        n = 16
        pts = [self.xy(r, b0 + (b1 - b0) * k / n) for k in range(n + 1)]
        self.d.line(pts, fill=color, width=3)
        (x0, y0), (x1, y1) = pts[-2], pts[-1]
        a = math.atan2(y1 - y0, x1 - x0)
        for s in (-1, 1):
            self.d.line([(x1, y1), (x1 - 12 * math.cos(a + s * 0.5), y1 - 12 * math.sin(a + s * 0.5))], fill=color, width=3)

    def dashed_circle(self, r, color=COL["disc"]):
        for k in range(0, 360, 12):
            self.d.arc([self.cx - r * SCALE, self.cy - r * SCALE, self.cx + r * SCALE, self.cy + r * SCALE], k, k + 7, fill=color, width=2)

    def north_scale(self):
        x, y = CELL - 40, 46
        self.d.polygon([(x, y - 20), (x - 8, y + 4), (x + 8, y + 4)], fill=COL["text"])
        self.d.text((x - 5, y + 6), "N", fill=COL["text"], font=font(14, True))
        x0, y0 = 16, CELL - 22
        self.d.line([(x0, y0), (x0 + 5 * SCALE, y0)], fill=COL["text"], width=3)
        for k in range(6):
            self.d.line([(x0 + k * SCALE, y0 - 4), (x0 + k * SCALE, y0 + 2)], fill=COL["text"], width=1)
        self.d.text((x0 + 5 * SCALE + 6, y0 - 9), "5 m", fill=COL["text"], font=font(13))


def well_parts(p, z, rooms_present=True):
    """우물 · 계단참 · 이 층에서 오르는 계단 · 원판"""
    p.band(0, P.WELL_R, 0, 360, COL["well"])
    lb, lh = P.well_landing(z) if z < P.LANTERN_Z0 else P.lantern_landing()
    p.band(P.WELL_STAIR_R[0], P.WELL_STAIR_R[1], lb - lh, lb + lh, COL["landing"])
    for lo, hi, a0, a1 in P.well_flights():
        if abs(lo - z) < 1e-6:
            p.band(P.WELL_STAIR_R[0], P.WELL_STAIR_R[1], a0, a1, COL["stair"])
            p.arrow_arc(sum(P.WELL_STAIR_R) / 2, a0 + 4, a1 - 2)
            p.label(sum(P.WELL_STAIR_R) / 2 + 0.05, (a0 + a1) / 2, f"↑ {hi:.0f} m", 12, (150, 60, 40))
    gap = math.degrees(0.6 / P.WELL_STAIR_R[0])
    # 우물 난간(회랑 쪽 · 계단참 우물 쪽)
    b = 0.0
    while b < 360:
        mid = b + 1
        if abs(((mid - lb) + 180) % 360 - 180) > lh:
            p.band(P.WELL_R, P.WELL_R + 0.16, b, b + 2, COL["rail"], step=1)
        elif abs(((mid - lb) + 180) % 360 - 180) > gap:
            p.band(P.WELL_STAIR_R[0], P.WELL_STAIR_R[0] + 0.16, b, b + 2, COL["rail"], step=1)
        b += 2.0
    p.dashed_circle(P.DISC["radius"])
    p.label(0, 0, "원판", 12, COL["disc"])


def shaft_level(lid, z, ko, rooms):
    p = Plan(f"{z:.0f} m — {ko}")
    ro, ri = P.r_out(z + 1), P.r_in(z + 1)
    if lid == "S14":
        p.band(ro, P.BASE_R, 0, 360, (236, 230, 214))
        p.ring_wall(P.BASE_R - P.PARAPET_T, P.BASE_R)
        p.label((ro + P.BASE_R) / 2, 160, "기단 지붕 테라스", 13)
    for a0, a1, rid, rko, door in rooms:
        p.band(P.ROOM_R0, ri, a0, a1, COL[KIND.get(rid, "life")])
    p.band(P.WELL_R, P.ROOM_R0, 0, 360, COL["floor"])
    openings = [(b, P.WIN_W) for b in P.windows(lid)]
    doors_out = []
    if lid == "S14":
        doors_out += [(b, P.DOOR_W) for b in P.TERRACE_DOORS]
    if lid == P.STUDY_BALCONY["level"]:
        doors_out.append((P.STUDY_BALCONY["bearing"], P.DOOR_W))
        sb = P.STUDY_BALCONY
        hd = math.degrees(sb["width"] / 2 / ro)
        p.band(ro, ro + sb["depth"], sb["bearing"] - hd, sb["bearing"] + hd, (225, 218, 200), outline=COL["rail"])
        p.label(ro + sb["depth"] + 1.0, sb["bearing"], "서재 발코니", 12)
    if lid == "S59":
        doors_out.append((P.BARTIZAN["bearing"], 1.4))
        c = p.xy(P.SHAFT_R + P.BARTIZAN["r"] - 0.6, P.BARTIZAN["bearing"])
        rr = P.BARTIZAN["r"] * SCALE
        p.d.ellipse([c[0] - rr, c[1] - rr, c[0] + rr, c[1] + rr], fill=(225, 218, 200), outline=COL["wall"], width=4)
        p.label(P.SHAFT_R + P.BARTIZAN["r"] - 0.6, P.BARTIZAN["bearing"], "망루", 12)
    p.ring_wall(ri, ro, doors_out)
    p.windows(ro - P.SHAFT_WALL / 2, P.windows(lid))
    single = len(rooms) == 1
    if lid != "S14":
        dws = [(b, 2.0) for b in (45.0, 135.0, 225.0, 315.0)] if single else [(d, P.DOOR_W) for *_, d in rooms]
        p.ring_wall(P.ROOM_R0, P.ROOM_R0 + 0.3, dws, fill=COL["wallin"])
        if not single:
            for a0, *_ in rooms:
                p.radial(P.ROOM_R0 + 0.3, ri, a0)
    for a0, a1, rid, rko, door in rooms:
        mid = (a0 + a1) / 2 if not single else 90.0
        p.label((P.ROOM_R0 + ri) / 2, mid, rko, 13)
    if lid == "S19":
        for k, b in enumerate(P.BED_BEARINGS):
            p.d.rectangle([*[v - 6 for v in p.xy(P.bed_r(), b)], *[v + 6 for v in p.xy(P.bed_r(), b)]], fill=(120, 60, 90))
            p.label(P.bed_r() - 1.1, b, f"{k + 1}", 11)
    if lid == "S14":
        hf = P.hall_flights()[2]
        p.band(P.HALL_STAIR_R[0], P.HALL_STAIR_R[1], hf[2] , hf[2] + 34, COL["stair"])
        p.label(10.25, hf[2] + 17, "대홀 계단 끝 ↑", 11, (150, 60, 40))
    well_parts(p, z)
    p.north_scale()
    return p.im


def hall_level():
    p = Plan("0 m — 1층 대홀(천장 14 m · 우물 Ø9)")
    p.band(0, P.HALL_R, 0, 360, COL["hall"])
    d = P.DOOR
    ops = [(d["bearing"], d["width"])] + [(b, P.GRAND_WIN["width"]) for b in P.GRAND_WINDOWS] + [(b, P.SIDE_WIN["width"]) for b in P.SIDE_WINDOWS]
    p.ring_wall(P.HALL_R, P.BASE_R, [(d["bearing"], d["width"])])
    p.windows(P.BASE_R - 0.75, P.GRAND_WINDOWS, P.GRAND_WIN["width"])
    p.windows(P.BASE_R - 0.75, P.SIDE_WINDOWS, P.SIDE_WIN["width"])
    pc = P.PILLARS
    for k in range(pc["count"]):
        b = pc["first"] + 360 / pc["count"] * k
        p.band(P.PILLAR_R0, P.PILLAR_R1, b - 2.4, b + 2.4, COL["wall"], step=1)
    (_, b1b, b1t, *_), (_, f1b, f1t, *_), (_, m1b, m1t, *_) = P.hall_flights()
    p.band(P.HALL_STAIR_R[0], P.HALL_STAIR_R[1], b1t, b1b, (120, 110, 100))
    p.label(8.4, (b1t + b1b) / 2, "↓ 지하 1층", 12, (150, 60, 40))
    p.band(P.HALL_STAIR_R[0], P.HALL_STAIR_R[1], f1t, f1b, COL["stair"])
    p.arrow_arc(10.25, f1b - 2, f1t + 2)
    p.label(8.4, (f1t + f1b) / 2, "↑ 7 m", 12, (150, 60, 40))
    for r in (P.MAGIC_CIRCLE_R, P.MAGIC_CIRCLE_R - 0.5):
        p.d.ellipse([p.cx - r * SCALE, p.cy - r * SCALE, p.cx + r * SCALE, p.cy + r * SCALE], outline=COL["rune"], width=3)
    p.dashed_circle(P.WELL_R, (150, 150, 150))
    p.label(0, 0, "마법진 · 원판", 12, COL["rune"])
    p.label(P.HALL_R + 2.6, 0, "정문(북) · 계단 12 단 ↑", 12)
    for b, t in ((175, "큰 창 175°"), (215, "215°"), (255, "255°")):
        p.label(P.BASE_R + 1.3, b, t, 11, COL["win"])
    p.label(15.0, 140, "화단 · 작물", 11)
    p.label(15.0, 345, "게시판", 11)
    p.north_scale()
    return p.im


def mezz_level():
    p = Plan("7 m — 중이층(회랑 길 · 방 · 창가 발코니)")
    p.band(P.PILLAR_R1, P.HALL_R, 0, 360, COL["floor"])
    for r in P.MEZZ_ROOMS:
        p.band(P.MEZZ_ROOM_R[0], P.HALL_R, r["a0"], r["a1"], COL[KIND[r["id"]]])
        p.label(15.7, (r["a0"] + r["a1"]) / 2, r["ko"], 12)
        p.radial(P.MEZZ_ROOM_R[0], P.HALL_R, r["a0"])
        p.radial(P.MEZZ_ROOM_R[0], P.HALL_R, r["a1"])
    b = 0.0
    while b < 360:
        mid = b + 0.5
        inside = any(r["a0"] < mid < r["a1"] for r in P.MEZZ_ROOMS)
        door = any(abs(((mid - r["door"]) + 180) % 360 - 180) < math.degrees(P.DOOR_W / 2 / 13.7) for r in P.MEZZ_ROOMS)
        if inside and not door:
            p.band(P.MEZZ_ROOM_R[0], P.MEZZ_ROOM_R[0] + 0.3, b, b + 1, COL["wallin"], step=1)
        b += 1.0
    p.band(16.7, 17.5, P.WINDOW_BAY[0], P.WINDOW_BAY[1], (252, 251, 247))
    p.band(16.6, 16.75, P.WINDOW_BAY[0], P.WINDOW_BAY[1], COL["rail"])
    p.label(15.0, 215, "창가 발코니", 13)
    p.ring_wall(P.HALL_R, P.BASE_R)
    p.windows(P.BASE_R - 0.75, P.GRAND_WINDOWS, P.GRAND_WIN["width"])
    p.band(P.PILLAR_R1, P.PILLAR_R1 + 0.15, 0, 360, COL["rail"])
    p.band(P.PILLAR_R1 - 0.05, P.PILLAR_R1 + 0.2, *P.MEZZ_BRIDGE, (252, 251, 247))
    (_, b1b, b1t, *_), (_, f1b, f1t, *_), (_, m1b, m1t, *_) = P.hall_flights()
    p.band(P.HALL_STAIR_R[0], P.HALL_STAIR_R[1], *P.MEZZ_LANDING, COL["landing"])
    p.band(P.HALL_STAIR_R[1], P.PILLAR_R1, *P.MEZZ_BRIDGE, COL["landing"])
    p.band(P.HALL_STAIR_R[0], P.HALL_STAIR_R[1], m1t, m1b, COL["stair"])
    p.arrow_arc(10.25, m1b - 2, m1t + 2)
    p.label(8.4, (m1b + m1t) / 2, "↑ 14 m", 12, (150, 60, 40))
    p.label(8.6, 36, "7 m 계단참 → 다리", 11)
    p.dashed_circle(P.WELL_R, (150, 150, 150))
    p.label(0, 0, "대홀 위 빈 곳", 12)
    p.north_scale()
    return p.im


def b1_level():
    p = Plan("-6 m — 지하 1층(주방 · 저장 · 사육 · 수련)")
    p.band(0, P.HALL_R, 0, 360, COL["floor"])
    for r in P.B1_ROOMS:
        p.band(P.B1_ROOM_R[0] + 0.4, P.HALL_R, r["a0"], r["a1"], COL[KIND[r["id"]]])
        p.label(14.6, (r["a0"] + r["a1"]) / 2, r["ko"], 13)
        p.radial(P.B1_ROOM_R[0], P.HALL_R, r["a0"])
    p.ring_wall(P.B1_ROOM_R[0], P.B1_ROOM_R[0] + 0.4, [(r["door"], P.DOOR_W + 0.4) for r in P.B1_ROOMS], fill=COL["wallin"])
    p.ring_wall(P.HALL_R, P.BASE_R)
    (_, b1b, b1t, *_), *_ = P.hall_flights()
    p.band(P.HALL_STAIR_R[0], P.HALL_STAIR_R[1], b1t, b1b, COL["stair"])
    p.arrow_arc(10.25, b1b - 2, b1t + 2)
    p.label(8.2, (b1t + b1b) / 2, "↑ 대홀 0 m", 12, (150, 60, 40))
    p.band(P.RUNE_ENGINE_R - 0.4, P.RUNE_ENGINE_R, 0, 360, COL["wallin"])
    p.label(0, 0, "룬 기관", 13, COL["rune"])
    p.label(6.5, 300, "계단 홀", 12)
    p.north_scale()
    return p.im


def lantern_level():
    p = Plan("70 m — 꼭대기 유리 등실 · 바깥 회랑(Ø26)")
    p.band(P.WELL_R, P.GALLERY_R, 0, 360, COL["floor"])
    p.band(P.LANTERN_R, P.GALLERY_R, 0, 360, (236, 230, 214))
    p.ring_wall(P.LANTERN_R - 0.2, P.LANTERN_R, [(90.0, P.DOOR_W), (270.0, P.DOOR_W)], fill=(120, 170, 200))
    p.ring_wall(P.GALLERY_R - P.PARAPET_T, P.GALLERY_R)
    p.label(6.2, 0, "등실(관측)", 13)
    p.label(10.5, 160, "바깥 회랑", 13)
    well_parts(p, P.LANTERN_Z0)
    p.north_scale()
    return p.im


def legend():
    im = Image.new("RGB", (CELL, CELL), (252, 251, 247))
    d = ImageDraw.Draw(im)
    d.text((16, 12), "범례 · 마법탑 리디자인 1 단계 뼈대", fill=COL["text"], font=font(20, True))
    items = [(COL[k], KIND_KO[k]) for k in ("hall", "life", "dorm", "learn", "make", "store", "shop", "story", "master", "combat", "spare")]
    items += [(COL["landing"], "계단참(원판 빛 다리 자리)"), (COL["stair"], "계단(화살표 = 오름)"), (COL["rail"], "난간"), (COL["win"], "창"), (COL["disc"], "원판(점선) · 지름 5.2 m"), (COL["wall"], "바깥벽 · 기둥"), (COL["wallin"], "방 벽 · 칸막이(틈 = 문)")]
    for k, (c, t) in enumerate(items):
        y = 52 + k * 26
        d.rectangle([20, y, 52, y + 18], fill=c, outline=(120, 120, 120))
        d.text((64, y - 1), t, fill=COL["text"], font=font(16))
    d.text((16, CELL - 70), "위 = 북(정문) · 오른쪽 = 동 · 높이 = 대홀 바닥 기준(평지 + 3 m)", fill=COL["text"], font=font(14))
    d.text((16, CELL - 46), "자료: Scripts/Tutorial/tower3_plan.py — make_tower3_plans.py", fill=COL["text"], font=font(14))
    return im


def main():
    tiles = [b1_level(), hall_level(), mezz_level()] + [shaft_level(lid, z, ko, rooms) for lid, z, ko, rooms in P.LEVELS] + [lantern_level(), legend()]
    cols = 4
    rows = (len(tiles) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * CELL, rows * CELL), (255, 255, 255))
    for i, t in enumerate(tiles):
        sheet.paste(t, ((i % cols) * CELL, (i // cols) * CELL))
        ImageDraw.Draw(sheet).rectangle([(i % cols) * CELL, (i // cols) * CELL, (i % cols + 1) * CELL - 1, (i // cols + 1) * CELL - 1], outline=(200, 200, 200))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(OUT, quality=88)
    print(f"{OUT} — 층 {len(tiles) - 1}")


if __name__ == "__main__":
    main()
