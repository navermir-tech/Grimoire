"""실제 영상 프레임 | 우리 동작 — 단계별 판 · 모든 프레임 판(blender_wing_compare.py 의 폴더 → 그림, 블렌더 없이).

    python art/tools/wing_compare_board.py <폴더> <out.jpg> --action wingflap --all front [--cols 10]          # 모든 프레임(날개 끝 길을 겹쳐 그림)
    python art/tools/wing_compare_board.py <폴더> <out.jpg> --action wingflap --stages stages.json             # 단계별 실제 | 우리

stages.json: {"stages": [{"name": "내리침 가운데", "frame": 14, "refs": {"front": "ref/a.jpg", "side": "ref/b.jpg"}}, …]}
- "frame" 대신 "t"(동작 0 ~ 1 몫)도 된다. refs 는 stages.json 기준 상대 경로, 없는 보기는 빈 칸.
- 우리 칸: 지금 프레임의 어깨 → 팔꿈치 → 손목 → 끝 줄, 그때까지 온 날개 끝 길(노랑 왼쪽 · 하늘 오른쪽).
"""
import json
import os
import sys
from PIL import Image, ImageDraw, ImageFont

a = sys.argv[1:]
D, OUT = a[0], a[1]


def opt(n, d):
    return a[a.index(n) + 1] if n in a else d


ACT = opt("--action", "wingflap")
I = json.load(open(os.path.join(D, f"{ACT}.json"), encoding="utf-8"))
N = len(I["frames"])
FONT = ImageFont.truetype("malgun.ttf", 18)
COL = {"L": (255, 210, 0), "R": (0, 190, 255)}


def ours(view, k, w, bones=True):
    im = Image.open(os.path.join(D, f"{ACT}_{view}_{I['frames'][k]:03d}.png")).convert("RGB")
    dr = ImageDraw.Draw(im)
    J = I["views"][view]["joints"]
    for s in ("L", "R"):
        tip = [tuple(J[i][s][3]) for i in range(k + 1)]
        if len(tip) > 1:
            dr.line(tip, fill=COL[s], width=2)
        if bones:
            q = [tuple(p) for p in J[k][s]]
            dr.line(q, fill=(230, 30, 30), width=2)
            for p in q:
                dr.ellipse([p[0] - 3, p[1] - 3, p[0] + 3, p[1] + 3], fill=(230, 30, 30))
    return im.resize((w, w), Image.LANCZOS)


def fit(path, w):
    c = Image.new("RGB", (w, w), (40, 40, 40))
    if path and os.path.exists(path):
        im = Image.open(path).convert("RGB")
        im.thumbnail((w, w), Image.LANCZOS)
        c.paste(im, ((w - im.width) // 2, (w - im.height) // 2))
    else:
        ImageDraw.Draw(c).text((10, w // 2), "기준 그림 없음", fill=(160, 160, 160), font=FONT)
    return c


if "--all" in a:
    v, cols, w = opt("--all", "front"), int(opt("--cols", "10")), int(opt("--w", "260"))
    rows = (N + cols - 1) // cols
    B = Image.new("RGB", (cols * w, rows * w), (20, 20, 20))
    for k in range(N):
        im = ours(v, k, w)
        ImageDraw.Draw(im).text((4, 2), f"f{I['frames'][k]}", fill=(0, 0, 0), font=FONT)
        B.paste(im, ((k % cols) * w, (k // cols) * w))
else:
    p = opt("--stages", "")
    S, base, w = json.load(open(p, encoding="utf-8"))["stages"], os.path.dirname(os.path.abspath(p)), int(opt("--w", "360"))
    views = list(I["views"])
    views = [v for v in views if any(v in s.get("refs", {}) for s in S)] or views
    B = Image.new("RGB", (2 * w * len(views), (w + 30) * len(S)), (20, 20, 20))
    dr = ImageDraw.Draw(B)
    for r, s in enumerate(S):
        f = s["frame"] if "frame" in s else s["t"] * I["frames"][-1]
        k = min(range(N), key=lambda i: abs(I["frames"][i] - f))
        for c, v in enumerate(views):
            ref = s.get("refs", {}).get(v)
            y = r * (w + 30)
            dr.text((2 * c * w + 6, y + 4), f"{s['name']} · {v} — 실제 | 우리 f{I['frames'][k]}", fill=(255, 255, 255), font=FONT)
            B.paste(fit(os.path.join(base, ref) if ref else None, w), (2 * c * w, y + 30))
            B.paste(ours(v, k, w), ((2 * c + 1) * w, y + 30))
B.save(OUT, quality=90)
print(OUT, B.size)
