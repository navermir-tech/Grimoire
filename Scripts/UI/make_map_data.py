# 지도 자료를 만든다(docs/systems/map-minimap.md) — 시스템 파이썬 + Pillow, 언리얼 없음.
#   python Scripts/UI/make_map_data.py           → Content/Grimoire/Data/Map/OpenBeta.json + Tower_<층>.png
#   python Scripts/UI/make_map_data.py --check   → 지도 자료(JSON)가 지금 레이아웃 · 탑 평면과 같은지만 본다(다르면 종료 코드 1)
#
# 정본은 둘이다 — 여기서 고치지 않는다:
#   · Scripts/Terrain/openbeta_layout.json — 땅 크기 · 원점 · 큰 지물(Landmarks) · 흥미지점(Pois)
#   · Scripts/Tutorial/tower2_plan.py — 마법탑 층 · 방 · 계단(탑이 바뀌면 이 스크립트를 다시 돌리면 층 지도가 따라온다)
# 바탕 종이 지도 그림(OpenBeta_Terrain.jpg)은 지형 생성기가 필요해 따로 굽는다 — Scripts/UI/bake_world_map.py(헤드리스 에디터).
#
# 좌표: 지도(m) U = 동 · V = 북. 월드(cm) X = 북 · Y = 동(구역 표와 같다). 탑 평면의 (x, y) 는 월드 (X, Y) 그대로다
# (tower2_apply.py 의 W() — 탑은 원점, 돌리지 않음). 그래서 층 그림은 위 = 평면 +x(북), 오른쪽 = 평면 +y(동).
import argparse
import json
import math
import os
import random
import sys

from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "Scripts", "Tutorial"))
import tower2_plan as P  # noqa: E402

LAYOUT = os.path.join(ROOT, "Scripts", "Terrain", "openbeta_layout.json")
OUT = os.path.join(ROOT, "Content", "Grimoire", "Data", "Map")
MAP_JSON = "OpenBeta.json"
TERRAIN_IMAGE = "OpenBeta_Terrain.jpg"

# 층 그림: 탑 가운데에서 ±HALF m(1층 현관 지붕 끝을 넣는다 — 탑 3판은 바깥 반지름 19 m + 현관 4.6 m = 23.6 m), 한 변 SIZE px
HALF = 25.0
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
GREEN = (98, 120, 70)


def floor_short(name):
    return name.split(" — ")[0]


def floor_radius(fid, z):
    """이 층에서 실내로 치는 반지름(m) — 발코니 · 테라스 포함"""
    if fid == "F1":
        return P.r_out(z + 1) + 0.2
    if fid == "UP1":
        return P.TERRACE_R + 0.3
    if fid == "OBS":
        return P.OBS_BALCONY_R + 0.3
    if fid == "UP2":
        return P.R_UPPER + 0.2
    return P.r_out(z + 1) + 2.6  # 발코니(벽 밖 ~2.3 m)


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


