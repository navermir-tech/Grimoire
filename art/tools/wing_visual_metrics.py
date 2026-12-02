"""날개 보이는 모습 검사 ⑫ · ⑬ · ⑭(메인 9 차 판정 — 손목 · 끝 두 점만 보면 그 사이 날개가 튀어도 통과했다).

    python art/tools/wing_visual_metrics.py <dump.npz> [--reverse] [--open-end N] [--plot out.png] [--label 이름]

⑫ 세 보기(앞 · 옆 · 3/4) 한쪽 날개 실루엣 넓이(m²): 펴는 동안 앞 프레임보다 5 % 넘게 준 프레임 0(--reverse = 접기 — 늘어난 프레임 0).
⑬ 가는 정도 = 평균 폭 = 넓이 ÷ 긴 축 길이(m — 실루엣 칸의 주성분 축 위 폭): 다 접힌 자세와 끝 자세 가운데 좁은 쪽보다 2 % 넘게 좁은 사이 프레임 0.
   (메인이 적은 4π · 넓이 ÷ 둘레² 는 펴진 날개가 길어서 넓은 판이어도 접힌 덩어리보다 낮게 나와 모든 펴진 프레임을 잡았다 — 가는 선 · 날 · 「T」는 평균 폭으로 잡힌다)
⑭ 깃 카드 법선이 이웃 프레임 사이 40° 넘게 돈 카드 수(프레임마다).
--open-end N: 펴기 구간 끝 프레임(그 뒤 치기는 ⑫ · ⑬ 에서 뺌).
"""
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

argv = sys.argv[1:]
D = np.load(argv[0])


def opt(n, d):
    return argv[argv.index(n) + 1] if n in argv else d


REV = "--reverse" in argv
frames = list(D["frames"])
END = int(opt("--open-end", str(frames[-1])))
RES = 0.01  # 칸 1 cm
LABEL = opt("--label", "")


def raster(tri):
    lo = tri.reshape(-1, 2).min(0)
    hi = tri.reshape(-1, 2).max(0)
    w, h = (int((hi - lo)[0] / RES) + 4, int((hi - lo)[1] / RES) + 4)
    im = Image.new("1", (w, h), 0)
    dr = ImageDraw.Draw(im)
    pts = ((tri - lo) / RES + 2).astype(np.float32)
    for t in pts:
        dr.polygon([tuple(p) for p in t], fill=1)
    a = np.array(im, bool)
    area = a.sum() * RES * RES
    ys, xs = np.nonzero(a)
    if len(xs) < 3:
        return area, 1.0
    c = np.stack([xs, ys], 1).astype(np.float64) * RES
    c -= c.mean(0)
    w_, v_ = np.linalg.eigh(np.cov(c.T))
    ax = v_[:, -1]
    t_ = c @ ax
    length = float(t_.max() - t_.min()) + RES
    return area, length


res = {}
for v in ("front", "side", "q34"):
    rows = []
    for i, f in enumerate(frames):
        ar, ln = raster(D[v][i])
        rows.append((f, ar, ar / max(ln, 1e-9)))
    res[v] = rows
idx = [i for i, f in enumerate(frames) if f <= END]
order = idx[::-1] if REV else idx  # 접기는 거꾸로 보면 펴기
fail12, fail13 = {}, {}
for v, rows in res.items():
    seq = [rows[i] for i in order]
    fail12[v] = [int(b[0]) for a, b in zip(seq, seq[1:]) if b[1] < a[1] * 0.95]
    base = min(seq[0][2], seq[-1][2])  # 다 접힘과 끝 자세(높이 든 V) 가운데 좁은 쪽 — V 는 3/4 에서 접힌 날개보다 좁다(0.32 대 0.34 m)
    fail13[v] = [int(r[0]) for r in seq[1:-1] if r[2] < base * 0.98]
N = D["normals"]
turn = []
for i in range(1, len(frames)):
    c = np.clip((N[i] * N[i - 1]).sum(1), -1, 1)
    turn.append((int(frames[i]), int((np.degrees(np.arccos(c)) > 40).sum())))
fail14 = [(f, n) for f, n in turn if n > 0 and f <= END + 1]
for v, rows in res.items():
    print(f"[wvis{LABEL}] ⑫ {v} 넓이(m²) " + " ".join(f"f{f}:{a:.2f}" for f, a, c in rows if f <= END) + f" · 준 프레임 {fail12[v]}")
    print(f"[wvis{LABEL}] ⑬ {v} 평균 폭(m) " + " ".join(f"f{f}:{c:.3f}" for f, a, c in rows if f <= END) + f" · 다 접힘보다 좁은 프레임 {fail13[v]}")
print(f"[wvis{LABEL}] ⑭ 40° 넘게 돈 깃 카드(프레임: 수) {fail14}")
tot = sum(len(x) for x in fail12.values()) + sum(len(x) for x in fail13.values()) + len(fail14)
print(f"[wvis{LABEL}] 합계 실패 {tot}")
P = opt("--plot", "")
if P:
    W, H = 900, 260
    im = Image.new("RGB", (W, H), "white")
    dr = ImageDraw.Draw(im)
    FT = ImageFont.truetype("C:/Windows/Fonts/malgun.ttf", 13)
    cols = {"front": (200, 40, 40), "side": (40, 120, 200), "q34": (40, 160, 60)}
    xs = [f for f in frames if f <= END]
    mx = max(a for rows in res.values() for f, a, c in rows if f <= END) or 1
    for v, rows in res.items():
        pts = [(40 + (f - xs[0]) / max(1, xs[-1] - xs[0]) * (W - 80), H - 30 - a / mx * (H - 60)) for f, a, c in rows if f <= END]
        dr.line(pts, fill=cols[v], width=3)
        for p in pts:
            dr.ellipse([p[0] - 3, p[1] - 3, p[0] + 3, p[1] + 3], fill=cols[v])
        dr.text((W - 120, 10 + 16 * list(cols).index(v)), f"{v} 넓이", fill=cols[v], font=FT)
    for f in xs:
        x = 40 + (f - xs[0]) / max(1, xs[-1] - xs[0]) * (W - 80)
        dr.text((x - 6, H - 20), f"f{f}", fill=(0, 0, 0), font=FT)
    im.save(P)
