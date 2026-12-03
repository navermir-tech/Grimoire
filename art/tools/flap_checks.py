"""나는 날갯짓(flap) · 활공(glide) 검사 F1 ~ F12 · G1 ~ G4(블렌더 없이 — blender_wing_path.py 의 npz 로).

    python art/tools/flap_checks.py <이름=npz> [<이름=npz> …] [--L 2.323] [--side L] [--flap flap] [--glide glide] [--stages flap-stages.json] [--plot out.png]

- 기준 = 조사 세션의 기준서(실제 큰 맹금 영상에서 잰 값 — 「flap-checks.md」 표). 선 날갯짓 검사(wingflap_checks.py)와 같은 점 · 같은 열 이름.
- 점 · 축은 blender_wing_path.py 머리말, 열(out · fwd · up · elev · dist · span · wr_out · wr_up · body …)은 wingflap_checks.series_npz 를 그대로 쓴다.
  더한 열: arm_elev = 어깨 → 손목을 앞에서 본 올림각, hand_elev = 손목 → 끝, bend = hand_elev − arm_elev(+ 끝이 위로 휨),
  wr_fwd = 손목 앞(머리 쪽, L 의 %), head_rel = 머리 − spine.001 높이, roll = 두 어깨 선의 기울기.
- 구간: 동작이 고리(첫 = 끝 프레임)면 마지막 프레임을 빼고 돌려 읽는다. elev(끝 각)의 극대 = 꼭대기(위상 0), 극소 = 바닥
  (오르내림 10° 넘는 것만). 꼭대기 → 다음 꼭대기 = 한 주기. 내리침 · 올림 가운데 = elev 가 0° 를 지나는 때(프레임 사이는 곧게 이어 읽음).
- 발(F12 · G4)은 몸 아랫선 · 발 끝 점이 있어야 잰다 — rig_check.py --flight-checks 가 덧붙인 npz(<동작>__belly · <동작>__feet)에만 있다.
  blender_wing_path.py 의 npz 로는 「못 잼」.
- 판정 글: ✅ 통과 · ❌ 실패 · △ 알림(알림만 하는 F8 · G3 · G4 일부) · — 못 잼.
"""
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from wingflap_checks import series_npz  # noqa: E402 — 선 날갯짓 검사와 같은 열

DELTA = 10.0  # 꼭대기 · 바닥으로 치는 끝 각 오르내림(°)
ALERT, NOALERT, PASS_ALERT = "알림", "알림 없음", "통과 · 알림"


def series(z, act, side="L", L=0.0):
    """npz(또는 같은 키의 dict) → 열 dict. 선 날갯짓 열 + 나는 날갯짓 열."""
    d = series_npz(z, act, side, L)
    A = np.asarray(z[act], float)
    L = d["L"]
    k = 0 if side == "L" else 5
    S, W, T = A[:, k], A[:, k + 2], A[:, k + 3]
    d["wr_fwd"] = -100 * (W - S)[:, 1] / L
    d["arm_elev"] = np.degrees(np.arctan2(d["wr_up"], d["wr_out"]))
    d["hand_elev"] = np.degrees(np.arctan2(d["up"] - d["wr_up"], d["out"] - d["wr_out"]))
    d["bend"] = d["hand_elev"] - d["arm_elev"]
    d["head_rel"] = 100 * (A[:, 12, 2] - A[:, 10, 2]) / L
    d["head_z"] = 100 * A[:, 12, 2] / L
    d["tip_z"] = 100 * T[:, 2] / L
    d["roll"] = np.degrees(np.arctan2(A[:, 0, 2] - A[:, 5, 2], A[:, 0, 0] - A[:, 5, 0]))
    kb, kf = f"{act}__belly", f"{act}__feet"
    if kb in z and kf in z:  # rig_check.py --flight-checks 가 덧붙인 점 — 몸 등축(spine.001 → neck.001)으로 견준다
        b = A[:, 11] - A[:, 10]
        b[:, 0] = 0
        b /= np.maximum(np.linalg.norm(b, axis=1, keepdims=True), 1e-9)
        dors = np.stack([np.zeros(len(b)), b[:, 2], -b[:, 1]], 1)
        belly = (np.asarray(z[kb], float) * dors).sum(1)
        feet = np.einsum("fkj,fj->fk", np.asarray(z[kf], float), dors).min(1)
        d["foot_drop"] = 100 * (belly - feet) / L
    d["closed"] = len(A) > 2 and float(np.abs(A[0] - A[-1]).max()) <= 1e-3 * L
    return d


