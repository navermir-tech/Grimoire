"""콘셉트 그림과 게임 스크린숏을 나란히 붙인 비교 그림을 만든다(docs/art/tower-art.md · docs/qa/level-art.md).

    python Scripts/QA/compare_concept.py

짝(콘셉트 → 스크린숏 전 · 후)은 아래 PAIRS. 결과는 docs/public/qa/tower-compare-<이름>.jpg — 왼쪽 콘셉트, 가운데 전, 오른쪽 후.
"""
import os
import sys

from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
CONCEPT = os.path.join(ROOT, "docs", "public", "art", "region1")
QA = os.path.join(ROOT, "docs", "public", "qa")
PAIRS = [
    ("exterior", "tower-exterior", "tower-aerial"),
    ("dusk", "tower-dusk", "tower-road-dusk"),
    ("road", "tower-dusk", "tower-road"),
    ("yard", "tower-yard", "tower-yard"),
    ("hall", "tower-in-hall", "tower-hall"),
    ("start", "tower-in-startroom", "tower-start"),
    ("library", "tower-in-library", "tower-library"),
    ("kitchen", "tower-in-kitchen", "tower-kitchen"),
]
H = 540


def fit(path):
    im = Image.open(path).convert("RGB")
    return im.resize((int(im.width * H / im.height), H), Image.LANCZOS)


def font(size):
    for f in ("C:/Windows/Fonts/malgun.ttf", "C:/Windows/Fonts/gulim.ttc"):
        if os.path.exists(f):
            return ImageFont.truetype(f, size)
    return ImageFont.load_default()


def main():
    made = 0
    for name, concept, shot in PAIRS:
        cpath = os.path.join(CONCEPT, concept + ".jpg")
        before = os.path.join(QA, f"{shot}-before.jpg") if not shot.endswith("-dusk") else os.path.join(QA, f"{shot[:-5]}-before-dusk.jpg")
        after = os.path.join(QA, f"{shot}-after.jpg") if not shot.endswith("-dusk") else os.path.join(QA, f"{shot[:-5]}-after-dusk.jpg")
        panels = [(cpath, "콘셉트"), (before, "전(그레이박스 · 팩)"), (after, "후(자체 제작)")]
        panels = [(p, t) for p, t in panels if os.path.exists(p)]
        if len(panels) < 2:
            print(f"건너뜀 {name}: 그림 모자람")
            continue
        ims = [(fit(p), t) for p, t in panels]
        out = Image.new("RGB", (sum(im.width for im, _ in ims) + 8 * (len(ims) - 1), H + 40), (24, 24, 28))
        d = ImageDraw.Draw(out)
        x = 0
        for im, title in ims:
            out.paste(im, (x, 40))
            d.text((x + 10, 8), title, fill=(235, 230, 220), font=font(22))
            x += im.width + 8
        path = os.path.join(QA, f"tower-compare-{name}.jpg")
        out.save(path, quality=86)
        made += 1
        print(f"[OK] {path}")
    return made


# 마법탑 2판(docs/art/tower-interior.md): 콘셉트 | 1판 시범(같은 콘셉트 자리) | 2판 — t2-<자리>-<태그>.jpg
PAIRS2 = [
    ("exterior", "tower-exterior", "tower-aerial-after", "t2-exterior"),
    ("approach", "tower-yard", "tower-yard-after", "t2-approach"),
    ("hall", "tower-in-hall", "tower-hall-after", "t2-hall"),
    ("start", "tower-in-startroom", "tower-start-after", "t2-start"),
    ("library", "tower-in-library", "tower-library-after", "t2-library"),
    ("kitchen", "tower-in-kitchen", "tower-kitchen-after", "t2-kitchen"),
]


def main2(tag):
    for name, concept, v1, v2 in PAIRS2:
        panels = [(os.path.join(CONCEPT, concept + ".jpg"), "콘셉트"), (os.path.join(QA, v1 + ".jpg"), "1판 시범(11-18)"), (os.path.join(QA, f"{v2}-{tag}.jpg"), "2판 — 들어가 사는 탑")]
        panels = [(p, t) for p, t in panels if os.path.exists(p)]
        if len(panels) < 2:
            print(f"건너뜀 {name}")
            continue
        ims = [(fit(p), t) for p, t in panels]
        out = Image.new("RGB", (sum(im.width for im, _ in ims) + 8 * (len(ims) - 1), H + 40), (24, 24, 28))
        d = ImageDraw.Draw(out)
        x = 0
        for im, title in ims:
            out.paste(im, (x, 40))
            d.text((x + 10, 8), title, fill=(235, 230, 220), font=font(22))
            x += im.width + 8
        path = os.path.join(QA, f"tower2-compare-{name}.jpg")
        out.save(path, quality=86)
        print(f"[OK] {path}")


