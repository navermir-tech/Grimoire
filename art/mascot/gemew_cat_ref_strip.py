"""젬냥 걸음 프레임 줄 + 같은 위상 · 같은 옆 각도의 고양이 도식(Q360 1 단계 — 메인 「프레임 줄마다 같은 각도 고양이 참고를 옆에」).

    python art/mascot/gemew_cat_ref_strip.py <rig_footfall 프레임 줄 폴더> <이름> <결과.jpg> [--actions Gemew_Walk:walk,Gemew_Run:gallop] [--json <gemew_gait_metrics.json>]

고양이 도식은 사진이 아니라 조사 값으로 그린 막대 그림이다(사진 판은 내려받기 허락 뒤 — 공유 노트 rigging-cat-research.md 출처):
- 걷기: 옆 순서 뒷왼 0 · 앞왼 0.25 · 뒷오 0.5 · 앞오 0.75, β 0.62(0.67 m/s — Weißig 2025) · 보폭 = 엉덩이 높이 × 1.9(51.7 cm ÷ 27 cm),
  머리 수평(흔들림 1 ~ 2 cm), 견갑이 앞다리와 함께 앞뒤로 구름, 꼬리 낮은 S. 뒷발이 같은 쪽 앞발이 막 뗀 자리를 디딤(direct register).
- 갤럽(회전): 뒷왼 0 · 뒷오 0.1 · 앞오 0.42 · 앞왼 0.52, β 0.28, 척추 뻗음 ↔ 모음 합 40 ~ 60°, 모은 공중 한 번.
프레임 줄 그림(rig_footfall.py --strip)은 주기를 같은 간격 8 장으로 나눈 것이라 도식도 같은 위상 k/8 로 그린다.
"""
import json
import math
import os
import sys

from PIL import Image, ImageDraw, ImageFont

argv = sys.argv[1:]
SRC, NAME, OUT = argv[0], argv[1], argv[2]


def opt(n, d):
    return argv[argv.index(n) + 1] if n in argv else d


ACTS = [a.split(":") for a in opt("--actions", "Gemew_Walk:walk,Gemew_Run:gallop").split(",")]
MET = json.load(open(opt("--json", ""), encoding="utf-8")) if opt("--json", "") else {}
GAIT = {"walk": dict(beta=0.62, ph={"BL": 0.0, "FL": 0.25, "BR": 0.5, "FR": 0.75}, stride=1.9, flex=0.0, bob=0.01),
        "gallop": dict(beta=0.28, ph={"BL": 0.0, "BR": 0.1, "FR": 0.42, "FL": 0.52}, stride=3.2, flex=50.0, bob=0.08)}
COL = {"FL": (220, 60, 50), "BL": (230, 170, 30), "FR": (40, 90, 210), "BR": (90, 200, 220)}  # rig_footfall 색과 같음(왼 앞 빨강 · 왼 뒤 주황 · 오른 앞 파랑 · 오른 뒤 하늘)
try:
    FONT = ImageFont.truetype("malgun.ttf", 18)
except OSError:
    FONT = ImageFont.load_default()


