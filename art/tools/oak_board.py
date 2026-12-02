# 참나무 검수 보드 묶기(blender_oak_board.py 그림 → 한 장). 2026-12-01
#   python art/tools/oak_board.py <그림 폴더> <결과.jpg> [변형 …]                     — 변형마다 한 줄(앞 · 옆 · 뒤 · 위 · 가지 앞 · 가지 옆 · 갈래 · 갈래 가지)
#   python art/tools/oak_board.py --pair <전 폴더> <후 폴더> <결과.jpg> [보기] [변형 …] — 변형마다 전 · 후를 나란히
import json
import os
import sys

from PIL import Image, ImageDraw, ImageFont

VIEWS = ["front", "side", "back", "top", "bark_front", "bark_side", "fork", "fork_bark"]
LABEL = {"front": "앞", "side": "옆", "back": "뒤", "top": "위", "bark_front": "가지만 앞(흠 공)", "bark_side": "가지만 옆(흠 공)", "fork": "첫 갈래", "fork_bark": "첫 갈래 가지만"}
FONT = "C:/Windows/Fonts/malgun.ttf"
T = 240


def font(n):
    try:
        return ImageFont.truetype(FONT, n)
    except OSError:
        return ImageFont.load_default()


def names_in(folder):
    return sorted({f.rsplit("_summary", 1)[0] for f in os.listdir(folder) if f.endswith("_summary.json")})


def summary_line(folder, nm):
    p = os.path.join(folder, f"{nm}_summary.json")
    if not os.path.exists(p):
        return ""
    s = json.load(open(p))
    return f"면 {s['faces']} · (a) 꺾임 {s['a']} · (b) 뜬 잎 {s['b']}/{s['leaves']} ({s['b_pct']} %) · (c) 끊김 {s['c']} · (d) 굵어짐 {s['d']} · 다빈치 {s['davinci']}"


def tile(folder, nm, view):
    p = os.path.join(folder, f"{nm}_{view}.png")
    return Image.open(p).convert("RGB").resize((T, T)) if os.path.exists(p) else Image.new("RGB", (T, T), (40, 40, 40))


def board(folder, dst, names):
    names = names or names_in(folder)
    head, row_h = 40, T + 30
    img = Image.new("RGB", (T * len(VIEWS), head + row_h * len(names)), (24, 24, 28))
    dr = ImageDraw.Draw(img)
    for k, v in enumerate(VIEWS):
        dr.text((k * T + 6, 10), LABEL[v], fill=(230, 230, 230), font=font(18))
    for r, nm in enumerate(names):
        y = head + r * row_h
        dr.text((6, y + 4), f"{nm}  {summary_line(folder, nm)}", fill=(255, 210, 120), font=font(16))
        for k, v in enumerate(VIEWS):
            img.paste(tile(folder, nm, v), (k * T, y + 28))
    img.save(dst, quality=88)
    print("[board]", dst)


def pair(before, after, dst, views, names):
    names = names or names_in(after)
    head, row_h = 40, T + 30
    W = T * len(views) * 2 + 20
    img = Image.new("RGB", (W, head + row_h * len(names)), (24, 24, 28))
    dr = ImageDraw.Draw(img)
    dr.text((6, 10), "고치기 전", fill=(230, 160, 160), font=font(20))
    dr.text((T * len(views) + 26, 10), "고친 뒤", fill=(160, 230, 160), font=font(20))
    for r, nm in enumerate(names):
        y = head + r * row_h
        dr.text((6, y + 4), f"{nm}  {summary_line(before, nm)}", fill=(255, 190, 190), font=font(13))
        dr.text((T * len(views) + 26, y + 4), summary_line(after, nm), fill=(190, 255, 190), font=font(13))
        for k, v in enumerate(views):
            img.paste(tile(before, nm, v), (k * T, y + 28))
            img.paste(tile(after, nm, v), (T * len(views) + 20 + k * T, y + 28))
    img.save(dst, quality=88)
    print("[pair]", dst)


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[0] == "--pair":
        views = a[4].split(",") if len(a) > 4 else ["front", "bark_front", "fork"]
        pair(a[1], a[2], a[3], views, a[5:])
    else:
        board(a[0], a[1], a[2:])
