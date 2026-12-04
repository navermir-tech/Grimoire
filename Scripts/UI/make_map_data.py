# 지도 자료를 만든다(docs/systems/map-minimap.md) — 시스템 파이썬 + Pillow, 언리얼 없음.
#   python Scripts/UI/make_map_data.py           → Content/Grimoire/Data/Map/OpenBeta.json + Tower_<층>.png
#   python Scripts/UI/make_map_data.py --check   → 지도 자료(JSON)가 지금 레이아웃 · 탑 평면과 같은지만 본다(다르면 종료 코드 1)
#
# 정본은 둘이다 — 여기서 고치지 않는다:
#   · Scripts/Terrain/openbeta_layout.json — 땅 크기 · 원점 · 큰 지물(Landmarks) · 흥미지점(Pois)
#   · Scripts/Tutorial/tower3_plan.py — 마법탑 층 · 방 · 계단 · 창 · 우물(탑이 바뀌면 이 스크립트를 다시 돌리면 층 지도가 따라온다)
# 바탕 종이 지도 그림(OpenBeta_Terrain.jpg)은 지형 생성기가 필요해 따로 굽는다 — Scripts/UI/bake_world_map.py(헤드리스 에디터).
#
# 좌표: 지도(m) U = 동 · V = 북. 월드(cm) X = 북 · Y = 동(구역 표와 같다). 탑 평면의 (x, y) 는 월드 (X, Y) 그대로다
# (tower3_apply.py 의 W() — 탑은 원점, 돌리지 않음). 그래서 층 그림은 위 = 평면 +x(북), 오른쪽 = 평면 +y(동).
import argparse
import json
import math
import os
import random
import re
import sys

from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "Scripts", "Tutorial"))
import tower3_plan as P  # noqa: E402

LAYOUT = os.path.join(ROOT, "Scripts", "Terrain", "openbeta_layout.json")
OUT = os.path.join(ROOT, "Content", "Grimoire", "Data", "Map")
MAP_JSON = "OpenBeta.json"
TERRAIN_IMAGE = "OpenBeta_Terrain.jpg"

# 층 그림: 탑 가운데에서 ±HALF m(기단 반지름 25 m + 정문 앞 계단 머리), 한 변 SIZE px
HALF = 27.5
SIZE = 640
SS = 2  # 겹 그리기(계단 없게)

PAPER = (233, 220, 189)
PAPER_DARK = (214, 198, 164)
INK = (78, 58, 40)
INK_SOFT = (128, 100, 72)
WALL = (104, 82, 60)
VOID = (92, 78, 64)
WINDOW = (120, 160, 175)
STAIR = (196, 168, 120)
GOLD = (176, 132, 52)
GREEN = (98, 120, 70)


def floors():
    """[(id, 바닥 m, 천장 m, 이름)] — 낮은 층부터, 탑 기준(0 = 대홀 바닥). 이름은 탑 평면 · 안내 글이 쓰는 그대로(괄호 설명 · 「 · 」 뒤는 뗀다)"""
    body = [(lid, z, name) for lid, z, name, _ in P.LEVELS] + [("TOP", P.TOP_LEVEL[1], P.TOP_LEVEL[2])]
    rows = [("B1", P.B1_Z, "지하 1층"), ("F1", 0.0, "대홀"), ("M1", P.MEZZ_Z, "회랑")] + body
    tops = [z for _, z, _ in rows[1:]] + [P.LANTERN_Z1]
    return [(fid, z, top, re.sub(r"\(.*?\)", "", name).split(" · ")[0].strip()) for (fid, z, name), top in zip(rows, tops)]


def floor_title(z, name):
    return f"{name} · {z:.0f} m" if z > 0 else name


def floor_radius(fid, z):
    """이 층에서 실내로 치는 반지름(m) — 발코니 · 테라스 포함"""
    if fid == "B1":
        return P.B1_ROOM_R[1] + 1.0
    if fid in ("F1", "M1", "S14"):                # 대홀 · 회랑 · 거실(기단 지붕 테라스)
        return P.BASE_R
    if fid == "TOP":
        return P.GALLERY_R + 0.3                  # 바깥 회랑
    return P.r_out(z + 1) + (P.STUDY_BALCONY["depth"] if fid == P.STUDY_BALCONY["level"] else 0.0) + 0.3