def _zigzag(x, delta):
    """극대 · 극소(오르내림 delta 넘는 것) — 처음엔 극대를 찾는다."""
    tops, bots, look_max, ext = [], [], True, 0
    for i in range(1, len(x)):
        if look_max:
            if x[i] > x[ext]:
                ext = i
            elif x[i] < x[ext] - delta:
                tops.append(ext)
                look_max, ext = False, i
        else:
            if x[i] < x[ext]:
                ext = i
            elif x[i] > x[ext] + delta:
                bots.append(ext)
                look_max, ext = True, i
    return tops, bots


class Cyc:
    """고리 동작을 세 번 이어 붙여 읽는 틀(꼭대기가 어디 있든 한 주기를 통째로)."""

    def __init__(self, d):
        n = len(d["t"])
        self.d = d
        self.P = n - 1 if d["closed"] else n
        self.idx = np.arange(3 * self.P) % self.P if d["closed"] else np.arange(n)
        self.e = d["elev"][self.idx]
        tops, _ = _zigzag(self.e, DELTA)
        self.cycles = [(a, b) for a, b in zip(tops, tops[1:]) if not d["closed"] or a < self.P]

    def v(self, key, x):
        return float(np.interp(x, np.arange(len(self.idx)), self.d[key][self.idx]))

    def f(self, x):
        """이어 붙인 자리 → 원래 프레임 번호 글."""
        y = x % self.P if self.d["closed"] else x
        return f"f{y:.0f}" if abs(y - round(y)) < 1e-6 else f"f{y:.1f}"

    def parts(self, a, b):
        e = self.e
        bot = a + int(np.argmin(e[a:b + 1]))
        dm = next((i + e[i] / (e[i] - e[i + 1]) for i in range(a, bot) if e[i] > 0 >= e[i + 1]), None)
        dm_note = ""
        if dm is None:  # 0° 를 안 지남 — 내리침에서 폭 최대
            dm = a + int(np.argmax([self.v("span", i) for i in range(a, bot + 1)]))
            dm_note = "(0° 안 지남 — 폭 최대)"
        um = next((i + (-e[i]) / (e[i + 1] - e[i]) for i in range(bot, b) if e[i] < 0 <= e[i + 1]), None)
        um_note = ""
        if um is None:  # 0° 를 안 지남 — 올림 시간 가운데
            um = (bot + b) / 2
            um_note = "(0° 안 지남 — 올림 시간 가운데)"
        return bot, dm, um, dm_note, um_note


def _wrap(p):
    return (p + 0.5) % 1.0 - 0.5


def _j(vals, fmt):
    return " · ".join(fmt.format(v) for v in vals)