# 2판 검수 전 · 후(같은 카메라): (이름, 콘셉트 또는 None, 그림 이름)
REVIEW = [("exterior", "tower-exterior", "t2-exterior"), ("hall", "tower-in-hall", "t2-hall"), ("atrium", None, "t2-atrium"),
          ("gallery", None, "t2-gallery"), ("room", None, "t2-room"), ("kitchen", "tower-in-kitchen", "t2-kitchen")]


def review(before, after):
    for name, concept, shot in REVIEW:
        panels = ([(os.path.join(CONCEPT, concept + ".jpg"), "콘셉트")] if concept else []) +             [(os.path.join(QA, f"{shot}-{before}.jpg"), "검수 전(2판 첫판)"), (os.path.join(QA, f"{shot}-{after}.jpg"), "검수 뒤")]
        panels = [(p, t) for p, t in panels if os.path.exists(p)]
        ims = [(fit(p), t) for p, t in panels]
        out = Image.new("RGB", (sum(im.width for im, _ in ims) + 8 * (len(ims) - 1), H + 40), (24, 24, 28))
        d = ImageDraw.Draw(out)
        x = 0
        for im, title in ims:
            out.paste(im, (x, 40))
            d.text((x + 10, 8), title, fill=(235, 230, 220), font=font(22))
            x += im.width + 8
        path = os.path.join(QA, f"tower2-review-{name}.jpg")
        out.save(path, quality=86)
        print(f"[OK] {path}")


def compose(name, panels, cols=None, prefix="tower3"):
    """panels = [(그림 경로, 제목)] — 있는 것만 한 줄(또는 cols 열 격자)로"""
    panels = [(p, t) for p, t in panels if os.path.exists(p)]
    if len(panels) < 2:
        print(f"건너뜀 {name}")
        return
    ims = [(fit(p), t) for p, t in panels]
    cols = cols or len(ims)
    rows = [ims[i:i + cols] for i in range(0, len(ims), cols)]
    wmax = max(sum(im.width for im, _ in r) + 8 * (len(r) - 1) for r in rows)
    out = Image.new("RGB", (wmax, (H + 40) * len(rows) + 8 * (len(rows) - 1)), (24, 24, 28))
    d = ImageDraw.Draw(out)
    for ri, r in enumerate(rows):
        x, y = 0, ri * (H + 48)
        for im, title in r:
            out.paste(im, (x, y + 40))
            d.text((x + 10, y + 8), title, fill=(235, 230, 220), font=font(22))
            x += im.width + 8
    path = os.path.join(QA, f"{prefix}-{name}.jpg")
    out.save(path, quality=86)
    print(f"[OK] {path}")


def scan(before, after):
    """스캔 표면 재질(Fab Megascans 돌 · 슬레이트 · 나무) 전 · 후 — before = 3판 태그(v3), after = 스캔 뒤 태그 → tower3scan-*.jpg"""
    q = lambda n: os.path.join(QA, n + ".jpg")  # noqa: E731
    c = lambda n: os.path.join(CONCEPT, n + ".jpg")  # noqa: E731
    for name, concept, shot in (("exterior", "tower-exterior", "exterior"), ("hall", "tower-in-hall", "hallbay"), ("yard", "tower-yard", "approach"),
                                ("terrace", None, "terrace"), ("library", None, "library"), ("kitchen", None, "kitchen")):
        panels = ([(c(concept), "콘셉트")] if concept else []) + [(q(f"t2-{shot}-{before}"), "3판"), (q(f"t2-{shot}-{after}"), "3판 + 스캔 표면")]
        compose(name, panels, prefix="tower3scan")


