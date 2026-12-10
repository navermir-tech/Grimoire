# 한 바퀴 로그(Saved/TowerPoi/<이름>.log)에서 흥미지점별 측정표를 뽑는다 — 각본의 say 줄로 구간을 나눈다.
#   python -X utf8 Scripts/LevelDesign/tour_measure.py [Saved/TowerPoi/tour.log]
# 구간마다: 시작(각본 시작부터 초) · 머문 시간 · 걸음(walk) 수 · 막힘(12 초 포기) 수 · 찍은 그림.
# 시간은 게임 시간(World 초)이다 — 영상(-benchmark 고정 프레임)이어도 사람이 한 것과 같은 길이로 읽힌다.
import re
import sys

path = sys.argv[1] if len(sys.argv) > 1 else "Saved/TowerPoi/tour.log"
line_re = re.compile(r"\[Play \+\s*([\d.]+)\] (.*?) \| 자리 ([-\d]+) ([-\d]+) ([-\d]+) .*?\| ?(.*)$")
segments = []
cur = {"name": "(시작 전)", "t0": 0.0, "walk": 0, "stuck": 0, "shots": [], "last": 0.0}
end_t = None
with open(path, encoding="utf-8", errors="replace") as f:
    for raw in f:
        m = line_re.search(raw)
        if not m:
            continue
        t = float(m.group(1))
        what = m.group(2).strip()
        note = m.group(6)
        cur["last"] = t
        if what.startswith("say "):
            segments.append(cur)
            cur = {"name": what[4:].strip(), "t0": t, "walk": 0, "stuck": 0, "shots": [], "last": t}
            continue
        if what.startswith("walk"):
            cur["walk"] += 1
            if "막힘" in raw:
                cur["stuck"] += 1
        if what.startswith("shot"):
            cur["shots"].append(what.split("/")[-1])
        if what == "끝" or what.startswith("끝"):
            end_t = t
segments.append(cur)
segments = [s for s in segments if s["name"] != "(시작 전)" or s["walk"]]

print("| 구간 | 시작(초) | 머문 시간 | 걸음 | 막힘 | 그림 |")
print("|---|---:|---:|---:|---:|---|")
for i, s in enumerate(segments):
    t1 = segments[i + 1]["t0"] if i + 1 < len(segments) else (end_t if end_t is not None else s["last"])
    dur = t1 - s["t0"]
    print(f"| {s['name']} | {s['t0']:.0f} | {int(dur // 60)}분 {dur % 60:.0f}초 | {s['walk']} | {s['stuck']} | {' · '.join(s['shots'])} |")
total = end_t if end_t is not None else (segments[-1]["last"] if segments else 0)
print(f"\n한 바퀴 {int(total // 60)}분 {total % 60:.0f}초 — 각본 「끝」 {'있음' if end_t is not None else '없음'}, 막힘 모두 {sum(s['stuck'] for s in segments)}")
