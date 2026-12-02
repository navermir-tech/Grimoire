"""rig_footfall.py 결과로 걸음 그림(발 디딤 막대) · 옆모습 프레임 줄 시트와 판정 표를 만든다 — docs/art/rigging-guide.md 「네발 걸음」.

    python art/tools/rig_footfall_sheet.py <결과 폴더> [--out 시트.jpg] [--title 제목] [--only 이름,이름] [--actions walk,trot] [--no-strip]

판정(걷기 · 트롯 · 측대 없는 걸음만 — 이름에 walk · trot · carry):
  ① 옆 지지(같은 쪽 두 발만 공중) ≤ 0.05 — 넘으면 「같은 쪽 앞 · 뒷다리가 함께 듦」(측대보 꼴)
  ② 같은 쪽 위상(앞발 디딤이 같은 쪽 뒷발 뒤) 0.1 ~ 0.9 — 0 이나 1 가까이면 같은 쪽 두 발이 함께 디딤
  ③ 주기 ÷ 자연 주기 ≥ 0.75(자연 보폭 λ = 2.3 · 엉덩이 높이 · Fr^0.3 — Alexander & Jayes 1983) — 짧으면 발을 떨리듯 빨리 놀리는
     종종걸음(대롱여우 · 라이쥬 걷기 6 프레임 = 0.25 s)이라 걸음 차례를 눈으로 못 읽는다
  ④ 좌우 위상 차 ≤ 0.08 — 왼쪽과 오른쪽의 같은 쪽 위상이 다르면 한쪽 다리만 박자가 어긋나 절뚝인다
갤럽 · 뜀(run · hop · bound)은 모으고 펴는 걸음이라 판정에서 빼고 숫자만 적는다.
표는 <결과 폴더>/footfall.md 에, 시트는 --out(기본 <결과 폴더>/footfall.jpg).
"""
import glob
import json
import os
import sys

from PIL import Image, ImageDraw, ImageFont

argv = sys.argv[1:]
DIR = argv[0]


def opt(name, default):
    return argv[argv.index(name) + 1] if name in argv else default


OUT = opt("--out", os.path.join(DIR, "footfall.jpg"))
TITLE = opt("--title", "발 디딤 그림 — 검정 = 디딤, 빨강 띠 = 옆 지지(같은 쪽 두 발 공중)")
ONLY = [x for x in opt("--only", "").split(",") if x]
ACTS = [x for x in opt("--actions", "").split(",") if x]
STRIP = "--no-strip" not in argv
LAT_MAX, LAG_MIN, CAD_MIN, LR_MAX = 0.05, 0.10, 0.75, 0.08
CHECKED = ("walk", "trot", "carry")
try:
    F = ImageFont.truetype("C:/Windows/Fonts/malgunbd.ttf", 16)
    FS = ImageFont.truetype("C:/Windows/Fonts/malgun.ttf", 14)
except OSError:
    F = FS = ImageFont.load_default()


def judge(name, r):
    n = name.lower()
    if "lr_lag" in r:  # 두 발 새: 걷기는 한 발씩 번갈아(왼 → 오 0.45 ~ 0.55), 깡충은 두 발 함께(0 ± 0.08)
        if "walk" in n and not (0.45 <= r["lr_lag"] <= 0.55):
            return [f"왼 → 오 위상 {r['lr_lag']:.2f}"]
        if "hop" in n and min(r["lr_lag"], 1 - r["lr_lag"]) > 0.08:
            return [f"깡충 두 발 어긋남 {r['lr_lag']:.2f}"]
        return []
    if not any(k in n for k in CHECKED):
        return []
    bad = []
    if r["lateral_support"] > LAT_MAX:
        bad.append(f"옆 지지 {r['lateral_support']:.2f}")
    for s, v in r["lateral_lag"].items():
        if not (LAG_MIN <= v <= 1 - LAG_MIN):
            bad.append(f"같은 쪽 위상 {s} {v:.2f}")
    dl = abs(r["lateral_lag"]["L"] - r["lateral_lag"]["R"])
    dl = min(dl, 1 - dl)
    if dl > LR_MAX:  # 좌우 위상 차(5 판 2 차 — 메인): 왼 · 오른 같은 쪽 위상이 다르면 한쪽만 절뚝인다(그루터기거북 0.25 · 0.81)
        bad.append(f"좌우 위상 차 {dl:.2f}")
    if r.get("cadence_ratio", 1.0) < CAD_MIN:
        bad.append(f"주기 ÷ 자연 {r['cadence_ratio']:.2f}")
    return bad