REAL = {
    "F1": "+43°(순항) · 65 – 80°(큰 날갯짓, 추정)", "F2": "−27° · −25 … −32° · −40 … −43°(추정)", "F3": "+11 … +16°(흰머리수리) · +9°(말똥가리)",
    "F4": "꺾임 −25 … −30°(말똥가리 −21 … −54°) · 팔 −13 … −17°", "F5": "꺾임 −26 … −39°(말똥가리 −57 … −64°) · 손목 위 +10 · 끝 위 −6 … +4 · 팔 +15 … +17°",
    "F6": "0.76 – 0.77", "F7": "어깨 ↔ 끝 94 · 손목 위 −1", "F8": "어깨 ↔ 끝 78 · 폭 0.64",
    "F9": "내리침 앞뒤 ± 10(추정) · 바닥 끝 위 −33 · −65 … −68(추정) · 올림 끝 뒤 30 – 60(추정)",
    "F10": "몫 0.47 – 0.68 · 주기는 문헌 2.5 Hz(0.40 s, 검독수리)뿐", "F11": "팔이 앞섬 — 바닥 0.09 – 0.13 · 꼭대기 0.04 주기",
    "F12": "몸 0 … +7° · 발은 꽁지 밑동 · 머리 ± 0.01 L(따라가는 화면)",
    "G1": "팔 +2 … +7° · 손 −2 … +15°(실제 +5 … +10° 추정)", "G2": "손목 앞 +6 · 끝은 손목선 3 뒤", "G3": "끝 깃 0.10 – 0.12 L 위", "G4": "몸 0 … +5° · 발은 꽁지 밑동",
}
NAME = {"F1": "꼭대기 높이", "F2": "바닥 깊이", "F3": "내리침에 끝이 위로 휨", "F4": "바닥에서 손만 깊이", "F5": "올림은 손목이 이끈다", "F6": "올림 폭",
        "F7": "내리침 가운데 다 폄", "F8": "꼭대기는 덜 편 V", "F9": "치는 면", "F10": "박자", "F11": "팔이 손보다 먼저", "F12": "몸 · 다리",
        "G1": "활공 앞 꺾임", "G2": "활공 평면", "G3": "활공 끝 깃", "G4": "활공 몸 · 다리 · 흔들림"}
LIM = {"F1": "꼭대기 끝 각 +30 … +80°", "F2": "바닥 끝 각 −15 … −55°", "F3": "위상 0.05 … 0.45 꺾임 평균 ≥ +5°", "F4": "바닥 꺾임 ≤ −12° · 팔 각 최소 ≥ −25°",
       "F5": "올림 가운데 꺾임 ≤ −20° · 손목 위 ≥ 끝 위 · 팔 각 ≥ +5°", "F6": "올림 가운데 폭 ÷ 내리침 가운데 폭 0.60 … 0.85",
       "F7": "내리침 가운데 어깨 ↔ 끝 ≥ 88 · 손목 위 −10 … +10", "F8": "(알림) 꼭대기 어깨 ↔ 끝 ≤ 92",
       "F9": "내리침 끝 앞 −15 … +20 · 바닥 끝 위 ≤ −20 · 올림 가운데 끝 앞 ≤ −10", "F10": "내리침 몫 0.45 … 0.70 · 주기 0.28 … 0.50 s",
       "F11": "팔 각 최소 · 최대가 손 각보다 0.03 주기 넘게 앞섬", "F12": "몸 축 −5 … +15° · 발이 몸 아랫선 아래 ≤ 0.10 L · 머리 위아래(몸 기준) ≤ 0.03 L",
       "G1": "팔 각 −2 … +10° · 손 각 −5 … +18° · 꺾임 ≥ −5°", "G2": "손목 앞 0 … +12 · 끝 앞 − 손목 앞 −20 … +3 · 어깨 ↔ 끝 ≥ 88",
       "G3": "(알림) 끝 깃이 날개 선보다 0.05 L 넘게 위", "G4": "몸 축 ≤ 8° · 발 F12 와 같이 · (알림) 끝 위아래 ≤ 0.05 L · 롤 진폭 ≤ 8°"}


def _feet(d, sl=slice(None)):
    """(글, 합격 | None) — 발이 몸 아랫선보다 아래로 내려간 거리(L)."""
    if "foot_drop" not in d:
        return "발 못 잼(몸 아랫선 · 발 끝 점 없음)", None
    v = float(d["foot_drop"][sl].max()) / 100
    return f"발이 아랫선 아래 최대 {v:+.2f} L", v <= 0.10


