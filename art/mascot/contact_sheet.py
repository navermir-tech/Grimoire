"""gemew_rig_check.py 낱장(shots.json)을 접촉 시트 한 장으로 — 행 = 자세 · 프레임, 열 = 각도.

    python art/mascot/contact_sheet.py <낱장 폴더> [열 수 — 기본 = 각도 수]
"""
import json
import os
import shutil
import sys

from PIL import Image, ImageDraw, ImageFont

tmp = sys.argv[1]
m = json.load(open(os.path.join(tmp, "shots.json"), encoding="utf-8"))
cols, size, shots = m["cols"], m["size"], m["shots"]
if len(sys.argv) > 2:
    cols = int(sys.argv[2])
rows = (len(shots) + cols - 1) // cols
sheet = Image.new("RGB", (cols * size, rows * size), (40, 40, 40))
d = ImageDraw.Draw(sheet)
try:
    font = ImageFont.truetype("C:/Windows/Fonts/malgun.ttf", max(12, size // 26))
except OSError:
    font = ImageFont.load_default()
for i, (label, view, path) in enumerate(shots):
    r, c = divmod(i, cols)
    sheet.paste(Image.open(path).convert("RGB"), (c * size, r * size))
    d.text((c * size + 6, r * size + 4), f"{label} · {view}", fill=(255, 240, 120), font=font)
sheet.save(m["dst"], quality=88)
if "--keep" not in sys.argv:
    shutil.rmtree(tmp, ignore_errors=True)
print("저장", m["dst"])
