"""선 날갯짓(wingflap) 검사 열둘 · 단계별 손목 · 끝 자리 오차(블렌더 없이 — blender_wing_path.py 의 npz 로).

    python art/tools/wingflap_checks.py <이름=npz> [<이름=npz> …] [--spec stages.json] [--L 2.323] [--stage-frames 0,5,9,…] [--plot out.png]

- 기준 = 조사 세션의 기준서(실제 새 영상에서 잰 값 — docs/art/rigging-guide.md 「선 날갯짓 — 기준서」). 식은 그 문서의 표와 같다.
- --spec: 기준서 단계 표(stages.json — 단계마다 초 · 손목 · 끝 자리 · 팔꿈치 · 손목 각 · 몸 축). 주면
  ① 그 막대 모형도 한 열로 넣어 검사가 실제 새를 통과시키는지 본다(「기준서 @단계」 = 단계 16 점만, 「기준서 @24」 = 단계 사이를 곧게 이어 24 fps 로).
  ② 우리 동작의 단계별 손목 · 끝 자리 오차 표(몸 기준, L 의 % — 과녁 ±10)를 찍는다. 단계 0 · 15(쉼)은 리그의 접힌 자세를 그대로 쓰므로 견주지 않는다.
- 단위: L = 날개 길이(어깨 → 첫째깃 끝, 다 편 때). --L 을 안 주면 동작 안의 최대(다 펴지 않는 동작은 작게 나온다 — 쉼 메시에서 잰 값을 준다).
- 축: out 몸 밖 · fwd 머리 쪽 수평 · up(세계) / cran 머리축(spine.001 → neck.001) · dors 등축(몸 기준 — 숙여도 안 바뀜).
- 구간: 펴기 = 처음 ~ dist(어깨 ↔ 끝) 가 처음 90 을 넘는 프레임. 그 뒤 dors 의 극소 = 바닥 · 극대 = 꼭대기(오르내림 15 % 넘는 것만).
  치기 = 펴기 끝 ~ 마지막 바닥, 접기 = 마지막 바닥 뒤 ~ 끝(10 번의 접기 길이만 마지막 dors 극대 ~ 끝).
- 5 번은 마지막 바닥 뒤 0.1 s 를 뺀다 — 기준서 값도 바닥(손목 등축 −5)에서 0.06 s 에 +31 로 오른다(글자대로면 실제 새가 걸림).
- 13 번(올림 면 — 12 차에 더함): 올림 프레임(바닥과 다음 꼭대기 사이 — --stage-frames 를 주면 단계 4 ~ 7 · 9 ~ 11 사이의 정수 프레임) 전부에서
  옆 카메라에 비친 날개 넓이 ÷ 앞 카메라 넓이 ≥ 1.5, 그 가운데 올림 중간(단계 5 · 10 의 프레임 — 손이 손목 아래로 늘어진 때, 표에 * 표)은
  손 면 법선의 옆 성분 ≥ 0.82(손 부채 면이 정중면 ± 35° 안)도. 손이 옆으로 펴지는 프레임(V 로 튕겨 펴는 f17 · f26)은 손 줄이 옆을 향해 법선이 옆일 수 없다
  — 그 프레임은 넓이 비만 본다(법선 값은 적어 둔다). 넓이 · 법선은 blender_wing_path.py 의
  <동작>_area · <동작>_handn(가림은 안 뺀 넓이 벡터 합). 실제 새의 올림은 옆에서 넓은 면(망토), 앞에서 좁고 높은 아치다 — 11 차는 반대(앞에서 둥근 주걱)였다.
- 발 · 머리 점이 없는 npz(옛 판) · 기준서 막대 모형은 그 칸이 「-」.
"""
import json
import sys

import numpy as np

a = sys.argv[1:]


def opt(n, d):
    return a[a.index(n) + 1] if n in a else d


SPEC, PLOT = opt("--spec", ""), opt("--plot", "")
L_FIX = float(opt("--L", "0"))
ACT, SIDE = opt("--action", "wingflap"), opt("--side", "L")
SF = [float(x) for x in opt("--stage-frames", "").split(",") if x]
SETS = [x.split("=", 1) for x in a if "=" in x and not x.startswith("--")]
GRACE = 0.1  # 5 번: 마지막 바닥 뒤 빼는 시간(s)
DELTA = 15.0  # 극값으로 치는 dors 오르내림(L 의 %)


