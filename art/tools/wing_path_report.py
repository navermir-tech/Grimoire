"""새 날개 길 표 · 궤적 그림(blender_wing_path.py 의 npz → 글 · 그림, 블렌더 없이).

    python art/tools/wing_path_report.py <이름=npz> [<이름=npz> …] --action wingflap [--plot out.png] [--csv out.csv] [--side L]

열(왼 날개 기본):
- 끝 옆 · 앞 · 위: 날개 끝 − 어깨, 세계 축(옆 = 몸 밖, 앞 = 머리 쪽 수평, 위), 날개 길이(어깨 → 끝 최대)의 %.
- 등축 · 머리축: 같은 벡터를 몸 축(골반 → 목)으로 — 등축 + 등 쪽 / − 배 쪽, 머리축 + 머리 쪽 / − 꽁지 쪽.
- 끝 각: 세계 수평에서 + 위. 폭: 두 날개 끝 사이 옆 거리 ÷ 쉼(편 날개) 폭 어림(어깨 → 끝 최대 × 2).
- 팔꿈치 · 손목: 안쪽 각(180 = 곧음). 면: 날개 면 법선이 세계 위에서 몇 도(0 = 수평 면, 90 = 선 면).
"""
import sys
import numpy as np

a = sys.argv[1:]


def opt(n, d):
    return a[a.index(n) + 1] if n in a else d


ACT, PLOT, CSV, SIDE = opt("--action", "wingflap"), opt("--plot", ""), opt("--csv", ""), opt("--side", "L")
SETS = [x.split("=", 1) for x in a if "=" in x and not x.startswith("--")]


def ang(u, v):
    u = u / np.maximum(np.linalg.norm(u, axis=1, keepdims=True), 1e-9)
    v = v / np.maximum(np.linalg.norm(v, axis=1, keepdims=True), 1e-9)
    return np.degrees(np.arccos(np.clip((u * v).sum(1), -1, 1)))


def table(npz, act, side="L"):
    A = npz[act]
    k, sg = (0, 1.0) if side == "L" else (5, -1.0)
    S, E, W, T, TE = (A[:, k + i] for i in range(5))
    pel, neck = A[:, 10], A[:, 11]
    L = max(np.linalg.norm(T - S, axis=1).max(), 1e-6)
    b = neck - pel
    b[:, 0] = 0
    b /= np.linalg.norm(b, axis=1, keepdims=True)
    dors = np.stack([np.zeros(len(b)), b[:, 2], -b[:, 1]], 1)
    v = (T - S) / L
    n = np.cross(W - S, TE - S)
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
    return dict(
        out=100 * v[:, 0] * sg, fwd=-100 * v[:, 1], up=100 * v[:, 2],
        dors=100 * (v * dors).sum(1), cran=100 * (v * b).sum(1),
        elev=np.degrees(np.arctan2(v[:, 2], np.hypot(v[:, 0], v[:, 1]))),
        span=100 * np.abs(A[:, 3, 0] - A[:, 8, 0]) / (2 * L),
        elbow=ang(S - E, W - E), wrist=ang(E - W, T - W), face=np.degrees(np.arccos(np.clip(np.abs(n[:, 2]), 0, 1))),
        body=np.degrees(np.arctan2(b[:, 2], -b[:, 1])), L=L,
        wr=(W - S) / L, el=(E - S) / L, tip=v)


COLS = (("out", "끝 옆%"), ("fwd", "앞%"), ("up", "위%"), ("dors", "등축%"), ("cran", "머리축%"), ("elev", "끝 각°"), ("span", "폭%"),
        ("elbow", "팔꿈치°"), ("wrist", "손목°"), ("face", "면°"), ("body", "몸 축°"))

if __name__ == "__main__":
    res = []
    for name, p in SETS:
        z = np.load(p)
        if ACT not in z:
            print(f"{name}: {ACT} 없음")
            continue
        t = table(z, ACT, SIDE)
        res.append((name, t))
        print(f"\n## {name} · {ACT} · {SIDE} 날개 길이 {t['L']:.2f} m")
        print("| f | " + " | ".join(h for _, h in COLS) + " |\n|" + "---|" * (len(COLS) + 1))
        for f in range(len(t["out"])):
            print(f"| {f} | " + " | ".join(f"{t[c][f]:.0f}" for c, _ in COLS) + " |")
        if CSV:
            with open(CSV.replace(".csv", f"_{name}.csv"), "w", encoding="utf-8") as h:
                h.write("f," + ",".join(c for c, _ in COLS) + "\n")
                for f in range(len(t["out"])):
                    h.write(f"{f}," + ",".join(f"{t[c][f]:.1f}" for c, _ in COLS) + "\n")
    if PLOT and res:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        plt.rcParams["font.family"] = "Malgun Gothic"
        plt.rcParams["axes.unicode_minus"] = False
        V = (("앞에서(옆 × 위)", lambda p: (p[:, 0] * (1 if SIDE == "L" else -1), p[:, 2])),
             ("옆에서(앞 ← → 뒤 × 위)", lambda p: (p[:, 1], p[:, 2])),
             ("위에서(옆 × 앞뒤, 아래 = 앞)", lambda p: (p[:, 0] * (1 if SIDE == "L" else -1), p[:, 1])))
        fig, ax = plt.subplots(len(res), 3, figsize=(18, 6 * len(res)), squeeze=False)
        for r, (name, t) in enumerate(res):
            n = len(t["tip"])
            c = plt.cm.turbo(np.linspace(0, 1, n))
            for j, (title, pr) in enumerate(V):
                x = ax[r][j]
                for f in range(0, n, max(1, n // 18)):
                    J = np.array([[0, 0, 0], t["el"][f], t["wr"][f], t["tip"][f]])
                    q = pr(J)
                    x.plot(q[0], q[1], "-", color=c[f], lw=1.2, alpha=.8)
                q = pr(t["tip"])
                x.plot(q[0], q[1], "-", color="k", lw=.8, alpha=.5)
                x.scatter(q[0], q[1], c=c, s=28, zorder=3)
                for f in range(0, n, 4):
                    x.annotate(f"f{f}", (q[0][f], q[1][f]), fontsize=9)
                q = pr(t["wr"])
                x.plot(q[0], q[1], ":", color="grey")
                x.axhline(0, color="#bbb", lw=.6)
                x.axvline(0, color="#bbb", lw=.6)
                x.set_aspect("equal")
                x.set_xlim(-1.15, 1.15)
                x.set_ylim(-1.15, 1.15)
                x.set_title(f"{name} · {ACT} — {title}")
        fig.tight_layout()
        fig.savefig(PLOT, dpi=75)
        print(f"그림 {PLOT}")
