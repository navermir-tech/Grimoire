# 탑 문턱 묶음 — 위에서 본 배치 그림(언리얼 없이).
#   python Scripts/LevelDesign/tower_poi_map.py
# 바탕: 마탑 구간 등고선 지도(build_openbeta.py 가 만든 openbeta-sector-map-v3.png — 지도 (380, 150) ~ (1820, 1150) m, 0.625 px/m).
# 위에 거리 띠 50 · 150 · 300 m, 길(openbeta_layout.json), 튜토리얼 구역, 흥미지점 넷 · 한 바퀴 동선(tower_poi.json)을 그린다.
# 결과: docs/public/art/level/tower-poi-map.png
import json
import math
import os

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
LAYOUT = json.load(open(os.path.join(ROOT, "Scripts", "Terrain", "openbeta_layout.json"), encoding="utf-8"))
DESIGN = json.load(open(os.path.join(HERE, "tower_poi.json"), encoding="utf-8"))
BASE = os.path.join(ROOT, "docs", "public", "art", "terrain", "openbeta-sector-map-v3.png")
OUT = os.path.join(ROOT, "docs", "public", "art", "level", "tower-poi-map.png")

U0, V1, PPM = 380.0, 1150.0, 0.625          # 바탕 지도의 왼쪽 위(지도 m) · px/m
CROP_U = (640, 1360)
CROP_V = (170, 770)
ZOOM = 2.0
FONT = "C:/Windows/Fonts/malgunbd.ttf"
KINDS = {"Puzzle": "속성 퍼즐", "Story": "이야기 흔적", "Resource": "자원", "Creature": "생물 자리", "Viewpoint": "전망"}


def px(u, v):
    x = ((u - U0) * PPM - (CROP_U[0] - U0) * PPM) * ZOOM
    y = ((V1 - v) * PPM - (V1 - CROP_V[1]) * PPM) * ZOOM
    return x, y


