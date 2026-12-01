"""마법탑 리디자인 3.5판 제안 목업 — 전후 보드(창틀 겹치기).

python -X utf8 art/tower-redesign/make_mock_boards.py [--test]
← art/tower-redesign/raw/mock/mock_<높이>_<방위>_<before|after>.png(마법탑 세션이 L_OpenBeta 에서 임시 편집 뒤 찍음 — 사양 mock_spec.py)
→ docs/public/art/tower-redesign/mock-windows.jpg · mock-terrace.jpg · mock-sunset-exterior.jpg · mock-frame-<방위>.jpg

after 의 대홀 · 중이층 그림에 리디자인 대홀 큰 아치 창 실루엣(돌 창턱 · 둥근 아치 · 놋쇠 창살)을 겹쳐
「창 너머로 보이는 모습」을 만든다. --test 는 3.5판 캡처(raw/views)로 창틀만 시험한다.
"""
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "art/tower-redesign/raw/mock"
OUT = ROOT / "docs/public/art/tower-redesign"
FONT = "C:/Windows/Fonts/malgunbd.ttf"
W, H = 1600, 900
WIN = [175, 215, 255]
LAND = [330, 30]
NAME = {175: "175° 바다(곶 끝 · 바위섬)", 215: "215° 해안", 255: "255° 서쪽 들 · 해안 폭포", 330: "330° 정문 옆 — 연못 분지", 30: "30° 정문 옆 — 풍차 · 큰길"}
BRASS, BRASS_D = (196, 156, 74), (110, 82, 34)