def flap_checks(d):
    """[(번호, 값 글, 판정)] · 구간 글. 판정 = True · False · ALERT · NOALERT · None(못 잼)."""
    c = Cyc(d)
    R = []
    if not c.cycles:
        info = f"주기를 못 나눔(끝 각 {d['elev'].min():+.0f} … {d['elev'].max():+.0f}°)"
        return [(k, info, None) for k in NAME if k.startswith("F")], [info]
    P = [c.parts(a, b) for a, b in c.cycles]
    fps = d["fps"]
    info = []
    for (a, b), (bot, dm, um, dn, un) in zip(c.cycles, P):
        info.append(f"꼭대기 {c.f(a)} → 내리침 가운데 {c.f(dm)}{dn} → 바닥 {c.f(bot)} → 올림 가운데 {c.f(um)}{un} → 다음 꼭대기 {c.f(b)}"
                    f"(한 주기 {b - a} 프레임 = {(b - a) / fps:.3f} s)")
    tops = [a for a, _ in c.cycles]
    bots = [p[0] for p in P]
    # F1 · F2
    tv = [c.v("elev", a) for a in tops]
    R.append(("F1", "꼭대기 끝 각 " + _j(tv, "{:+.0f}°"), all(30 <= v <= 80 for v in tv)))
    bv = [c.v("elev", x) for x in bots]
    R.append(("F2", "바닥 끝 각 " + _j(bv, "{:+.0f}°"), all(-55 <= v <= -15 for v in bv)))
    # F3 — 위상 0.05 … 0.45 의 꺾임 평균(프레임 사이를 곧게 이어 81 점)
    f3 = [float(np.mean([c.v("bend", a + p * (b - a)) for p in np.linspace(0.05, 0.45, 81)])) for a, b in c.cycles]
    R.append(("F3", "꺾임 평균 " + _j(f3, "{:+.0f}°"), all(v >= 5 for v in f3)))
    # F4 — 바닥 꺾임 · 팔 각 최소(한 주기 전체)
    b4 = [c.v("bend", x) for x in bots]
    a4 = [min(c.v("arm_elev", i) for i in range(a, b)) for a, b in c.cycles]
    R.append(("F4", "바닥 꺾임 " + _j(b4, "{:+.0f}°") + " / 팔 각 최소 " + _j(a4, "{:+.0f}°"), all(v <= -12 for v in b4) and all(v >= -25 for v in a4)))
    # F5 — 올림 가운데
    b5 = [c.v("bend", p[2]) for p in P]
    w5 = [c.v("wr_up", p[2]) for p in P]
    t5 = [c.v("up", p[2]) for p in P]
    a5 = [c.v("arm_elev", p[2]) for p in P]
    R.append(("F5", "꺾임 " + _j(b5, "{:+.0f}°") + " / 손목 위 " + _j(w5, "{:+.0f}") + " · 끝 위 " + _j(t5, "{:+.0f}") + " / 팔 각 " + _j(a5, "{:+.0f}°"),
              all(v <= -20 for v in b5) and all(w >= t for w, t in zip(w5, t5)) and all(v >= 5 for v in a5)))
    # F6 — 폭 비
    r6 = [c.v("span", p[2]) / max(c.v("span", p[1]), 1e-9) for p in P]
    R.append(("F6", "폭 " + _j([c.v("span", p[2]) for p in P], "{:.0f}") + " ÷ " + _j([c.v("span", p[1]) for p in P], "{:.0f}") + " = " + _j(r6, "{:.2f}"),
              all(0.60 <= v <= 0.85 for v in r6)))
    # F7 — 내리침 가운데
    d7 = [c.v("dist", p[1]) for p in P]
    w7 = [c.v("wr_up", p[1]) for p in P]
    R.append(("F7", "어깨 ↔ 끝 " + _j(d7, "{:.0f}") + " / 손목 위 " + _j(w7, "{:+.0f}"), all(v >= 88 for v in d7) and all(-10 <= v <= 10 for v in w7)))
    # F8 — 알림
    d8 = [c.v("dist", a) for a in tops]
    R.append(("F8", "꼭대기 어깨 ↔ 끝 " + _j(d8, "{:.0f}"), ALERT if any(v > 92 for v in d8) else NOALERT))
    # F9 — 치는 면
    f9 = [(min(c.v("fwd", i) for i in range(a, p[0] + 1)), max(c.v("fwd", i) for i in range(a, p[0] + 1))) for (a, b), p in zip(c.cycles, P)]
    u9 = [c.v("up", p[0]) for p in P]
    m9 = [c.v("fwd", p[2]) for p in P]
    R.append(("F9", "내리침 끝 앞 " + _j(f9, "{0[0]:+.0f} … {0[1]:+.0f}") + " / 바닥 끝 위 " + _j(u9, "{:+.0f}") + " / 올림 가운데 끝 앞 " + _j(m9, "{:+.0f}"),
              all(-15 <= lo and hi <= 20 for lo, hi in f9) and all(v <= -20 for v in u9) and all(v <= -10 for v in m9)))
    # F10 — 박자
    sh = [(p[0] - a) / (b - a) for (a, b), p in zip(c.cycles, P)]
    per = [(b - a) / fps for a, b in c.cycles]
    R.append(("F10", "내리침 몫 " + _j(sh, "{:.2f}") + " / 한 주기 " + _j(per, "{:.3f} s") + "(" + _j([1 / p for p in per], "{:.1f} Hz") + ")",
              all(0.45 <= v <= 0.70 for v in sh) and all(0.28 <= v <= 0.50 for v in per)))
    # F11 — 팔이 손보다 먼저(프레임 단위)
    lo11, hi11, ok11 = [], [], True
    for a, b in c.cycles:
        fr = np.arange(a, b)
        arm = np.array([c.v("arm_elev", i) for i in fr])
        hand = np.array([c.v("hand_elev", i) for i in fr])
        lmin = _wrap((np.argmin(hand) - np.argmin(arm)) / (b - a))
        lmax = _wrap((np.argmax(hand) - np.argmax(arm)) / (b - a))
        lo11.append(f"{c.f(fr[np.argmin(arm)])} · {c.f(fr[np.argmin(hand)])} → {lmin:+.2f}")
        hi11.append(f"{c.f(fr[np.argmax(arm)])} · {c.f(fr[np.argmax(hand)])} → {lmax:+.2f}")
        ok11 = ok11 and lmin > 0.03 and lmax > 0.03
    R.append(("F11", "최소(팔 · 손 → 앞섬 주기) " + " / ".join(lo11) + " ; 최대 " + " / ".join(hi11), ok11))
    # F12 — 몸 · 다리 · 머리(머리는 몸 spine.001 기준 — 따라가는 화면과 같게. 세계 높이는 참고)
    fr = c.idx[:c.P] if d["closed"] else np.arange(len(d["t"]))
    body = d["body"][fr]
    hr = float(np.ptp(d["head_rel"][fr])) / 100
    hw = float(np.ptp(d["head_z"][fr])) / 100
    ft, fok = _feet(d, fr)
    ok = -5 <= body.min() and body.max() <= 15 and hr <= 0.03 and (fok is not False)
    ok = bool(ok)
    R.append(("F12", f"몸 축 {body.min():+.0f} … {body.max():+.0f}° / {ft} / 머리 위아래(몸 기준) {hr:.3f} L(세계 높이 {hw:.3f} L — 참고)", ok))
    return R, info


