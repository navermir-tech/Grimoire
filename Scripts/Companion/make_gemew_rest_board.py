# 젬냥 결정 빛(Q355) · 곁잠(Q354) 촬영 후처리 — docs/systems/companion 「확인」.
#   python Scripts/Companion/make_gemew_rest_board.py --map day   # shoot_gemew_rest.ps1 이 부른다: 로그의 스크린샷 시각 → 일정표 이름
#   python Scripts/Companion/make_gemew_rest_board.py --board     # → docs/public/qa/gemew-crystal-board.jpg · gemew-sleep-board.jpg
import argparse
import glob
import json
import os
import re
import shutil
from datetime import datetime

from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
SHOTS = os.path.join(ROOT, "Saved", "GemewRestShots")
OUT = os.path.join(ROOT, "docs", "public", "qa")
MOODS = [("Calm", "평온"), ("Joy", "기쁨"), ("Curious", "호기심"), ("Surprise", "놀람"), ("Sleepy", "졸림"), ("Wary", "경계"), ("Sulky", "서운함"), ("Affection", "애정")]
SLEEP = [("bed_sleepcam_1", "침대 · 잠 카메라"), ("bed_side", "침대 · 옆"), ("bed_q34", "침대 · 비스듬히"), ("roll_sleepcam", "침낭 · 잠 카메라"), ("roll_side", "침낭 · 옆")]
STAMP = re.compile(r"^\[(\d{4}\.\d{2}\.\d{2}-\d{2}\.\d{2}\.\d{2}):(\d{3})\]")
BG = (24, 22, 30)


def stamp(line):
    m = STAMP.match(line)
    if not m:
        return None
    return datetime.strptime(m.group(1), "%Y.%m.%d-%H.%M.%S").timestamp() + int(m.group(2)) / 1000.0


def map_shots(tag):
    out_dir = os.path.join(SHOTS, tag)
    log = os.path.join(ROOT, "Saved", "QA", f"shoot-gemew-rest-{tag}.log")
    with open(os.path.join(out_dir, "schedule.json"), encoding="utf-8-sig") as f:
        schedule = json.load(f)
    t0 = None
    shots = []
    with open(log, encoding="utf-8", errors="replace") as f:
        for line in f:
            if t0 is None and "[Grim.Base.AfterJoin]" in line:
                t0 = stamp(line) - 2.0
            m = re.search(r'Tracing Screenshot "(ScreenShot\d+)"', line)
            if m and t0 is not None:
                shots.append((stamp(line) - t0, m.group(1)))
    files = {os.path.splitext(os.path.basename(p))[0]: p for p in glob.glob(os.path.join(ROOT, "Saved", "Screenshots", "**", "ScreenShot*.png"), recursive=True)}
    for p in glob.glob(os.path.join(out_dir, "*.png")):
        os.remove(p)
    used = set()
    named = 0
    for entry in schedule:
        best = None
        for i, (t, name) in enumerate(shots):
            if i in used:
                continue
            d = abs(t - entry["t"])
            if d < 0.6 and (best is None or d < best[0]):
                best = (d, i, name)
        if best and best[2] in files:
            used.add(best[1])
            shutil.copy(files[best[2]], os.path.join(out_dir, entry["name"] + ".png"))
            named += 1
    print(f"[{tag}] 일정 {len(schedule)} · 스크린샷 {len(shots)} · 이름 붙임 {named}")


def font(size):
    for path in ("C:/Windows/Fonts/malgunbd.ttf", "C:/Windows/Fonts/malgun.ttf"):
        if os.path.exists(path):
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def shot(tag, name):
    p = os.path.join(SHOTS, tag, name + ".png")
    return Image.open(p).convert("RGB") if os.path.exists(p) else None