def cat(draw, ox, oy, s, t, g):
    """옆모습(머리 왼쪽 — 젬냥 프레임 줄과 같은 방향) 고양이 막대 그림. s = 엉덩이 높이 px."""
    G = GAIT[g]
    hip_h, body = s, 1.0 * s
    bob = G["bob"] * s * math.cos(2 * math.pi * (t - 0.9)) if g == "gallop" else G["bob"] * s * math.cos(4 * math.pi * t)
    flex = math.radians(G["flex"] / 2) * math.cos(2 * math.pi * (t - 0.85))
    hip = (ox + body / 2, oy - hip_h - bob)
    sh = (ox - body / 2 * math.cos(flex), oy - hip_h * 1.02 - bob - body / 2 * math.sin(flex))
    mid = ((hip[0] + sh[0]) / 2, (hip[1] + sh[1]) / 2 - 0.12 * s * math.cos(flex))
    draw.line([hip, mid, sh], fill=(60, 60, 60), width=7)
    head = (sh[0] - 0.32 * s, oy - hip_h * 1.35)  # 머리 수평(갤럽도 몸보다 덜 출렁임)
    draw.line([sh, (sh[0] - 0.15 * s, sh[1] - 0.25 * s), head], fill=(60, 60, 60), width=5)
    draw.ellipse([head[0] - 0.14 * s, head[1] - 0.12 * s, head[0] + 0.14 * s, head[1] + 0.12 * s], outline=(60, 60, 60), width=4)
    draw.polygon([(head[0] - 0.02 * s, head[1] - 0.1 * s), (head[0] + 0.06 * s, head[1] - 0.28 * s), (head[0] + 0.1 * s, head[1] - 0.08 * s)], outline=(60, 60, 60))
    tw = 0.06 * s * math.sin(2 * math.pi * (t - 0.25))
    tail = [hip, (hip[0] + 0.35 * s, hip[1] + 0.15 * s + tw), (hip[0] + 0.7 * s, hip[1] + 0.05 * s - tw), (hip[0] + 0.85 * s, hip[1] - 0.2 * s)]
    draw.line(tail, fill=(60, 60, 60), width=4, joint="curve")
    stride = G["stride"] * hip_h
    for leg in ("FR", "BR", "FL", "BL"):  # 먼 쪽(오른) 먼저
        ph = (t - G["ph"][leg]) % 1.0
        root = sh if leg[0] == "F" else hip
        if ph < G["beta"]:  # 디딤: 발이 앞 → 뒤로 곧게
            u = ph / G["beta"]
            fx, fz = root[0] - stride * G["beta"] * (0.5 - u), 0.0
        else:  # 듦: 뒤 → 앞, 발 들기
            u = (ph - G["beta"]) / (1 - G["beta"])
            fx, fz = root[0] + stride * G["beta"] * (0.5 - u), 0.18 * s * math.sin(math.pi * u)
        foot = (fx, oy - fz)
        L = math.dist(root, foot)
        seg = 0.62 * hip_h
        bend = math.sqrt(max(seg * seg - (L / 2) ** 2, 0.0))
        mx, my = (root[0] + foot[0]) / 2, (root[1] + foot[1]) / 2
        dx, dy = (foot[0] - root[0]) / max(L, 1e-6), (foot[1] - root[1]) / max(L, 1e-6)
        sgn = -1 if leg[0] == "F" else 1  # 앞다리 팔꿈치 뒤 · 뒷다리 무릎 앞(머리 왼쪽이므로 뒤 = +x)
        knee = (mx - sgn * dy * bend * -1, my + sgn * dx * bend * -1)
        w = 5 if leg[1] == "L" else 3
        draw.line([root, knee, foot], fill=COL[leg], width=w)
        draw.ellipse([foot[0] - 5, foot[1] - 5, foot[0] + 5, foot[1] + 5], fill=COL[leg])


rows = []
for act, g in ACTS:
    frames = [os.path.join(SRC, f"{NAME}_{act}_{k}.png") for k in range(8)]
    if not all(os.path.exists(f) for f in frames):
        print(f"[catref] 프레임 줄 없음 {act}")
        continue
    ims = [Image.open(f).convert("RGB") for f in frames]
    w, h = ims[0].size
    row = Image.new("RGB", (w * 8 + 260, h * 2 + 40), "white")
    d = ImageDraw.Draw(row)
    m = MET.get(act, {})
    lab = [f"젬냥 {act.replace('Gemew_', '')}", f"{m.get('frames', '?')} f · {m.get('ground_cm_s', 0):.0f} cm/s" if m else ""]
    if m:
        lab += [f"머리 높이 폭 {m['head_range_cm']:.1f} cm", f"견갑 구름 {m['scapula_deg']['L']:.0f}° · {m['scapula_deg']['R']:.0f}°",
                f"뒷발 ↔ 앞발 자리 {min(m['hind_in_fore_cm'] or [0]):.0f} cm", f"꼬리 끝 늦음 {m['tail_lag_f']} f"]
    for i, t_ in enumerate(lab):
        d.text((8, 10 + 24 * i), t_, fill=(0, 0, 0), font=FONT)
    d.text((8, h + 50), f"고양이 도식 ({'걷기 β 0.62' if g == 'walk' else '회전 갤럽 β 0.28'})", fill=(0, 0, 0), font=FONT)
    d.text((8, h + 74), "같은 위상 k/8 · 옆", fill=(90, 90, 90), font=FONT)
    for k, im in enumerate(ims):
        row.paste(im, (260 + k * w, 0))
        cell = Image.new("RGB", (w, h), (235, 235, 235))
        cd = ImageDraw.Draw(cell)
        cd.line([(0, h - 20), (w, h - 20)], fill=(150, 150, 150), width=2)
        cat(cd, w / 2, h - 20, 0.32 * h, k / 8, g)
        row.paste(cell, (260 + k * w, h + 40))
    rows.append(row)
if rows:
    W = max(r.width for r in rows)
    board = Image.new("RGB", (W, sum(r.height for r in rows) + 50), "white")
    ImageDraw.Draw(board).text((10, 12), "젬냥 Q360 1 단계 — 프레임 줄(위) · 같은 위상 고양이 도식(아래). 다리 색: 왼 앞 빨강 · 왼 뒤 주황 · 오른 앞 파랑 · 오른 뒤 하늘", fill=(0, 0, 0), font=FONT)
    y = 50
    for r in rows:
        board.paste(r, (0, y))
        y += r.height
    board.save(OUT, quality=88)
    print(f"[catref] 저장 {OUT}")