def main():
    base = Image.open(BASE).convert("RGB")
    box = (int((CROP_U[0] - U0) * PPM), int((V1 - CROP_V[1]) * PPM), int((CROP_U[1] - U0) * PPM), int((V1 - CROP_V[0]) * PPM))
    img = base.crop(box)
    img = img.resize((int(img.width * ZOOM), int(img.height * ZOOM)), Image.LANCZOS)
    img = Image.blend(img, Image.new("RGB", img.size, (255, 255, 255)), 0.25)
    d = ImageDraw.Draw(img, "RGBA")
    f_big = ImageFont.truetype(FONT, 22)
    f_mid = ImageFont.truetype(FONT, 17)
    f_small = ImageFont.truetype(FONT, 14)
    tu, tv = DESIGN["Tower"]["X"], DESIGN["Tower"]["Y"]
    tx, ty = px(tu, tv)

    # 거리 띠
    for r, label in ((50, "50 m 마탑의 뜰"), (150, "150 m 정원과 길"), (300, "300 m")):
        rp = r * PPM * ZOOM
        d.ellipse((tx - rp, ty - rp, tx + rp, ty + rp), outline=(60, 60, 120, 200), width=2)
        d.text((tx + rp * 0.71 + 4, ty - rp * 0.71 - 18), label, font=f_small, fill=(40, 40, 100, 255))
    # 튜토리얼 구역(손대지 않음) — 앞마당 · 사냥 자리 · 모닥불 · 거점 터가 든 0~60 m 북쪽 부채꼴
    rp = 60 * PPM * ZOOM
    d.pieslice((tx - rp, ty - rp, tx + rp, ty + rp), 200, 340, fill=(255, 210, 60, 70), outline=(200, 150, 0, 220), width=2)
    d.text((tx - 58, ty - rp - 20), "튜토리얼 구역 — 그대로", font=f_small, fill=(120, 80, 0, 255))

    # 길
    for p in LAYOUT["Paths"]:
        pts = [px(q["X"], q["Y"]) for q in p["Points"]]
        d.line(pts, fill=(150, 110, 60, 160), width=5)

    # 한 바퀴 동선
    loop = [px(u, v) for u, v in DESIGN["Loop"]]
    for (x0, y0), (x1, y1) in zip(loop, loop[1:]):
        n = int(math.hypot(x1 - x0, y1 - y0) / 14)
        for k in range(0, n, 2):
            a, b = k / n, min(1.0, (k + 1) / n)
            d.line((x0 + (x1 - x0) * a, y0 + (y1 - y0) * a, x0 + (x1 - x0) * b, y0 + (y1 - y0) * b), fill=(200, 40, 120, 230), width=4)
    total = sum(math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(DESIGN["Loop"], DESIGN["Loop"][1:]))

    # 탑
    d.ellipse((tx - 12, ty - 12, tx + 12, ty + 12), fill=(220, 40, 40, 255), outline=(255, 255, 255, 255), width=3)
    d.text((tx + 16, ty - 4), "마법탑", font=f_mid, fill=(150, 20, 20, 255))

    # 흥미지점
    for i, p in enumerate(DESIGN["Pois"], 1):
        x, y = px(p["Center"]["X"], p["Center"]["Y"])
        col = (90, 60, 220) if p["Magic"] else (70, 140, 60)
        rr = max(p["Radius"] * PPM * ZOOM, 13)
        d.ellipse((x - rr, y - rr, x + rr, y + rr), fill=col + (230,), outline=(255, 255, 255, 255), width=3)
        d.text((x - 6, y - 12), str(i), font=f_mid, fill=(255, 255, 255, 255))
        dist = math.hypot(p["Center"]["X"] - tu, p["Center"]["Y"] - tv)
        tag = "마법" if p["Magic"] else "평범"
        lines = [f"{i}. {p['Label']}", f"{tag} · {KINDS.get(p['Kind'], p['Kind'])} · {dist:.0f} m · {p['Dwell']}"]
        w = max(d.textlength(t, font=f_mid) for t in lines)
        side = p.get("LabelSide", "right")
        if side == "up":
            lx, ly = x - w / 2, y - rr - 52
        elif side == "left":
            lx, ly = x - rr - 8 - w, y - 20
        else:
            lx, ly = x + rr + 8, y - 20
        d.rectangle((lx - 4, ly - 2, lx + w + 4, ly + 42), fill=(255, 255, 255, 210))
        d.text((lx, ly), lines[0], font=f_mid, fill=col + (255,))
        d.text((lx, ly + 21), lines[1], font=f_small, fill=(40, 40, 40, 255))

    # 범례
    d.rectangle((10, 10, 470, 108), fill=(255, 255, 255, 225), outline=(80, 80, 80, 255))
    d.text((20, 16), "탑 문턱 묶음 — 흥미지점 넷 (마법 2 · 평범 2)", font=f_big, fill=(20, 20, 20, 255))
    d.ellipse((22, 54, 38, 70), fill=(90, 60, 220, 255))
    d.text((44, 52), "마법", font=f_small, fill=(20, 20, 20, 255))
    d.ellipse((92, 54, 108, 70), fill=(70, 140, 60, 255))
    d.text((114, 52), "평범(손대면 마법 반응)", font=f_small, fill=(20, 20, 20, 255))
    d.line((22, 88, 60, 88), fill=(200, 40, 120, 255), width=4)
    d.text((66, 79), f"한 바퀴 동선 약 {total:.0f} m(달리기 약 {total / 5 / 60:.1f}분)", font=f_small, fill=(20, 20, 20, 255))
    d.text((img.width - 120, img.height - 26), "↑ 북   지도 m", font=f_small, fill=(20, 20, 20, 255))

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    img.save(OUT)
    print(json.dumps({"out": OUT, "size": img.size, "loop_m": round(total)}))


if __name__ == "__main__":
    main()