rows = []
for p in sorted(glob.glob(os.path.join(DIR, "*.json"))):
    d = json.load(open(p, encoding="utf-8"))
    if "actions" not in d or (ONLY and d["name"] not in ONLY):
        continue
    for a, r in d["actions"].items():
        if ACTS and not any(a == x or a.endswith(x) for x in ACTS):
            continue
        rows.append((d["name"], a, r, d["fps"]))

ORDER = ["LH", "LF", "RF", "RH"]  # Hildebrand 차례(왼 뒤 · 왼 앞 · 오른 앞 · 오른 뒤)
BW, RH_, LW = 360, 14, 330
SW = 150 if STRIP else 0
rowh = max(4 * RH_ + 40, 120 if STRIP else 0)
W = LW + BW + 20 + (SW * 8 if STRIP else 0)
img = Image.new("RGB", (W, 30 + rowh * len(rows)), "white")
d = ImageDraw.Draw(img)
d.text((6, 6), TITLE, fill="black", font=F)
md = ["| 몸 | 동작 | 프레임 · 초 | 땅 속도 cm/s · Fr | 주기 ÷ 자연 | β LH · LF · RH · RF | 같은 쪽 위상 L · R | 대각 위상 | 같은 쪽만 공중 | 대각만 공중 | 세 발 디딤 | 네 발 디딤 | 판정 |", "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
for i, (nm, a, r, fps) in enumerate(rows):
    y = 30 + i * rowh
    bad = judge(a, r)
    checked = any(k in a.lower() for k in CHECKED) or ("lr_lag" in r and any(k in a.lower() for k in ("walk", "hop")))
    if "lr_lag" in r:  # 두 발 새 줄
        col = (200, 0, 0) if bad else (0, 120, 0)
        d.text((6, y + 4), f"{nm} · {a}", fill="black", font=F)
        d.text((6, y + 24), f"{r['frames']} f · {r['seconds']:.2f} s", fill="black", font=FS)
        d.text((6, y + 42), f"왼 → 오 위상 {r['lr_lag']:.2f} · 두 발 디딤 {r['support'].get('2', r['support'].get(2, 0)):.2f}", fill="black", font=FS)
        d.text((6, y + 78), ("실패: " + " · ".join(bad)) if bad else "통과", fill=col, font=FS)
        N = r["frames"]
        for j_, lab in enumerate(("L", "R")):
            yy = y + 8 + j_ * (RH_ + 4)
            d.text((LW - 26, yy - 2), lab, fill="black", font=FS)
            for f in range(N):
                if r["mask"][lab][f]:
                    d.rectangle([LW + BW * f / N, yy, LW + BW * (f + 1) / N - 1, yy + RH_], fill=(30, 30, 30))
            d.rectangle([LW, yy, LW + BW, yy + RH_], outline=(150, 150, 150))
        if STRIP:
            for k in range(8):
                q = os.path.join(DIR, "strip", f"{nm}_{a}_{k}.png")
                if os.path.exists(q):
                    t = Image.open(q).convert("RGB")
                    t.thumbnail((SW, rowh - 4))
                    img.paste(t, (LW + BW + 20 + k * SW, y + 2))
        md.append(f"| {nm} | {a} | {N} · {r['seconds']:.2f} | — | — | {r['feet']['L']['duty']:.2f} · {r['feet']['R']['duty']:.2f} | 왼 → 오 {r['lr_lag']:.2f} | — | — | — | 두 발 {r['support'].get('2', r['support'].get(2, 0)):.2f} | — | {('❌ ' + ' · '.join(bad)) if bad else '✅'} |")
        continue
    col = (200, 0, 0) if bad else ((0, 120, 0) if checked else (90, 90, 90))
    d.text((6, y + 4), f"{nm} · {a}", fill="black", font=F)
    d.text((6, y + 24), f"{r['frames']} f · {r['seconds']:.2f} s · {r.get('ground_speed', 0) * 100:.0f} cm/s · ÷자연 {r.get('cadence_ratio', 0):.2f}", fill="black", font=FS)
    d.text((6, y + 42), f"위상 L {r['lateral_lag']['L']:.2f} R {r['lateral_lag']['R']:.2f}", fill="black", font=FS)
    sp = r.get("support", {})
    d.text((6, y + 60), f"같은 쪽만 공중 {r['lateral_support']:.2f} · 대각만 {r['diagonal_support']:.2f} · 세 발 {sp.get('3', sp.get(3, 0)):.2f}", fill="black", font=FS)
    d.text((6, y + 78), ("실패: " + " · ".join(bad)) if bad else ("통과" if checked else "— 갤럽 · 뜀(판정 밖)"), fill=col, font=FS)
    N = r["frames"]
    m = r["mask"]
    x0 = LW
    for j, lab in enumerate(ORDER):
        yy = y + 8 + j * (RH_ + 4)
        d.text((x0 - 26, yy - 2), lab, fill="black", font=FS)
        for f in range(N):
            if m[lab][f]:
                d.rectangle([x0 + BW * f / N, yy, x0 + BW * (f + 1) / N - 1, yy + RH_], fill=(30, 30, 30))
        d.rectangle([x0, yy, x0 + BW, yy + RH_], outline=(150, 150, 150))
    yy = y + 8 + 4 * (RH_ + 4)
    for f in range(N):
        lat = (not m["LH"][f] and not m["LF"][f] and m["RH"][f] and m["RF"][f]) or (not m["RH"][f] and not m["RF"][f] and m["LH"][f] and m["LF"][f])
        if lat:
            d.rectangle([x0 + BW * f / N, yy, x0 + BW * (f + 1) / N - 1, yy + 6], fill=(220, 30, 30))
    if STRIP:
        for k in range(8):
            q = os.path.join(DIR, "strip", f"{nm}_{a}_{k}.png")
            if os.path.exists(q):
                t = Image.open(q).convert("RGB")
                t.thumbnail((SW, rowh - 4))
                img.paste(t, (LW + BW + 20 + k * SW, y + 2))
    fe = r["feet"]
    md.append(f"| {nm} | {a} | {N} · {r['seconds']:.2f} | {r.get('ground_speed', 0) * 100:.0f} · {r.get('froude', 0):.2f} | {r.get('cadence_ratio', 0):.2f} | {fe['LH']['duty']:.2f} · {fe['LF']['duty']:.2f} · {fe['RH']['duty']:.2f} · {fe['RF']['duty']:.2f} | "
              f"{r['lateral_lag']['L']:.2f} · {r['lateral_lag']['R']:.2f} | {r['diag_lag']['LH-RF']:.2f} | {r['lateral_support']:.2f} | {r['diagonal_support']:.2f} | {r.get('support', {}).get('3', r.get('support', {}).get(3, 0)):.2f} | {r.get('support', {}).get('4', r.get('support', {}).get(4, 0)):.2f} | "
              f"{('❌ ' + ' · '.join(bad)) if bad else ('✅' if checked else '—')} |")
img.save(OUT, quality=85)
open(os.path.join(DIR, "footfall.md"), "w", encoding="utf-8").write("\n".join(md) + "\n")
print("\n".join(md))
print(f"[footfall_sheet] {OUT} {img.size}")
