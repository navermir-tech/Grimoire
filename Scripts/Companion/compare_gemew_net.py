"""젬냥 2 인 화면 견줌 — 서버 · 손님의 Grim.Gemew.Trace 로그를 같은 시각(로그 앞 시각 — 같은 PC)으로 맞춰 동작 · 자리 · 방향을 견준다.

    python Scripts/Companion/compare_gemew_net.py Saved/NetCheckGemewStep        # 언리얼 둘(server.log · client.log)
    python Scripts/Companion/compare_gemew_net.py Saved/PieGemewNet/editor.log   # 언리얼 하나(에디터 플레이 — 줄의 net= 으로 가름)

몸 = 액터가 아니라 발끝 뼈가 액터에서 어디 있는지 — 손님 화면에서 메시만 돌거나 뜨면 액터 자리 · 동작은 같아도 여기서 걸린다.
"""
import bisect
import math
import os
import re
import statistics as st
import sys
from datetime import datetime



def load(path, net=None):
    rows = []
    for line in open(path, encoding="utf-8", errors="replace"):
        m = re.match(r"\[([\d.]+-[\d.]+):(\d+)\].*gemew-trace (.*)", line)
        if not m:
            continue
        d = dict(p.split("=", 1) for p in m.group(3).split())
        if net is not None and int(d["net"]) != net:
            continue
        t = datetime.strptime(m.group(1), "%Y.%m.%d-%H.%M.%S").timestamp() + int(m.group(2)) / 1000
        rows.append({"t": t, "clip": d["clip"].rsplit(",", 1)[0], "step": int(d["step"]), "fly": int(d["fly"]),
                     "at": [float(x) for x in d["at"].split(",")], "yaw": float(d["yaw"]),
                     "bones": {k: [float(x) for x in v.split(",")] for k, v in d.items() if "toe" in k}})
    return rows


def facing(b):
    """뒷발 가운데 → 앞발 가운데 방향(도)"""
    x, y = (b["front_toe_L"][i] + b["front_toe_R"][i] - b["toe_L"][i] - b["toe_R"][i] for i in (0, 1))
    return math.degrees(math.atan2(y, x))


def segments(rows):
    out = []
    for r in rows:
        if not out or out[-1][0] != r["clip"]:
            out.append([r["clip"], r["t"], r["t"]])
        out[-1][2] = r["t"]
    return out


def main(d):
    s, c = (load(d, 2), load(d, 3)) if os.path.isfile(d) else (load(f"{d}/server.log"), load(f"{d}/client.log"))
    if not s or not c:
        sys.exit(f"gemew-trace 줄 없음(서버 {len(s)} · 손님 {len(c)})")
    t0 = max(s[0]["t"], c[0]["t"])
    print(f"서버 {len(s)} 프레임 · 손님 {len(c)} 프레임")
    ss, cs = segments(s), segments(c)
    print("서버 동작 :", " → ".join(f"{x[0]}({x[1] - t0:.1f}s)" for x in ss))
    print("손님 동작 :", " → ".join(f"{x[0]}({x[1] - t0:.1f}s)" for x in cs))
    # 서버의 동작마다 손님에서 같은 동작이 시작한 때(1.5 초 안)
    print("동작          서버 시작  길이   손님 늦음 ms  손님 길이")
    miss, lags, used = 0, [], set()
    for clip, a, b in ss:
        near = [(abs(x[1] - a), i) for i, x in enumerate(cs) if x[0] == clip and i not in used and abs(x[1] - a) < 1.5]
        if a < t0 + 0.05:
            continue
        if not near:
            miss += 1
            print(f"{clip:12s} {a - t0:8.2f} {b - a:6.2f}   손님 화면에 없음")
            continue
        i = min(near)[1]
        used.add(i)
        lags.append((cs[i][1] - a) * 1000)
        print(f"{clip:12s} {a - t0:8.2f} {b - a:6.2f} {lags[-1]:10.0f} {cs[i][2] - cs[i][1]:10.2f}")
    extra = [x[0] for i, x in enumerate(cs) if i not in used and x[1] > t0 + 0.05]
    # 자리 — 손님은 조금 늦게 보이므로 같은 시각 차와, 가장 잘 맞는 늦음을 뺀 차를 둘 다 낸다
    ts = [r["t"] for r in s]

    def diff(lag):
        out = []
        for r in c:
            i = bisect.bisect_left(ts, r["t"] - lag)
            if 0 < i < len(ts):
                a, b = s[i - 1], s[i]
                k = (r["t"] - lag - a["t"]) / max(1e-6, b["t"] - a["t"])
                at = [x + (y - x) * k for x, y in zip(a["at"], b["at"])]
                yaw = a["yaw"] + ((b["yaw"] - a["yaw"] + 180) % 360 - 180) * k
                out.append((math.dist(at[:2], r["at"][:2]), abs(at[2] - r["at"][2]), abs((yaw - r["yaw"] + 180) % 360 - 180)))
        return out

    best = min((i * 0.01 for i in range(0, 41)), key=lambda g: st.mean(x[0] for x in diff(g)))
    for name, g in (("같은 시각", 0.0), (f"늦음 {best * 1000:.0f} ms 빼고", best)):
        x = diff(g)
        print(f"{name}: 자리 차 가운데 {st.median(v[0] for v in x):.1f} · 최대 {max(v[0] for v in x):.1f} cm, 높이 최대 {max(v[1] for v in x):.1f} cm, 방향 최대 {max(v[2] for v in x):.1f}°")
    for name, rows in (("서버", s), ("손님", c)):
        rows = [r for r in rows if r["fly"] == 0]
        sole = min(b[2] - r["at"][2] for r in rows for b in r["bones"].values())
        turn = st.median((facing(r["bones"]) - r["yaw"] + 180) % 360 - 180 for r in rows)
        print(f"{name} 몸: 가장 낮은 발끝 뼈 = 액터 {sole:+.1f} cm, 몸이 보는 쪽 = 액터 방향 {turn:+.0f}°")
    e = math.dist(s[-1]["at"], c[-1]["at"])
    print(f"끝 자리 차 {e:.1f} cm · 동작 늦음 최대 {max(lags or [0]):.0f} ms · 손님에 없는 동작 {miss} · 손님에만 있는 동작 {extra}")


main(sys.argv[1])