def draw_floor(fid):
    z = P.FLOOR_Z[fid]
    W = SIZE * SS
    img = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    ro, ri = P.r_out(z + 1), P.r_in(z + 1)
    rooms = [r for r in P.ROOMS if r["floor"] == fid]

    # 테라스 · 발코니 고리(바깥) — 바닥처럼 옅게
    if fid == "UP1":
        disc(d, P.TERRACE_R, fill=PAPER_DARK, outline=INK_SOFT, width=3 * SS)
    if fid == "OBS":
        disc(d, P.OBS_BALCONY_R, fill=PAPER_DARK, outline=INK_SOFT, width=3 * SS)
    # 1층 현관(정문 쪽 +x 로 내민 지붕 · 통로)
    if fid == "F1":
        a = to_px(ro + 4.6, -3.6)
        b = to_px(ro - 0.3, 3.6)
        d.rectangle([a[0], a[1], b[0], b[1]], fill=PAPER_DARK, outline=INK, width=3 * SS)
    # 바깥벽 · 안 바닥
    if fid == "OBS":
        disc(d, P.OBS_GLASS_R + 0.15, fill=WINDOW)
        disc(d, P.OBS_GLASS_R - 0.15, fill=PAPER)
    else:
        disc(d, ro, fill=WALL)
        disc(d, ri, fill=PAPER)
    # 방(부채꼴)
    for r in rooms:
        sector(d, P.GALLERY_R + P.INNER_T / 2, ri, r["a0"], r["a1"], PAPER)
    # 회랑 · 아트리움
    if fid in ("UP1", "UP2"):
        disc(d, P.ATRIUM_R, fill=VOID, outline=INK, width=2 * SS)
    elif fid == "OBS":
        disc(d, 3.0, fill=(150, 175, 180), outline=INK_SOFT, width=2 * SS)  # 유리 천창
    elif fid == "F1":
        disc(d, P.GALLERY_R, fill=PAPER_DARK, outline=INK, width=3 * SS)
        disc(d, 3.0, outline=(160, 120, 60), width=3 * SS)  # 룬 원
    else:
        disc(d, P.GALLERY_R, outline=INK, width=3 * SS)
        disc(d, P.ATRIUM_R, fill=VOID, outline=INK, width=2 * SS)
        # 뚫린 곳 빗금(아트리움 원 안에만)
        c = to_px(0, 0)
        k = SIZE * SS / (2 * HALF)
        hatch = Image.new("RGBA", (W, W), (0, 0, 0, 0))
        hd = ImageDraw.Draw(hatch)
        for i in range(-14, 15):
            x0 = c[0] + i * 0.55 * k
            hd.line([(x0 - P.ATRIUM_R * k, c[1] + P.ATRIUM_R * k), (x0 + P.ATRIUM_R * k, c[1] - P.ATRIUM_R * k)], fill=(122, 106, 88, 255), width=1 * SS)
        mask = Image.new("L", (W, W), 0)
        ImageDraw.Draw(mask).ellipse([c[0] - P.ATRIUM_R * k, c[1] - P.ATRIUM_R * k, c[0] + P.ATRIUM_R * k, c[1] + P.ATRIUM_R * k], fill=255)
        img.paste(hatch, (0, 0), Image.composite(hatch.split()[3], Image.new("L", (W, W), 0), mask))
        d = ImageDraw.Draw(img)
        disc(d, P.ATRIUM_R, outline=INK, width=2 * SS)
    # 방 칸막이 · 문 · 창 · 발코니 · 옆문
    for r in rooms:
        for a in (r["a0"], r["a1"]):
            d.line([polar(P.GALLERY_R, a), polar(ri, a)], fill=INK, width=2 * SS)
        door = r.get("door")
        if door is not None:
            half = math.degrees(door["w"] / 2 / P.GALLERY_R)
            arc_line(d, P.GALLERY_R, door["at"] - half, door["at"] + half, PAPER, 5)
        elif r.get("hall"):
            # 대홀 창가(탑 3판 HallBay — 문 없이 회랑 고리벽을 큰 아치로 텄다): 고리벽 전체를 연다
            arc_line(d, P.GALLERY_R, r["a0"] + 1, r["a1"] - 1, PAPER_DARK, 5)
        for wa in r.get("windows", []):
            d.line([polar(ri + 0.05, wa), polar(ro - 0.05, wa)], fill=WINDOW, width=4 * SS)
        b = r.get("balcony")
        if b is not None:
            half_b = math.degrees(1.4 / ro)
            sector(d, ro, ro + 1.6, b - half_b * 1.4, b + half_b * 1.4, PAPER_DARK, outline=INK_SOFT, width=2)
            arc_line(d, ri, b - half_b * 0.5, b + half_b * 0.5, PAPER, 5)
        for la in r.get("links", []):
            d.line([polar(ri - 2.2, la), polar(ri - 0.8, la)], fill=PAPER, width=5 * SS)
    if fid == "F1":
        # 정문
        arc_line(d, ro, -6, 6, PAPER_DARK, 9)
    if fid == "UP1":
        for a in P.TERRACE_DOORS:
            arc_line(d, P.R_UPPER - 0.4, a - 4, a + 4, PAPER, 7)
    # 나선 계단(이 층에서 오르는 쪽 · 내려오는 끝)
    for lo, hi, a0, a1, z0, z1 in P.stair_flights():
        if fid == lo:
            span = (a0, min(a1, a0 + 120))
        elif fid == hi:
            span = (max(a0, a1 - 60), a1)
        else:
            continue
        sector(d, P.STAIR_R0, P.STAIR_R1, span[0], span[1], STAIR, outline=INK_SOFT, width=1)
        step = math.degrees(0.6 / ((P.STAIR_R0 + P.STAIR_R1) / 2))
        a = span[0]
        while a < span[1]:
            d.line([polar(P.STAIR_R0, a), polar(P.STAIR_R1, a)], fill=INK_SOFT, width=1 * SS)
            a += step
    # 망루
    if fid in ("UP1", "UP2", "OBS"):
        t = P.TURRET
        cx, cy = polar(t["r"], t["angle"])
        k = SIZE * SS / (2 * HALF)
        d.ellipse([cx - t["radius"] * k, cy - t["radius"] * k, cx + t["radius"] * k, cy + t["radius"] * k], fill=WALL, outline=INK, width=2 * SS)
    # 바깥 테두리 잉크
    if fid != "OBS":
        disc(d, ro, outline=INK, width=3 * SS)
    img = img.resize((SIZE, SIZE), Image.LANCZOS)
    return paper_texture(img, seed=sum(map(ord, fid)))


