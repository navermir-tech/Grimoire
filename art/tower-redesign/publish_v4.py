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


def main():
    for job in KO:
        src = HERE / "raw" / f"{job}.png"
        if src.exists():
            Image.open(src).convert("RGB").save(OUT / f"{job}.jpg", quality=86)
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
