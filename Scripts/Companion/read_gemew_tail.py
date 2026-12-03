"""런타임 꼬리 로그 표(Grim.Gemew.Trace) — 프레임마다 동작 · 속도 · 도는 빠르기 · 더한 휨(좌우/위아래) · 몸 기울기 · 꼬리 끝 실제 자리(몸 기준 cm).

    python Scripts/Companion/read_gemew_tail.py <로그> [시작초 끝초] [간격초=0.05]
"""
import math
import re
import sys

sys.stdout.reconfigure(encoding="utf-8")
rows = []
for line in open(sys.argv[1], encoding="utf-8", errors="replace"):
    m = re.search(r"gemew-trace (.*)", line)
    if not m:
        continue
    d = dict(p.split("=", 1) for p in m.group(1).split())
    r = {k: float(d[k]) for k in ("t", "dt", "yaw", "speed")}
    r["clip"] = d["clip"].split(",")[0]
    r["fly"] = int(d["fly"])
    r["tail"] = [float(x) for x in d["tail"].split(",")]
    b = {k: [float(x) for x in d[k].split(",")] for k in d if k.startswith(("tail_tip", "spine_003"))}
    ends = sorted(k for k in b if k.startswith("tail_tip"))
    p0, p1 = b.get("spine_003"), b.get(ends[-1]) if ends else None
    a = math.radians(r["yaw"])
    if p0 and p1:
        dx, dy = p1[0] - p0[0], p1[1] - p0[1]
        r["tip"] = (dx * math.cos(a) + dy * math.sin(a), -dx * math.sin(a) + dy * math.cos(a), p1[2] - p0[2])
    rows.append(r)
t0, t1 = (float(sys.argv[2]), float(sys.argv[3])) if len(sys.argv) > 3 else (rows[0]["t"], rows[-1]["t"])
st = float(sys.argv[4]) if len(sys.argv) > 4 else 0.05
print("   t초   동작        속도  돎°/s   더한 휨 좌우  위아래  기울기 | 꼬리 끝(밑동에서 cm) 뒤로   오른쪽   위")
p = None
for r in rows:
    if not t0 <= r["t"] <= t1:
        continue
    if p is None:
        p = r
    if r["t"] - p["t"] >= st:
        w = ((r["yaw"] - p["yaw"] + 180) % 360 - 180) / max(1e-4, r["t"] - p["t"])
        tip = r.get("tip", (0, 0, 0))
        print(f"{r['t']:7.2f} {r['clip']:11s} {r['speed']:5.0f} {w:6.0f} {r['tail'][0]:12.1f} {r['tail'][1]:7.1f} {r['tail'][2]:7.1f} | {-tip[0]:20.1f} {tip[1]:8.1f} {tip[2]:6.1f}")
        p = r