def glide_checks(d):
    n = len(d["t"])
    fr = np.arange(n - 1 if d["closed"] and n > 2 else n)
    g = {k: d[k][fr] for k in ("arm_elev", "hand_elev", "bend", "wr_fwd", "fwd", "dist", "body", "tip_z", "roll")}
    R = []
    ae, he, be = g["arm_elev"], g["hand_elev"], g["bend"]
    R.append(("G1", f"팔 각 {ae.min():+.0f} … {ae.max():+.0f}° / 손 각 {he.min():+.0f} … {he.max():+.0f}° / 꺾임 {be.min():+.0f} … {be.max():+.0f}°",
              -2 <= ae.min() and ae.max() <= 10 and -5 <= he.min() and he.max() <= 18 and be.min() >= -5))
    wf, tw = g["wr_fwd"], g["fwd"] - g["wr_fwd"]
    R.append(("G2", f"손목 앞 {wf.min():+.0f} … {wf.max():+.0f} / 끝 앞 − 손목 앞 {tw.min():+.0f} … {tw.max():+.0f} / 어깨 ↔ 끝 최소 {g['dist'].min():.0f}",
              0 <= wf.min() and wf.max() <= 12 and -20 <= tw.min() and tw.max() <= 3 and g["dist"].min() >= 88))
    R.append(("G3", f"못 잼 — 점이 어깨 · 손목 · 끝 정점뿐이라 손 선 위 끝 깃 말림을 가를 수 없다(참고: 손 전체 꺾임 {be.mean():+.0f}°)", None))
    ft, fok = _feet(d, fr)
    tz = float(np.ptp(g["tip_z"])) / 100
    rl = float(np.abs(g["roll"] - np.median(g["roll"])).max())
    ok = bool(g["body"].max() <= 8 and (fok is not False))
    alert = tz > 0.05 or rl > 8
    R.append(("G4", f"몸 축 {g['body'].min():+.0f} … {g['body'].max():+.0f}° / {ft} / 끝 위아래 {tz:.3f} L · 롤 진폭 {rl:.1f}°" + (" — 알림 걸림" if alert else ""), PASS_ALERT if ok and alert else ok))
    return R


