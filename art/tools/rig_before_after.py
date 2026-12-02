"""종마다 「가장 나빴던 프레임」을 같은 각도로 전 · 후 나란히 + 숫자(찢어짐 · 다리 늘음 · 반대 꺾임 · 파고듦 · 미끄러짐 전 → 후) — 사용자 보고용 보드.

    python -X utf8 art/tools/rig_before_after.py <전 rig_check 결과 폴더> <후 결과 폴더> <결과 폴더> [--map run=run,preset:quadruped:walk=walk]

- 두 폴더는 art/tools/rig_check.py 결과(<이름>.json · <이름>_shots.json · shots/). 동작 이름이 바뀐 것은 --map 전=후 로 짝짓는다(기본: Tripo 걷기 프리셋 → 새 걷기).
- 동작마다 「전」에서 기준을 가장 많이 넘은 프레임과 「후」에서 가장 나쁜 프레임을 옆 · 3/4 두 각도로 — 빨간 테 = 기준 넘음, 몸 빨강 = 늘어남.
결과: <결과 폴더>/ba-<이름>.jpg
"""
import json
import os
import sys

from PIL import Image, ImageDraw, ImageFont

BEFORE, AFTER, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
MAP = {"preset:quadruped:walk": "walk"}
if "--map" in sys.argv:
    MAP.update(dict(kv.split("=") for kv in sys.argv[sys.argv.index("--map") + 1].split(",")))
os.makedirs(OUT, exist_ok=True)


def font(sz, bold=False):
    f = "C:/Windows/Fonts/malgunbd.ttf" if bold else "C:/Windows/Fonts/malgun.ttf"
    return ImageFont.truetype(f, sz) if os.path.exists(f) else ImageFont.load_default()


F, FS, FB = font(15), font(13), font(20, True)
TW, TH = 300, 250


def load(d, name):
    r = json.load(open(os.path.join(d, f"{name}.json"), encoding="utf-8"))
    s = json.load(open(os.path.join(d, f"{name}_shots.json"), encoding="utf-8"))
    return {a["action"]: a for a in r["actions"]}, s["shots"]


def worst(shots, act):
    c = [s for s in shots if s["action"] == act]
    return max(c, key=lambda s: len(s["bad"])) if c else None


def tile(d, name, s, view):
    p = os.path.join(d, "shots", f"{name}__{s['action'].replace(':', '_')}__f{s['frame']:03d}__{view}.png")
    im = Image.open(p).convert("RGB").resize((TW, TH), Image.LANCZOS) if os.path.exists(p) else Image.new("RGB", (TW, TH), (60, 60, 60))
    if s["bad"]:
        ImageDraw.Draw(im).rectangle([0, 0, TW - 1, TH - 1], outline=(220, 30, 30), width=5)
    return im


def nums(r):
    # 늘어남 % = 뼈 길이 변화(%) · 다리 가죽 늘음(가장 늘어난 0.1 % 모서리가 쉰 자세보다 몇 % 긴가), 땅 뚫음 mm = 몸이 땅 아래로 들어간 깊이
    return (f"뼈 길이 {r['seg_max'] * 100:+.1f} % · 가죽 늘음 {(r['leg_p999'] - 1) * 100:+.0f} % · 찢어짐 {r['tear']} · 반대 꺾임 {len(r['reverse'])} · "
            f"땅 뚫음 {r['sink_mm']:.0f} mm · 미끄러짐 {r['slide_cm']:.1f} cm" + (f" · 이음 {r.get('seam_mm', 0):.0f} mm" if "seam_mm" in r else ""))


for fn in sorted(os.listdir(BEFORE)):
    if not fn.endswith("_shots.json"):
        continue
    name = fn[:-len("_shots.json")]
    if not os.path.exists(os.path.join(AFTER, f"{name}_shots.json")):
        continue
    rb, sb = load(BEFORE, name)
    ra, sa = load(AFTER, name)
    rows = []
    for act in rb:
        aa = MAP.get(act, act)
        if aa not in ra:  # 짝 이름이 이 몸에 없으면 같은 이름(예: 재칼로프는 트롯이 없어 Tripo 걷기 → 새 걷기)
            aa = act if act in ra else MAP.get(act + "*", "walk")
        if aa not in ra:
            continue
        wb, wa = worst(sb, act), worst(sa, aa)
        if wb and wa:
            rows.append((act, aa, wb, wa))
    if not rows:
        continue
    W = TW * 4 + 18
    sheet = Image.new("RGB", (W, 40 + len(rows) * (TH + 62)), (255, 255, 255))
    d = ImageDraw.Draw(sheet)
    d.text((8, 8), f"{name} — 가장 나빴던 프레임, 같은 각도(옆 · 3/4): 왼쪽 둘 = 전 · 오른쪽 둘 = 후", fill=(0, 0, 0), font=FB)
    for i, (act, aa, wb, wa) in enumerate(rows):
        y = 40 + i * (TH + 62)
        for j, (dd, s) in enumerate(((BEFORE, wb), (AFTER, wa))):
            for k, v in enumerate(("side", "q34")):
                sheet.paste(tile(dd, name, s, v), (j * (2 * TW + 18) + k * TW, y + 22))
        d.text((8, y), f"{act} f{wb['frame']}  →  {aa} f{wa['frame']}", fill=(0, 0, 0), font=F)
        d.text((8, y + TH + 24), "전  " + nums(rb[act]), fill=(190, 20, 20), font=FS)
        d.text((8, y + TH + 42), "후  " + nums(ra[aa]), fill=(20, 110, 40), font=FS)
    p = os.path.join(OUT, f"ba-{name}.jpg")
    sheet.save(p, quality=82)
    print(f"[ba] {p} — 동작 {len(rows)}")
