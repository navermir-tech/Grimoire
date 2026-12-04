"""유적 수호자 시안 그림을 문서용 JPG 로 — docs/public/art/ruin-guardian/.

    python -X utf8 art/creatures/ruin-guardian/publish.py

raw/<id>.png · raw/<id>-act.png → <id>.jpg · <id>-act.jpg, 그리고 기존 생물과 나란히 놓은 화풍 견줌
tone-compare.jpg(고르지 않은 앞 시안 셋) · tone-compare-unicorn.jpg(유니콘 셋).
"""
import os

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
OUT = os.path.join(ROOT, "docs", "public", "art", "ruin-guardian")
PUB = os.path.join(ROOT, "docs", "public", "art")
IDS = ["a-arcade", "b-mosaic", "c-window", "u1-pure", "u2-old", "u3-ruin", "u1-sheet"]
OLD = [("정동걸음이", "creatures/geode-walker.jpg"), ("그루터기거북", "creatures/hiisi-tortoise.jpg"), ("젬냥", "mascot/mc_scale.jpg")]
NEW = [("A 회랑등", "a-arcade"), ("B 모자이크등", "b-mosaic"), ("C 장미창 뱀", "c-window")]
OLD_U = [("켈피", "creatures/kelpie.jpg"), ("정동걸음이", "creatures/geode-walker.jpg"), ("젬냥", "mascot/mc_scale.jpg")]
NEW_U = [("U1 새벽 유니콘", "u1-pure"), ("U2 늙은 유니콘", "u2-old"), ("U3 유적 유니콘", "u3-ruin")]
# 배 아래 살주름을 문질러 매끈하게 할 자리 — (가운데 x, y, 반지름)
SMOOTH = {
    "u1-pure": [(976, 552, 16)],
    "u1-pure-act": [(350, 275, 10), (842, 276, 10), (1377, 293, 11), (324, 779, 9), (787, 769, 13), (1374, 761, 10)],
    "u2-old-act": [(160, 828, 10), (751, 800, 14)],
    "u3-ruin-act": [(185, 291, 7), (1203, 295, 7), (190, 814, 7), (757, 786, 12), (1211, 797, 7)],
}
# 그림 도구가 사람 크기를 못 맞춰 계산한 키로 붙인다 — (발 x, 발 y, 사람 키 px). 어깨 2.8 m = 485 px → 1.8 m = 312 px
HUMAN = {"u3-ruin": (1262, 890, 312)}


def stand(im, x, y, h):
    """키 h px 의 사람 실루엣을 발이 (x, y) 에 오게 세운다. 모양은 u1-pure 의 회색 사람에서 딴다."""
    src = Image.open(os.path.join(HERE, "raw", "u1-pure.png")).convert("RGB").crop((215, 290, 392, 872))
    ref = src.getpixel((90, 160))
    bands = [c.point([255 if abs(v - r) < 14 else 0 for v in range(256)]) for c, r in zip(src.split(), ref)]
    m = ImageChops.darker(ImageChops.darker(bands[0], bands[1]), bands[2]).filter(ImageFilter.MedianFilter(5))
    m = m.crop(m.getbbox())
    m = m.resize((round(m.width * h / m.height), h), Image.LANCZOS)
    im.paste(Image.new("RGB", m.size, ref), (x - m.width // 2, y - h), m)
    return im


def sizes():
    """같은 유니콘에 사람만 다른 크기로 — 어깨 1.6 m · 2.8 m 견줌(u1-pure-act 의 선 자세 칸)."""
    font = ImageFont.truetype("C:/Windows/Fonts/malgunbd.ttf", 30)
    k, sh = 2, 225  # 확대 배수, 칸 안에서 잰 어깨 높이 px
    pic = finish("u1-pure-act", Image.open(os.path.join(HERE, "raw", "u1-pure-act.png"))).crop((517, 4, 1021, 506))
    pic = pic.resize((pic.width * k, pic.height * k), Image.LANCZOS)
    board = Image.new("RGB", (pic.width * 2 + 10, pic.height + 50), (20, 20, 24))
    d = ImageDraw.Draw(board)
    for c, m in enumerate((1.6, 2.8)):
        x = c * (pic.width + 10)
        d.text((x + 12, 5), f"어깨 {m} m (사람 1.8 m)", font=font, fill=(240, 232, 210))
        board.paste(stand(pic.copy(), 96, 418 * k, round(sh * k * 1.8 / m)), (x, 50))
    board.save(os.path.join(OUT, "unicorn-size.jpg"), quality=88)


def finish(job, im):
    im = im.convert("RGB")
    for x, y, r in SMOOTH.get(job, []):
        m = Image.new("L", im.size, 0)
        ImageDraw.Draw(m).ellipse((x - r, y - r, x + r, y + r), fill=255)
        im = Image.composite(im.filter(ImageFilter.GaussianBlur(7)), im, m.filter(ImageFilter.GaussianBlur(3)))
    if job in HUMAN:
        im = stand(im, *HUMAN[job])
    return im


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
                finish(i + suf, Image.open(p)).save(os.path.join(OUT, f"{i}{suf}.jpg"), quality=90)
    compare("tone-compare.jpg", NEW, OLD)
    compare("tone-compare-unicorn.jpg", NEW_U, OLD_U)
    sizes()


def compare(out, new, old):
    w, h, t = 640, 427, 40
    font = ImageFont.truetype("C:/Windows/Fonts/malgunbd.ttf", 24)
    board = Image.new("RGB", (w * 3 + 20, (h + t) * 2 + 10), (20, 20, 24))
    d = ImageDraw.Draw(board)
    rows = [[(n, os.path.join(HERE, "raw", f"{i}.png"), i) for n, i in new], [(n, os.path.join(PUB, p), "") for n, p in old]]
    for r, row in enumerate(rows):
        for c, (name, p, job) in enumerate(row):
            x, y = c * (w + 10), r * (h + t + 10)
            d.text((x + 10, y + 4), name, font=font, fill=(240, 232, 210))
            if os.path.exists(p):
                board.paste(cell(finish(job, Image.open(p)), w, h), (x, y + t))
    board.save(os.path.join(OUT, out), quality=88)


if __name__ == "__main__":
    main()
