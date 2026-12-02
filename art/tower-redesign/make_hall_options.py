"""다 안 대홀 천장 높이 세 안(14 · 18 · 22 m) 한 장 — 실루엣(원화 외관 A 와 같은 쪽) · 대홀 단면 · 숫자.

    GRIM_SIL_SET=hall "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" -b --factory-startup -P art/tower-redesign/blender_silhouette_options.py -- art/tower-redesign/raw/hall
    python -X utf8 art/tower-redesign/make_hall_options.py
→ docs/public/art/tower-redesign/t3-hall-options.jpg

단면은 정문(북) ↔ 큰 창(남) 자름: 가운데 0, 왼쪽 = 남(큰 창), 오른쪽 = 북(정문 · 문턱 단 +1.5 m → 대홀로 내려가는 계단). 단위 m.
"""
import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
S = ROOT / "art/tower-redesign/raw/hall"
OUT = ROOT / "docs/public/art/tower-redesign/t3-hall-options.jpg"
F = ImageFont.truetype(r"C:\Windows\Fonts\malgun.ttf", 17)
FB = ImageFont.truetype(r"C:\Windows\Fonts\malgunbd.ttf", 20)
HALL_R, BASE_R, GROUND = 23.5, 25.0, -3.0
OPTS = [("C14", 14.0, 7.0, 12.6, 97), ("C18", 18.0, 9.0, 16.2, 101), ("C22", 22.0, 11.0, 19.8, 105)]
INK = (30, 30, 40)


def section(H, mezz, win_top, w=560, h=440):
    im = Image.new("RGB", (w, h), (246, 243, 236))
    d = ImageDraw.Draw(im)
    sc = 9.5
    ox, oy = w / 2, h - 60

    def P(x, z):
        return (ox + x * sc, oy - z * sc)

    def box(x0, z0, x1, z1, fill, outline=None):
        a, b = P(min(x0, x1), max(z0, z1)), P(max(x0, x1), min(z0, z1))
        d.rectangle([a, b], fill=fill, outline=outline)

    stone, dark, wood, glass = (196, 184, 160), (120, 110, 96), (170, 130, 90), (150, 195, 215)
    box(-BASE_R - 2, GROUND - 3, BASE_R + 8, GROUND, (150, 170, 120))            # 땅
    box(-BASE_R + 1.5, -6.4, BASE_R - 1.5, 0, (220, 214, 200))                  # 지하 1층 덩어리
    box(-BASE_R, 0, BASE_R, -0.4, dark)                                           # 대홀 바닥
    for s in (-1, 1):                                                             # 기단 벽
        box(s * HALL_R, -6.4, s * BASE_R, H, stone)
    box(-BASE_R, H, BASE_R, H + 0.4, dark)                                        # 천장(테라스 바닥)
    box(-8.0, H - 0.1, 8.0, H + 0.5, (246, 243, 236))                             # 천장 둥근 구멍 Ø16
    box(-BASE_R + 0.45, H + 0.4, -BASE_R, H + 1.6, stone)                         # 흉벽
    box(BASE_R - 0.45, H + 0.4, BASE_R, H + 1.6, stone)
    box(-12.5, H + 0.4, -11.5, H + 10, stone)                                     # 몸 벽(위로)
    box(11.5, H + 0.4, 12.5, H + 10, stone)
    box(-HALL_R - 0.2, 1.0, -HALL_R + 0.2, win_top, glass)                        # 큰 창(남)
    for s in (-1, 1):                                                             # 기둥 고리(r 11.5 ~ 12.5) — 아치 위 벽
        box(s * 11.5, 0, s * 12.5, H, (205, 195, 175), outline=(150, 140, 120))
    spring = H - 4.5
    for s in (-1, 1):
        d.arc([P(s * 12 - 2.25, spring + 2.25), P(s * 12 + 2.25, spring - 2.25)], 180, 360, fill=INK, width=2)
    box(18.0, mezz, HALL_R, mezz - 0.4, wood)                                     # 중이층 회랑(북쪽 — 정문 위)
    box(-HALL_R, mezz, -18.0, mezz - 0.4, (246, 243, 236))                        # 남쪽은 창가라 회랑 없음
    box(11.0, mezz, 18.0, mezz - 0.3, (190, 150, 110))                            # 공중 다리(안쪽 계단참 → 회랑)
    box(HALL_R - 3.5, 1.5, HALL_R, 1.1, dark)                                     # 정문 안 문턱 단 +1.5
    for k in range(6):                                                            # 대홀로 내려가는 계단
        x0 = HALL_R - 3.5 - k * 0.5
        box(x0 - 0.5, 1.5 - 0.25 * (k + 1), x0, 1.5 - 0.25 * k - 0.25, dark)
    box(HALL_R, 0, BASE_R, 1.5 + 8.5, (246, 243, 236))                            # 정문(아치 폭 6 · 1.5 ~ 10)
    for k in range(18):                                                           # 바깥 정문 계단(땅 −3 → +1.5)
        x0 = BASE_R + k * 0.4
        box(x0, GROUND, x0 + 0.4, 1.5 - 0.25 * k, (180, 170, 150))
    d.ellipse([P(-2.0, 0.2), P(2.0, 0.0)], fill=(80, 170, 220))                   # 마법진 · 빛기둥
    d.line([P(0, 0), P(0, H + 10)], fill=(90, 200, 240), width=3)
    for x, z in ((21.0, 1.5), (0.0, 0.0), (20.0, mezz)):                          # 사람 1.8 m
        box(x - 0.3, z, x + 0.3, z + 1.8, (190, 40, 40))
    e = P(21.0, 1.5 + 1.6)
    d.line([e, P(-HALL_R, H)], fill=(200, 120, 40), width=1)                      # 문턱 단 눈높이 → 맞은편 천장 끝
    d.line([P(0, 1.6), P(-HALL_R, H)], fill=(120, 120, 200), width=1)             # 가운데 눈높이 → 천장 끝
    d.text((8, 6), f"대홀 천장 {H:.0f} m · 중이층 {mezz:.0f} m · 큰 창 1 ~ {win_top:.1f} m", font=FB, fill=INK)
    d.text(P(-HALL_R + 0.5, -1.5), "남 · 큰 창", font=F, fill=INK)
    d.text(P(8, -1.5), "북 · 정문(문턱 단 +1.5)", font=F, fill=INK)
    return im