def to_px(x_north, y_east):
    """평면(월드) m → 그림 px(겹 그리기 크기)"""
    s = SIZE * SS / (2 * HALF)
    return (SIZE * SS / 2 + y_east * s, SIZE * SS / 2 - x_north * s)


def polar(r, a_deg):
    a = math.radians(a_deg)
    return to_px(r * math.cos(a), r * math.sin(a))


def disc(d, r, fill=None, outline=None, width=1):
    c = to_px(0, 0)
    k = SIZE * SS / (2 * HALF)
    d.ellipse([c[0] - r * k, c[1] - r * k, c[0] + r * k, c[1] + r * k], fill=fill, outline=outline, width=width)


def sector(d, r0, r1, a0, a1, fill, outline=INK_SOFT, width=2):
    n = max(8, int(abs(a1 - a0) / 3))
    pts = [polar(r1, a0 + (a1 - a0) * i / n) for i in range(n + 1)] + [polar(r0, a1 - (a1 - a0) * i / n) for i in range(n + 1)]
    d.polygon(pts, fill=fill)
    if outline:
        d.line(pts + [pts[0]], fill=outline, width=width * SS)


def arc_line(d, r, a0, a1, fill, width):
    n = max(4, int(abs(a1 - a0) / 2))
    d.line([polar(r, a0 + (a1 - a0) * i / n) for i in range(n + 1)], fill=fill, width=width * SS)