def surround(before, after):
    """탑 둘레 꾸밈(Q200) 전 · 후 — before = 스캔 표면 뒤 태그(v3scan), after = 둘레 꾸밈 태그(sur) → towersur-*.jpg"""
    q = lambda n: os.path.join(QA, n + ".jpg")  # noqa: E731
    c = lambda n: os.path.join(CONCEPT, n + ".jpg")  # noqa: E731
    compose("exterior", [(c("tower-exterior"), "콘셉트"), (q(f"t2-exterior-{before}"), "전"), (q(f"t2-exterior-{after}"), "탑 둘레 꾸밈")], prefix="towersur")
    compose("yard", [(c("tower-yard"), "콘셉트"), (q(f"t2-approach-{before}"), "전"), (q("sur-yard-after"), "탑 둘레 꾸밈 — 같은 쪽(앞마당에서 현관)")], prefix="towersur")
    compose("plaza", [(c("tower-yard"), "콘셉트"), (q("sur-plaza-after"), "광장 · 화로 제단 · 화단"), (q("sur-plaza-night"), "밤")], prefix="towersur")
    compose("garden", [(q("sur-aerial-after"), "남동 높은 데서"), (q("sur-garden-after"), "정원과 길(110 m)"), (q("sur-float-after"), "떠 있는 돌 무리"), (q("sur-stones-after"), "선돌 원(180 m)")], cols=2, prefix="towersur")
    far = []
    for spot, title in (("yard", "앞마당 90 m"), ("road", "큰길 210 m"), ("300", "300 m"), ("600", "풍차 언덕 600 m")):
        far += [(q(f"t2far-{spot}-v3"), f"{title} — 전"), (q(f"t2far-{spot}-{after}"), f"{title} — 둘레 꾸밈")]
    compose("far", far, cols=2, prefix="towersur")


def v3(before, after):
    """3판(Q238 · 아트 톤 · 무드 조명) 전 · 후 — before = 2판 검수 뒤 낮 그림 태그(c), after = 3판 태그"""
    q = lambda n: os.path.join(QA, n + ".jpg")  # noqa: E731
    c = lambda n: os.path.join(CONCEPT, n + ".jpg")  # noqa: E731
    compose("exterior", [(c("tower-exterior"), "콘셉트"), (q(f"t2-exterior-{before}"), "2판"), (q(f"t2-exterior-{after}"), "3판")])
    compose("hall", [(c("tower-in-hall"), "콘셉트"), (q(f"t2-hall-{before}"), "2판"), (q(f"t2-hallbay-{after}"), "3판 — 대홀 창가 큰 아치 창")])
    compose("yard", [(c("tower-yard"), "콘셉트"), (q(f"t2-approach-{before}"), "2판"), (q(f"t2-approach-{after}"), "3판 — 바닥 겹 · 나무")])
    compose("myroom", [(q(f"t2-room-{before}"), "2판 4층 방"), (q(f"t2-myroom-{after}"), "3판 — 내 방(첫 스폰 자리)")])
    for spot in ("hall", "atrium", "kitchen", "library", "room", "greenhouse"):
        compose(f"light-{spot}", [(q(f"t2-{spot}-{before}"), "2판 낮"), (q(f"t2-{spot}-{after}"), "3판 낮"),
                                  (q(f"t2-{spot}-beforenight"), "2판 밤"), (q(f"t2-{spot}-{after}night"), "3판 밤")], cols=2)
    far = []
    for spot, title in (("yard", "앞마당 90 m"), ("road", "큰길 210 m"), ("300", "300 m"), ("600", "풍차 언덕 600 m"), ("beacon", "봉화 언덕 570 m"), ("1km", "1 km")):
        far += [(q(f"t2far-{spot}-before"), f"{title} — 2판"), (q(f"t2far-{spot}-{after}"), f"{title} — 3판")]
    compose("far", far, cols=2)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if len(sys.argv) > 3 and sys.argv[1] == "--v3":
        v3(sys.argv[2], sys.argv[3])         # python Scripts/QA/compare_concept.py --v3 c v3
    elif len(sys.argv) > 3 and sys.argv[1] == "--surround":
        surround(sys.argv[2], sys.argv[3])   # python Scripts/QA/compare_concept.py --surround v3scan sur
    elif len(sys.argv) > 3 and sys.argv[1] == "--scan":
        scan(sys.argv[2], sys.argv[3])       # python Scripts/QA/compare_concept.py --scan v3 v3scan
    elif len(sys.argv) > 3 and sys.argv[1] == "--review":
        review(sys.argv[2], sys.argv[3])     # python Scripts/QA/compare_concept.py --review b c
    elif len(sys.argv) > 2 and sys.argv[1] == "--tower2":
        main2(sys.argv[2])       # python Scripts/QA/compare_concept.py --tower2 <태그>
    else:
        main()
