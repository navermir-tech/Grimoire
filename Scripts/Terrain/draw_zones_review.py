# 구역 경계 · 게임 문구 검토 그림(Q197) — 시스템 파이썬 + Pillow, 언리얼 없음.
#   python Scripts/Terrain/draw_zones_review.py
#   → docs/public/world/zones-review.jpg(종이 지도 위 큰 구역 8 경계 · 이름 · 문구, 마탑 곶 소구역 12)
#   → docs/public/world/zones-review-tower.jpg(마탑 곶 확대 — 소구역 12)
#   → 표 Markdown 을 표준 출력으로(docs/systems/world-zones.md 「구역 문구 · 경계 검토」에 붙인다)
#
# 정본: Scripts/Terrain/openbeta_layout.json 의 Sections(구역 판정 규칙은 docs/systems/world-zones.md 「경계 규칙」 그대로 —
# 큰 구역 = 점을 품은 첫 Polygon, 소구역 = 그 큰 구역 안에서 가장 가까운 Center, Radius 가 있으면 그 안만).
# 바탕: Content/Grimoire/Data/Map/OpenBeta_Terrain.jpg(2 m/px, 북쪽이 위 — Scripts/UI/bake_world_map.py).
import json
import os

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
LAYOUT = os.path.join(ROOT, "Scripts", "Terrain", "openbeta_layout.json")
BASE = os.path.join(ROOT, "Content", "Grimoire", "Data", "Map", "OpenBeta_Terrain.jpg")
OUT_DIR = os.path.join(ROOT, "docs", "public", "world")
FONT = r"C:\Windows\Fonts\malgunbd.ttf"
FONT_R = r"C:\Windows\Fonts\malgun.ttf"

MAP_W, MAP_H = 2032.0, 4064.0
SCALE = 1  # 바탕 그림 픽셀 배율(바탕은 2 m/px)

COLORS = [(214, 76, 60), (232, 160, 40), (70, 140, 200), (90, 160, 70),
          (150, 90, 190), (40, 150, 150), (200, 90, 140), (120, 110, 90)]


def load():
    with open(LAYOUT, encoding="utf-8") as f:
        return json.load(f)["Sections"]


def inside(poly, x, y):
    c = False
    n = len(poly)
    for i in range(n):
        x1, y1 = poly[i]
        x2, y2 = poly[(i + 1) % n]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            c = not c
    return c


def font(size, bold=True):
    return ImageFont.truetype(FONT if bold else FONT_R, size)


def text_box(d, xy, text, f, fill, anchor="mm", pad=4, bg=(250, 244, 228, 215)):
    b = d.textbbox(xy, text, font=f, anchor=anchor)
    d.rounded_rectangle([b[0] - pad, b[1] - pad, b[2] + pad, b[3] + pad], radius=4, fill=bg)
    d.text(xy, text, font=f, fill=fill, anchor=anchor)