def paper_texture(img, seed):
    """종이 결: 낮은 얼룩 + 고운 알갱이를 곱한다(알파는 그대로)"""
    from PIL import ImageChops
    rng = random.Random(seed)
    w, h = img.size
    blot = Image.new("L", (w // 16, h // 16))
    blot.putdata([rng.randint(236, 255) for _ in range((w // 16) * (h // 16))])
    blot = blot.resize((w, h), Image.BICUBIC).filter(ImageFilter.GaussianBlur(10))
    grain = Image.new("L", (w, h))
    grain.putdata([rng.randint(240, 255) for _ in range(w * h)])
    factor = ImageChops.multiply(blot, grain)
    r, g, b, a = img.split()
    return Image.merge("RGBA", tuple(ImageChops.multiply(ch, factor) for ch in (r, g, b)) + (a,))


def stair(d, r0, r1, a0, a1):
    """오르는 계단(디딤 선)"""
    a0, a1 = min(a0, a1), max(a0, a1)
    sector(d, r0, r1, a0, a1, STAIR, outline=INK_SOFT, width=1)
    step = math.degrees(0.6 / ((r0 + r1) / 2))
    a = a0 + step
    while a < a1:
        d.line([polar(r0, a), polar(r1, a)], fill=INK_SOFT, width=1 * SS)
        a += step


def hatch_disc(img, r, fill=VOID):
    """뚫린 곳(우물 · 트임) — 어두운 바닥에 빗금"""
    d = ImageDraw.Draw(img)
    disc(d, r, fill=fill)
    c, k, W = to_px(0, 0), SIZE * SS / (2 * HALF), SIZE * SS
    lines = Image.new("L", (W, W), 0)
    ld = ImageDraw.Draw(lines)
    n = int(2 * r / 0.55) + 2
    for i in range(-n, n + 1):
        x0 = c[0] + i * 0.55 * k
        ld.line([(x0 - r * k, c[1] + r * k), (x0 + r * k, c[1] - r * k)], fill=255, width=SS)
    mask = Image.new("L", (W, W), 0)
    ImageDraw.Draw(mask).ellipse([c[0] - r * k, c[1] - r * k, c[0] + r * k, c[1] + r * k], fill=255)
    from PIL import ImageChops
    img.paste(Image.new("RGBA", (W, W), (122, 106, 88, 255)), (0, 0), ImageChops.multiply(lines, mask))


def window(d, r0, r1, a, width):
    half = math.degrees(width / 2 / r1)
    sector(d, r0, r1, a - half, a + half, WINDOW, outline=None)


def rooms_ring(d, r0, r1, rooms, door_w):
    """부채꼴 방: (a0, a1, 문 방위)"""
    for a0, a1, _door in rooms:
        sector(d, r0, r1, a0, a1, PAPER, outline=None)
    for a0, a1, _door in rooms:
        if a1 - a0 < 359:
            for a in (a0, a1):
                d.line([polar(r0, a), polar(r1, a)], fill=INK, width=2 * SS)
    disc(d, r0, outline=INK, width=3 * SS)
    for _a0, _a1, door in rooms:
        if door is not None:
            half = math.degrees(door_w / 2 / r0)
            arc_line(d, r0 - 0.1, door - half, door + half, PAPER, 6)


def draw_b1(img, d):
    r0, r1 = P.B1_ROOM_R
    disc(d, r1 + 0.8, fill=WALL)
    disc(d, r1, fill=PAPER)
    rooms_ring(d, r0, r1, [(r["a0"], r["a1"], r["door"]) for r in P.B1_ROOMS], 2.0)
    disc(d, r0 - 0.2, fill=PAPER_DARK)
    for r in P.B1_ROOMS:
        half = math.degrees(1.0 / r0)
        arc_line(d, r0, r["door"] - half, r["door"] + half, PAPER, 8)
    stair(d, *P.HALL_STAIR_R, P.B1_STAIR["top"], P.B1_STAIR["bottom"])
    disc(d, P.RUNE_ENGINE_R, fill=PAPER, outline=GOLD, width=3 * SS)      # 룬 기관
    disc(d, P.DISC["radius"], outline=GOLD, width=2 * SS)                   # 떠오르는 원판이 앉는 자리
    disc(d, r1 + 0.8, outline=INK, width=3 * SS)


def base_walls(d, z, fill=PAPER):
    """기단 벽 + 창 · 정문(그 높이에 있는 것)"""
    disc(d, P.BASE_R, fill=WALL)
    disc(d, P.HALL_R, fill=fill)
    for a in P.GRAND_WINDOWS:
        window(d, P.HALL_R - 0.05, P.BASE_R, a, P.GRAND_WIN["width"])
    if z < 1:
        for a in P.SIDE_WINDOWS:
            window(d, P.HALL_R - 0.05, P.BASE_R, a, P.SIDE_WIN["width"])


def piers(d):
    half = math.degrees(P.PILLARS["size"] / 2 / P.PILLARS["r"])
    for a in P.PILLARS["bearings"]:
        sector(d, P.PILLAR_R0, P.PILLAR_R1 + 0.2, a - half, a + half, WALL, outline=INK, width=1)


def draw_f1(img, d):
    half = P.ENTRY["width"] / 2
    a, b = to_px(P.BASE_R + 2.2, -half), to_px(P.BASE_R - 0.3, half)        # 정문 앞 계단 머리
    d.rectangle([a[0], a[1], b[0], b[1]], fill=STAIR, outline=INK_SOFT, width=2 * SS)
    base_walls(d, 0.0)
    half_d = math.degrees(P.DOOR["width"] / 2 / P.BASE_R)
    sector(d, P.HALL_R - 0.1, P.BASE_R + 0.1, -half_d, half_d, PAPER_DARK, outline=None)      # 정문
    n = 6                                                                  # 정문 안 문턱 단 → 내려오는 계단
    x0 = P.ENTRY["r0"] - 3.0
    c0, c1 = to_px(P.HALL_R - 0.6, -half), to_px(P.ENTRY["r0"], half)
    d.rectangle([c0[0], c0[1], c1[0], c1[1]], fill=PAPER_DARK, outline=INK_SOFT, width=1 * SS)
    for i in range(n + 1):
        x = x0 + (P.ENTRY["r0"] - x0) * i / n
        d.line([to_px(x, -half), to_px(x, half)], fill=INK_SOFT, width=1 * SS)
    piers(d)
    for name, a0, a1, _z0, _z1, (r0, r1) in P.hall_flights():
        if name == "F1":
            stair(d, r0, r1, a0, a1)
        elif name == "B1":
            sector(d, r0, r1, min(a0, a1), max(a0, a1), VOID, outline=INK, width=2)           # 지하 1층 계단 구멍
            stair(d, r0, r1, min(a0, a1), min(a0, a1) + 34.0)
    for r, w in ((P.MAGIC_CIRCLE_R, 3), (P.MAGIC_CIRCLE_R - 0.7, 1)):
        disc(d, r, outline=GOLD, width=w * SS)                             # 마법진(원판 자리)
    for k in range(6):
        cx, cy = polar(P.MAGIC_CIRCLE_R - 0.35, 60.0 * k + 30.0)
        q = 0.8 * SIZE * SS / (2 * HALF)
        d.ellipse([cx - q, cy - q, cx + q, cy + q], fill=PAPER, outline=GOLD, width=2 * SS)
    disc(d, P.BASE_R, outline=INK, width=3 * SS)


def draw_m1(img, d):
    base_walls(d, P.MEZZ_Z)
    hatch_disc(img, P.HALL_R - 0.05, fill=VOID)                            # 두 층 트임 — 그 위에 걷는 바닥만 얹는다
    r0 = P.PILLAR_R0
    for m in P.MEZZ_ROOMS:
        sector(d, r0, P.HALL_R, m["a0"], m["a1"], PAPER, outline=INK, width=2)
    e0, e1 = P.ENTRY_BRIDGE["r"]
    sector(d, e0, e1, -P.ENTRY_BRIDGE["half"], P.ENTRY_BRIDGE["half"], PAPER, outline=INK, width=2)
    sector(d, e0, e1, P.UPPER_STAIR["bottom"], 360.0 - P.ENTRY_BRIDGE["half"], PAPER, outline=None)
    sector(d, P.GRAND_STAIR["r"][0], r0 + 0.1, P.MEZZ_LANDING[0], P.MEZZ_LANDING[1], PAPER, outline=INK_SOFT, width=1)
    piers(d)
    for name, a0, a1, _z0, _z1, (s0, s1) in P.hall_flights():
        if name in ("F1", "M1"):
            stair(d, s0, s1, a0, a1)
    disc(d, P.BASE_R, outline=INK, width=3 * SS)


def draw_body(img, d, fid, z):
    """몸 층 — 우물 · 우물 안 계단 · 회랑 고리 · 방 고리"""
    ro, ri = P.r_out(z + 1), P.r_in(z + 1)
    wide = fid == "S14"
    top = fid == "TOP"
    if wide:
        disc(d, P.BASE_R, fill=PAPER_DARK, outline=INK_SOFT, width=3 * SS)  # 기단 지붕 테라스
        u = next(f for f in P.hall_flights() if f[0] == "M1")
        stair(d, *u[5], u[1], u[2])                                        # 회랑에서 올라온 계단
    if top:
        disc(d, P.GALLERY_R, fill=PAPER_DARK, outline=INK_SOFT, width=3 * SS)
        ro, ri = P.LANTERN_R, P.LANTERN_R - 0.35
    b = P.BARTIZAN                                                        # 망루(그 높이에 있는 층만)
    if b["z0"] - 0.1 <= z < b["z1"]:
        cx, cy = polar(b["c"], b["bearing"])
        q = b["r"] * SIZE * SS / (2 * HALF)
        d.ellipse([cx - q, cy - q, cx + q, cy + q], fill=PAPER, outline=WALL, width=5 * SS)
    sb = P.STUDY_BALCONY
    if fid == sb["level"]:
        half = math.degrees(sb["width"] / 2 / ro)
        sector(d, ro - 0.1, ro + sb["depth"], sb["bearing"] - half, sb["bearing"] + half, PAPER_DARK)
    disc(d, ro, fill=WINDOW if top else WALL)
    disc(d, ri, fill=PAPER)
    L = P.LOUNGE if wide else None
    if L:
        for a in L["windows"]:
            window(d, ri - 0.05, ro, a, L["window"]["w"])
        for a, w in [(a, L["door"]["w"]) for a in L["doors"]] + [(L["sea"]["b"], L["sea"]["w"])]:
            half = math.degrees(w / 2 / ro)
            sector(d, ri - 0.1, ro + 0.1, a - half, a + half, PAPER_DARK, outline=None)         # 테라스 문
        half = math.degrees(L["fire"]["w"] / 2 / ri)
        sector(d, ri - L["fire"]["d"], ri + 0.1, L["fire"]["b"] - half, L["fire"]["b"] + half, (150, 84, 58))   # 벽난로
    elif not top:
        dorm = P.DORM if fid == "S19" else None
        for a in P.dorm_window_bearings() if dorm else P.windows(fid):
            window(d, ri - 0.05, ro, a, dorm["win"]["w"] if dorm else P.WIN_W)
    if not top and not wide:
        rooms = [(a0, a1, door) for a0, a1, _rid, _ko, door in next(lv[3] for lv in P.LEVELS if lv[0] == fid)]
        if len(rooms) > 1:
            rooms_ring(d, P.ROOM_R0, ri, rooms, P.DOOR_W)
        if fid == "S19" and P.DORM:                                       # 침대 칸막이 · 침대
            st = P.DORM["step"] / 2
            for a in P.BED_BEARINGS:
                for e in (a - st, a + st):
                    d.line([polar(ri - P.DORM["post"], e), polar(ri, e)], fill=INK_SOFT, width=2 * SS)
                half = math.degrees(0.6 / P.bed_r())
                sector(d, P.bed_r() - 1.05, P.bed_r() + 1.05, a - half, a + half, PAPER_DARK)
    disc(d, ro, outline=INK, width=3 * SS)
    # 우물(거실은 둥근 구멍) · 계단참 · 여기 닿는 계단
    hatch_disc(img, P.OCULUS_R if wide else P.WELL_R)
    disc(d, P.OCULUS_R if wide else P.WELL_R, outline=INK, width=2 * SS)
    at, half = P.well_landing(z)
    if wide and P.LOUNGE:                                                  # 거실: 계단참까지 다리
        w = P.LOUNGE["bridge"]["w"] / 2
        a, b2 = to_px(P.OCULUS_R + 0.1, -w), to_px(P.WELL_STAIR_R[1] - 0.2, w)
        d.rectangle([a[0], a[1], b2[0], b2[1]], fill=PAPER, outline=INK_SOFT, width=1 * SS)
    sector(d, *P.WELL_STAIR_R, at - half, at + half, PAPER, outline=INK_SOFT, width=1)
    for lo, hi, a0, a1 in P.well_flights():
        if abs(lo - z) < 0.01:
            stair(d, *P.WELL_STAIR_R, a0, a1)
    disc(d, P.DISC["radius"], outline=GOLD, width=2 * SS)                   # 떠오르는 원판이 지나는 자리


def draw_floor(fid, z):
    W = SIZE * SS
    img = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    if fid == "B1":
        draw_b1(img, d)
    elif fid == "F1":
        draw_f1(img, d)
    elif fid == "M1":
        draw_m1(img, d)
    else:
        draw_body(img, d, fid, z)
    img = img.resize((SIZE, SIZE), Image.LANCZOS)
    return paper_texture(img, seed=sum(map(ord, fid)))


def label(ko, r, a_deg):
    """이름표(실내 가운데에서 m — 지도 축 X = 동, Y = 북)"""
    a = math.radians(a_deg)
    return {"Label": ko, "X": round(r * math.sin(a), 2), "Y": round(r * math.cos(a), 2)}


def room_labels(fid, z, name):
    if fid == "B1":
        return [label(r["ko"], P.B1_MID, (r["a0"] + r["a1"]) / 2) for r in P.B1_ROOMS]
    if fid == "F1":
        return [label("대홀", 7.0, 180.0), label("정문", P.BASE_R - 3.6, 0.0)]
    if fid == "M1":
        return [label(m["ko"], P.BASE_R + 3.8, (m["a0"] + m["a1"]) / 2) for m in P.MEZZ_ROOMS]     # 칸이 좁아(3.5 m) 탑 벽 바깥에 적는다
    ri = P.r_in(z + 1)
    if fid == "S14":
        return [label(name, (P.OCULUS_R + ri) / 2, 300.0), label("테라스", (P.r_out(z) + P.BASE_R) / 2, 0.0)]
    if fid == "TOP":
        return [label(name, 6.3, 0.0)]
    rooms = next(lv[3] for lv in P.LEVELS if lv[0] == fid)
    return [label(ko.split(" · ")[0], (P.ROOM_R0 + ri) / 2, (a0 + a1) / 2 if len(rooms) > 1 else 0.0) for a0, a1, _rid, ko, _door in rooms]


def build_json(layout):
    origin = layout["WorldOrigin"]
    size_u = layout["ComponentsX"] * layout["SectionsPerComponent"] * layout["SectionQuads"] * layout["QuadSize"]
    size_v = layout["ComponentsY"] * layout["SectionsPerComponent"] * layout["SectionQuads"] * layout["QuadSize"]
    markers = []
    for lm in layout.get("Landmarks", []):
        markers.append({"Id": lm["Name"], "Kind": lm.get("Kind", ""), "Icon": "Landmark", "Label": lm.get("Label", lm["Name"]), "X": lm["Center"]["X"], "Y": lm["Center"]["Y"]})
    for poi in layout.get("Pois", []):
        markers.append({"Id": poi["Name"], "Kind": poi.get("Kind", ""), "Icon": "Poi", "Label": poi.get("Label", poi["Name"]), "X": poi["Center"]["X"], "Y": poi["Center"]["Y"]})
    tower = next(lm for lm in layout["Landmarks"] if lm["Kind"] == "Tower")
    rows = []
    for fid, z, top, name in floors():
        rows.append({
            "Id": fid, "Label": name, "Title": floor_title(z, name), "Z0": round(z, 2), "Z1": round(top, 2),
            "Radius": round(floor_radius(fid, z), 2), "Image": f"Tower_{fid}.png", "HalfExtent": HALF, "Rooms": room_labels(fid, z, name),
        })
    interior = {
        "Id": "Tower", "Label": tower.get("Label", "마법탑"),
        "CenterWorld": {"X": round((tower["Center"]["Y"] - origin["Y"]) * 100, 1), "Y": round((tower["Center"]["X"] - origin["X"]) * 100, 1)},
        # 탑 기준 0 = 대홀 바닥 = 탑 언덕 평지(TowerHill.Height m)보다 3 m 위(P.GROUND_Z = −3) — tower3_apply.py 와 같다
        "GroundZ": round((layout["TowerHill"]["Height"] - P.GROUND_Z) * 100, 1),
        "Floors": rows,
    }
    return {
        "_comment": "생성물 — 고치지 말 것. 정본은 Scripts/Terrain/openbeta_layout.json(땅 · 표식)과 Scripts/Tutorial/tower3_plan.py(탑 층). python Scripts/UI/make_map_data.py (docs/systems/map-minimap.md)",
        "Map": "L_OpenBeta",
        "Image": TERRAIN_IMAGE,
        "MapMin": {"X": 0, "Y": 0},
        "MapMax": {"X": size_u, "Y": size_v},
        "WorldOrigin": {"X": origin["X"], "Y": origin["Y"]},
        "Markers": markers,
        "Interiors": [interior],
    }


def dumps(data):
    return json.dumps(data, ensure_ascii=False, indent=1) + "\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true", help="지도 자료 JSON 이 지금 정본과 같은지만 본다")
    args = ap.parse_args()
    with open(LAYOUT, encoding="utf-8") as f:
        layout = json.load(f)
    text = dumps(build_json(layout))
    path = os.path.join(OUT, MAP_JSON)
    if args.check:
        old = open(path, encoding="utf-8").read() if os.path.exists(path) else ""
        if old != text:
            print(f"다르다: {path} — python Scripts/UI/make_map_data.py 를 돌린다")
            sys.exit(1)
        print("같다")
        return
    os.makedirs(OUT, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    keep = set()
    for fid, z, _top, _name in floors():
        keep.add(f"Tower_{fid}.png")
        draw_floor(fid, z).save(os.path.join(OUT, f"Tower_{fid}.png"), optimize=True)
    for old in os.listdir(OUT):                          # 옛 탑 층 그림
        if old.startswith("Tower_") and old not in keep:
            os.remove(os.path.join(OUT, old))
    data = json.loads(text)
    print(f"저장 {path} — 표식 {len(data['Markers'])} · 탑 층 {len(keep)} (그림 {SIZE} px, ±{HALF} m)")


if __name__ == "__main__":
    main()