def _ang(u, v):
    u = u / np.maximum(np.linalg.norm(u, axis=1, keepdims=True), 1e-9)
    v = v / np.maximum(np.linalg.norm(v, axis=1, keepdims=True), 1e-9)
    return np.degrees(np.arccos(np.clip((u * v).sum(1), -1, 1)))


def series_npz(z, act=ACT, side=SIDE, L=0.0):
    A = z[act]
    fps = float(z["fps"]) if "fps" in z else 24.0
    k, sg = (0, 1.0) if side == "L" else (5, -1.0)
    S, E, W, T, TE = (A[:, k + i] for i in range(5))
    pel, neck, head = A[:, 10], A[:, 11], A[:, 12]
    L = L or max(np.linalg.norm(T - S, axis=1).max(), 1e-6)
    b = neck - pel
    b[:, 0] = 0
    b /= np.linalg.norm(b, axis=1, keepdims=True)
    dors = np.stack([np.zeros(len(b)), b[:, 2], -b[:, 1]], 1)
    v, w = (T - S) / L, (W - S) / L
    n = np.cross(W - S, TE - S)
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
    d = dict(
        t=np.arange(len(A)) / fps, fps=fps, L=L,
        out=100 * v[:, 0] * sg, fwd=-100 * v[:, 1], up=100 * v[:, 2], dors=100 * (v * dors).sum(1), cran=100 * (v * b).sum(1),
        elev=np.degrees(np.arctan2(v[:, 2], np.hypot(v[:, 0], v[:, 1]))), dist=100 * np.linalg.norm(v, axis=1),
        span=100 * np.abs(A[:, 3, 0] - A[:, 8, 0]) / (2 * L), elbow=_ang(S - E, W - E), wrist=_ang(E - W, T - W),
        face=np.degrees(np.arccos(np.clip(np.abs(n[:, 2]), 0, 1))), body=np.degrees(np.arctan2(b[:, 2], -b[:, 1])),
        wr_out=100 * w[:, 0] * sg, wr_up=100 * w[:, 2], wr_dors=100 * (w * dors).sum(1), wr_cran=100 * (w * b).sum(1),
        tipw=T / L, head_drop=100 * (head[0, 2] - head[:, 2]) / L, head_side=100 * np.abs(head[:, 0] - head[0, 0]) / L)
    if A.shape[1] >= 16:  # 발 점(blender_wing_path.py 가 덧붙임)
        d["foot"] = 100 * np.max([np.linalg.norm(A[:, i] - A[0, i], axis=1) for i in (14, 15)], axis=0) / L
    if act + "_area" in z:  # 날개 넓이 벡터 · 손 면 법선(검사 13)
        ar, hn = z[act + "_area"][:, 0 if side == "L" else 1], z[act + "_handn"][:, 0 if side == "L" else 1]
        d["ar_side"], d["ar_front"], d["hn_lat"] = ar[:, 0], ar[:, 1], np.abs(hn[:, 0])
    return d


def _world(bv, ax):
    r = np.radians(ax)
    c, s = np.cos(r), np.sin(r)
    return np.stack([bv[:, 0], bv[:, 1] * c - bv[:, 2] * s, bv[:, 1] * s + bv[:, 2] * c], 1)


