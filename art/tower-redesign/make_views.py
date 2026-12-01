"""마법탑 리디자인 — 창 방위표(지도 위에 정문 · 대홀 창 · 테라스 · 등실이 보는 방향과 거기 있는 것).

python -X utf8 art/tower-redesign/make_views.py
→ docs/public/art/tower-redesign/views-bearings.jpg, 표준 출력에 방위별 표(문서용)

방위 = 나침반(0° = 북 = 정문, 90° = 동, 180° = 남, 270° = 서). 리디자인 각도(make_structure.py)와
Scripts/Tutorial/tower2_plan.py 의 각도는 이 방위와 같다 — L_OpenBeta 는 월드 +X = 북, +Y = 동, 탑 Yaw 0
(Scripts/Terrain/build_openbeta.py · docs/systems/terrain.md).

바탕 지도는 마탑 구간 확대 지도(docs/public/art/terrain/openbeta-sector-map-v3.png, 지도 X 380 ~ 1820 · Y 150 ~ 1150, 1.6 m/px).
표식 · 연못은 Content/Grimoire/Data/Map/OpenBeta.json · Scripts/Terrain/openbeta_layout.json 에서 읽는다.
"""
import json
import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "docs/public/art/tower-redesign/views-bearings.jpg"
MAP = ROOT / "docs/public/art/terrain/openbeta-sector-map-v3.png"
MAP_X0, MAP_Y1, MPP = 380.0, 1150.0, 1.6      # 지도 그림 왼쪽 위 = (380, 1150), 1.6 m/px
TOWER = (1000.0, 380.0)
GROUND = 45.0          # 탑 평지 높이(m, 해수면 위)
PLATEAU_R = 45.0       # 탑 평지 반지름
HALL_WIN_R = 17.5      # 대홀 창 안쪽 면

K = 1.2                # 지도 확대
TOP = 150              # 위쪽 여백(먼 표식 화살표)
SEA = 230              # 지도 아래 바다 띠(px) — 지도는 탑 남쪽 230 m 까지만 있다
PANEL = 470

NOW = [(185, "지금 185°"), (215, "지금 215°"), (245, "지금 245°")]
PROPOSE = [(175, "제안 175°"), (215, "제안 215°"), (255, "제안 255°")]
GATE_SIDE = [(330, "정문 옆 330°"), (30, "정문 옆 30°")]

FONT = "C:/Windows/Fonts/malgun.ttf"
FONT_B = "C:/Windows/Fonts/malgunbd.ttf"


def f(size, bold=False):
    return ImageFont.truetype(FONT_B if bold else FONT, size)


def bearing_dist(u, v):
    du, dv = u - TOWER[0], v - TOWER[1]
    return (math.degrees(math.atan2(du, dv)) % 360, math.hypot(du, dv))


def to_px(u, v):
    return ((u - MAP_X0) / MPP * K, (MAP_Y1 - v) / MPP * K + TOP)


def ray(b, d):
    return to_px(TOWER[0] + d * math.sin(math.radians(b)), TOWER[1] + d * math.cos(math.radians(b)))


def hidden_radius(eye, target_h, edge_r=PLATEAU_R, win_r=HALL_WIN_R):
    """창에서 본 눈높이 eye(바닥 위 m)로, 높이 target_h(해수면 위) 인 것이 평지 가장자리 너머 보이기 시작하는 거리(탑 가운데에서, 추정)."""
    slope = eye / (edge_r - win_r)
    return win_r + (GROUND + eye - target_h) / slope


def water_distance(im, b, step=5, max_d=1300):
    """지도 그림에서 그 방위로 처음 물(바다 · 연못 · 강)이 나오는 거리(m) — 지도 밖이면 None."""
    for d in range(step, max_d, step):
        u = TOWER[0] + d * math.sin(math.radians(b))
        v = TOWER[1] + d * math.cos(math.radians(b))
        x, y = (u - MAP_X0) / MPP, (MAP_Y1 - v) / MPP
        if not (0 <= x < im.width and 0 <= y < im.height):
            return None
        r, g, bl = im.getpixel((int(x), int(y)))[:3]
        if bl > r + 60 and bl > g + 20:
            return d
    return None


