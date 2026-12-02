"""젬냥 걸음 · 날아 따라가기 전 · 후 GIF(Q360 속도 사다리) — shoot_gemew_gait.ps1 -Tag before / after 프레임을 나란히.
docs/systems/companion 「확인」.

    python -X utf8 Scripts/Companion/make_gemew_gait_gif.py [--width 480] [--out docs/public/qa]

결과: <out>/gemew-gait-<장면>.gif(전 | 후, 게임 0.1 초 = 한 장 100 ms — 물어 오기는 0.2 초 = 200 ms).
"""
import glob
import os
import sys

from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
argv = sys.argv[1:]


def opt(name, default):
    return argv[argv.index(name) + 1] if name in argv else default


W = int(opt("--width", "320"))
COLORS = int(opt("--colors", "64"))
# 젬냥 따라가는 카메라라 젬냥은 가운데 — 가운데만 잘라(960 × 540 중 600 × 440 — 날 때 위까지) 크기를 줄인다(문서 그림은 LFS 가 아니다)
CROP = (180, 0, 780, 440)
OUT = opt("--out", os.path.join(ROOT, "docs", "public", "qa"))
FR = os.path.join(ROOT, "Saved", "GemewGait")
F = ImageFont.truetype("C:/Windows/Fonts/malgunbd.ttf", 13)
# 장면 → (이름, 한 장 ms = 게임 시간, 프레임 거르기) — 발 밀림을 보는 장면(달리기 · 짧게 몇 걸음)은 0.1 초 그대로
SCENES = [
    ("walk", "서 있다 주인이 걷기 시작(500)", 200, 2),
    ("run", "주인 달리기(800)", 100, 1),
    ("stop", "주인 멈춤 → 맴돌다 내려앉음", 200, 2),
    ("short", "짧게 몇 걸음(2.25 m × 3)", 100, 1),
    ("fetch", "물어 오기", 400, 2),
]
SIDES = [("before", "전 — 지금 main"), ("after", "후 — 사다리 · 날아 따라감")]
os.makedirs(OUT, exist_ok=True)


def label(img, text, sub):
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, img.width, 24], fill=(0, 0, 0))
    d.text((6, 3), text, font=F, fill=(255, 255, 255))
    if sub:
        w = d.textlength(sub, font=F)
        d.text((img.width - w - 6, 3), sub, font=F, fill=(255, 220, 120))


for scene, title, ms, every in SCENES:
    sides = []
    for tag, name in SIDES:
        files = sorted(glob.glob(os.path.join(FR, tag, f"{scene}_*.png")))[::every]
        sides.append((name, files))
    n = min(len(f) for _, f in sides)
    if n == 0:
        print(f"[건너뜀] {scene} — 프레임 없음({', '.join(f'{t}:{len(f)}' for (t, _), (_, f) in zip(SIDES, sides))})")
        continue
    frames = []
    for i in range(n):
        tiles = []
        for name, files in sides:
            im = Image.open(files[i]).convert("RGB").crop(CROP)
            im = im.resize((W, round(im.height * W / im.width)), Image.LANCZOS)
            label(im, name, f"{i * ms / 1000:.1f} s")
            tiles.append(im)
        board = Image.new("RGB", (W * len(tiles) + 4 * (len(tiles) - 1), tiles[0].height), (20, 20, 20))
        for k, t in enumerate(tiles):
            board.paste(t, (k * (W + 4), 0))
        head = Image.new("RGB", (board.width, 22), (0, 0, 0))
        ImageDraw.Draw(head).text((6, 2), title, font=F, fill=(255, 220, 120))
        full = Image.new("RGB", (board.width, board.height + 22))
        full.paste(head, (0, 0))
        full.paste(board, (0, 22))
        board = full
        frames.append(board.quantize(colors=COLORS, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE))
    path = os.path.join(OUT, f"gemew-gait-{scene}.gif")
    frames[0].save(path, save_all=True, append_images=frames[1:], duration=ms, loop=0, optimize=True)
    print(f"{path} — {n} 장 · {os.path.getsize(path) / 1e6:.1f} MB")