def main():
    secs = load()
    regions = [s for s in secs if s["Tier"] == "Region"]
    sectors = [s for s in secs if s["Tier"] == "Sector"]
    base = Image.open(BASE).convert("RGBA")
    W, H = base.size
    k = W / MAP_W  # px per m

    def px(p):
        return (p["X"] * k, (MAP_H - p["Y"]) * k)

    polys = [[(p["X"], p["Y"]) for p in r["Polygon"]] for r in regions]
    # 소구역마다 Center 가 든 큰 구역
    for s in sectors:
        s["_region"] = next(i for i, pl in enumerate(polys) if inside(pl, s["Center"]["X"], s["Center"]["Y"]))

    # 큰 구역 칠하기(픽셀마다 첫 다각형) + 소구역 색인(마탑 곶 안 가장 가까운 Center)
    fill = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    fp = fill.load()
    region_of = [[-1] * W for _ in range(H)]
    sector_of = [[-1] * W for _ in range(H)]
    for yy in range(H):
        my = MAP_H - (yy + 0.5) / k
        for xx in range(W):
            mx = (xx + 0.5) / k
            for i, poly in enumerate(polys):
                if inside(poly, mx, my):
                    region_of[yy][xx] = i
                    c = COLORS[i % len(COLORS)]
                    fp[xx, yy] = (c[0], c[1], c[2], 46)
                    break
            ri = region_of[yy][xx]
            if ri >= 0:
                best, bd = -1, 1e18
                for j, s in enumerate(sectors):
                    # 소구역 Center 가 든 큰 구역과 같아야 한다
                    if s["_region"] != ri:
                        continue
                    dx, dy = mx - s["Center"]["X"], my - s["Center"]["Y"]
                    dd = dx * dx + dy * dy
                    r = s.get("Radius")
                    if r is not None and dd > r * r:
                        continue
                    if dd < bd:
                        best, bd = j, dd
                sector_of[yy][xx] = best
    img = Image.alpha_composite(base, fill)
    d = ImageDraw.Draw(img)

    # 경계 선: 이웃 픽셀의 구역이 다르면
    lp = img.load()
    for yy in range(1, H - 1):
        for xx in range(1, W - 1):
            r0 = region_of[yy][xx]
            if r0 != region_of[yy][xx + 1] or r0 != region_of[yy + 1][xx]:
                for ox in (0, 1):
                    for oy in (0, 1):
                        lp[xx + ox, yy + oy] = (60, 36, 20, 255)
            elif r0 >= 0 and sector_of[yy][xx] >= 0 and (
                    sector_of[yy][xx] != sector_of[yy][xx + 1] or sector_of[yy][xx] != sector_of[yy + 1][xx]):
                lp[xx, yy] = (150, 60, 40, 255)

    # 이름 · 문구
    f_big, f_sub, f_small = font(22), font(13, False), font(12)
    for i, r in enumerate(regions):
        x, y = px(r["Center"])
        c = COLORS[i % len(COLORS)]
        text_box(d, (x, y - 10), f"{i + 1}. {r['Label']}", f_big, (c[0] // 2, c[1] // 2, c[2] // 2))
        text_box(d, (x, y + 18), r["Subtitle"], f_sub, (70, 50, 35))
    for j, s in enumerate(sectors):
        x, y = px(s["Center"])
        d.ellipse([x - 3, y - 3, x + 3, y + 3], fill=(150, 60, 40, 255))
        text_box(d, (x + 6, y), f"{chr(ord('a') + j)} {s['Label']}", f_small, (120, 40, 25), anchor="lm", pad=2)

    # 제목 · 범례
    text_box(d, (12, 14), "1번 지역 구역 경계 · 게임 문구 (Q197 검토용)", font(20), (50, 35, 25), anchor="lt", pad=6)
    text_box(d, (12, 48), "굵은 선 = 큰 구역 8 · 가는 붉은 선 = 마탑 곶 소구역 12(가장 가까운 점) · 북쪽이 위 · 한 칸 2 m", font(12, False),
             (70, 50, 35), anchor="lt", pad=4)
    os.makedirs(OUT_DIR, exist_ok=True)
    img.convert("RGB").save(os.path.join(OUT_DIR, "zones-review.jpg"), quality=88)

    # 마탑 곶 확대
    tc = regions[0]
    xs = [p["X"] for p in tc["Polygon"]]
    ys = [p["Y"] for p in tc["Polygon"]]
    pad = 60
    box = [int(max(0, (min(xs) - pad) * k)), int(max(0, (MAP_H - max(ys) - pad) * k)),
           int(min(W, (max(xs) + pad) * k)), int(min(H, (MAP_H - min(ys) + pad) * k))]
    crop = img.crop(box)
    z = 2
    crop = crop.resize((crop.width * z, crop.height * z), Image.LANCZOS)
    cd = ImageDraw.Draw(crop)
    for j, s in enumerate(sectors):
        x, y = px(s["Center"])
        x, y = (x - box[0]) * z, (y - box[1]) * z
        text_box(cd, (x + 10, y + 16), s["Subtitle"], font(13, False), (70, 50, 35), anchor="lt", pad=2)
    text_box(cd, (10, 10), "마탑 곶 확대 — 소구역 12 이름 · 문구", font(18), (50, 35, 25), anchor="lt", pad=5)
    crop.convert("RGB").save(os.path.join(OUT_DIR, "zones-review-tower.jpg"), quality=88)

    # 표
    print("| # | 단계 | 이름(`Label`) | 게임 문구(`Subtitle`) | 개발 설명(`Note`) | 정본 이름 |")
    print("|---|---|---|---|---|---|")
    for i, r in enumerate(regions):
        print(f"| {i + 1} | 큰 구역 | {r['Label']} | {r['Subtitle']} | {r['Note']} | `{r['Name']}` |")
    for j, s in enumerate(sectors):
        print(f"| {chr(ord('a') + j)} | 마탑 곶 소구역 | {s['Label']} | {s['Subtitle']} | {s['Note']} | `{s['Name']}` |")


if __name__ == "__main__":
    main()
