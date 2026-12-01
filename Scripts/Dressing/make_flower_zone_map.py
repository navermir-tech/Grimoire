# 꽃잎 구역 색 지도(Q205, 2026-12-01 — docs/art/tower-surroundings.md 「꽃 색」): L_OpenBeta 전체를 덮는 작은 색 텍스처.
#
#   python Scripts/Dressing/make_flower_zone_map.py     → art/env/materials/T_GrimFlower_ZoneMap.png (PIL, 언리얼 없이)
#
# 꽃 재질 M_GrimFlower 가 월드 XY 로 읽어 꽃잎에 곱한다. 그래서 색마다 폴리지 타입을 나누지 않는다(드로 콜).
# 규칙은 meadow_place.py 의 zone_color(서쪽 분홍 · 가운데 흰빛 · 동쪽 노랑) + 물가 25 m 푸른빛 + 탑 뜰(이 계획) 보라 — 경계는 30 m 섞임.
# 지도 좌표: u(동, m) = 월드 Y / 100 + WorldOrigin.X, v(북, m) = 월드 X / 100 + WorldOrigin.Y. 텍스처 가로 = u, 세로 = v(아래 → 위가 북).
import json
import math
import os

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
LAYOUT = os.path.join(ROOT, "Scripts", "Terrain", "openbeta_layout.json")
OUT = os.path.join(ROOT, "art", "env", "materials", "T_GrimFlower_ZoneMap.png")
M_PER_PX = 8.0

# 꽃잎 색(선형) — docs/art/tower-surroundings.md 「꽃 색」
COLORS = {
    "Pink": (0.95, 0.55, 0.70),
    "White": (0.98, 0.96, 0.90),
    "Yellow": (1.0, 0.82, 0.30),
    "Blue": (0.45, 0.65, 1.0),
    "Violet": (0.52, 0.30, 0.95),     # 탑 뜰(탑의 남색 · 놋쇠와 맞춘 라벤더)
}
ZONE_U = (820.0, 1200.0)       # meadow_place.zone_color 의 경계
BLEND = 30.0
WATER_M = 25.0
TOWER_M = (90.0, 150.0)        # 탑에서 이 안은 보라, 그 사이 섞임


def seg_dist(px, py, ax, ay, bx, by):
    dx, dy = bx - ax, by - ay
    t = 0.0 if dx == dy == 0 else max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy)))
    return math.hypot(px - ax - t * dx, py - ay - t * dy)


def polyline(u, v, pts):
    return min(seg_dist(u, v, pts[i]["X"], pts[i]["Y"], pts[i + 1]["X"], pts[i + 1]["Y"]) for i in range(len(pts) - 1))


def smooth(e0, e1, x):
    t = max(0.0, min(1.0, (x - e0) / (e1 - e0)))
    return t * t * (3 - 2 * t)


def mix(a, b, t):
    return tuple(a[i] + (b[i] - a[i]) * t for i in range(3))


def to_srgb(c):
    return int(round(255 * (c * 12.92 if c <= 0.0031308 else 1.055 * c ** (1 / 2.4) - 0.055)))


def main():
    raw = json.load(open(LAYOUT, encoding="utf-8"))
    size_u = raw["ComponentsX"] * raw["SectionsPerComponent"] * raw["SectionQuads"] * raw["QuadSize"]
    size_v = raw["ComponentsY"] * raw["SectionsPerComponent"] * raw["SectionQuads"] * raw["QuadSize"]
    tower = raw["TowerHill"]["Center"]
    w, h = int(size_u / M_PER_PX), int(size_v / M_PER_PX)

    def water(u, v):
        best = 1e9
        for c in raw["Creeks"]:
            best = min(best, polyline(u, v, c["Points"]) - c["Width"] / 2 - c.get("BankWidth", 4))
        for p in raw["Ponds"]:
            best = min(best, math.hypot(u - p["Center"]["X"], v - p["Center"]["Y"]) - p["Radius"] - p.get("ShoreWidth", 10))
        r = raw["River"]
        return min(best, polyline(u, v, r["Points"]) - r["Width"] / 2 - r.get("BankWidth", 20))

    img = Image.new("RGB", (w, h))
    px = img.load()
    for j in range(h):
        v = (h - 1 - j + 0.5) * M_PER_PX           # 위 줄 = 북
        for i in range(w):
            u = (i + 0.5) * M_PER_PX
            c = mix(COLORS["Pink"], COLORS["White"], smooth(ZONE_U[0] - BLEND, ZONE_U[0] + BLEND, u))
            c = mix(c, COLORS["Yellow"], smooth(ZONE_U[1] - BLEND, ZONE_U[1] + BLEND, u))
            c = mix(COLORS["Blue"], c, smooth(WATER_M, WATER_M + 15, water(u, v)))
            c = mix(COLORS["Violet"], c, smooth(TOWER_M[0], TOWER_M[1], math.hypot(u - tower["X"], v - tower["Y"])))
            px[i, j] = tuple(to_srgb(x) for x in c)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    img.save(OUT)
    # 재질이 쓰는 값(지도 → UV): UV.x = u / size_u, UV.y = 1 − v / size_v
    print(json.dumps({"out": OUT, "w": w, "h": h, "size_u": size_u, "size_v": size_v, "origin": raw["WorldOrigin"]}))


if __name__ == "__main__":
    main()