def _norm(ok):
    return ok if ok is None or isinstance(ok, str) else bool(ok)


def evaluate(z, L=0.0, side="L", flap="flap", glide="glide"):
    """{rows: [(번호, 이름, 한도, 실제 범위, 우리 값, 판정)], info: [글], series: {동작: dict}}"""
    rows, info, ser = [], [], {}
    if flap in z:
        d = series(z, flap, side, L)
        ser[flap] = d
        R, inf = flap_checks(d)
        info += [f"{flap}: {len(d['t'])} 프레임 · {d['fps']:.0f} fps · L {d['L']:.3f} m · " + ("고리(마지막 = 처음 — 빼고 읽음)" if d["closed"] else "고리 아님")] + [f"  - {x}" for x in inf]
        rows += [(k, NAME[k], LIM[k], REAL[k], txt, _norm(ok)) for k, txt, ok in R]
    else:
        info.append(f"{flap}: 동작 없음")
        rows += [(k, NAME[k], LIM[k], REAL[k], "동작 없음", None) for k in NAME if k.startswith("F")]
    if glide in z:
        d = series(z, glide, side, L)
        ser[glide] = d
        info.append(f"{glide}: {len(d['t'])} 프레임 · L {d['L']:.3f} m · " + ("고리" if d["closed"] else "고리 아님") + " — 모든 프레임")
        rows += [(k, NAME[k], LIM[k], REAL[k], txt, _norm(ok)) for k, txt, ok in glide_checks(d)]
    else:
        info.append(f"{glide}: 동작 없음")
        rows += [(k, NAME[k], LIM[k], REAL[k], "동작 없음", None) for k in NAME if k.startswith("G")]
    return dict(rows=rows, info=info, series=ser)


def mark(ok):
    return {True: "✅ 통과", False: "❌ 실패", ALERT: "△ 알림", NOALERT: "✅ 알림 없음", PASS_ALERT: "✅ 통과 · △ 알림", None: "— 못 잼"}[ok]


def tally(rows, prefix):
    r = [x for x in rows if x[0].startswith(prefix)]
    j = [x for x in r if x[5] in (True, False, PASS_ALERT) and x[5] is not None]
    return (f"{sum(1 for x in j if x[5] is True or x[5] == PASS_ALERT)} ÷ {len(j)}"
            + f"(알림 {sum(1 for x in r if x[5] in (ALERT, PASS_ALERT) or '알림 걸림' in x[4])} · 못 잼 {sum(1 for x in r if x[5] is None)})")


def markdown(title, res):
    out = [f"### 나는 날갯짓 · 활공 검사 — {title}", "", "구간:", ""] + [f"- {x}" if not x.startswith("  ") else x for x in res["info"]]
    out += ["", "| # | 이름 | 한도 | 실제 새(잰 범위) | 우리 값 | 판정 |", "|---|---|---|---|---|---|"]
    out += [f"| {k} | {nm} | {lim} | {real} | {txt} | {mark(ok)} |" for k, nm, lim, real, txt, ok in res["rows"]]
    out += ["", f"통과 — 나는 날갯짓 {tally(res['rows'], 'F')} · 활공 {tally(res['rows'], 'G')}"]
    return out