def series_spec(J, fps=0.0):
    """기준서 막대 모형. fps = 0 이면 단계 16 점만, 아니면 단계 사이를 곧게 이어 그 fps 로."""
    st = J["stages"]
    ts = np.array([s["t"] for s in st])
    t = ts if not fps else np.arange(int(round(ts[-1] * fps)) + 1) / fps

    def col(key):
        V = np.array([s[key] for s in st], float)
        return np.stack([np.interp(t, ts, V[:, i]) for i in range(V.shape[1])], 1) if V.ndim == 2 else np.interp(t, ts, V)

    wb, tb, ax = col("wrist_body"), col("tip_body"), col("axis_lean")
    ww, tw = _world(wb, ax), _world(tb, ax)
    nan = np.full(len(t), np.nan)
    return dict(
        t=t, fps=fps or 30.0, L=1.0, spec=True, stage=not fps,
        out=100 * tb[:, 0], fwd=100 * tw[:, 1], up=100 * tw[:, 2], dors=100 * tb[:, 2], cran=100 * tb[:, 1],
        elev=np.degrees(np.arctan2(tw[:, 2], np.hypot(tw[:, 0], tw[:, 1]))), dist=100 * np.linalg.norm(tb, axis=1),
        span=100 * col("span_over_L") / 2, elbow=col("elbow"), wrist=col("wrist"), face=nan, body=ax,
        wr_out=100 * wb[:, 0], wr_up=100 * ww[:, 2], wr_dors=100 * wb[:, 2], wr_cran=100 * wb[:, 1],
        tipw=np.stack([tw[:, 0], -tw[:, 1], tw[:, 2]], 1), head_drop=nan, head_side=nan)


def segments(d):
    """펴기 끝 · 바닥 · 꼭대기(바닥 사이) · 접기 시작 꼭대기(마지막 바닥 뒤 dors 극대)."""
    n = len(d["t"])
    over = np.nonzero(d["dist"] > 90)[0]
    i0 = int(over[0]) if len(over) else int(np.argmax(d["dist"]))
    x = d["dors"]
    bots, tops, look_min, ext = [], [], True, i0
    for i in range(i0 + 1, n):
        if look_min:
            if x[i] < x[ext]:
                ext = i
            elif x[i] > x[ext] + DELTA:
                bots.append(ext)
                look_min, ext = False, i
        else:
            if x[i] > x[ext]:
                ext = i
            elif x[i] < x[ext] - DELTA:
                tops.append(ext)
                look_min, ext = True, i
    last = bots[-1] if bots else i0
    mid_tops = [i for i in tops if i < last]
    after = [i for i in tops if i > last]
    ftop = after[0] if after else (int(last + np.argmax(x[last:])) if last < n - 1 else last)
    return dict(open_end=i0, opened=bool(len(over)), bots=bots, tops=mid_tops, fold_top=ftop, last=last)


def _at(d, key, tt):
    return float(np.interp(tt, d["t"], d[key]))


