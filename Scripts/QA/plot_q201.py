# Q201 위에서 본 그림(2026-12-01): 블록아웃 꽃밭을 지운 자리 · 남긴 돌담 밑 꽃 · D27 색 꽃밭 30 띠를 지도 위에 찍는다.
#   python Scripts/QA/plot_q201.py   → docs/public/qa/q201-flowers-map.png
# 읽는 것: Saved/Q201/report.json(remove_blockout_flowers.py) · Saved/MeadowPlace/report.json(D27 자리 — 있으면)
import json
import os

from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
R = json.load(open(os.path.join(ROOT, "Saved", "Q201", "report.json"), encoding="utf-8"))
MEADOW = os.path.join(ROOT, "Saved", "MeadowPlace", "report.json")
OUT = os.path.join(ROOT, "docs", "public", "qa", "q201-flowers-map.png")

pts = R["removed"] + R["kept_wall"] + R["kept_other"]
d27 = []
if os.path.exists(MEADOW):
    d27 = [(p["x"], p["y"]) for p in json.load(open(MEADOW, encoding="utf-8"))["placed"] if p.get("id") == "D27"]
xs = [p[0] for p in pts] + [p[0] for p in d27] + [0]
ys = [p[1] for p in pts] + [p[1] for p in d27] + [0]
x0, x1, y0, y1 = min(xs) - 3000, max(xs) + 3000, min(ys) - 3000, max(ys) + 3000
W = 1400
H = int(W * (x1 - x0) / (y1 - y0))
img = Image.new("RGB", (W, H), (34, 52, 30))
d = ImageDraw.Draw(img)


def to_px(x, y):        # 위 = 북(+X), 오른쪽 = 동(+Y)
    return (y - y0) / (y1 - y0) * W, (x1 - x) / (x1 - x0) * H


def dot(p, r, col):
    u, v = to_px(*p)
    d.ellipse((u - r, v - r, u + r, v + r), fill=col)


for p in R["removed"]:
    dot(p, 2.5, (235, 70, 60))
for p in R["kept_wall"]:
    dot(p, 2.5, (240, 220, 120))
for p in R["kept_other"]:
    dot(p, 2, (150, 200, 255))
for p in d27:
    dot(p, 3, (255, 140, 220))
for c in R["patches"]:
    u, v = to_px(c["x"], c["y"])
    d.ellipse((u - 14, v - 14, u + 14, v + 14), outline=(235, 70, 60), width=2)
u, v = to_px(0, 0)
d.rectangle((u - 7, v - 7, u + 7, v + 7), fill=(255, 255, 255))
try:
    font = ImageFont.truetype("malgun.ttf", 22)
except OSError:
    font = ImageFont.load_default()
legend = [((235, 70, 60), f"지운 블록아웃 꽃밭 {len(R['patches'])} 곳(꽃 {len(R['removed'])})"), ((240, 220, 120), f"남긴 돌담 밑 꽃 {len(R['kept_wall'])}"),
          ((150, 200, 255), f"남긴 그 밖 한두 포기 {len(R['kept_other'])}"), ((255, 140, 220), "D27 색 꽃밭 띠(표본)"), ((255, 255, 255), "마법탑")]
for i, (col, text) in enumerate(legend):
    d.rectangle((16, 16 + i * 30, 34, 34 + i * 30), fill=col)
    d.text((44, 12 + i * 30), text, fill=(240, 240, 235), font=font)
img.save(OUT)
print(OUT, W, H)