def main():
    data = json.loads((ROOT / "Content/Grimoire/Data/Map/OpenBeta.json").read_text(encoding="utf-8"))
    layout = json.loads((ROOT / "Scripts/Terrain/openbeta_layout.json").read_text(encoding="utf-8"))
    marks = {m["Id"]: m for m in data["Markers"]}
    near = [("Landmark_FloatingRock", "부유석"), ("Poi_Float_Ruin", "무너진 관측소"), ("Landmark_Windmill", "풍차"),
            ("Poi_Beacon_Top", "봉화 언덕"), ("Poi_Saddle_Cairn", "동쪽 안부"), ("Poi_Yard_Brazier", "앞마당 화로")]
    far = [("Landmark_GiantTree", "거대 고목"), ("Landmark_Waterfall", "폭포"), ("Landmark_Watchtower", "폐허 감시탑"),
           ("Landmark_StoneCircle", "선돌 고리"), ("Landmark_RockGate", "북쪽 고개 바위 문")]
    pond = next(p for p in layout["Ponds"] if p["Name"] == "Pond_TowerWest")

    base = Image.open(MAP).convert("RGB")
    mw, mh = int(base.width * K), int(base.height * K)
    W, H = mw + PANEL, mh + TOP + SEA + 130
    img = Image.new("RGB", (W, H), (251, 248, 241))
    ImageDraw.Draw(img).rectangle([0, TOP + mh, mw, TOP + mh + SEA], fill=(109, 161, 202))
    img.paste(base.resize((mw, mh), Image.LANCZOS), (0, TOP))
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    tx, ty = to_px(*TOWER)

    # 대홀 바닥 눈높이에서 가리는 둘레(추정) — 낮은 땅(27 m) · 바다(0 m)
    r_land = hidden_radius(1.7, 27.0)
    r_sea = hidden_radius(1.7, 0.0)
    for r, col in ((r_land, (120, 60, 140, 200)),):
        rp = r / MPP * K
        d.ellipse([tx - rp, ty - rp, tx + rp, ty + rp], outline=col, width=2)
    # 창 쐐기
    def wedge(b, half, length, fill, outline, width=2, dash=False):
        pts = [(tx, ty)] + [ray(a, length) for a in (b - half, b - half / 2, b, b + half / 2, b + half)]
        d.polygon(pts, fill=fill)
        for a in (b - half, b + half):
            x1, y1 = ray(a, length)
            if dash:
                n = 18
                for k in range(n):
                    if k % 2 == 0:
                        d.line([(tx + (x1 - tx) * k / n, ty + (y1 - ty) * k / n), (tx + (x1 - tx) * (k + 1) / n, ty + (y1 - ty) * (k + 1) / n)], fill=outline, width=width)
            else:
                d.line([(tx, ty), (x1, y1)], fill=outline, width=width)

    for b, _ in NOW:
        wedge(b, 9, 330, (43, 179, 192, 90), (29, 127, 137, 255))
    for b, _ in PROPOSE:
        wedge(b, 9, 400, (201, 162, 39, 60), (160, 120, 20, 255), 3, dash=True)
    for b, _ in GATE_SIDE:
        wedge(b, 8, 560, (90, 90, 90, 30), (70, 70, 70, 230), 2, dash=True)
    # 정문 화살표(북)
    gx, gy = ray(0, 150)
    d.line([(tx, ty), (gx, gy)], fill=(43, 47, 58, 255), width=5)
    d.polygon([(gx, gy - 14), (gx - 9, gy + 4), (gx + 9, gy + 4)], fill=(43, 47, 58, 255))
    img = Image.alpha_composite(img.convert("RGBA"), ov).convert("RGB")
    d = ImageDraw.Draw(img)

    # 탑 · 평지
    for r, col, w in ((PLATEAU_R, (90, 80, 60), 1), (21.0, (43, 47, 58), 3)):
        rp = r / MPP * K
        d.ellipse([tx - rp, ty - rp, tx + rp, ty + rp], outline=col, width=w)
    d.ellipse([tx - 5, ty - 5, tx + 5, ty + 5], fill=(220, 40, 40))

    def label(x, y, s, size=15, bold=False, fill=(43, 47, 58), anchor="lm", box=True):
        font = f(size, bold)
        bb = d.textbbox((x, y), s, font=font, anchor=anchor)
        if box:
            d.rectangle([bb[0] - 4, bb[1] - 2, bb[2] + 4, bb[3] + 2], fill=(251, 248, 241))
        d.text((x, y), s, font=font, fill=fill, anchor=anchor)

    label(gx + 14, gy + 10, "정문(북) → 큰길 · 대륙", 17, True)
    # 창 이름표
    for b, s in NOW:
        x, y = ray(b, 300)
        label(x, y, s, 14, True, (29, 127, 137), "mm")
    for b, s in PROPOSE:
        x, y = ray(b, 390 if b != 215 else 375)
        label(x, y, s, 14, True, (150, 110, 15), "mm")
    for b, s in GATE_SIDE:
        x, y = ray(b, 520)
        label(x, y, s, 14, True, (70, 70, 70), "mm")
    lx, ly = ray(118, r_land)
    label(lx + 8, ly, f"← 대홀 바닥에서 이 안쪽 낮은 땅은 안 보임(약 {r_land:.0f} m, 추정)", 13, False, (120, 60, 140), "lm")

    # 가까운 표식
    rows = []
    for mid, ko in near:
        m = marks[mid]
        b, dist = bearing_dist(m["X"], m["Y"])
        x, y = to_px(m["X"], m["Y"])
        d.ellipse([x - 5, y - 5, x + 5, y + 5], fill=(43, 47, 58))
        label(x + 9, y, f"{ko} {b:.0f}° · {dist:.0f} m", 13)
        rows.append((b, dist, ko))
    b, dist = bearing_dist(pond["Center"]["X"], pond["Center"]["Y"])
    x, y = to_px(pond["Center"]["X"], pond["Center"]["Y"])
    label(x - 2, y + 34, f"서쪽 연못 {b:.0f}° · {dist:.0f} m", 13, anchor="mm")
    rows.append((b, dist, "서쪽 연못"))
    # 바다 · 강
    label(mw // 2 + 120, TOP + mh + SEA - 30, "바다 — 남쪽은 수평선까지 바다(지도 밖)", 15, True, (30, 80, 140), "mm")
    rx, ry = to_px(1790, 380)
    label(rx - 8, ry, "큰 강 90° · 약 790 m", 13, False, (30, 80, 140), "rm")
    # 먼 표식 — 위쪽 테두리 화살표
    far.sort(key=lambda t: bearing_dist(marks[t[0]]["X"], marks[t[0]]["Y"])[0] if bearing_dist(marks[t[0]]["X"], marks[t[0]]["Y"])[0] < 180 else bearing_dist(marks[t[0]]["X"], marks[t[0]]["Y"])[0] - 360)
    for k, (mid, ko) in enumerate(far):
        m = marks[mid]
        b, dist = bearing_dist(m["X"], m["Y"])
        rows.append((b, dist, ko))
        # 탑에서 그 방위로 지도 위쪽 끝까지
        t = (TOP - ty) / (-math.cos(math.radians(b)) * K / MPP) if math.cos(math.radians(b)) > 0 else 0
        ex = tx + math.sin(math.radians(b)) * t * K / MPP
        d.line([(tx, ty), (ex, TOP)], fill=(110, 110, 110), width=1)
        yy = TOP - 18 - k * 22
        d.line([(ex, TOP), (ex, yy + 10)], fill=(43, 47, 58), width=2)
        d.polygon([(ex, yy + 2), (ex - 6, yy + 12), (ex + 6, yy + 12)], fill=(43, 47, 58))
        label(ex + 9, yy + 6, f"{ko} {b:.0f}° · {dist / 1000:.1f} km", 13, True)
    label(10, 18, "마법탑 창 방위표 — 정문 · 대홀 큰 창이 실제 L_OpenBeta 에서 보는 방향", 20, True, box=False)
    label(10, 46, "방위 = 나침반(0° 북 = 정문). 바탕 = 마탑 구간 지도(1.6 m/px, 등고선 2 m). 위 화살표 = 지도 밖 먼 표식.", 13, box=False)

    # 오른쪽 범례 · 표
    px = mw + 18
    y = TOP
    label(px, y, "범례", 17, True, box=False); y += 30
    for col, s in (((29, 127, 137), "지금 구조도 큰 창 185 · 215 · 245°"), ((160, 120, 20), "제안 큰 창 175 · 215 · 255°(점선)"),
                   ((70, 70, 70), "제안 정문 옆 창 330 · 30°(점선, 땅 쪽)"), ((120, 60, 140), "대홀 바닥 눈높이에서 가리는 둘레(추정)"),
                   ((90, 80, 60), "탑 평지 가장자리(반지름 45 m)")):
        d.rectangle([px, y - 7, px + 22, y + 7], fill=col)
        label(px + 30, y, s, 13, box=False); y += 24
    y += 12
    label(px, y, "방위별로 있는 것", 17, True, box=False); y += 28
    probe = base.convert("RGB")
    table = []
    for b in range(0, 360, 30):
        wd = water_distance(probe, b)
        table.append((b, wd))
    for b, s in ((0, "북: 큰길 · 앞마당 · 들 · 봉화 언덕 · 고목(1.6 km) · 폭포(2.5 km)"),
                 (30, "북동: 풍차 · 밀밭 · 들벌 · 감시탑(1.9 km)"),
                 (90, "동: 동쪽 언덕 줄기 · 안부 · 큰 강(790 m)"),
                 (135, "남동: 동쪽 언덕이 바다로 떨어지는 해안(약 270 m)"),
                 (180, "남: 곶 끝 절벽 · 바다(약 230 m 앞부터)"),
                 (215, "남서: 해안이 서쪽으로 휘는 곳 · 바다(약 230 m)"),
                 (255, "서남서: 서쪽 들 · 낮은 언덕 · 그 너머 바다(약 600 m)"),
                 (285, "서: 서쪽 들 · 말굽 꼴 언덕 줄기"),
                 (310, "북서: 연못 분지 · 부유석 · 무너진 관측소")):
        font = f(13)
        words, line = s.split(" "), ""
        lines = []
        for w_ in words:
            t = (line + " " + w_).strip()
            if d.textlength(t, font=font) > PANEL - 90:
                lines.append(line); line = w_
            else:
                line = t
        lines.append(line)
        label(px, y, f"{b:>3}°", 13, True, box=False)
        for k, ln in enumerate(lines):
            label(px + 44, y + k * 19, ln, 13, box=False)
        y += 19 * len(lines) + 6
    y += 8
    label(px, y, "대홀 창에서 보이기 시작하는 거리(추정)", 15, True, box=False); y += 24
    for eye, ko in ((1.7, "바닥(눈 1.7 m)"), (8.7, "중이층(눈 8.7 m)"), (15.7, "테라스(눈 15.7 m)")):
        label(px, y, f"{ko}: 땅 {hidden_radius(eye, 27):.0f} m · 바다 {hidden_radius(eye, 0):.0f} m 밖부터", 13, box=False); y += 20
    label(px, y, "평지(45 m, 반지름 45 m) 가장자리가 앞을 가린다.", 12, box=False, fill=(100, 100, 100)); y += 18
    label(px, y, "실제 모습은 마법탑 세션 캡처로 확인한다.", 12, box=False, fill=(100, 100, 100))

    # 아래 설명
    by = TOP + mh + SEA + 20
    for s in ("· 정문은 북쪽(큰길 · 대륙 쪽)을 본다 — 곶은 남쪽으로 바다에 나가 있다. 정문 방위는 맞다.",
              "· 대홀 큰 창 셋(지금 185 · 215 · 245°)은 모두 남 ~ 남서 — 바다 쪽이다. 원화 왼쪽 창의 폭포 · 계곡은 실제로는 정문 뒤쪽 2.5 km 북에 있다.",
              "· 바닥에서는 평지 가장자리에 가려 해안 · 들이 안 보이고 하늘 · 먼 수평선만 보인다(추정). 해안 · 땅은 중이층 · 테라스 · 등실에서 보인다.",
              "· 제안: 큰 창을 175 · 215 · 255°로 조금 벌리고(바다 · 해안 · 서쪽 들), 정문 양옆 330 · 30°에 땅 쪽 창을 낸다. 레벨 쪽 제안은 문서 「창 전망」."):
        label(10, by, s, 14, box=False); by += 26
    img.save(OUT, quality=88)
    print("wrote", OUT.name, img.size)

    print("\n| 방위 | 처음 물(지도) |")
    print("|---|---|")
    for b, wd in table:
        print(f"| {b}° | {wd if wd else '지도 밖'} m |")
    print("\n| 표식 | 방위 | 거리 |\n|---|---|---|")
    for b, dist, ko in sorted(rows):
        print(f"| {ko} | {b:.0f}° | {dist:.0f} m |")
    for eye in (1.7, 4.7, 8.7, 15.7, 71.7):
        print(f"eye {eye}: land27 {hidden_radius(eye, 27):.0f} m, sea {hidden_radius(eye, 0):.0f} m")
    for edge in (26.0, 28.0):
        print(f"edge {edge}: eye1.7 land {hidden_radius(1.7, 27, edge):.0f} sea {hidden_radius(1.7, 0, edge):.0f}; eye4.7 sea {hidden_radius(4.7, 0, edge):.0f}")


if __name__ == "__main__":
    main()
