"""마법탑 리디자인 원화 — raw PNG → 사이트 JPG · 나란히 보드.

python -X utf8 art/tower-redesign/publish.py
- docs/public/art/tower-redesign/<작업>.jpg (가로 1536, 품질 88)
- board-<안>.jpg : 위 = 기존 외관 | 안 외관, 아래 = 기존 대홀 | 안 대홀
- board-all.jpg  : 외관 네 안 2 × 2
"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

from make_prompts import OPTIONS

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
RAW = HERE / "raw"
OUT = ROOT / "docs/public/art/tower-redesign"
OLD_EXT = ROOT / "docs/public/art/region1/tower-exterior.jpg"
OLD_HALL = ROOT / "docs/public/art/region1/tower-in-hall.jpg"
FONT = "C:/Windows/Fonts/malgunbd.ttf"
CELL = (768, 512)
CAP = 44


def font(size):
    return ImageFont.truetype(FONT, size)


def cell(img_path, caption):
    im = Image.open(img_path).convert("RGB").resize(CELL, Image.LANCZOS)
    c = Image.new("RGB", (CELL[0], CELL[1] + CAP), (24, 26, 34))
    c.paste(im, (0, CAP))
    ImageDraw.Draw(c).text((14, 8), caption, font=font(24), fill=(240, 228, 196))
    return c


def grid(cells, cols, path):
    rows = (len(cells) + cols - 1) // cols
    w, h = cells[0].size
    g = 6
    board = Image.new("RGB", (cols * w + (cols + 1) * g, rows * h + (rows + 1) * g), (12, 13, 18))
    for i, c in enumerate(cells):
        board.paste(c, (g + (i % cols) * (w + g), g + (i // cols) * (h + g)))
    board.save(path, quality=88)
    print(path.name, board.size)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for png in sorted(RAW.glob("*.png")):
        im = Image.open(png).convert("RGB")
        if im.width > 1536:
            im = im.resize((1536, round(im.height * 1536 / im.width)), Image.LANCZOS)
        im.save(OUT / f"{png.stem}.jpg", quality=88)
        print(png.stem, im.size)
    have = []
    for o in OPTIONS:
        e, h = RAW / f"ext-{o['id']}.png", RAW / f"hall-{o['id']}.png"
        if not (e.exists() and h.exists()):
            continue
        have.append(o)
        grid([cell(OLD_EXT, "기존 콘셉트 — 외관"), cell(e, f"{o['ko']} — 외관"),
              cell(OLD_HALL, "기존 콘셉트 — 탑 홀"), cell(h, f"{o['ko']} — 1층 대홀")],
             2, OUT / f"board-{o['id']}.jpg")
    if have:
        grid([cell(RAW / f"ext-{o['id']}.png", o["ko"]) for o in have], 2, OUT / "board-all.jpg")
    # 2판(A 고름): 1판 A 외관 | 2판 같은 구도 / 2판 땅 쪽 해 질 녘 | 2판 대홀
    v2 = [RAW / f"{j}.png" for j in ("ext-a", "ext-a2", "ext-a2-land", "hall-a2")]
    if all(p.exists() for p in v2):
        grid([cell(v2[0], "1판 A — 외관"), cell(v2[1], "2판 A — 외관(같은 구도, 벽 닫음)"),
              cell(v2[2], "2판 A — 땅 쪽에서 · 해 질 녘"), cell(v2[3], "2판 A — 1층 대홀(바다 + 육지 창)")],
             2, OUT / "board-a2.jpg")


if __name__ == "__main__":
    main()
