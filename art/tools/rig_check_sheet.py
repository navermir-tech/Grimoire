"""rig_check.py 그림을 접촉 시트로 잇는다 — 동작마다 한 장(프레임 줄 × 옆 · 앞 · 3/4) + 몸마다 한 장(동작마다 가장 나쁜 프레임).

    python -X utf8 art/tools/rig_check_sheet.py <rig_check 결과 폴더> [--thumb 240] [--jpg]

- 문제 프레임은 빨간 테 · 그 까닭(뼈 길이 · 찢어짐 · 다리 늘어남 · 반대 꺾임 · 땅 파고듦 · 발 미끄러짐)을 칸 아래에 적는다.
- 몸 색: 회색 = 쉰 자세 길이, 노랑 → 빨강 = 모서리가 1.6 배 → 3 배 늘어남(rig_check.py 「늘음 색」).
결과: <폴더>/sheets/<이름>__<동작>.jpg · <폴더>/sheets/<이름>__overview.jpg
"""
import json
import os
import sys

from PIL import Image, ImageDraw, ImageFont

DIR = sys.argv[1]
TH = int(sys.argv[sys.argv.index("--thumb") + 1]) if "--thumb" in sys.argv else 240
VIEWS = ("side", "front", "q34")
VIEW_KO = {"side": "옆", "front": "앞", "q34": "3/4"}
os.makedirs(os.path.join(DIR, "sheets"), exist_ok=True)


def font(sz):
    for f in ("C:/Windows/Fonts/malgun.ttf", "C:/Windows/Fonts/malgunbd.ttf"):
        if os.path.exists(f):
            return ImageFont.truetype(f, sz)
    return ImageFont.load_default()


F, FS, FB = font(15), font(12), font(18)
TW, THH = TH, int(TH * 300 / 360)
CAP = 34


def cell(path, bad, label):
    im = Image.open(path).convert("RGB").resize((TW, THH), Image.LANCZOS) if os.path.exists(path) else Image.new("RGB", (TW, THH), (60, 60, 60))
    c = Image.new("RGB", (TW, THH + CAP), (245, 245, 245))
    c.paste(im, (0, 0))
    d = ImageDraw.Draw(c)
    if bad:
        d.rectangle([0, 0, TW - 1, THH - 1], outline=(220, 30, 30), width=5)
    d.text((4, THH + 2), label, fill=(20, 20, 20), font=F)
    if bad:
        d.text((4, THH + 18), " · ".join(bad)[:40], fill=(200, 20, 20), font=FS)
    return c


def shot(name, act, f, v):
    return os.path.join(DIR, "shots", f"{name}__{act.replace(':', '_')}__f{f:03d}__{v}.png")


for fn in sorted(os.listdir(DIR)):
    if not fn.endswith("_shots.json"):
        continue
    meta = json.load(open(os.path.join(DIR, fn), encoding="utf-8"))
    name = meta["name"]
    res = json.load(open(os.path.join(DIR, f"{name}.json"), encoding="utf-8"))
    by_act = {}
    for s in meta["shots"]:
        by_act.setdefault(s["action"], []).append(s)
    over = []
    for act, shots in by_act.items():
        rows = [[cell(shot(name, act, s["frame"], v), s["bad"], f"f{s['frame']} {VIEW_KO[v]}") for v in VIEWS] for s in shots]
        W, Hh = TW * 3, (THH + CAP) * len(rows) + 30
        sheet = Image.new("RGB", (W, Hh), (255, 255, 255))
        r = next(a for a in res["actions"] if a["action"] == act)
        ImageDraw.Draw(sheet).text((6, 5), f"{name} · {act} — {'실패: ' + ' · '.join(r['fail']) if r['fail'] else '통과'}", fill=(0, 0, 0), font=FB)
        for i, row in enumerate(rows):
            for j, c in enumerate(row):
                sheet.paste(c, (j * TW, 30 + i * (THH + CAP)))
        sheet.save(os.path.join(DIR, "sheets", f"{name}__{act.replace(':', '_')}.jpg"), quality=88)
        # 가장 나쁜 프레임(까닭이 가장 많은) — 없으면 가운데
        worst = max(shots, key=lambda s: (len(s["bad"]), -abs(s["frame"] - shots[len(shots) // 2]["frame"])))
        over.append((act, worst, r))
    W = TW * 3 + 230
    sheet = Image.new("RGB", (W, (THH + CAP) * len(over) + 34), (255, 255, 255))
    d = ImageDraw.Draw(sheet)
    d.text((6, 6), f"{name} — 동작마다 가장 나쁜 프레임(빨간 테 = 기준 넘음, 몸 빨강 = 모서리 늘어남)", fill=(0, 0, 0), font=FB)
    for i, (act, s, r) in enumerate(over):
        y = 34 + i * (THH + CAP)
        d.text((6, y + 6), act.replace("Gemew_", ""), fill=(0, 0, 0), font=FB)
        txt = [f"뼈 길이 {r['seg_max'] * 100:.1f} %", f"찢어짐 {r['tear']}", f"다리 늘음 {r['leg_p999']:.2f}", f"반대 꺾임 {len(r['reverse'])}",
               f"파고듦 {r['sink_mm']:.0f} mm", f"미끄러짐 {r['slide_cm']:.1f} cm"]
        for k, t in enumerate(txt):
            d.text((6, y + 32 + k * 17), t, fill=(30, 30, 30), font=FS)
        for j, v in enumerate(VIEWS):
            sheet.paste(cell(shot(name, act, s["frame"], v), s["bad"], f"f{s['frame']} {VIEW_KO[v]}"), (230 + j * TW, y))
    sheet.save(os.path.join(DIR, "sheets", f"{name}__overview.jpg"), quality=88)
    print(f"[sheet] {name}: 동작 {len(over)} → {DIR}/sheets/{name}__overview.jpg")