def frame(img):
    """큰 아치 창 실루엣: 둘레는 안쪽 돌벽(어둡게), 가운데 둥근 아치 구멍, 놋쇠 세로살 둘 · 가로살 하나 · 아치 고리."""
    img = img.convert("RGB").resize((W, H), Image.LANCZOS)
    x0, x1, sill, arch_c = 360, 1240, 860, 470
    r = (x1 - x0) // 2
    cx = (x0 + x1) // 2
    mask = Image.new("L", (W, H), 255)          # 255 = 돌벽
    md = ImageDraw.Draw(mask)
    md.rectangle([x0, arch_c, x1, sill], fill=0)
    md.ellipse([x0, arch_c - r, x1, arch_c + r], fill=0)
    wall = Image.new("RGB", (W, H), (58, 52, 46))
    wd = ImageDraw.Draw(wall)
    for k in range(0, H, 60):                   # 마름돌 줄눈
        wd.line([(0, k), (W, k)], fill=(44, 39, 34), width=3)
        off = 0 if (k // 60) % 2 == 0 else 90
        for x in range(-180 + off, W, 180):
            wd.line([(x, k), (x, k + 60)], fill=(44, 39, 34), width=3)
    shade = Image.new("L", (W, H), 0)           # 창 둘레 빛(안쪽 벽에 비친 밖의 빛)
    sd = ImageDraw.Draw(shade)
    sd.rectangle([x0 - 40, arch_c, x1 + 40, sill + 30], fill=90)
    sd.ellipse([x0 - 40, arch_c - r - 40, x1 + 40, arch_c + r + 40], fill=90)
    shade = shade.filter(ImageFilter.GaussianBlur(60))
    wall = Image.composite(Image.new("RGB", (W, H), (150, 132, 108)), wall, shade)
    out = Image.composite(wall, img, mask)
    d = ImageDraw.Draw(out)
    # 창턱 · 아치 테두리 돌(두께)
    d.rectangle([x0 - 26, sill, x1 + 26, sill + 40], fill=(120, 106, 88))
    d.arc([x0 - 14, arch_c - r - 14, x1 + 14, arch_c + r + 14], 180, 360, fill=(120, 106, 88), width=26)
    d.line([(x0 - 1, arch_c), (x0 - 1, sill)], fill=(120, 106, 88), width=26)
    d.line([(x1 + 1, arch_c), (x1 + 1, sill)], fill=(120, 106, 88), width=26)
    # 놋쇠 창살
    for x in (x0 + (x1 - x0) // 3, x0 + 2 * (x1 - x0) // 3):
        top = arch_c - int((r * r - (x - cx) ** 2) ** 0.5)
        d.line([(x, top), (x, sill)], fill=BRASS_D, width=14)
        d.line([(x, top), (x, sill)], fill=BRASS, width=8)
    ty = arch_c          # 가로살 = 아치가 시작하는 높이(아치 고리가 그 위에 앉는다)
    d.line([(x0, ty), (x1, ty)], fill=BRASS_D, width=14)
    d.line([(x0, ty), (x1, ty)], fill=BRASS, width=8)
    d.arc([x0 + 70, arch_c - r + 70, x1 - 70, arch_c + r - 70], 180, 360, fill=BRASS_D, width=12)
    d.arc([x0 + 70, arch_c - r + 70, x1 - 70, arch_c + r - 70], 180, 360, fill=BRASS, width=7)
    return out


def load(name, framed=False):
    p = RAW / f"{name}.png"
    if not p.exists():
        im = Image.new("RGB", (W, H), (200, 200, 200))
        ImageDraw.Draw(im).text((40, 40), f"없음: {name}", font=ImageFont.truetype(FONT, 48), fill=(80, 80, 80))
        return im
    im = Image.open(p).convert("RGB")
    return frame(im) if framed else im.resize((W, H), Image.LANCZOS)


def grid(cells, cols, tw, title, out, heads=None):
    """cells = [(그림, 이름표)], 이름표는 그림 밑."""
    th = tw * H // W
    rows = (len(cells) + cols - 1) // cols
    top = 46 + (28 if heads else 0)
    img = Image.new("RGB", (cols * tw, top + rows * (th + 30)), (251, 248, 241))
    d = ImageDraw.Draw(img)
    d.text((10, 10), title, font=ImageFont.truetype(FONT, 20), fill=(43, 47, 58))
    f = ImageFont.truetype(FONT, 15)
    if heads:
        for k, h in enumerate(heads):
            d.text((k * tw + 6, 46), h, font=ImageFont.truetype(FONT, 16), fill=(29, 127, 137) if "제안" in h else (43, 47, 58))
    for k, (im, lab) in enumerate(cells):
        x, y = (k % cols) * tw, top + (k // cols) * (th + 30)
        img.paste(im.resize((tw - 6, th - 6), Image.LANCZOS), (x + 3, y + 3))
        d.text((x + 6, y + th + 4), lab, font=f, fill=(43, 47, 58))
    img.save(OUT / out, quality=82)
    print("wrote", out, img.size)


def main():
    if "--test" in sys.argv:
        src = ROOT / "art/tower-redesign/raw/views/view_mezz_240.png"
        frame(Image.open(src)).save(ROOT / "art/tower-redesign/raw/frame_test.jpg", quality=85)
        print("wrote raw/frame_test.jpg")
        return
    cells = []
    for b in WIN + LAND:
        cells += [(load(f"mock_hall_{b:03d}_before"), f"지금 대홀 바닥(눈 1.7 m) · {NAME[b]}"),
                  (load(f"mock_hall_{b:03d}_after", True), f"제안: 바닥 +3 m(눈 4.7 m) · 큰 창 · 곶 깎기"),
                  (load(f"mock_mezz_{b:03d}_before"), f"지금 중이층(눈 8.7 m) · {b}°"),
                  (load(f"mock_mezz_{b:03d}_after", True), f"제안: 창가 전망 발코니 7 m · {b}°")]
    grid(cells, 4, 400, "3.5판 제안 목업 — 대홀 큰 창(175 · 215 · 255°) · 정문 옆 창(330 · 30°), 지금 ↔ 제안(L_OpenBeta 임시 편집, 창틀은 겹친 그림)",
         "mock-windows.jpg", ["지금 — 대홀 바닥", "제안 — 대홀 바닥 +3 m", "지금 — 중이층", "제안 — 창가 발코니(7 m)"])
    cells = [(load(f"mock_terr_{b:03d}_before"), f"지금 테라스 · {NAME[b]}") for b in WIN + LAND]
    cells += [(load(f"mock_terr_{b:03d}_after"), f"제안 · {b}° — 곶 깎기 · 바위섬 · 폭포 · 나무") for b in WIN + LAND]
    grid(cells, 5, 320, "3.5판 제안 목업 — 기단 테라스(눈 15.7 m), 위 = 지금, 아래 = 제안", "mock-terrace.jpg")
    cells = [(load("mock_hall_255_sunset_before"), "지금 — 대홀 바닥 255° 노을"), (load("mock_hall_255_sunset_after", True), "제안 — 바닥 +3 m · 큰 창 255° 노을"),
             (load("mock_exterior_before"), "지금 — 남서 바다 위에서 본 곶"), (load("mock_exterior_after"), "제안 — 곶 깎기 · 바다 기둥 셋 · 해안 폭포 · 서쪽 나무")]
    grid(cells, 2, 800, "3.5판 제안 목업 — 노을 · 바깥 전경, 왼쪽 = 지금, 오른쪽 = 제안", "mock-sunset-exterior.jpg")


if __name__ == "__main__":
    main()