def crop_center(im, w_frac, h_frac, dy=0.0):
    w, h = im.size
    cw, ch = int(w * w_frac), int(h * h_frac)
    x = (w - cw) // 2
    y = max(0, min(h - ch, (h - ch) // 2 + int(dy * h)))
    return im.crop((x, y, x + cw, y + ch))


def grid(title, rows, cols, cell, out_name, cropper=None):
    cw, ch = cell
    label_h = 26
    width = 20 + len(cols) * (cw + 6)
    height = 50 + len(rows) * (ch + label_h + 6)
    canvas = Image.new("RGB", (width, height), BG)
    draw = ImageDraw.Draw(canvas)
    draw.text((10, 10), title, font=font(18), fill=(240, 232, 245))
    for r, tag in enumerate(rows):
        for c, (name, label) in enumerate(cols):
            x = 10 + c * (cw + 6)
            y = 44 + r * (ch + label_h + 6)
            im = shot(tag, name)
            if im is not None:
                if cropper:
                    im = cropper(im)
                canvas.paste(im.resize((cw, ch)), (x, y + label_h))
            draw.text((x + 4, y + 3), f"{label} · {'낮' if tag == 'day' else '밤'}", font=font(15), fill=(255, 226, 240))
    canvas.save(os.path.join(OUT, out_name), quality=86)
    print("→", os.path.join(OUT, out_name))


def board():
    os.makedirs(OUT, exist_ok=True)
    grid("젬냥 결정 빛 — 기분 여덟 색(Q355), 게임 화면 낮(위) · 밤(아래), L_OpenBeta 같은 자리",
         ["day", "night"], [(f"crystal_{m}", k) for m, k in MOODS], (240, 240), "gemew-crystal-board.jpg",
         cropper=lambda im: crop_center(im, 0.5, 0.9, 0.0))
    grid("젬냥 결정 빛 — 비스듬히(평온 · 기쁨 · 경계 · 애정)",
         ["day", "night"], [(f"crystalq_{m}", k) for m, k in (MOODS[0], MOODS[1], MOODS[5], MOODS[7])], (400, 225), "gemew-crystal-q34.jpg")
    grid("곁잠 — 누운 자세(임시: 뼈 몇 개만 돌림) · 잠 카메라 · 젬냥 가슴 위(Q354)",
         ["day", "night"], SLEEP, (400, 225), "gemew-sleep-board.jpg")
    # 고치기 전 보드(Saved/GemewRestShots/crystal-board-before.jpg)가 있으면 전(위) · 후(아래)
    before = os.path.join(SHOTS, "crystal-board-before.jpg")
    if os.path.exists(before):
        a = Image.open(before).convert("RGB")
        b = Image.open(os.path.join(OUT, "gemew-crystal-board.jpg")).convert("RGB")
        both = Image.new("RGB", (max(a.width, b.width), a.height + b.height + 40), BG)
        d = ImageDraw.Draw(both)
        both.paste(a, (0, 0))
        d.text((10, a.height + 8), "▲ 전: 목 둘레 × 채도 마스크(목털까지 빛남)   ▼ 후: 결정 마스크 텍스처(구슬 · 고리만) · 세기 낮춤", font=font(18), fill=(255, 226, 240))
        both.paste(b, (0, a.height + 40))
        both.save(os.path.join(OUT, "gemew-crystal-before-after.jpg"), quality=84)
        print("→", os.path.join(OUT, "gemew-crystal-before-after.jpg"))
    for tag in ("day", "night"):
        for name, _ in SLEEP:
            im = shot(tag, name)
            if im is not None:
                im.thumbnail((960, 540))
                im.save(os.path.join(OUT, f"gemew-{name.replace('_', '-')}-{tag}.jpg"), quality=84)


def append_night(prev_path, label):
    """지난 보드 아래에 지금 밤 줄을 한 줄 더(같은 자리 · 같은 자르기) — gemew-crystal-night-compare.jpg"""
    prev = Image.open(prev_path).convert("RGB")
    cw, ch, label_h = 240, 240, 26
    row = Image.new("RGB", (prev.width, 44 + label_h + ch + 10), BG)
    d = ImageDraw.Draw(row)
    d.text((10, 10), label, font=font(18), fill=(255, 226, 240))
    for c, (m, k) in enumerate(MOODS):
        x = 10 + c * (cw + 6)
        im = shot("night", f"crystal_{m}")
        if im is not None:
            row.paste(crop_center(im, 0.5, 0.9, 0.0).resize((cw, ch)), (x, 44 + label_h))
        d.text((x + 4, 44 + 3), f"{k} · 밤(새)", font=font(15), fill=(255, 226, 240))
    out = Image.new("RGB", (prev.width, prev.height + row.height), BG)
    out.paste(prev, (0, 0))
    out.paste(row, (0, prev.height))
    path = os.path.join(OUT, "gemew-crystal-night-compare.jpg")
    out.save(path, quality=86)
    print("→", path)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--map", choices=["day", "night"])
    ap.add_argument("--board", action="store_true")
    ap.add_argument("--append-night", help="지난 보드 그림 — 그 아래에 지금 밤 줄을 붙인다")
    a = ap.parse_args()
    if a.append_night:
        append_night(a.append_night, "▼ 고친 밤 줄 — 발광만 감정별 채도 · 세기(색상은 얼굴 시트 그대로): 평온 옅은 분홍 · 놀람 밝은 흰 푸름 · 서운함 어둡고 푸르게 · 애정 진한 분홍")
    if a.map:
        map_shots(a.map)
    if a.board:
        board()
