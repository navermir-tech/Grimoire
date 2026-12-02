"""리깅 확인 맵 전 · 후 프레임(shoot_rig_gif.ps1)을 같은 자리끼리 나란히 이은 GIF 로 — docs/art/rigging-guide.md 「언리얼 전 · 후」.

    python -X utf8 Scripts/Creatures/make_rig_gif.py [--night] [--width 440] [--out docs/public/art/rigging]

Saved/RigCheck/frames/before[-night]/<자리>_<nn>.png 와 after[-night]/ 같은 이름을 왼쪽(전) · 오른쪽(후)으로 잇고 위에 이름표.
결과: <out>/ue-<자리>[-night].gif — 한 장 100 ms, 되풀이.
"""
import os
import sys
from collections import defaultdict

from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
NIGHT = "--night" in sys.argv
W = int(sys.argv[sys.argv.index("--width") + 1]) if "--width" in sys.argv else 440
OUT = sys.argv[sys.argv.index("--out") + 1] if "--out" in sys.argv else os.path.join(ROOT, "docs", "public", "art", "rigging")
suf = "-night" if NIGHT else ""
FR = os.path.join(ROOT, "Saved", "RigCheck", "frames")
os.makedirs(OUT, exist_ok=True)


def font(sz):
    for f in ("C:/Windows/Fonts/malgunbd.ttf", "C:/Windows/Fonts/malgun.ttf"):
        if os.path.exists(f):
            return ImageFont.truetype(f, sz)
    return ImageFont.load_default()


F = font(18)


def frames(tag):
    d = os.path.join(FR, tag + suf)
    out = defaultdict(list)
    if os.path.isdir(d):
        for fn in sorted(os.listdir(d)):
            if fn.endswith(".png"):
                out[fn.rsplit("_", 1)[0]].append(os.path.join(d, fn))
    return out


before, after = frames("before"), frames("after")
for name in sorted(set(before) | set(after)):
    b, a = before.get(name, []), after.get(name, [])
    n = max(len(b), len(a))
    if n == 0:
        continue
    seq = []
    for i in range(n):
        tiles = []
        for lst, label in ((b, "전"), (a, "후")):
            if lst:
                im = Image.open(lst[i % len(lst)]).convert("RGB")
                im = im.resize((W, int(im.height * W / im.width)), Image.LANCZOS)
            else:
                im = Image.new("RGB", (W, int(W * 9 / 16)), (40, 40, 40))
            d = ImageDraw.Draw(im)
            d.rectangle([0, 0, 64, 30], fill=(0, 0, 0))
            d.text((8, 3), label, fill=(255, 255, 255), font=F)
            tiles.append(im)
        h = max(t.height for t in tiles)
        frame = Image.new("RGB", (W * 2 + 6, h + 28), (255, 255, 255))
        ImageDraw.Draw(frame).text((8, 3), f"{name}{' (밤)' if NIGHT else ''}", fill=(0, 0, 0), font=F)
        for k, t in enumerate(tiles):
            frame.paste(t, (k * (W + 6), 28))
        seq.append(frame.convert("P", palette=Image.ADAPTIVE, colors=128))
    path = os.path.join(OUT, f"ue-{name}{suf}.gif")
    seq[0].save(path, save_all=True, append_images=seq[1:], duration=100, loop=0, optimize=True)
    print(f"[gif] {path} — 프레임 {n} · {os.path.getsize(path) // 1024} KB")