def checks(d):
    """[(번호, 이름, 한도, 값 글, 합격 여부 | None)] — None = 잴 수 없음."""
    g = segments(d)
    t, n = d["t"], len(d["t"])
    bots, tops, i0, last = g["bots"], g["tops"], g["open_end"], g["last"]
    R = []

    def add(no, name, lim, txt, ok):
        R.append((no, name, lim, txt, ok))

    # 1 내리침이 배 쪽까지
    if bots:
        dv, ev = [d["dors"][i] for i in bots], [d["elev"][i] for i in bots]
        add(1, "내리침이 배 쪽까지", "바닥 등축 ≤ −30 · 끝 각 ≤ −5°", "등축 " + " · ".join(f"{v:+.0f}" for v in dv) + " / 끝 각 " + " · ".join(f"{v:+.0f}°" for v in ev),
            max(dv) <= -30 and max(ev) <= -5)
    else:
        add(1, "내리침이 배 쪽까지", "바닥 등축 ≤ −30 · 끝 각 ≤ −5°", f"바닥 없음(등축 최소 {d['dors'][i0:].min():+.0f} · 끝 각 최소 {d['elev'][i0:].min():+.0f}°)", False)
    # 2 꼭대기
    if tops:
        dv, ev = [d["dors"][i] for i in tops], [d["elev"][i] for i in tops]
        add(2, "꼭대기가 너무 높지 않게", "꼭대기 끝 각 +20 … +55° · 등축 50 … 80", "끝 각 " + " · ".join(f"{v:+.0f}°" for v in ev) + " / 등축 " + " · ".join(f"{v:+.0f}" for v in dv),
            all(20 <= v <= 55 for v in ev) and all(50 <= v <= 80 for v in dv))
    else:
        j = int(i0 + np.argmax(d["dors"][i0:]))
        add(2, "꼭대기가 너무 높지 않게", "꼭대기 끝 각 +20 … +55° · 등축 50 … 80", f"바닥 사이 꼭대기 없음(등축 최대 f{j}: 끝 각 {d['elev'][j]:+.0f}° · 등축 {d['dors'][j]:+.0f})", False)
    # 3 편 날개는 옆으로
    sp = d["dist"] >= 85
    if sp.any():
        j = int(np.nonzero(sp)[0][np.argmin(d["out"][sp])])
        add(3, "편 날개는 옆으로", "편 프레임(어깨 ↔ 끝 ≥ 85) 끝 옆 ≥ 60", f"최소 {d['out'][j]:+.0f}(f{j} — 편 프레임 {int(sp.sum())})", d["out"][sp].min() >= 60)
    else:
        add(3, "편 날개는 옆으로", "편 프레임(어깨 ↔ 끝 ≥ 85) 끝 옆 ≥ 60", "편 프레임 없음", False)
    # 4 뒤를 향한 끝은 접힌 날개만
    bk = d["cran"] < -35
    bad = bk & ((d["dist"] > 80) | ((d["dist"] >= 65) & (d["elbow"] > 120)))
    if bk.any():
        j = int(np.nonzero(bk)[0][np.argmax(d["dist"][bk])])
        txt = f"머리축 < −35 인 {int(bk.sum())} 프레임: 어깨 ↔ 끝 최대 {d['dist'][j]:.0f}(f{j}, 팔꿈치 {d['elbow'][j]:.0f}°)"
        if bad.any():
            txt += " · 걸린 프레임 " + ",".join(f"f{i}" for i in np.nonzero(bad)[0][:8])
    else:
        txt = "머리축 < −35 인 프레임 없음"
    add(4, "뒤를 향한 끝은 접힌 날개만", "머리축 < −35 일 때 어깨 ↔ 끝 ≤ 80, 65 … 80 이면 팔꿈치 ≤ 120°", txt, not bad.any())
    # 5 접는 동안 손목은 어깨 위
    t0, t1 = t[last], t[-1]
    if bots and t1 > t0:
        m1 = (t > t0 + GRACE) & (t <= t0 + 0.6 * (t1 - t0))
        m2 = t >= t0 + 0.4 * (t1 - t0)
        lo = d["wr_dors"][m1].min() if m1.any() else np.nan
        hi = d["wr_out"][m2].max() if m2.any() else np.nan
        add(5, "접는 동안 손목은 어깨 위", "접기 앞 60 % 손목 등축 ≥ +15 · 40 % 뒤 손목 옆 ≤ 20", f"손목 등축 최소 {lo:+.0f} / 손목 옆 최대 {hi:+.0f}", lo >= 15 and hi <= 20)
    else:
        add(5, "접는 동안 손목은 어깨 위", "접기 앞 60 % 손목 등축 ≥ +15 · 40 % 뒤 손목 옆 ≤ 20", "접기 구간을 못 나눔(바닥 없음)", False)
    # 6 펼 때 손목이 먼저
    op = slice(0, i0 + 1)
    a_ = np.nonzero(d["wrist"][op] > 120)[0]
    b_ = np.nonzero(d["wr_up"][op] > 20)[0]
    if d.get("stage"):  # 단계 점만 — 사이를 곧게 이어 넘는 때를 잰다
        fine = np.linspace(0, t[i0], 400)
        ta = next((x for x in fine if _at(d, "wrist", x) > 120), None)
        tb = next((x for x in fine if _at(d, "wr_up", x) > 20), None)
        add(6, "펼 때 손목이 먼저", "손목 각 > 120° 가 손목 위 > +20 보다 앞서면 실패", f"손목 위 +20: {tb:.2f} s → 손목 각 120°: {ta:.2f} s" if ta is not None and tb is not None else "넘지 않음",
            tb is not None and (ta is None or ta >= tb))
    else:
        fa, fb = (int(a_[0]) if len(a_) else None), (int(b_[0]) if len(b_) else None)
        txt = (f"손목 위 +20: f{fb}" if fb is not None else f"손목 위 +20 못 넘음(최대 {d['wr_up'][op].max():+.0f})") + " → " + (f"손목 각 120°: f{fa}" if fa is not None else "손목 각 120° 못 넘음")
        if fa == 0:
            txt += "(처음부터 펴져 있음)"
        add(6, "펼 때 손목이 먼저", "손목 각 > 120° 가 손목 위 > +20 보다 앞서면 실패", txt, fb is not None and (fa is None or fa >= fb))
    # 7 올림은 접어서 · 8 내리칠 때마다 다 편 수평
    downs = [(([i0] + tops)[k], bots[k]) for k in range(min(len(bots), len(tops) + 1))]
    ups = [(bots[k], tops[k]) for k in range(min(len(bots), len(tops)))] + ([(last, g["fold_top"])] if bots and g["fold_top"] > last else [])
    if ups and downs:
        dm = max(_at(d, "span", (t[p] + t[q]) / 2) for p, q in downs)
        ws, ss, hs = [], [], []
        for p, q in ups:
            tm = (t[p] + t[q]) / 2
            ws.append(_at(d, "wrist", tm))
            ss.append(100 * _at(d, "span", tm) / dm)
            hs.append(_at(d, "wr_up", tm) - _at(d, "up", tm))
        add(7, "올림은 접어서", "올림 가운데 손목 각 ≤ 100° · 폭 ≤ 내리침 가운데의 70 % · 손목 − 끝 높이 ≥ +30",
            "손목 각 " + " · ".join(f"{v:.0f}°" for v in ws) + " / 폭 " + " · ".join(f"{v:.0f} %" for v in ss) + " / 손목 − 끝 " + " · ".join(f"{v:+.0f}" for v in hs),
            max(ws) <= 100 and max(ss) <= 70 and min(hs) >= 30)
        mx = [d["span"][p:q + 1].max() for p, q in downs]
        add(8, "내리칠 때마다 다 편 수평", "내리침마다 폭 최대 ≥ 105 %", "폭 " + " · ".join(f"{v:.0f} %" for v in mx), min(mx) >= 105)
    else:
        add(7, "올림은 접어서", "올림 가운데 손목 각 ≤ 100° · 폭 ≤ 내리침 가운데의 70 % · 손목 − 끝 높이 ≥ +30", f"올림을 못 나눔(치는 동안 손목 각 최소 {d['wrist'][i0:last + 1].min():.0f}°)", False)
        add(8, "내리칠 때마다 다 편 수평", "내리침마다 폭 최대 ≥ 105 %", f"내리침을 못 나눔(폭 최대 {d['span'].max():.0f} %)", False)
    # 9 옆에서 날이 아닌 면
    if np.isnan(d["face"]).all():
        add(9, "옆에서 날이 아닌 면", "편 프레임 면 ≤ 65°", "-(막대 모형 — 면 없음)", None)
    elif sp.any():
        j = int(np.nonzero(sp)[0][np.argmax(d["face"][sp])])
        add(9, "옆에서 날이 아닌 면", "편 프레임 면 ≤ 65°", f"최대 {d['face'][j]:.0f}°(f{j}) · 65° 넘는 편 프레임 {int((d['face'][sp] > 65).sum())} ÷ {int(sp.sum())}", d["face"][sp].max() <= 65)
    else:
        add(9, "옆에서 날이 아닌 면", "편 프레임 면 ≤ 65°", "편 프레임 없음", False)
    # 10 박자
    per = [t[bots[k + 1]] - t[bots[k]] for k in range(len(bots) - 1)]
    shr = [100 * (t[bots[k + 1]] - t[tops[k]]) / (t[bots[k + 1]] - t[bots[k]]) for k in range(min(len(bots) - 1, len(tops)))]
    t_open, t_fold = t[i0], t[-1] - t[g["fold_top"]]
    ok = bool(per) and all(0.25 <= p <= 0.45 for p in per) and bool(shr) and all(45 <= s <= 65 for s in shr) and t_open >= 0.35 and t_fold >= 0.55
    add(10, "박자", "한 번 0.25 … 0.45 s · 내리침 몫 45 … 65 % · 펴기 ≥ 0.35 s · 접기 ≥ 0.55 s",
        ("한 번 " + " · ".join(f"{p:.2f} s" for p in per) if per else "치기 한 번을 못 잼") + (" / 내리침 " + " · ".join(f"{s:.0f} %" for s in shr) if shr else "")
        + f" / 펴기 {t_open:.2f} s / 접기 {t_fold:.2f} s / 모두 {t[-1]:.2f} s", ok)
    # 11 한 프레임에 튀지 않게
    if d.get("stage"):
        sp_ = np.linalg.norm(np.diff(d["tipw"], axis=0), axis=1) / np.maximum(np.diff(t), 1e-9) / 30
        j = int(np.argmax(sp_))
        add(11, "한 프레임에 튀지 않게", "끝 이동 ≤ 0.6 L ÷ (1/30 s)", f"최대 {sp_[j]:.2f} L(단계 {j} → {j + 1})", sp_[j] <= 0.6)
    else:
        mv = np.linalg.norm(np.diff(d["tipw"], axis=0), axis=1)
        j = int(np.argmax(mv))
        lim = 0.6 * 30 / d["fps"]
        add(11, "한 프레임에 튀지 않게", "끝 이동 ≤ 0.6 L ÷ (1/30 s)", f"최대 {mv[j]:.2f} L(f{j} → f{j + 1}, {d['fps']:.0f} fps 한도 {lim:.2f})", mv[j] <= lim)
    # 12 몸
    bt = slice(i0, last + 1)
    lean = d["body"][0] - d["body"][bt]
    txt = f"몸 축 쉼 {d['body'][0]:.0f}° → 치는 동안 {d['body'][bt].min():.0f} … {d['body'][bt].max():.0f}°(숙임 {lean.min():+.0f} … {lean.max():+.0f}°)"
    ok = bool(bots) and lean.min() >= 10 and lean.max() <= 25
    if not np.isnan(d["head_drop"]).all():
        hd = d["head_drop"][bt]
        txt += f" / 머리 {hd.min():+.0f} … {hd.max():+.0f} % 낮아짐 · 옆 {d['head_side'].max():.1f} %"
        ok = ok and hd.min() >= 5 and hd.max() <= 15 and d["head_side"].max() <= 3
    else:
        txt += " / 머리 -"
    if "foot" in d:
        txt += f" / 발 {d['foot'].max():.1f} %"
        ok = ok and d["foot"].max() <= 2
    else:
        txt += " / 발 -"
    add(12, "몸", "치는 동안 몸 축이 쉼보다 10 … 25° 작게 · 머리 5 … 15 % 낮게 · 머리 옆 ≤ 3 % · 발 ≤ 2 %", txt, ok)
    # 13 올림 면: 옆에서 넓게 · 앞에서 좁게
    lim13 = "올림 프레임 전부: 옆 넓이 ÷ 앞 넓이 ≥ 1.5 · 올림 중간(*)은 손 면 법선 옆 성분 ≥ 0.82(정중면 ± 35°)도"
    if "ar_side" in d:
        if len(SF) >= 12:
            ups = [f for f in range(n) if SF[4] < f < SF[7] or SF[9] < f < SF[11]]
            mids = {int(round(SF[5])), int(round(SF[10]))}
        else:
            nxt = sorted(tops + [g["fold_top"]])
            ups = [f for b_ in bots for f in range(b_ + 1, next((x for x in nxt if x > b_), b_))]
            mids = {f for f in ups if d["up"][f] < d["wr_up"][f]}  # 손이 늘어진(끝이 손목보다 낮은) 프레임
        if ups:
            ra = d["ar_side"][ups] / np.maximum(d["ar_front"][ups], 1e-9)
            hl = d["hn_lat"][ups]
            bad = [f"f{f}" for f, r_, h_ in zip(ups, ra, hl) if r_ < 1.5 or (f in mids and h_ < 0.82)]
            txt = " · ".join(f"f{f}{chr(42) if f in mids else str()} {r_:.2f}({h_:.2f})" for f, r_, h_ in zip(ups, ra, hl)) + f" — 넓이 비(법선 옆 성분), 걸린 프레임 {len(bad)} ÷ {len(ups)}"
            add(13, "올림은 옆에서 넓은 면", lim13, txt, not bad)
        else:
            add(13, "올림은 옆에서 넓은 면", lim13, "올림 프레임 없음", False)
    else:
        add(13, "올림은 옆에서 넓은 면", lim13, "-(넓이 없음)", None)
    return R, g


