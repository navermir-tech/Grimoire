# 지도 · 미니맵 사용자 검토 보드(docs/qa/map.md) — shoot_qa.ps1 -Set Map 의 그림을 한 장으로 모은다.
#   python Scripts/QA/map_review_board.py   → docs/public/qa/qa-map-review.jpg (+ 미니맵 확대 비교 qa-map-creatures-compare.jpg)
# 원래 크기 그림(Saved/QA/full)이 있으면 그것을 쓴다(미니맵을 크게 자르려고).
import os

from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
QA = os.path.join(ROOT, "docs", "public", "qa")
FULL = os.path.join(ROOT, "Saved", "QA", "full")  # shoot_qa.ps1 가 남기는 원래 크기


def font(size, bold=True):
    for f in ("C:/Windows/Fonts/malgunbd.ttf" if bold else "C:/Windows/Fonts/malgun.ttf", "C:/Windows/Fonts/malgun.ttf"):
        if os.path.exists(f):
            return ImageFont.truetype(f, size)
    return ImageFont.load_default()


def load(name):
    path = os.path.join(FULL, name + ".jpg")
    if not os.path.exists(path):
        path = os.path.join(QA, name + ".jpg")
    return Image.open(path).convert("RGB") if os.path.exists(path) else None


def crop_minimap(im):
    """오른쪽 아래 미니맵 둘레(지름 = 화면 높이 20 % + 띠)"""
    w, h = im.size
    side = int(h * 0.34)
    return im.crop((w - side, h - side, w, h))


def captioned(im, text, width):
    im = im.resize((width, int(im.height * width / im.width)), Image.LANCZOS)
    out = Image.new("RGB", (width, im.height + 44), (24, 20, 16))
    out.paste(im, (0, 44))
    ImageDraw.Draw(out).text((12, 8), text, font=font(22), fill=(250, 232, 190))
    return out


def grid(cells, cols, gap=12, bg=(14, 12, 10)):
    w = max(c.width for c in cells)
    rows = (len(cells) + cols - 1) // cols
    hs = [max(c.height for c in cells[r * cols:(r + 1) * cols]) for r in range(rows)]
    out = Image.new("RGB", (cols * w + (cols + 1) * gap, sum(hs) + (rows + 1) * gap), bg)
    y = gap
    for r in range(rows):
        x = gap
        for c in cells[r * cols:(r + 1) * cols]:
            out.paste(c, (x, y))
            x += w + gap
        y += hs[r] + gap
    return out


def main():
    day = load("qa-minimap-day")
    off = load("qa-minimap-creatures-off")
    tower = load("qa-map-tower-minimap")
    world = load("qa-map-world")
    near = load("qa-map-world-near")
    f1 = load("qa-map-tower-big-f1")
    f4 = load("qa-map-tower-big-f4")
    north = load("qa-minimap-north")

    if day and off:
        compare = grid([captioned(crop_minimap(day), "마법 생물 표시 켬(Q169 시험 — 비교용)", 560),
                        captioned(crop_minimap(off), "끔 (Q290 기본 — bShowWildCreatures=False)", 560)], 2)
        compare.save(os.path.join(QA, "qa-map-creatures-compare.jpg"), quality=90)

    cells = []
    if day:
        cells.append(captioned(day, "① 미니맵 — 낮, 앞마당(NPC · 적 · 마법 생물)", 900))
    if world:
        w, h = world.size
        whole = world.crop((int(w * 0.36), int(h * 0.05), int(w * 0.645), int(h * 0.60)))  # 4.3 km 전체 — 지도 부분만
        pair = [whole] + ([near] if near else [])
        H = 520
        pair = [im.resize((int(im.width * H / im.height), H), Image.LANCZOS) for im in pair]
        joined = Image.new("RGB", (sum(im.width for im in pair) + 10 * (len(pair) - 1), H), (14, 12, 10))
        x = 0
        for im in pair:
            joined.paste(im, (x, 0))
            x += im.width + 10
        cells.append(captioned(joined, "② 큰 지도 — 전체(가 본 곳만 이름 · 아이콘) · 가까이", 900))
    if tower:
        cells.append(captioned(tower, "③ 마법탑 안 미니맵 — 1층 평면도", 900))
    if f4:
        cells.append(captioned(f4, "③ 큰 지도 층 지도 — 4층(내 방 1 ~ 8)", 900))
    if day and off:
        cells.append(captioned(crop_minimap(day), "④ 마법 생물 표시 켬", 900))
        cells.append(captioned(crop_minimap(off), "④ 마법 생물 표시 끔(Q290 기본)", 900))
    if cells:
        grid(cells, 2).save(os.path.join(QA, "qa-map-review.jpg"), quality=88)
        print("저장", os.path.join(QA, "qa-map-review.jpg"))
    extra = [c for c in (near, f1, north) if c]
    print("그 밖의 장면", len(extra))


if __name__ == "__main__":
    main()