def room_labels(fid):
    """층 지도 이름표(실내 가운데에서 m — 지도 축 X = 동, Y = 북)"""
    z = P.FLOOR_Z[fid]
    ri = P.r_in(z + 1)
    out = []
    for r in P.ROOMS:
        if r["floor"] != fid:
            continue
        mid = math.radians((r["a0"] + r["a1"]) / 2)
        rad = (P.GALLERY_R + ri) / 2
        out.append({"Label": r["ko"], "X": round(rad * math.sin(mid), 2), "Y": round(rad * math.cos(mid), 2)})
    if fid == "F1":
        out.append({"Label": "대홀", "X": 0.0, "Y": 0.0})
        out.append({"Label": "현관", "X": 0.0, "Y": round(P.r_out(1) + 2.2, 2)})
    if fid == "UP1":
        out.append({"Label": "옥상 테라스", "X": round((P.TERRACE_R + P.R_UPPER) / 2 * math.sin(math.radians(60)), 2), "Y": round((P.TERRACE_R + P.R_UPPER) / 2 * math.cos(math.radians(60)), 2)})
    if fid == "OBS":
        out.append({"Label": P.OBSERVATORY["ko"], "X": 0.0, "Y": 4.5})
    return out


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
    floors = []
    for fid, z, h, name in P.FLOORS:
        floors.append({
            "Id": fid, "Label": floor_short(name), "Title": name, "Z0": z, "Z1": round(z + h, 2),
            "Radius": round(floor_radius(fid, z), 2), "Image": f"Tower_{fid}.png", "HalfExtent": HALF, "Rooms": room_labels(fid),
        })
    interior = {
        "Id": "Tower", "Label": tower.get("Label", "마법탑"),
        "CenterWorld": {"X": round((tower["Center"]["Y"] - origin["Y"]) * 100, 1), "Y": round((tower["Center"]["X"] - origin["X"]) * 100, 1)},
        # 1층 바닥 = 탑 언덕 평지 높이(TowerHill.Height m) — tower2_apply.py 가 로그로 내는 「탑 바닥 높이」와 같다
        "GroundZ": round(layout["TowerHill"]["Height"] * 100, 1),
        "Floors": floors,
    }
    return {
        "_comment": "생성물 — 고치지 말 것. 정본은 Scripts/Terrain/openbeta_layout.json(땅 · 표식)과 Scripts/Tutorial/tower2_plan.py(탑 층). python Scripts/UI/make_map_data.py (docs/systems/map-minimap.md)",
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
    for fid, *_ in P.FLOORS:
        draw_floor(fid).save(os.path.join(OUT, f"Tower_{fid}.png"), optimize=True)
    data = json.loads(text)
    print(f"저장 {path} — 표식 {len(data['Markers'])} · 탑 층 {len(P.FLOORS)} (그림 {SIZE} px, ±{HALF} m)")


if __name__ == "__main__":
    main()
