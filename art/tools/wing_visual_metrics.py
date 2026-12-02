"""날개 보이는 모습 검사(메인 10 차에서 고침 — ⑫′ · ⑬′ · ⑭′ · ⑮). 손목 · 끝 두 점만 보면 그 사이 날개가 튀어도 통과했다(9 차).

    python art/tools/wing_visual_metrics.py <dump.npz> [--reverse] [--open-end N] [--plot out.png] [--label 이름]

처음 세운 ⑫(펴는 동안 세 보기 넓이가 줄지 않음)는 기하로 불가능했다 — 접힌 날개(윗면이 밖)와 높이 든 V(윗면이 안)의 법선이 148° 달라
어느 보기에서든 한 번은 날로 보이는 순간을 지난다(실제 물수리도 옆에서 뒤로 뻗은 가는 날로 보인다). 이상해 보이는 것은 ① 아직 뭉쳐 접힌
날개가 막대 · 가시로 서는 것 ② 섰다 · 사라졌다 · 다시 나오는 것 ③ 한두 프레임에 통째로 휙 뒤집히는 것이라 그것을 잰다.

열림 몫 = 팔꿈치 · 손목 굽힘각이 다 접힘(0) → 끝 자세(1) 사이 어디인지(어깨 · 팔꿈치 · 손목 · 손 끝 자리로).
⑫′ 세 보기(앞 · 옆 · 3/4) 한쪽 날개 실루엣 넓이(m², 1 cm 칸): 곡선의 골 1 개까지(그 보기 최대의 3 % 넘는 오르내림만 셈),
    이웃 프레임 사이 넓이 변화가 그 보기 최대의 35 % 안.
⑬′ 손이 아직 접힌 동안(팔꿈치 · 손목 열림 모두 30 % 아래)만: 평균 폭(넓이 ÷ 긴 축 길이)이 다 접힌 자세보다 2 % 넘게 좁은 프레임 0,
    뭉치 끝(다 접힌 자세에서 어깨에서 가장 먼 날개 정점)이 다 접힌 자리에서 몸 길이 15 % 넘게 떨어진 프레임 0.
⑭′ 깃 카드 법선이 이웃 프레임 사이 40° 넘게 돈 카드 0, 그리고 뒤집힘이 다섯 프레임 넘게 나뉨(카드 평균 돌림 합의 80 % 를 덮는 데 프레임 5 개 이상).
⑯ 막대(손질 1 · 2 — 펴기 · 치기 · 접기 모든 프레임): 보기마다 평균 폭이 다 접힌 자세의 절반 아래로 내려간 프레임 0(날개 전체가 한꺼번에 날로 선 가는 막대 · 가시).
⑰ 가는 선(메인 10 차 비틀기 판): 손이 열린 프레임(팔꿈치 · 손목 열림 가운데 큰 쪽 30 % 넘음)에서 평균 폭이 0.2 m 아래 0.
   네 보기(앞 · 옆 · 3/4 · 반대 3/4)는 수평 둘레 여덟 방향(45° 간격)과 같다 — 한쪽 날개 실루엣은 마주 보는 두 방향에서 같은 그림자.
⑮ 날로 보이는 순간(넓이 곡선의 골 — 양 끝보다 3 % 넘게 낮은 사이 프레임 가운데 가장 낮은 곳)은 열림 50 % 뒤(접힌 채 날로 서지 않게).
--reverse = 접기 차례(거꾸로 읽으면 펴기). --open-end N: 펴기 구간 끝 프레임(그 뒤 치기는 뺌).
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
THIN = float(opt("--thin", "0.2"))  # ⑰ 가는 선 기준(m)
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
    t_ = c @ v_[:, -1]
    return area, float(t_.max() - t_.min()) + RES


def valleys(seq, tol):
    """넓이 곡선의 골 자리(tol 넘는 오르내림만) — 내려가다 tol 넘게 다시 오르면 그 바닥이 골."""
    out, d, last, li = [], 0, seq[0], 0
    for i, x in enumerate(seq[1:], 1):
        if d >= 0 and x < last - tol:
            d, last, li = -1, x, i
        elif d <= 0 and x > last + tol:
            if d < 0:
                out.append(li)
            d, last, li = 1, x, i
        elif (d >= 0 and x > last) or (d <= 0 and x < last):
            last, li = x, i
    return out


idx = [i for i, f in enumerate(frames) if f <= END]
order = idx[::-1] if REV else idx  # 접기는 거꾸로 보면 펴기 — order[0] 이 다 접힘


def bend(a, b, c):
    u, v = b - a, c - b
    return np.degrees(np.arccos(np.clip(u @ v / (np.linalg.norm(u) * np.linalg.norm(v) + 1e-9), -1, 1)))


J = D["joints"]
be = np.array([bend(J[i, 0], J[i, 1], J[i, 2]) for i in range(len(frames))])
bw = np.array([bend(J[i, 1], J[i, 2], J[i, 3]) for i in range(len(frames))])
i0, i1 = order[0], order[-1]
oe = (be - be[i0]) / (be[i1] - be[i0] if abs(be[i1] - be[i0]) > 1e-6 else 1.0)
ow = (bw - bw[i0]) / (bw[i1] - bw[i0] if abs(bw[i1] - bw[i0]) > 1e-6 else 1.0)
openv = (oe + ow) / 2
folded = {i for i in order if max(oe[i], ow[i]) < 0.3}
WC = D["wco"]
k_tip = int(np.argmax(((WC[i0] - J[i0, 0]) ** 2).sum(1)))
tipd = np.linalg.norm(WC[:, k_tip] - WC[i0, k_tip], axis=1)
blen = float(D["body_len"][i0])

res = {}
VIEWS = [v for v in ("front", "side", "q34", "q34b") if v in D.files]
for v in VIEWS:
    res[v] = [raster(D[v][i]) for i in range(len(frames))]
fail = {"12_valley": [], "12_jump": [], "13_thin": [], "13_tip": [], "14_card": [], "14_spread": [], "15_edge": [], "16_stick": [], "17_line": []}
for v, rows in res.items():
    w0 = rows[i0][0] / max(rows[i0][1], 1e-9)
    fail["17_line"] += [(v, int(frames[i]), round(rows[i][0] / rows[i][1], 3)) for i in range(len(frames)) if max(oe[i], ow[i]) >= 0.3 and rows[i][0] / max(rows[i][1], 1e-9) < THIN]
    fail["16_stick"] += [(v, int(frames[i]), round(rows[i][0] / rows[i][1], 3)) for i in range(len(frames)) if rows[i][0] / max(rows[i][1], 1e-9) < 0.5 * w0]
for v, rows in res.items():
    ar = [rows[i][0] for i in order]
    wd = [rows[i][0] / max(rows[i][1], 1e-9) for i in order]
    mx = max(ar)
    vl = valleys(ar, 0.03 * mx)
    if len(vl) > 1:
        fail["12_valley"].append((v, [int(frames[order[j]]) for j in vl]))
    fail["12_jump"] += [(v, int(frames[order[j]])) for j in range(1, len(ar)) if abs(ar[j] - ar[j - 1]) > 0.35 * mx]
    fail["13_thin"] += [(v, int(frames[order[j]])) for j in range(1, len(ar)) if order[j] in folded and wd[j] < min(wd[0] * 0.98, wd[0] - RES)]  # 칸 1 cm 보다 작은 차는 잰 오차
    jm = int(np.argmin(ar[1:-1])) + 1 if len(ar) > 2 else 0
    if jm and ar[jm] < min(ar[0], ar[-1]) * 0.97 - 0.01 and openv[order[jm]] < 0.5:  # 0.01 m² = 칸 100 개(앞에서 접힌 날개는 0.11 m² 라 3 % 가 칸 30 개)
        fail["15_edge"].append((v, int(frames[order[jm]]), round(float(openv[order[jm]]), 2)))
fail["13_tip"] = [(int(frames[i]), round(float(tipd[i]), 2)) for i in order if i in folded and tipd[i] > 0.15 * blen]
N = D["normals"]
turns = []
for a, b in zip(order, order[1:]):
    t_ = np.degrees(np.arccos(np.clip((N[a] * N[b]).sum(1), -1, 1)))
    turns.append((int(frames[b]), t_))
fail["14_card"] = [(f, int((t_ > 40).sum())) for f, t_ in turns if (t_ > 40).any()]
mt_ = sorted((t_.mean() for f, t_ in turns), reverse=True)  # 뒤집힘(카드 평균 돌림 합)의 80 % 를 덮는 데 드는 프레임 수 — 다섯 이상
nspread = next((k + 1 for k in range(len(mt_)) if sum(mt_[:k + 1]) >= 0.8 * sum(mt_)), 0)
if nspread < 5:
    fail["14_spread"] = [nspread]

seqf = [int(frames[i]) for i in order]
print(f"[wvis{LABEL}] 열림(팔꿈치 · 손목 평균) " + " ".join(f"f{frames[i]}:{openv[i]:.2f}" for i in order) + f" · 손 접힘 프레임 {sorted(int(frames[i]) for i in folded)}")
for v, rows in res.items():
    print(f"[wvis{LABEL}] {v} 넓이(m²) " + " ".join(f"f{frames[i]}:{rows[i][0]:.2f}" for i in order) + " · 평균 폭(m) " + " ".join(f"{rows[i][0] / rows[i][1]:.3f}" for i in order))
print(f"[wvis{LABEL}] 뭉치 끝 떨어짐(m, 몸 길이 {blen:.2f} m × 15 % = {0.15 * blen:.2f}) " + " ".join(f"f{frames[i]}:{tipd[i]:.2f}" for i in order if i in folded))
print(f"[wvis{LABEL}] 카드 돌림(평균 / 최대 °) " + " ".join(f"f{f}:{t_.mean():.0f}/{t_.max():.0f}" for f, t_ in turns) + f" · 돌림 80 % 를 덮는 프레임 {nspread}")
names = {"12_valley": "⑫′ 골 둘 넘음(보기, 골 프레임)", "12_jump": "⑫′ 넓이 35 % 넘게 뜀(보기, 프레임)", "13_thin": "⑬′ 접힌 뭉치가 가늘어짐(보기, 프레임)",
         "13_tip": "⑬′ 뭉치 끝 떨어짐(프레임, m)", "14_card": "⑭′ 40° 넘게 돈 카드(프레임, 수)", "14_spread": "⑭′ 뒤집힘(돌림 합 80 %)이 다섯 프레임 아래(프레임 수)",
         "15_edge": "⑮ 열림 50 % 전에 날로 섬(보기, 프레임, 열림)", "16_stick": "⑯ 막대 — 평균 폭이 다 접힘의 절반 아래(보기, 프레임, m)", "17_line": f"⑰ 가는 선 — 손이 열린 프레임에서 평균 폭 {THIN} m 아래(보기, 프레임, m)"}
for k, n in names.items():
    print(f"[wvis{LABEL}] {n} {fail[k]}")
print(f"[wvis{LABEL}] 합계 실패 {sum(len(x) for x in fail.values())}")
P = opt("--plot", "")
if P:
    W, H = 960, 280
    im = Image.new("RGB", (W, H), "white")
    dr = ImageDraw.Draw(im)
    FT = ImageFont.truetype("C:/Windows/Fonts/malgun.ttf", 13)
    cols = {"front": (200, 40, 40), "side": (40, 120, 200), "q34": (40, 160, 60), "q34b": (150, 90, 190)}
    nm = {"front": "앞", "side": "옆", "q34": "3/4", "q34b": "반대 3/4"}
    mx = max(r[0] for rows in res.values() for r in rows) or 1
    X = lambda j: 50 + j / max(1, len(order) - 1) * (W - 150)  # noqa: E731
    dr.text((10, 6), f"한쪽 날개 실루엣 넓이{LABEL}({'다 접힘 ← 편' if REV else '다 접힘 → 편'}) — 회색 막대 = 열림 몫", fill=(0, 0, 0), font=FT)
    for j, i in enumerate(order):
        h_ = min(1.0, max(0.0, float(openv[i]))) * (H - 70)
        dr.rectangle([X(j) - 4, H - 30 - h_, X(j) + 4, H - 30], fill=(215, 215, 215))
    for v, rows in res.items():
        pts = [(X(j), H - 30 - rows[i][0] / mx * (H - 70)) for j, i in enumerate(order)]
        dr.line(pts, fill=cols[v], width=3)
        for p in pts:
            dr.ellipse([p[0] - 3, p[1] - 3, p[0] + 3, p[1] + 3], fill=cols[v])
        dr.text((W - 40, 24 + 16 * list(cols).index(v)), nm[v], fill=cols[v], font=FT)
    for j, i in enumerate(order):
        dr.text((X(j) - 8, H - 22), f"f{frames[i]}", fill=(0, 0, 0), font=FT)
    im.save(P)