def fit(p, w, h):
    im = Image.open(p).convert("RGB")
    s = min(w / im.width, h / im.height)
    return im.resize((int(im.width * s), int(im.height * s)), Image.LANCZOS)


W = Image.new("RGB", (2280, 1340), (250, 248, 242))
d = ImageDraw.Draw(W)
d.text((16, 10), "다 안 대홀 천장 높이 세 안 — 위: 남서 215° 실루엣(원화 외관 A 와 같은 쪽) · 가운데: 대홀 단면(정문 ↔ 큰 창) · 아래: 숫자. 굵은 글씨 = 세울 안(18 m)", font=FB, fill=INK)
tiles = [(ROOT / "docs/public/art/tower-redesign/ext-a2.jpg", "원화 외관 A")] + [(S / f"persp_{k}.png", f"다 · 대홀 {H:.0f} m · 탑 {top} m") for k, H, _, _, top in OPTS]
for i, (p, t) in enumerate(tiles):
    x = 16 + i * 566
    im = fit(p, 550, 370)
    W.paste(im, (x, 46))
    d.text((x + 6, 50), t, font=FB, fill=INK if i != 2 else (160, 40, 20))
for i, (k, H, mezz, wt, top) in enumerate(OPTS):
    W.paste(section(H, mezz, wt), (16 + (i + 1) * 566 - 280, 440))
rows = [("", "대홀 14 m", "대홀 18 m (세움)", "대홀 22 m"),
        ("높이 ÷ 지름(Ø47)", "0.30", "0.38", "0.47"),
        ("정문 문턱 단 눈높이 → 맞은편 천장 끝 올려다보는 각", f"{math.degrees(math.atan((14 - 3.1) / 44.5)):.0f}°", f"{math.degrees(math.atan((18 - 3.1) / 44.5)):.0f}°",
         f"{math.degrees(math.atan((22 - 3.1) / 44.5)):.0f}°"),
        ("홀 가운데 눈높이 → 천장 끝", f"{math.degrees(math.atan((14 - 1.6) / 23.5)):.0f}°", f"{math.degrees(math.atan((18 - 1.6) / 23.5)):.0f}°", f"{math.degrees(math.atan((22 - 1.6) / 23.5)):.0f}°"),
        ("큰 창(폭 7.5)", "1 ~ 12.6 m", "1 ~ 16.2 m", "1 ~ 19.8 m"),
        ("중이층 회랑", "7 m", "9 m", "11 m"),
        ("탑 높이 · 기단 땅 위 높이", "97 m · 17 m", "101 m · 21 m", "105 m · 25 m"),
        ("몸 높이(52 m) ÷ 기단 땅 위 높이 (원화 약 1.3)", "3.1", "2.5", "2.1"),
        ("몸 층 높이", "그대로", "+4 m(층 이름은 그대로)", "+8 m"),
        ("대홀 계단(안쪽 r 8.5 ~ 11, 경사 0.5) 한 줄 · 두 줄", "7 m · 7 m", "9 m · 9 m(106°씩)", "11 m · 11 m(129°씩 — 계단 홀 한 바퀴에 거의 참)")]
cw = [560, 330, 420, 520]
y = 900
for r, row in enumerate(rows):
    x = 16
    for c, txt in enumerate(row):
        d.rectangle([x, y, x + cw[c], y + 34], outline=(180, 175, 165), fill=(255, 252, 245) if r else (235, 228, 215))
        d.text((x + 6, y + 6), txt, font=FB if (r == 0 or c == 2) else F, fill=INK)
        x += cw[c]
    y += 34
notes = ["18 m 를 고른 까닭: 높이 ÷ 지름 0.38 · 정문 문턱 단에서 올려다보는 각 19° 로 원화 int-hall-r3 (아치 창 위로 회랑 · 그 위 열린 천장) 비례에 가깝다.",
         "22 m 는 대홀 계단 두 줄이 계단 홀을 거의 한 바퀴 돌아 지하 1층 줄과 겹치고, 몸 층이 모두 8 m 오른다. 14 m 는 Ø47 홀에서 납작하다(0.30).",
         "기단을 높이면 실루엣은 원화(몸 ÷ 기단 약 1.3) 쪽으로 간다 — 14 m 3.1 → 18 m 2.5 → 22 m 2.1."]
for k, n in enumerate(notes):
    d.text((16, y + 14 + k * 26), n, font=F, fill=INK)
W.save(OUT, quality=86)
print(OUT, W.size)
