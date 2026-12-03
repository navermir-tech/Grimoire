"""젬냥 걷기 ↔ 실제 고양이 견줌판(메인 12-02 2 차 보고 꼴) — gemew_render.py 의 EEVEE 렌더 폴더에서.

    python art/mascot/gemew_walk_board.py <렌더 폴더> <고양이 옆 프레임 폴더(5no0)> <고양이 앞 프레임 폴더(5yOI)> <결과 폴더> [--frames 26]
        [--gemew-lh-td 0] [--cat-lh-td 15] [--cat-cycle 34] [--scale 0.5] [--act Walk]   (고양이 앞 폴더 "-" = 앞 GIF 없음)

만드는 것(<결과 폴더>):
- walk-8phase.jpg: 맨 앞 칸 가만히 자세, 그 옆 젬냥 8 단계(옆, 다리 높이 수평 카메라), 바로 아래 같은 단계 실제 고양이 — 같은 축척(1 cm = 8.6 px × scale:
  고양이 영상 프레임의 다리 높이로 맞춘 젬냥 렌더 860 px/m).
- walk-all-frames.jpg: 모든 프레임 옆 · 앞 · 뒤 · 위 + 같은 위상 고양이 옆.
- walk-side-{1x,quarter}.gif · walk-front-{1x,quarter}.gif: 젬냥 | 고양이 나란히(실제 속도 · 1/4).
위상 맞춤: 젬냥 왼뒷발 디딤(--gemew-lh-td) = 고양이 왼뒷발 디딤(옆 5no0 f15, 34 f 주기). 앞 보기 고양이(5yOI 성묘, 0.2 s 간격 · 주기 3.4 s 영상)는
오른앞발 디딤(영상 6.6 s) = 젬냥 위상 0.68.
고양이 프레임은 남의 영상 — 결과는 공유 노트에만 둔다(저장소 · 문서 사이트에 올리지 않음).
"""
import os
import sys

from PIL import Image, ImageDraw, ImageFont

argv = sys.argv[1:]
RD, CSIDE, CFRONT, OUT = argv[:4]


def opt(n, d):
    return argv[argv.index(n) + 1] if n in argv else d


NF = int(opt("--frames", "26"))
ACT = opt("--act", "Walk")
NAME = ACT.lower()
GTD = float(opt("--gemew-lh-td", "0"))
CTD = int(opt("--cat-lh-td", "15"))
CC = int(opt("--cat-cycle", "34"))
SC = float(opt("--scale", "0.5"))
os.makedirs(OUT, exist_ok=True)
F = ImageFont.truetype("C:/Windows/Fonts/malgun.ttf", 15)
FB = ImageFont.truetype("C:/Windows/Fonts/malgunbd.ttf", 20)
import re
cat_side = {int(m.group(1)): os.path.join(CSIDE, x) for x in os.listdir(CSIDE) if x.endswith(".png") for m in [re.search(r"_f(\d+)", x)] if m}
cat_front = sorted((float(x.split("_v")[1][:-4]), os.path.join(CFRONT, x)) for x in os.listdir(CFRONT) if x.startswith("5yOI_v") and x.endswith(".png")) if CFRONT != "-" else []


def g(tag, act, f, view):
    return Image.open(os.path.join(RD, f"{tag}_Gemew_{act}_{f}_{view}.png")).convert("RGB")


def white(im):
    im = im.convert("RGBA")
    if "--cat-flip" in argv:  # 고양이가 왼쪽을 보는 영상 — 젬냥처럼 오른쪽을 보게
        im = im.transpose(Image.FLIP_LEFT_RIGHT)
    c = Image.new("RGBA", im.size, (255, 255, 255, 255))
    c.alpha_composite(im)
    return c.convert("RGB")


def ph_of(f):
    return (f / NF - GTD) % 1.0


def cat_side_frame(f):
    """왼뒷발 디딤 프레임부터 한 주기 안의 고양이 프레임(없으면 한 주기 앞 · 뒤로 접음 — 프레임 번호가 0 부터가 아닌 영상)."""
    k = CTD + int(round(ph_of(f) * CC)) % CC
    for cand in (k, k - CC, k + CC):
        if cand in cat_side:
            return cand
    return min(cat_side, key=lambda x: abs(x - k))


def cat_front_img(f):
    v = 6.6 + (ph_of(f) - 0.68) * 3.4
    lo, hi = cat_front[0][0], cat_front[-1][0]
    while v < lo:
        v += 3.4
    while v > hi + 0.1:
        v -= 3.4
    return white(Image.open(min(cat_front, key=lambda t: abs(t[0] - v))[1]))


