"""네발 걸음 5 판 — 리깅 확인 맵 프레임(shoot_rig_gif.ps1 -Tag g5)을 종마다 「보통 걷기 | 느린 걷기」(검은 개는 게임 트롯도) 나란히 GIF 로.
docs/art/rigging-guide.md 「네발 걸음」.

    python -X utf8 Scripts/Creatures/make_gait_gif.py [--tag g5] [--night] [--width 400] [--out docs/public/art/rigging]

결과: <out>/gait5-<종>[-night].gif — 한 장 100 ms, 되풀이.
"""
import os
import sys

from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
argv = sys.argv[1:]


def opt(name, default):
    return argv[argv.index(name) + 1] if name in argv else default


TAG = opt("--tag", "g5") + ("-night" if "--night" in argv else "")
W = int(opt("--width", "400"))
OUT = opt("--out", os.path.join(ROOT, "docs", "public", "art", "rigging"))
FR = os.path.join(ROOT, "Saved", "RigCheck", "frames", TAG)
F = ImageFont.truetype("C:/Windows/Fonts/malgunbd.ttf", 16)
SPECIES = [("BlackDog", [("BlackDogWalk", "게임 걷기 = 트롯 150"), ("BlackDogWalkN", "보통 걷기"), ("BlackDogWalkSlow", "느린 걷기")]),
           ("Fox", [("FoxWalk", "보통 걷기"), ("FoxWalkSlow", "느린 걷기")]),
           ("Jackalope", [("JackalopeWalk", "보통 걷기"), ("JackalopeWalkSlow", "느린 걷기")])] + \
          [(n, [(f"{n}Walk", "보통 걷기"), (f"{n}WalkSlow", "느린 걷기")]) for n in ("Baku", "DryadStag", "KudaFox", "Raiju", "Otso", "HiisiTortoise", "Afanc")]
os.makedirs(OUT, exist_ok=True)
for sp, cols in SPECIES:
    frames = []
    for i in range(10):
        ims = []
        for st, lab in cols:
            p = os.path.join(FR, f"{st}_{i:02d}.png")
            ims.append((Image.open(p).convert("RGB") if os.path.exists(p) else None, lab))
        if not any(im for im, _ in ims):
            continue
        h = next(int(im.height * W / im.width) for im, _ in ims if im)
        out = Image.new("RGB", (W * len(cols), h + 24), "white")
        d = ImageDraw.Draw(out)
        for j, (im, lab) in enumerate(ims):
            if im:
                out.paste(im.resize((W, h)), (j * W, 24))
            d.text((j * W + 6, 3), f"{sp} — {lab}", fill="black", font=F)
        frames.append(out.convert("P", palette=Image.ADAPTIVE, colors=96))
    if frames:
        name = os.path.join(OUT, f"gait5-{sp}{'-night' if 'night' in TAG else ''}.gif")
        frames[0].save(name, save_all=True, append_images=frames[1:], duration=100, loop=0)
        print(f"[gait_gif] {name} · {len(frames)} 장")