REAL = {1: "등축 −44 … −53 · 끝 각 −3 … −39°", 2: "끝 각 +34 … +35° · 등축 +59 … +73", 3: "꼭대기 69 … 81 · 바닥 78 – 79 · 수평 ≥ 91", 4: "접기 중간 72(팔꿈치 77 – 80°) · 펴기 중간 47 – 69",
        5: "손목 위 22 – 37 % 를 0.33 s 지킴 · 손목 옆 36 → 9 – 14", 6: "손목 꼭대기 28.67 s → 손 펴짐 28.70 – 28.77 s", 7: "폭 45 – 57 % · 손목이 끝보다 60 – 90 위 · 손목 각 33 – 42°(모형)",
        8: "≥ 108 – 110 %(하한)", 9: "재지 못함(35 – 50° 로 계산됨)", 10: "한 번 0.25 – 0.33 s · 몫 50 – 63 % · 펴기 0.37 – 0.47 s · 접기 0.6 – 0.85 s", 11: "가장 빠른 곳 0.48 L(손이 튕겨 펴질 때)",
        12: "몸 축 43° → 22 – 28° · 머리 9 – 12 % 낮아짐 · 좌우 ± 2 % · 발 ± 1.2 %", 13: "재지 못함 — 눈으로: 옆 넓은 망토 · 앞 좁고 높은 아치(손목 위 · 손 늘어짐)"}


