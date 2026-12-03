"""젬냥 런타임 꼬리 GIF(QA-GEM) — shoot_gemew_tail.ps1 프레임을 옆 | 위 | 게임 카메라로 나란히, 1 배 · 1/4 속도.
장면: ground(출발 → 90° 돌기 → 급정지) · fly(날다 90° 기울여 돌기).

    python -X utf8 Scripts/Companion/make_gemew_tail_gif.py [--tag tail] [--width 300] [--out docs/public/qa]

결과: <out>/gemew-tail-<장면>.gif · gemew-tail-<장면>-slow.gif(한 장 = 게임 1/15 초, 느린 것은 네 배).
"""
import glob
import os
import sys

from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
argv = sys.argv[1:]


def opt(name, default):
    return argv[argv.index(name) + 1] if name in argv else default


W = int(opt("--width", "300"))
OUT = opt("--out", os.path.join(ROOT, "docs", "public", "qa"))
FR = os.path.join(ROOT, "Saved", "GemewGait", opt("--tag", "tail"))
F = ImageFont.truetype("C:/Windows/Fonts/malgunbd.ttf", 13)
VIEWS = [("Side", "옆"), ("Top", "바로 위"), ("Back", "뒤 위(게임 카메라)")]
SCENES = [("ground", "출발 → 달리며 90° 돌기 → 급정지"), ("fly", "날다 90° 기울여 돌기")]
CROP = (190, 40, 770, 520)
os.makedirs(OUT, exist_ok=True)

for scene, title in SCENES:
    files = [sorted(glob.glob(os.path.join(FR, f"{scene}_{v}_*.png"))) for v, _ in VIEWS]
    n = min(map(len, files))
    if not n:
        print(f"[건너뜀] {scene} — 프레임 없음")
        continue
    boards = []
    for i in range(n):
        tiles = [Image.open(f[i]).convert("RGB").crop(CROP) for f in files]
        h = round(tiles[0].height * W / tiles[0].width)
        board = Image.new("RGB", (W * 3 + 8, h + 44), (0, 0, 0))
        d = ImageDraw.Draw(board)
        for k, t in enumerate(tiles):
            board.paste(t.resize((W, h), Image.LANCZOS), (k * (W + 4), 44))
            d.text((k * (W + 4) + 6, 24), VIEWS[k][1], font=F, fill=(255, 255, 255))
        text = f"{title} · {i / 15:.2f} s"
        d.text((6, 2), text, font=F, fill=(255, 220, 120))
        boards.append(board)
    for name, ms in ((f"gemew-tail-{scene}", 70), (f"gemew-tail-{scene}-slow", 270)):
        pal = boards[n // 2].quantize(96)
        out = [b.quantize(96, palette=pal, dither=Image.Dither.NONE) for b in boards]
        path = os.path.join(OUT, name + ".gif")
        out[0].save(path, save_all=True, append_images=out[1:], duration=ms, loop=0, optimize=True)
        print(f"{path} {n} 장 {os.path.getsize(path) / 1e6:.1f} MB")