def rows_json(res):
    return [dict(no=k, name=nm, limit=lim, real=real, ours=txt, verdict=(ok if isinstance(ok, bool) or ok is None else str(ok))) for k, nm, lim, real, txt, ok in res["rows"]]


def plot(res, path, stages=None, flap="flap", glide="glide"):
    """길 그림(앞 · 옆 · 위) — 우리 끝 · 손목 길과 날개 선(어깨 → 손목 → 끝), 기준서 단계 값(flap-stages.json)."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams["font.family"] = "Malgun Gothic"
    plt.rcParams["axes.unicode_minus"] = False
    J = json.load(open(stages, encoding="utf-8")) if stages else None
    V = (("앞에서(옆 → · 위 ↑)", 0, 2), ("옆에서(← 앞 · 위 ↑)", 1, 2), ("위에서(옆 → · 앞 ↑)", 0, 1))
    fig, ax = plt.subplots(2, 3, figsize=(21, 14))
    d = res["series"].get(flap)
    fr = []
    if d is not None:  # 첫 주기만(꼭대기 → 다음 꼭대기 앞) — 같은 주기가 겹쳐 글자가 엉키지 않게
        c = Cyc(d)
        fr = [int(i) for i in (c.idx[c.cycles[0][0]:c.cycles[0][1]] if c.cycles else np.arange(len(d["t"]) - (1 if d["closed"] else 0)))]

    def hx(ix, q):  # 옆 보기는 앞이 왼쪽
        return -q if ix == 1 else q

    for j, (title, ix, iy) in enumerate(V):
        x = ax[0][j]
        if d is not None:
            n = len(fr)
            T = np.stack([d["out"], d["fwd"], d["up"]], 1)[fr] / 100
            Wp = np.stack([d["wr_out"], d["wr_fwd"], d["wr_up"]], 1)[fr] / 100
            col = plt.cm.turbo(np.linspace(0, 1, n))
            x.plot(hx(ix, np.r_[T[:, ix], T[:1, ix]]), np.r_[T[:, iy], T[:1, iy]], "-", color="#d62728", lw=1.6, label=f"우리 {flap} 끝")
            x.scatter(hx(ix, T[:, ix]), T[:, iy], c=col, s=30, zorder=3)
            x.plot(hx(ix, np.r_[Wp[:, ix], Wp[:1, ix]]), np.r_[Wp[:, iy], Wp[:1, iy]], "--", color="#d62728", lw=1.0, label=f"우리 {flap} 손목")
            for i, f in enumerate(fr):
                x.annotate(f"f{f}", (hx(ix, T[i, ix]), T[i, iy]), fontsize=8, color="#d62728", xytext=(3, 3), textcoords="offset points")
        if J:
            st = J["stages"]
            Ts = np.array([s["tip_body"] for s in st])
            Ws = np.array([s["wrist_body"] for s in st])
            x.plot(hx(ix, np.r_[Ts[:, ix], Ts[:1, ix]]), np.r_[Ts[:, iy], Ts[:1, iy]], "-o", color="k", lw=2, ms=5, label="기준서 끝(앞뒤는 추정)")
            x.plot(hx(ix, np.r_[Ws[:, ix], Ws[:1, ix]]), np.r_[Ws[:, iy], Ws[:1, iy]], ":o", color="k", lw=1.2, ms=3, label="기준서 손목")
            for k in range(len(st)):
                x.annotate(str(k), (hx(ix, Ts[k, ix]), Ts[k, iy]), fontsize=11, fontweight="bold", xytext=(-10, 4), textcoords="offset points")
        x.plot([0], [0], "k+", ms=12)
        x.axhline(0, color="#bbb", lw=.6)
        x.axvline(0, color="#bbb", lw=.6)
        x.set_aspect("equal")
        x.set_xlim(-1.1, 1.1)
        x.set_ylim(-1.1, 1.1)
        x.set_title(f"끝 · 손목 길 — {title} · 어깨 기준, L 의 몫")
        x.legend(loc="lower left", fontsize=9)
    # 아래 줄: 앞에서 본 날개 선(어깨 → 손목 → 끝) — 우리 flap 프레임마다 · 기준서 단계마다 · 활공
    x = ax[1][0]
    if d is not None:
        col = plt.cm.turbo(np.linspace(0, 1, len(fr)))
        for i, f in enumerate(fr):
            x.plot([0, d["wr_out"][f] / 100, d["out"][f] / 100], [0, d["wr_up"][f] / 100, d["up"][f] / 100], "-o", color=col[i], ms=3, lw=1.4)
            x.annotate(f"f{f} {d['bend'][f]:+.0f}°", (d["out"][f] / 100, d["up"][f] / 100), fontsize=8, color=col[i], xytext=(3, 0), textcoords="offset points")
    x.set_title(f"우리 {flap} 날개 선 — 앞에서(숫자 = 꺾임)")
    x = ax[1][1]
    if J:
        col = plt.cm.turbo(np.linspace(0, 1, len(J["stages"])))
        for k, s in enumerate(J["stages"]):
            w, t = s["wrist_body"], s["tip_body"]
            x.plot([0, w[0], t[0]], [0, w[2], t[2]], "-o", color=col[k], ms=3, lw=1.6)
            x.annotate(f"{s['stage']} {s['bend']:+d}°", (t[0], t[2]), fontsize=8, color=col[k], xytext=(3, 0), textcoords="offset points")
    x.set_title("기준서 단계 날개 선 — 앞에서(flap-stages.json, 숫자 = 꺾임)")
    x = ax[1][2]
    g = res["series"].get(glide)
    if g is not None:
        for f in range(0, len(g["t"]), 6):
            x.plot([0, g["wr_out"][f] / 100, g["out"][f] / 100], [0, g["wr_up"][f] / 100, g["up"][f] / 100], "-o", color="#d62728", ms=3, lw=1.2, alpha=.7)
        x.plot([], [], "-", color="#d62728", label=f"우리 {glide}(6 프레임마다)")
    if J and "glide" in J:
        gj = J["glide"]
        for a_ in gj["arm_elev"]:
            for h_ in gj["hand_elev"]:
                w = 0.47 * np.array([np.cos(np.radians(a_)), np.sin(np.radians(a_))])
                t = w + 0.53 * np.array([np.cos(np.radians(h_)), np.sin(np.radians(h_))])
                x.plot([0, w[0], t[0]], [0, w[1], t[1]], "-", color="k", lw=1, alpha=.6)
        x.plot([], [], "-", color="k", label="기준서 활공 끝값(팔 0 · 7° × 손 -2 · 15°, 손목 47 % 점)")
    x.legend(loc="lower left", fontsize=9)
    x.set_title("활공 날개 선 — 앞에서")
    for x in ax[1]:
        x.plot([0], [0], "k+", ms=12)
        x.axhline(0, color="#bbb", lw=.6)
        x.axvline(0, color="#bbb", lw=.6)
        x.set_aspect("equal")
        x.set_xlim(-0.1, 1.1)
        x.set_ylim(-0.6, 1.0)
    fig.tight_layout()
    fig.savefig(path, dpi=70)
    return path


if __name__ == "__main__":
    a = sys.argv[1:]

    def opt(n, dflt):
        return a[a.index(n) + 1] if n in a else dflt

    L_FIX, SIDE = float(opt("--L", "0")), opt("--side", "L")
    FLAP, GLIDE, STAGES, PLOT = opt("--flap", "flap"), opt("--glide", "glide"), opt("--stages", ""), opt("--plot", "")
    sets = [x.split("=", 1) for x in a if "=" in x and not x.startswith("--")]
    first = None
    for name, p in sets:
        z = np.load(p)
        res = evaluate(z, L_FIX, SIDE, FLAP, GLIDE)
        first = first or res
        print("\n".join(markdown(name, res)) + "\n")
    if PLOT and first:
        print(f"그림 {plot(first, PLOT, STAGES or None, FLAP, GLIDE)}")
