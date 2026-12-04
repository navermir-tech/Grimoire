"""캐릭터 시트를 Tripo 멀티뷰 입력(front · left · back)으로 자른다 — 세 장 모두 같은 캔버스 · 같은 키 · 같은 바닥선.

    python art/tools/cut_character_views.py <결과 폴더> <시트.png>                       # 한 장에 정면 · 왼쪽 옆 · 후면
    python art/tools/cut_character_views.py <결과 폴더> <앞뒤.png> --side <옆.png>        # 앞 · 뒤 턴어라운드 + 따로 그린 옆모습
    --raw : 크기를 맞추지 않고 시트 그대로, 꼭대기를 맞춘다(머리카락 — 앞에서는 목덜미 쪽이 안 보여 시점마다 키가 다르다)
"""
import os
import sys

from PIL import Image, ImageChops


def objects(path):
    img = Image.open(path).convert("RGB")
    bg = img.getpixel((4, 4))
    mask = ImageChops.difference(img, Image.new("RGB", img.size, bg)).convert("L").point(lambda v: 255 if v > 26 else 0)
    cols = [mask.crop((x, 0, x + 1, img.height)).histogram()[255] > 4 for x in range(img.width)]  # 바닥선 같은 가는 줄은 거른다
    runs, start = [], None
    for i, f in enumerate(cols + [False]):
        if f and start is None:
            start = i
        elif not f and start is not None:
            if i - start > img.width * 0.06:
                runs.append((start, i))
            start = None
    out = []
    for x0, x1 in runs:
        part = mask.crop((x0, 0, x1, img.height))
        rows = [y for y in range(img.height) if part.crop((0, y, x1 - x0, y + 1)).histogram()[255] > 3]
        out.append(img.crop((x0, rows[0], x1, rows[-1] + 1)))
    return out, bg


def main(argv):
    out_dir, sheet = argv[0], argv[1]
    found, bg = objects(sheet)
    if "--side" in argv:
        side, _ = objects(argv[argv.index("--side") + 1])
        views = {"front": found[0], "left": side[0], "back": found[1]}
    else:
        views = dict(zip(("front", "left", "back"), found))
    height = max(v.height for v in views.values())
    raw = "--raw" in argv
    if not raw:
        views = {k: v.resize((round(v.width * height / v.height), height), Image.LANCZOS) for k, v in views.items()}
    side_px = int(max(height, max(v.width for v in views.values())) * 1.1)
    os.makedirs(out_dir, exist_ok=True)
    for k, v in views.items():
        c = Image.new("RGB", (side_px, side_px), bg)
        c.paste(v, ((side_px - v.width) // 2, int(side_px * 0.955) - (height if raw else v.height)))
        c.save(os.path.join(out_dir, f"{k}.png"))
        print(k, v.size, "→", side_px)


if __name__ == "__main__":
    main(sys.argv[1:])