def sc(im, k=SC):
    return im.resize((int(im.width * k), int(im.height * k)), Image.LANCZOS)


# 1) 8 단계
cols = [("가만히", None)] + [(f"{k}/8", round(k * NF / 8) % NF) for k in range(8)]
gw, gh = sc(g("s", ACT, 0, "side")).size
cw_, ch_ = sc(white(Image.open(cat_side[CTD]))).size
W = gw
im = Image.new("RGB", (W * len(cols), 40 + gh + ch_ + 30), "white")
d = ImageDraw.Draw(im)
for i, (lab, f) in enumerate(cols):
    x = i * W
    if f is None:
        im.paste(sc(g("s", "Idle", 0, "side")), (x, 40))
        d.text((x + 6, 8), "가만히 자세(Idle f0)", font=FB, fill=(0, 0, 0))
        continue
    im.paste(sc(g("s", ACT, f, "side")), (x, 40))
    cf = cat_side_frame(f)
    im.paste(sc(white(Image.open(cat_side[cf]))), (x + (W - cw_) // 2, 40 + gh))
    d.text((x + 6, 8), f"{lab} · 젬냥 f{f} · 고양이 f{cf:02d}", font=FB, fill=(0, 0, 0))
d.text((6, 40 + gh + ch_ + 6), f"위: 젬냥(EEVEE · 다리 높이 수평 카메라 · 고양이와 같은 축척 1 cm ≈ 8.6 px) · 아래: 실제 고양이 {opt('--cat-name', '5no0')} 같은 단계(왼뒷발 디딤 = 0)", font=F, fill=(60, 60, 60))
im.save(os.path.join(OUT, f"{NAME}-8phase.jpg"), quality=88)

# 2) 모든 프레임
K = 0.32
views = [("side", "s", "옆"), ("front", "f", "앞"), ("back", "f", "뒤"), ("top", "t", "위")]
cell = {v: sc(g(t, ACT, 0, v), K).size for v, t, _ in views}
cw2 = max(c[0] for c in cell.values())
rows_h = [cell[v][1] for v, _, _ in views] + [int(cell["side"][1] * 0.8)]
im = Image.new("RGB", (60 + cw2 * NF, 40 + sum(rows_h) + 10), "white")
d = ImageDraw.Draw(im)
d.text((6, 6), f"젬냥 {ACT} 모든 프레임({NF} f · 24 fps) — 옆 · 앞 · 뒤 · 위, 아래 줄 같은 위상 실제 고양이(왼뒷발 디딤 = 0)", font=FB, fill=(0, 0, 0))
for f in range(NF):
    x = 60 + f * cw2
    y = 40
    d.text((x + 4, 24), f"f{f} φ{ph_of(f):.2f}", font=F, fill=(0, 0, 0))
    for (v, t, lab), h in zip(views, rows_h):
        p = sc(g(t, ACT, f, v), K)
        im.paste(p, (x + (cw2 - p.width) // 2, y))
        if f == 0:
            d.text((6, y + h // 2), lab, font=FB, fill=(0, 0, 0))
        y += h
    c = sc(white(Image.open(cat_side[cat_side_frame(f)])), K * 0.8 * 1.0)
    im.paste(c, (x + (cw2 - c.width) // 2, y))
    if f == 0:
        d.text((6, y + rows_h[-1] // 2), "고양이", font=FB, fill=(0, 0, 0))
im.save(os.path.join(OUT, f"{NAME}-all-frames.jpg"), quality=86)

# 3) GIF
for v, t in (("side", "s"), ("front", "f")):
    if v == "front" and not cat_front:
        continue
    fr = []
    for f in range(NF):
        a = sc(g(t, ACT, f, v), 0.5)
        b = sc(white(Image.open(cat_side[cat_side_frame(f)])), 0.5) if v == "side" else cat_front_img(f)
        if v == "front":
            b.thumbnail((a.width, a.height))
        c = Image.new("RGB", (a.width + b.width, max(a.height, b.height)), "white")
        c.paste(a, (0, 0))
        c.paste(b, (a.width, c.height - b.height))
        dd = ImageDraw.Draw(c)
        dd.text((6, 6), f"젬냥 f{f}", font=F, fill=(0, 0, 0))
        dd.text((a.width + 6, 6), "고양이", font=F, fill=(0, 0, 0))
        fr.append(c.convert("P", palette=Image.ADAPTIVE, colors=128))
    for spd, dur in (("1x", 42), ("quarter", 167)):
        fr[0].save(os.path.join(OUT, f"{NAME}-{v}-{spd}.gif"), save_all=True, append_images=fr[1:], duration=dur, loop=0)
print("[board] 끝", OUT)
