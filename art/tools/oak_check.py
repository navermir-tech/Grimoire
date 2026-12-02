# 참나무 · 사과나무 자동 검수(2026-12-01 — 사용자 「가지가 인위적으로 꺾인 나무 · 가지 없이 잎만 · 갈래에서 끊겨 보임」).
#   python art/tools/oak_check.py [art/trees]          → <폴더>/check/report.json + 표 출력
# blender_oak.py 가 메시와 함께 내보낸 뼈대(<폴더>/check/<메시>_skel.json — 관 중심선 · 반지름 · 부모 · 잎 카드 가운데)를 본다.
#   (a) 꺾임: 이어진 마디 사이 각 > KINK°, 굵은 가지가 갈래에서 > FORK_KINK° 로 한 점에서 튀어나옴 — 「인위적으로 꺾임」
#       (첫 판 뼈대는 마디 각이 최대 24° 로 매끈했고, 눈에 띈 꺾임은 줄기 꼭대기에서 굵은 가지가 옆으로 꺾여 나오는 갈래였다)
#   (b) 뜬 잎: 잎 카드 가운데에서 가장 가까운 가지 겉까지 > LEAF_GAP m — 「가지 없이 잎만」
#   (c) 끊김: 자식 밑동이 부모 겉 밖(틈) · 부모 끝 너머에서 시작, 자식이 부모보다 굵음, 덮이지 않은 굵은 관 끝(열린 구멍)
#   (d) 굵어짐: 한 가지 안에서 끝으로 가며 반지름이 THICKEN 배 넘게 커지는 곳
# 덧: 다빈치 비 — 갈래에서 (부모 뒤² + 자식²) / 부모 앞² (1 에 가까울수록 자연스럽다)
import json
import math
import os
import sys

KINK = 35.0
FORK_KINK = 55.0
LEAF_GAP = 0.45
THICKEN = 1.05
OPEN_END = 0.04          # 이보다 굵은 관 끝이 다른 관에 묻히지 않으면 구멍으로 보인다


def sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def norm(a):
    return math.sqrt(dot(a, a))


def angle(u, v):
    nu, nv = norm(u), norm(v)
    if nu < 1e-6 or nv < 1e-6:
        return 0.0
    return math.degrees(math.acos(max(-1.0, min(1.0, dot(u, v) / (nu * nv)))))


def seg_closest(p, a, b):
    """선분 ab 위 p 에 가장 가까운 점의 매개 t(0~1, 자르지 않은 값도 돌려준다)"""
    ab = sub(b, a)
    L2 = dot(ab, ab)
    t_raw = dot(sub(p, a), ab) / L2 if L2 > 1e-12 else 0.0
    t = max(0.0, min(1.0, t_raw))
    q = (a[0] + ab[0] * t, a[1] + ab[1] * t, a[2] + ab[2] * t)
    return t, t_raw, norm(sub(p, q))


def near_chain(p, ch):
    """p 에서 관 ch 의 겉까지 거리(음수 = 안), 가장 가까운 마디 · 매개 · 그 자리 반지름"""
    best = (1e9, 0, 0.0, 0.0, 0.0)
    pts, rr = ch["pts"], ch["radii"]
    for i in range(len(pts) - 1):
        t, t_raw, d = seg_closest(p, pts[i], pts[i + 1])
        r = rr[i] + (rr[i + 1] - rr[i]) * t
        if d - r < best[0]:
            best = (d - r, i, t, t_raw, r)
    return best


