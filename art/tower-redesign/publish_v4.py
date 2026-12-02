"""마법탑 리디자인 4판 — 층별 실내 원화를 사이트 JPG · 묶음 보드로.

python -X utf8 art/tower-redesign/publish_v4.py
← art/tower-redesign/raw/int-<층>.png(커밋하지 않음)
→ docs/public/art/tower-redesign/int-<층>.jpg · board-v4-1.jpg(1묶음) · board-v4-2.jpg(2묶음)
"""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from make_prompts_v4 import JOBS

HERE = Path(__file__).resolve().parent
OUT = HERE.parents[1] / "docs/public/art/tower-redesign"
FONT = "C:/Windows/Fonts/malgunbd.ttf"
BATCHES = {1: ["int-hall", "int-b1", "int-mezz", "int-s14", "int-dorm", "int-lantern"],
           2: ["int-alch", "int-green", "int-s34", "int-s44", "int-study", "int-seal"]}
KO = {j["job"]: j["ko"] for j in JOBS}
# 1묶음 고침(메인 검수 2026-12-01): 층 → 고친 판. 대홀 r2 는 2판 대홀을 다시 그려 버렸고 r3 를 쓴다.
FIX = {"int-hall": ("int-hall-r3", "서쪽 창 → 낮은 구릉"), "int-mezz": ("int-mezz-r2", "대홀 14 m 천장 · 가운데 9 m 구멍"),
       "int-dorm": ("int-dorm-r2", "굽은 바깥벽에 머리를 둔 침대 칸"),
       "int-alch": ("int-alch-r2", "불 화덕 · 놋쇠 연금 변성 원(여섯 속성 원 뺌)")}
# 마무리 보드 — 아래층부터 꼭대기까지(높이, 층)
FINAL = [("-6 m", "int-b1"), ("0 m", "int-hall"), ("7 m", "int-mezz"), ("14 m", "int-s14"), ("19 m", "int-dorm"), ("24 m", "int-alch"),
         ("29 m", "int-green"), ("34 m", "int-s34"), ("44 m", "int-s44"), ("54 m", "int-study"), ("59 m", "int-seal"), ("70 m", "int-lantern")]


def final_board():
    tw, th, cols = 640, 427, 3
    rows = (len(FINAL) + cols - 1) // cols
    img = Image.new("RGB", (cols * tw, 50 + rows * (th + 34)), (251, 248, 241))
    d = ImageDraw.Draw(img)
    d.text((10, 12), "마법탑 리디자인 4판 — 층별 실내 원화 12층(아래 → 꼭대기, 확정 구조 · 실제 방위)", font=ImageFont.truetype(FONT, 22), fill=(43, 47, 58))
    f = ImageFont.truetype(FONT, 17)
    for k, (h, j) in enumerate(FINAL):
        name = FIX[j][0] if j in FIX else j
        src = HERE / "raw" / f"{name}.png"
        if not src.exists():
            continue
        x, y = (k % cols) * tw, 50 + (k // cols) * (th + 34)
        img.paste(Image.open(src).convert("RGB").resize((tw - 8, th - 8), Image.LANCZOS), (x + 4, y + 4))
        lab = KO[j] if KO[j].startswith(h) else f"{h}  {KO[j]}"
        d.text((x + 8, y + th + 6), lab, font=f, fill=(43, 47, 58))
    img.save(OUT / "board-v4-final.jpg", quality=84)
    print("wrote board-v4-final.jpg")


def fix_board():
    have = [(j, f, t) for j, (f, t) in FIX.items() if (HERE / "raw" / f"{f}.png").exists()]
    if not have:
        return
    tw, th = 760, 507
    img = Image.new("RGB", (2 * tw, 44 + len(have) * (th + 34)), (251, 248, 241))
    d = ImageDraw.Draw(img)
    d.text((10, 10), "마법탑 리디자인 4판 — 1묶음 고침(왼쪽 = 지난 판, 오른쪽 = 고친 판)", font=ImageFont.truetype(FONT, 20), fill=(43, 47, 58))
    f = ImageFont.truetype(FONT, 17)
    for k, (j, fx, t) in enumerate(have):
        y = 44 + k * (th + 34)
        for c, name, lab in ((0, j, f"{KO[j]} — 지난 판"), (1, fx, f"{KO[j]} — 고친 판: {t}")):
            img.paste(Image.open(HERE / "raw" / f"{name}.png").convert("RGB").resize((tw - 8, th - 8), Image.LANCZOS), (c * tw + 4, y + 4))
            d.text((c * tw + 8, y + th + 6), lab, font=f, fill=(29, 127, 137) if c else (43, 47, 58))
    img.save(OUT / "board-v4-fix.jpg", quality=84)
    print("wrote board-v4-fix.jpg", len(have))


def main():
    for job in list(KO) + [f for f, _ in FIX.values()]:
        src = HERE / "raw" / f"{job}.png"
        if src.exists():
            Image.open(src).convert("RGB").save(OUT / f"{job}.jpg", quality=86)
    fix_board()
    final_board()
    for n, jobs in BATCHES.items():
        have = [j for j in jobs if (HERE / "raw" / f"{j}.png").exists()]
        if not have:
            continue
        tw, th, cols = 760, 507, 2
        rows = (len(have) + cols - 1) // cols
        img = Image.new("RGB", (cols * tw, 44 + rows * (th + 34)), (251, 248, 241))
        d = ImageDraw.Draw(img)
        d.text((10, 10), f"마법탑 리디자인 4판 — 층별 실내 원화 {n}묶음(확정 구조 · 실제 방위)", font=ImageFont.truetype(FONT, 20), fill=(43, 47, 58))
        f = ImageFont.truetype(FONT, 17)
        for k, j in enumerate(have):
            x, y = (k % cols) * tw, 44 + (k // cols) * (th + 34)
            img.paste(Image.open(HERE / "raw" / f"{j}.png").convert("RGB").resize((tw - 8, th - 8), Image.LANCZOS), (x + 4, y + 4))
            d.text((x + 8, y + th + 6), f"{KO[j]}  ({j})", font=f, fill=(43, 47, 58))
        img.save(OUT / f"board-v4-{n}.jpg", quality=84)
        print("wrote", f"board-v4-{n}.jpg", len(have))


if __name__ == "__main__":
    main()
