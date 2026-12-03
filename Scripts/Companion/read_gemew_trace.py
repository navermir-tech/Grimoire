"""Grim.Gemew.Trace 로그 읽기 — 동작 구간마다 시간 · 간 거리 · 돈 각도 · 디딘 발 밀림 · 발 속도.

    python Scripts/Companion/read_gemew_trace.py Saved/QA/shoot-gemew-step.log

디딘 발 = 발끝 뼈가 그 발의 가장 낮은 높이에서 PLANT cm 안. 밀림 = 디딘 구간 하나에서 발이 땅 위로 옮긴 거리(cm).
"""
import math
import re
import sys

PLANT = 0.6
rows = []
for line in open(sys.argv[1], encoding="utf-8", errors="replace"):
    m = re.search(r"gemew-trace (.*)", line)
    if not m:
        continue
    d = dict(p.split("=", 1) for p in m.group(1).split())
    r = {k: float(d[k]) for k in ("t", "dt", "yaw", "speed")}
    r["step"], r["fly"], r["state"] = int(d["step"]), int(d["fly"]), int(d["state"])
    r["clip"], ph = d["clip"].rsplit(",", 1)
    r["phase"] = float(ph)
    r["at"] = [float(x) for x in d["at"].split(",")]
    r["bones"] = {k: [float(x) for x in v.split(",")] for k, v in d.items() if "toe" in k or k in ("head", "hips")}
    rows.append(r)
if not rows:
    sys.exit("gemew-trace 줄 없음")
feet = [b for b in rows[0]["bones"] if "toe" in b]
walk = [r for r in rows if r["fly"] == 0 and r["clip"] in ("Walk", "Idle")] or rows
low = {b: min(r["bones"][b][2] - r["at"][2] for r in walk) for b in feet}

segs = []
for r in rows:
    key = (r["clip"], r["step"], r["fly"], r["state"])
    if not segs or segs[-1][0] != key:
        segs.append((key, []))
    segs[-1][1].append(r)

print(f"{len(rows)} 프레임 · 발 {feet}")
print("  시작s  길이s  동작          step  거리cm  돌기°   속도 최소~최대  발 밀림 최대cm  발 속도 최대cm/s")
for (clip, step, fly, state), rs in segs:
    i0 = rows.index(rs[0])
    part = rows[max(0, i0 - 1):i0 + len(rs)]
    dist = sum(math.dist(a["at"][:2], b["at"][:2]) for a, b in zip(part, part[1:]))
    yaw = sum((b["yaw"] - a["yaw"] + 180) % 360 - 180 for a, b in zip(part, part[1:]))
    slide = 0.0
    if fly == 0:
        for b in feet:
            start = None
            for r in part:
                p = r["bones"][b]
                if p[2] - r["at"][2] <= low[b] + PLANT:
                    start = start or p
                    slide = max(slide, math.dist(start[:2], p[:2]))
                else:
                    start = None
    jump = max((math.dist(a["bones"][b], c["bones"][b]) / c["dt"] for a, c in zip(part, part[1:]) for b in a["bones"] if c["dt"] > 0.002), default=0.0)
    sp = [r["speed"] for r in rs]
    print(f"{rs[0]['t']:7.2f} {rs[-1]['t'] - rs[0]['t'] + rs[-1]['dt']:6.2f}  {clip:12s} {step:4d} {dist:7.1f} {yaw:7.1f}  {min(sp):6.1f} ~ {max(sp):6.1f}  {slide:10.1f}  {jump:10.0f}   상태 {state} fly {fly}")
