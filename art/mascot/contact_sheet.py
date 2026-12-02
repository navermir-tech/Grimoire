"""gemew_rig_check.py 낱장(shots.json)을 접촉 시트 한 장으로 — 행 = 자세 · 프레임, 열 = 각도.

    python art/mascot/contact_sheet.py <낱장 폴더> [열 수 — 기본 = 각도 수] [--gif <결과.gif> [--fps 12]]

--gif: 자세(프레임)마다 각도들을 가로로 이은 것을 한 장면으로 한 움직이는 GIF(동작 프레임 띠 — action:<이름>:0,1,2,… 로 찍은 낱장).
"""
import json
import os
import shutil
import sys

from PIL import Image, ImageDraw, ImageFont

tmp = sys.argv[1]
m = json.load(open(os.path.join(tmp, "shots.json"), encoding="utf-8"))
cols, size, shots = m["cols"], m["size"], m["shots"]
if len(sys.argv) > 2 and sys.argv[2].isdigit():
    cols = int(sys.argv[2])
if "--gif" in sys.argv:
    out = sys.argv[sys.argv.index("--gif") + 1]
    fps = float(sys.argv[sys.argv.index("--fps") + 1]) if "--fps" in sys.argv else 12.0
    views = m["cols"]
    frames = []
    for r in range(0, len(shots), views):
        row = [Image.open(p_).convert("RGB") for _, _, p_ in shots[r:r + views]]
        fr = Image.new("RGB", (size * len(row), size), (40, 40, 40))
        for c_, im in enumerate(row):
            fr.paste(im, (c_ * size, 0))
        frames.append(fr.quantize(colors=200, method=Image.Quantize.MEDIANCUT))
    frames[0].save(out, save_all=True, append_images=frames[1:], duration=int(1000 / fps), loop=0, optimize=True)
    print("GIF", out, len(frames), "장면")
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
