"""유적 수호자 시안 그림을 문서용 JPG 로 — docs/public/art/ruin-guardian/.

    python -X utf8 art/creatures/ruin-guardian/publish.py

raw/<id>.png · raw/<id>-act.png → <id>.jpg · <id>-act.jpg, 그리고 기존 생물과 나란히 놓은 화풍 견줌 tone-compare.jpg.
"""
import os

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
OUT = os.path.join(ROOT, "docs", "public", "art", "ruin-guardian")
PUB = os.path.join(ROOT, "docs", "public", "art")
IDS = ["a-arcade", "b-mosaic", "c-window"]
OLD = [("정동걸음이", "creatures/geode-walker.jpg"), ("그루터기거북", "creatures/hiisi-tortoise.jpg"), ("젬냥", "mascot/mc_scale.jpg")]
NEW = [("A 회랑등", "a-arcade"), ("B 모자이크등", "b-mosaic"), ("C 장미창 뱀", "c-window")]


def cell(im, w, h):
    im = im.convert("RGB")
    s = min(w / im.width, h / im.height)
    im = im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS)
    c = Image.new("RGB", (w, h), (34, 34, 38))
    c.paste(im, ((w - im.width) // 2, (h - im.height) // 2))
    return c


def main():
    os.makedirs(OUT, exist_ok=True)
    for i in IDS:
        for suf in ("", "-act"):
            p = os.path.join(HERE, "raw", f"{i}{suf}.png")
            if os.path.exists(p):
                Image.open(p).convert("RGB").save(os.path.join(OUT, f"{i}{suf}.jpg"), quality=90)
    w, h, t = 640, 427, 40
    font = ImageFont.truetype("C:/Windows/Fonts/malgunbd.ttf", 24)
    board = Image.new("RGB", (w * 3 + 20, (h + t) * 2 + 10), (20, 20, 24))
    d = ImageDraw.Draw(board)
    rows = [[(n, os.path.join(HERE, "raw", f"{i}.png")) for n, i in NEW], [(n, os.path.join(PUB, p)) for n, p in OLD]]
    for r, row in enumerate(rows):
        for c, (name, p) in enumerate(row):
            x, y = c * (w + 10), r * (h + t + 10)
            d.text((x + 10, y + 4), name, font=font, fill=(240, 232, 210))
            if os.path.exists(p):
                board.paste(cell(Image.open(p), w, h), (x, y + t))
    board.save(os.path.join(OUT, "tone-compare.jpg"), quality=88)


if __name__ == "__main__":
    main()
