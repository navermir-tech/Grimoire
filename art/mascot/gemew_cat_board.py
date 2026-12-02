"""젬냥 걸음 전 프레임 보드 — 위 줄 젬냥(옆 · 뒤 · 위), 아래 줄 같은 위상의 실제 고양이 프레임(메인 12-02 「똑같이」 견줌).

    python art/mascot/gemew_cat_board.py <젬냥 렌더 폴더> <동작> <프레임 수> <고양이 프레임 폴더> <결과.jpg>
        [--cat-cycle 34] [--cat-lh-td 15] [--gemew-lh-td 0.0] [--views side,back,top] [--tag g] [--title 글]
        [--gif <결과 앞머리>]   # 옆 보기 젬냥 | 고양이 나란히 GIF 실제 속도 · 1/4

- 젬냥 렌더는 pilot_render.py 꼴 이름(<tag>_Gemew_<동작>_<f>_<보기>.png).
- 위상 맞춤: 젬냥 왼뒷발 디딤 위상(--gemew-lh-td, rig_footfall json 의 LH 디딤 시작)과 고양이 왼뒷발 디딤 프레임(--cat-lh-td)을 0 으로 맞춰
  젬냥 프레임 f 의 위상 φ = f / 프레임 수 − 젬냥 디딤 → 고양이 프레임 round(디딤 + φ × 주기) mod 주기.
- 고양이 프레임은 남의 영상 캡처다 — 이 보드는 공유 노트에서 판정에만 쓰고 저장소 · 문서 사이트에는 올리지 않는다(도식만).
"""
import os
import sys

from PIL import Image, ImageDraw, ImageFont

argv = sys.argv[1:]
RD, ACT, NF, CD, OUT = argv[0], argv[1], int(argv[2]), argv[3], argv[4]


def opt(n, d):
    return argv[argv.index(n) + 1] if n in argv else d


CC = int(opt("--cat-cycle", "34"))
CTD = float(opt("--cat-lh-td", "15"))
GTD = float(opt("--gemew-lh-td", "0.0"))
VIEWS = opt("--views", "side,back,top").split(",")
TAG = opt("--tag", "g")
F = ImageFont.truetype("C:/Windows/Fonts/malgun.ttf", 13)
FB = ImageFont.truetype("C:/Windows/Fonts/malgunbd.ttf", 18)
cats = sorted(x for x in os.listdir(CD) if x.endswith(".png"))
cat_by_f = {int(x.rsplit("_f", 1)[1][:2]): os.path.join(CD, x) for x in cats}


def cat_frame(f):
    ph = (f / NF - GTD) % 1.0
    return int(round(CTD + ph * CC)) % CC, ph


def fit(p, W, H, bg=(255, 255, 255)):
    im = Image.open(p).convert("RGBA")
    c = Image.new("RGBA", im.size, bg + (255,))
    c.alpha_composite(im)
    im = c.convert("RGB")
    im.thumbnail((W, H))
    out = Image.new("RGB", (W, H), bg)
    out.paste(im, ((W - im.width) // 2, (H - im.height) // 2))
    return out


W = 170
rows = len(VIEWS) + 1
im = Image.new("RGB", (90 + W * NF, 60 + rows * W + 20), "white")
d = ImageDraw.Draw(im)
d.text((10, 8), opt("--title", f"젬냥 {ACT} 모든 프레임({NF} f · 24 fps) — 아래 줄 같은 위상 실제 고양이(왼뒷발 디딤 = 0)"), font=FB, fill=(0, 0, 0))
for j, v in enumerate(VIEWS + ["cat"]):
    d.text((6, 60 + j * W + W // 2), {"side": "옆", "back": "뒤", "top": "위", "front": "앞", "cat": "고양이"}.get(v, v), font=F, fill=(0, 0, 0))
for f in range(NF):
    x = 90 + f * W
    cf, ph = cat_frame(f)
    d.text((x + 4, 40), f"f{f} · φ {ph:.2f}", font=F, fill=(0, 0, 0))
    for j, v in enumerate(VIEWS):
        im.paste(fit(os.path.join(RD, f"{TAG}_Gemew_{ACT}_{f}_{v}.png"), W, W), (x, 60 + j * W))
    if cf in cat_by_f:
        im.paste(fit(cat_by_f[cf], W, W), (x, 60 + len(VIEWS) * W))
        d.text((x + 4, 60 + rows * W + 2), f"고양이 f{cf:02d}", font=F, fill=(90, 90, 90))
im.save(OUT, quality=86)
if opt("--gif", ""):
    fr = []
    for f in range(NF):
        cf, _ = cat_frame(f)
        a = fit(os.path.join(RD, f"{TAG}_Gemew_{ACT}_{f}_side.png"), 300, 300)
        b = fit(cat_by_f[cf], 300, 300) if cf in cat_by_f else Image.new("RGB", (300, 300), "white")
        c = Image.new("RGB", (600, 300), "white")
        c.paste(a, (0, 0))
        c.paste(b, (300, 0))
        fr.append(c)
    for spd, dur in (("1x", 42), ("quarter", 167)):
        fr[0].save(f"{opt('--gif', '')}-{spd}.gif", save_all=True, append_images=fr[1:], duration=dur, loop=0)
print("ok", OUT)