def check(skel):
    chains, leaves = skel["chains"], skel["leaves"]
    wood = [c for c in chains if c["kind"] != "root"]
    out = dict(a=[], b=[], c=[], d=[])
    davinci = []
    # (a) 꺾임 · (d) 굵어짐
    for ci, ch in enumerate(chains):
        pts, rr = ch["pts"], ch["radii"]
        for i in range(1, len(pts) - 1):
            ang = angle(sub(pts[i], pts[i - 1]), sub(pts[i + 1], pts[i]))
            if ang > KINK and rr[i] > 0.015:
                out["a"].append(dict(p=pts[i], v=round(ang, 1), chain=ci))
        for i in range(len(rr) - 1):
            if rr[i + 1] > rr[i] * THICKEN and rr[i + 1] - rr[i] > 0.005:
                out["d"].append(dict(p=pts[i + 1], v=round(rr[i + 1] / rr[i], 2), chain=ci))
    # (c) 끊김 — 갈래 밑동, (a) 갈래 급꺾임 — 굵은 가지(4 cm 넘고 부모의 45 % 넘게 굵음)가 부모에서 FORK_KINK° 넘게 꺾여 한 점에서 튀어나옴
    kids = {}
    for ci, ch in enumerate(chains):
        if ch["parent"] < 0 or ch["kind"] == "root":
            continue
        par = chains[ch["parent"]]
        p0 = ch["pts"][0]
        d_surf, i, t, t_raw, rp = near_chain(p0, par)
        rc = ch["radii"][0]
        if rc >= 0.04 and rc >= 0.45 * rp:
            acc, k = 0.0, 1
            while k < len(ch["pts"]) - 1 and acc + norm(sub(ch["pts"][k], ch["pts"][k - 1])) < 0.6:
                acc += norm(sub(ch["pts"][k], ch["pts"][k - 1]))
                k += 1
            ang = angle(sub(par["pts"][i + 1], par["pts"][i]), sub(ch["pts"][k], p0))
            if ang > FORK_KINK:
                out["a"].append(dict(p=p0, v=round(ang, 1), chain=ci, fork=True))
        kids.setdefault(ch["parent"], []).append((i + t, ch["radii"][0]))
        last = len(par["pts"]) - 2
        beyond = (i == last and t_raw > 1.0) and norm(sub(p0, par["pts"][-1])) > 0.02
        if beyond:
            out["c"].append(dict(p=p0, v="부모 끝 너머", chain=ci))
        elif d_surf > -0.25 * rp:                           # 밑동 가운데가 부모 겉 가까이 · 밖 — 자식 관 반쪽이 밖으로 드러나 틈
            out["c"].append(dict(p=p0, v=f"틈 {d_surf + rp:.2f}/{rp:.2f}", chain=ci))
        if ch["radii"][0] > rp * 1.0 + 0.005:
            out["c"].append(dict(p=p0, v=f"자식이 더 굵음 {ch['radii'][0]:.2f}>{rp:.2f}", chain=ci))
    # (c) 열린 관 끝(다른 관 속에 묻히지 않은 굵은 끝)
    for ci, ch in enumerate(chains):
        if ch["kind"] == "root":
            continue
        r_end = ch["radii"][-1]
        if r_end <= OPEN_END:
            continue
        p = ch["pts"][-1]
        buried = any(near_chain(p, o)[0] < -r_end * 0.8 for oj, o in enumerate(wood) if o is not ch)
        if not buried:
            out["c"].append(dict(p=p, v=f"열린 끝 r {r_end:.2f}", chain=ci))
    # 다빈치 비
    for pi, ks in kids.items():
        par = chains[pi]
        for s, rc in ks:
            i = min(int(s), len(par["radii"]) - 2)
            before = par["radii"][i]                                     # 갈래 바로 앞 · 뒤 마디
            after = par["radii"][i + 1]
            davinci.append((after ** 2 + rc ** 2) / max(before ** 2, 1e-6))
    # (b) 뜬 잎
    for li, (p, kind) in enumerate(leaves):
        gap = min(near_chain(p, c)[0] for c in wood)
        if gap > LEAF_GAP:
            out["b"].append(dict(p=p, v=round(gap, 2), kind=kind, i=li))
    summary = {k: len(v) for k, v in out.items()}
    summary["leaves"] = len(leaves)
    summary["b_pct"] = round(100.0 * summary["b"] / max(len(leaves), 1), 1)
    summary["b_max"] = max([x["v"] for x in out["b"]], default=0.0)
    summary["a_max"] = max([x["v"] for x in out["a"]], default=0.0)
    summary["davinci"] = round(sum(davinci) / max(len(davinci), 1), 2)
    summary["faces"] = skel.get("faces")
    summary["chains"] = len(chains)
    return summary, out


def main():
    folder = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "trees")
    cdir = os.path.join(folder, "check")
    report = {}
    print(f"{'변형':<16}{'면':>7}{'잎':>6}{'(a)꺾임':>9}{'최대°':>7}{'(b)뜬잎':>9}{'%':>6}{'최대m':>7}{'(c)끊김':>9}{'(d)굵어짐':>10}{'다빈치':>8}")
    for f in sorted(os.listdir(cdir)):
        if not f.endswith("_skel.json"):
            continue
        name = f[:-len("_skel.json")]
        s, out = check(json.load(open(os.path.join(cdir, f), encoding="utf-8")))
        report[name] = dict(summary=s, defects=out)
        print(f"{name:<16}{s['faces']:>7}{s['leaves']:>6}{s['a']:>9}{s['a_max']:>7}{s['b']:>9}{s['b_pct']:>6}{s['b_max']:>7}{s['c']:>9}{s['d']:>10}{s['davinci']:>8}")
    tot = {k: sum(r["summary"][k] for r in report.values()) for k in ("a", "b", "c", "d", "leaves")}
    print(f"{'합':<16}{'':>7}{tot['leaves']:>6}{tot['a']:>9}{'':>7}{tot['b']:>9}{'':>6}{'':>7}{tot['c']:>9}{tot['d']:>10}")
    json.dump(report, open(os.path.join(cdir, "report.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=0)


if __name__ == "__main__":
    main()