def stage_table(d, J, sf):
    """단계별 손목 · 끝 자리(몸 기준, L 의 %) — 기준서와의 거리."""
    rows = []
    for k, s in enumerate(J["stages"]):
        tt = (sf[k] / d["fps"]) if sf else s["t"]
        w = np.array([_at(d, c, tt) for c in ("wr_out", "wr_cran", "wr_dors")])
        tp = np.array([_at(d, c, tt) for c in ("out", "cran", "dors")])
        ws, ts_ = 100 * np.array(s["wrist_body"]), 100 * np.array(s["tip_body"])
        rows.append((s["stage"], tt * d["fps"], w, ws, float(np.linalg.norm(w - ws)), tp, ts_, float(np.linalg.norm(tp - ts_)), k in (0, len(J["stages"]) - 1)))
    return rows


def _v(x):
    return " · ".join(f"{c:+.0f}" for c in x)


if __name__ == "__main__":
    cols, J = [], None
    if SPEC:
        J = json.load(open(SPEC, encoding="utf-8"))
        cols += [("기준서 @단계", series_spec(J)), ("기준서 @24", series_spec(J, 24.0))]
    for name, p in SETS:
        z = np.load(p)
        if ACT not in z:
            print(f"{name}: {ACT} 없음")
            continue
        cols.append((name, series_npz(z, L=L_FIX)))
    res = [(nm, d) + checks(d) for nm, d in cols]
    print("\n## 구간")
    for nm, d, R, g in res:
        u = "단계" if d.get("stage") else "f"
        print(f"- {nm}: 길이 {d['t'][-1]:.2f} s · L {d['L']:.3f} · 펴기 끝 {u}{g['open_end']}" + ("" if g["opened"] else "(90 못 넘음)") + f" · 바닥 {g['bots']} · 꼭대기 {g['tops']} · 접기 시작 꼭대기 {u}{g['fold_top']}")
    print("\n## 검사 열둘 + 13(올림 면)\n")
    print("| # | 이름 | 한도 | 실제 새(잰 범위) | " + " | ".join(nm for nm, *_ in res) + " |\n|" + "---|" * (4 + len(res)))
    for i in range(len(res[0][2])):
        no, name, lim = res[0][2][i][:3]
        cells = [("✅ " if r[2][i][4] else "— " if r[2][i][4] is None else "❌ ") + r[2][i][3] for r in res]
        print(f"| {no} | {name} | {lim} | {REAL[no]} | " + " | ".join(cells) + " |")
    print("\n| | " + " | ".join(nm for nm, *_ in res) + " |\n|" + "---|" * (1 + len(res)))
    print("| 통과 | " + " | ".join(f"{sum(1 for x in r[2] if x[4])} ÷ {sum(1 for x in r[2] if x[4] is not None)}" for r in res) + " |")
    if J:
        for nm, d, R, g in res:
            if d.get("spec"):
                continue
            print(f"\n## 단계별 손목 · 끝 자리 — {nm}(몸 기준 옆 · 머리축 · 등축, L 의 %, 과녁 ±10)\n")
            print("| 단계 | f | 손목 우리 | 손목 기준서 | 차 | 끝 우리 | 끝 기준서 | 차 | |\n|---|---|---|---|---|---|---|---|---|")
            worst = 0.0
            for st, f, w, ws, ew, tp, ts_, et, rest in stage_table(d, J, SF):
                mark = "쉼(리그 접힘 그대로)" if rest else ("✅" if max(ew, et) <= 10 else "❌")
                worst = worst if rest else max(worst, ew, et)
                print(f"| {st} | {f:.1f} | {_v(w)} | {_v(ws)} | {ew:.0f} | {_v(tp)} | {_v(ts_)} | {et:.0f} | {mark} |")
            print(f"\n가장 큰 차(쉼 빼고) {worst:.0f} % L")
    if PLOT and J:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        plt.rcParams["font.family"] = "Malgun Gothic"
        plt.rcParams["axes.unicode_minus"] = False
        ours = [(nm, d) for nm, d, *_ in res if not d.get("spec")]
        st = J["stages"]
        V = (("앞에서(옆 × 위)", 0, 2), ("옆에서(앞 ← × 위)", 1, 2), ("위에서(옆 × 앞 ↓)", 0, 1))
        fig, ax = plt.subplots(2, 3, figsize=(21, 14))
        colr = ("#d62728", "#7f7f7f", "#1f77b4", "#2ca02c")
        for r, (what, kw, kt) in enumerate((("끝", "tip_world_lean", ("out", "fwd", "up")), ("손목", "wrist_world_lean", ("wr_out", None, "wr_up")))):
            P = np.array([s[kw] for s in st]) * 100
            for j, (title, ix, iy) in enumerate(V):
                x = ax[r][j]
                # 기준서(숙임 반영 세계) — fwd 는 왼쪽이 앞이 되게 뒤집는다(우리 옆 보기와 같은 방향)
                sx = (lambda q: -q) if ix == 1 else (lambda q: q)
                sy = (lambda q: -q) if iy == 1 else (lambda q: q)
                x.plot(sx(P[:, ix]), sy(P[:, iy]), "-o", color="k", lw=2.2, ms=5, label="기준서(숙임 반영)", zorder=4)
                for k in range(len(st)):
                    x.annotate(str(k), (sx(P[k, ix]), sy(P[k, iy])), fontsize=11, fontweight="bold", xytext=(4, 4), textcoords="offset points")
                for c, (nm, d) in zip(colr, ours):
                    if what == "끝":
                        Q = np.stack([d["out"], d["fwd"], d["up"]], 1)
                    else:
                        wf = (d["wr_cran"] * np.cos(np.radians(d["body"])) - d["wr_dors"] * np.sin(np.radians(d["body"])))
                        Q = np.stack([d["wr_out"], wf, d["wr_up"]], 1)
                    x.plot(sx(Q[:, ix]), sy(Q[:, iy]), "-", color=c, lw=1.4, marker=".", ms=6, label=nm, alpha=.9)
                    for f in range(0, len(Q), 4):
                        x.annotate(f"f{f}", (sx(Q[f, ix]), sy(Q[f, iy])), fontsize=8, color=c)
                x.axhline(0, color="#bbb", lw=.6)
                x.axvline(0, color="#bbb", lw=.6)
                x.set_aspect("equal")
                x.set_xlim(-115, 115)
                x.set_ylim(-115, 115)
                x.set_title(f"{what} 길 — {title} · 어깨 기준, L 의 %")
                x.legend(loc="lower left", fontsize=9)
        fig.tight_layout()
        fig.savefig(PLOT, dpi=70)
        print(f"그림 {PLOT}")
