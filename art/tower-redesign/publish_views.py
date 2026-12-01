"""마법탑 리디자인 — 창 전망 캡처(마법탑 세션이 L_OpenBeta 에서 찍음)를 높이별 접촉 시트로.

python -X utf8 art/tower-redesign/publish_views.py
← art/tower-redesign/raw/views/view_<높이>_<방위>.png(1600 × 900, 커밋하지 않음 — 촬영 목록은 공유 노트 tower-views-shotlist.md)
→ docs/public/art/tower-redesign/views-<hall|mezz|terr|lant>.jpg · views-sunset.jpg

방위 = 나침반(0° = 북 = 정문). 큰 창 후보 방위(175 ~ 255°)는 금빛 테두리, 지금 구조도 큰 창 쪽(180 · 210 · 240°)은 청록 이름표.
"""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "art/tower-redesign/raw/views"
OUT = ROOT / "docs/public/art/tower-redesign"
FONT = "C:/Windows/Fonts/malgunbd.ttf"
TW, TH, COLS = 400, 225, 4
DIRS = {0: "북 · 정문 · 큰길", 30: "북동 · 풍차", 60: "동북동 · 안부", 90: "동 · 언덕 · 강", 120: "동남동", 150: "남남동 · 해안",
        180: "남 · 곶 끝 · 바다", 210: "남서 · 해안", 240: "서남서 · 해안 · 들", 270: "서 · 들", 300: "서북서 · 연못", 330: "북북서 · 연못 분지"}
SETS = {"hall": "대홀 바닥 눈높이(+1.7 m)", "mezz": "중이층 눈높이(+8.7 m)", "terr": "기단 테라스(+15.7 m)", "lant": "유리 등실(+71.7 m)"}
WINDOW_NOW = (180, 210, 240)


def sheet(key, title):
    rows = 3
    W, H = COLS * TW, rows * (TH + 30) + 44
    img = Image.new("RGB", (W, H), (251, 248, 241))
    d = ImageDraw.Draw(img)
    d.text((10, 10), f"{title} — 30° 간격 12방위(나침반, 0° = 북 = 정문). L_OpenBeta 실제 화면", font=ImageFont.truetype(FONT, 20), fill=(43, 47, 58))
    f = ImageFont.truetype(FONT, 15)
    for k, b in enumerate(range(0, 360, 30)):
        src = RAW / f"view_{key}_{b:03d}.png"
        x, y = (k % COLS) * TW, 44 + (k // COLS) * (TH + 30)
        if src.exists():
            img.paste(Image.open(src).convert("RGB").resize((TW - 6, TH - 6), Image.LANCZOS), (x + 3, y + 3))
        col = (29, 127, 137) if b in WINDOW_NOW else (43, 47, 58)
        if b in WINDOW_NOW:
            d.rectangle([x + 1, y + 1, x + TW - 2, y + TH - 2], outline=(43, 179, 192), width=3)
        d.text((x + 6, y + TH + 4), f"{b}° {DIRS[b]}" + ("  ← 지금 큰 창 쪽" if b in WINDOW_NOW else ""), font=f, fill=col)
    out = OUT / f"views-{key}.jpg"
    img.save(out, quality=82)
    print("wrote", out.name, img.size)


def sunset():
    pics = [("view_mezz_270_sunset.png", "중이층 270° 서 — 해 질 녘"), ("view_terr_180_sunset.png", "테라스 180° 남 — 해 질 녘")]
    W, H = 2 * 800, 450 + 34
    img = Image.new("RGB", (W, H), (251, 248, 241))
    d = ImageDraw.Draw(img)
    f = ImageFont.truetype(FONT, 16)
    for k, (name, lab) in enumerate(pics):
        src = RAW / name
        if src.exists():
            img.paste(Image.open(src).convert("RGB").resize((796, 448), Image.LANCZOS), (k * 800 + 2, 2))
        d.text((k * 800 + 8, 456), lab, font=f, fill=(43, 47, 58))
    img.save(OUT / "views-sunset.jpg", quality=82)
    print("wrote views-sunset.jpg")


if __name__ == "__main__":
    for k, t in SETS.items():
        sheet(k, t)
    sunset()
