"""QA-RIG-071 — 깃 날개 · 몸 밝기 견줌(docs/qa/rigging.md). Scripts/Creatures/shoot_rig_light.ps1 가 찍은 그림을 읽는다.
새 가림: 바닥(밝고 무채) · 지평선 검은 띠(휘도 0.05 밑) · 하늘(지평선 위) · 금빛 무늬(채도 높은 주황) · 플레이어(오른쪽 띠) · 그림자(아래 띠)를 뺀 어두운 화소.
몸 = --body 상자 안 새 화소, 날개 = 상자 밖 새 화소(머리 상자 --head 는 뺌). 프레임마다 두 중앙 휘도(0~255, Rec.709)와 비(날개 / 몸).
  python Scripts/Creatures/rig_light_metrics.py Saved/RigCheck/light/before [Saved/RigCheck/light/after] [--debug out.png]
출력: 시각(t30 · t45 · t60)마다 비의 중앙 · 최대(그 프레임 — 날개 화소가 --minwing 몫 넘는 프레임만), 그리고 내리침 끝 프레임(날개 화소가 가장 낮게 내려간 프레임) 값, 가장 밝은 날개 프레임의 날개 ÷ 주기 몸 중앙(몸 상자를 날개가 가리는 프레임에도 맞는 값 — QA-RIG-071 판정에 쓴다)."""
import argparse
import glob
import os
import re
from collections import defaultdict

import numpy as np
from PIL import Image

ap = argparse.ArgumentParser()
ap.add_argument("dirs", nargs="+")
ap.add_argument("--body", default="700,370,960,450", help="몸 상자 x0,y0,x1,y1 (1280x720 기준)")
ap.add_argument("--head", default="960,270,1080,370")
ap.add_argument("--player", type=int, default=1100, help="이 x 오른쪽은 플레이어 — 날개 끝(위 260 줄 위)만 셈")
ap.add_argument("--horizon", type=int, default=150)
ap.add_argument("--shadow", type=int, default=600)
ap.add_argument("--debug", default=None)
ap.add_argument("--minwing", type=float, default=0.3, help="최대 비는 날개 화소가 그 주기 최대의 이 몫 넘는 프레임만(옆날 프레임은 가장자리 섞인 화소뿐)")
a = ap.parse_args()
BX = [int(v) for v in a.body.split(",")]
HX = [int(v) for v in a.head.split(",")]


def masks(im):
    f = im.astype(np.float32) / 255.0
    r, g, b = f[..., 0], f[..., 1], f[..., 2]
    mx, mn = f.max(-1), f.min(-1)
    sat = (mx - mn) / np.maximum(mx, 1e-6)
    lum = 0.2126 * r + 0.7152 * g + 0.0722 * b
    h, w = lum.shape
    yy, xx = np.mgrid[0:h, 0:w]
    ground = (lum > 0.62) & (sat < 0.12)
    gold = (sat > 0.45) & (r > g) & (g > b)
    bird = ~ground & ~gold & (yy > a.horizon) & (yy < a.shadow) & (lum < 0.6) & (lum > 0.05)   # 0.05 밑 = 지평선 검은 띠
    bird &= ~((xx > a.player) & (yy > 260))
    bird &= ~(sat > 0.25) | (lum < 0.25)   # 그림자 · 하늘빛 파랑 빼기
    body = bird & (xx >= BX[0]) & (xx < BX[2]) & (yy >= BX[1]) & (yy < BX[3])
    head = (xx >= HX[0]) & (xx < HX[2]) & (yy >= HX[1]) & (yy < HX[3])
    wing = bird & ~body & ~head
    return lum * 255, body, wing, yy


for d in a.dirs:
    fs = sorted(glob.glob(os.path.join(d, "t*_*.png")))
    by = defaultdict(list)
    for p in fs:
        m = re.match(r"t(\d+)_(\d+)\.png", os.path.basename(p))
        im = np.asarray(Image.open(p).convert("RGB"))
        lum, body, wing, yy = masks(im)
        if body.sum() < 200 or wing.sum() < 200:
            continue
        lb, lw = float(np.median(lum[body])), float(np.median(lum[wing]))
        low = float(np.percentile(yy[wing], 95))   # 날개 아래 끝 줄
        by[m.group(1)].append((int(m.group(2)), lb, lw, lw / max(lb, 1e-3), low, int(wing.sum())))
        if a.debug and m.group(1) == "45" and int(m.group(2)) == 20:
            o = im.copy()
            o[body] = (o[body] * 0.5 + np.array([255, 0, 0]) * 0.5).astype(np.uint8)
            o[wing] = (o[wing] * 0.5 + np.array([0, 120, 255]) * 0.5).astype(np.uint8)
            Image.fromarray(o).save(a.debug.replace(".png", f"-{os.path.basename(os.path.normpath(d))}.png"))
    print(f"[빛] {d}")
    for t, rows in sorted(by.items()):
        rs = np.array([r[3] for r in rows])
        k = max(rows, key=lambda r: r[4])
        big = max(r[5] for r in rows)
        mx = max((r for r in rows if r[5] >= a.minwing * big), key=lambda r: r[3])
        bm = float(np.median([r[1] for r in rows]))
        hw = max(rows, key=lambda r: r[2])
        print(f"[빛]  해 {int(t) / 100:.2f}: 프레임 {len(rows)} · 몸 {bm:.1f} · 날개 {np.median([r[2] for r in rows]):.1f} · 비 중앙 {np.median(rs):.2f} · 최대 {mx[3]:.2f}(f{mx[0]}) · 내리침 끝 f{k[0]} 몸 {k[1]:.1f} 날개 {k[2]:.1f} 비 {k[3]:.2f} · 가장 밝은 날개 f{hw[0]} {hw[2]:.1f} ÷ 주기 몸 {bm:.1f} = {hw[2] / bm:.2f}")
