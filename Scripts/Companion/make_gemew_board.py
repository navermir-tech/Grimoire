# 젬냥 동행 촬영 후처리 — docs/systems/companion 「확인」.
#   python Scripts/Companion/make_gemew_board.py --map day      # shoot_gemew_companion.ps1 이 부른다: 로그의 스크린샷 시각 → 일정표 이름
#   python Scripts/Companion/make_gemew_board.py --board        # 낮 · 밤 장면 → docs/public/qa/gemew-*.jpg · GIF · 콘셉트 나란히 보드
import argparse
import glob
import json
import os
import re
import shutil
from datetime import datetime

from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
SHOTS = os.path.join(ROOT, "Saved", "GemewCompanionShots")
OUT = os.path.join(ROOT, "docs", "public", "qa")
CONCEPTS = [os.path.join(ROOT, "docs", "public", "art", "mascot", n) for n in ("mc_face.jpg", "mc_sheet3d_soft.jpg")]  # 확정 콘셉트 — 얼굴 · 표정 시트(여덟 감정) · 4면 시트
# 장면 → (보드에 쓸 프레임 번호, 이름)
SCENES = [
    ("follow", 7, "따라오기"),
    ("fly", 6, "날기(2.2 m 턱)"),
    ("glide", 8, "활공(7 m)"),
    ("gift", 16, "선물"),
    ("callout", 4, "알리기"),
    ("campfire", 5, "모닥불"),
    ("sleep", 3, "곁잠"),
    ("water", 7, "물 위"),
]
GIFS = {"day": ["follow", "fly", "glide", "gift", "water"], "night": ["fly", "gift"]}
STAMP = re.compile(r"^\[(\d{4}\.\d{2}\.\d{2}-\d{2}\.\d{2}\.\d{2}):(\d{3})\]")


def stamp(line):
    m = STAMP.match(line)
    if not m:
        return None
    t = datetime.strptime(m.group(1), "%Y.%m.%d-%H.%M.%S")
    return t.timestamp() + int(m.group(2)) / 1000.0


def map_shots(tag):
    out_dir = os.path.join(SHOTS, tag)
    log = os.path.join(ROOT, "Saved", "QA", f"shoot-gemew-companion-{tag}.log")
    with open(os.path.join(out_dir, "schedule.json"), encoding="utf-8-sig") as f:
        schedule = json.load(f)
    t0 = None
    shots = []
    with open(log, encoding="utf-8", errors="replace") as f:
        for line in f:
            if t0 is None and "[Grim.Base.AfterJoin]" in line:
                t0 = stamp(line) - 2.0  # 첫 명령 = 2 초(시각 맞춤)
            m = re.search(r'Tracing Screenshot "(ScreenShot\d+)"', line)
            if m and t0 is not None:
                shots.append((stamp(line) - t0, m.group(1)))
    files = {os.path.splitext(os.path.basename(p))[0]: p for p in glob.glob(os.path.join(ROOT, "Saved", "Screenshots", "**", "ScreenShot*.png"), recursive=True)}
    for p in glob.glob(os.path.join(out_dir, "*.png")):
        os.remove(p)
    used = set()
    named = 0
    # 일정표 차례대로, 아직 안 쓴 스크린샷 중 시각이 가장 가까운 것(0.45 초 안)
    for entry in schedule:
        best = None
        for i, (t, name) in enumerate(shots):
            if i in used:
                continue
            d = abs(t - entry["t"])
            if d < 0.45 and (best is None or d < best[0]):
                best = (d, i, name)
        if best and best[2] in files:
            used.add(best[1])
            shutil.copy(files[best[2]], os.path.join(out_dir, entry["name"] + ".png"))
            named += 1
    print(f"[{tag}] 일정 {len(schedule)} · 스크린샷 {len(shots)} · 이름 붙임 {named}")


def frames(tag, scene):
    return sorted(glob.glob(os.path.join(SHOTS, tag, f"{scene}_*.png")))


def pick(tag, scene, index):
    fs = frames(tag, scene)
    if not fs:
        return None
    want = os.path.join(SHOTS, tag, f"{scene}_{index:02d}.png")
    return want if want in fs else fs[min(len(fs) - 1, len(fs) // 2)]


def font(size):
    for path in ("C:/Windows/Fonts/malgunbd.ttf", "C:/Windows/Fonts/malgun.ttf"):
        if os.path.exists(path):
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def board():
    os.makedirs(OUT, exist_ok=True)
    # 장면 JPG(낮 · 밤)
    for tag in ("day", "night"):
        for scene, index, _ in SCENES:
            p = pick(tag, scene, index)
            if p:
                im = Image.open(p).convert("RGB")
                im.thumbnail((960, 540))
                im.save(os.path.join(OUT, f"gemew-{scene}-{tag}.jpg"), quality=84)
    # GIF
    for tag, scenes in GIFS.items():
        for scene in scenes:
            fs = frames(tag, scene)
            if len(fs) < 3:
                continue
            if scene == "gift":
                fs = fs[::2]  # 11 초를 0.8 초 간격으로
            ims = []
            for p in fs:
                im = Image.open(p).convert("RGB")
                im.thumbnail((400, 225))
                ims.append(im.convert("P", palette=Image.ADAPTIVE, colors=64))
            step = 500 if scene == "gift" else 200
            ims[0].save(os.path.join(OUT, f"gemew-{scene}-{tag}.gif"), save_all=True, append_images=ims[1:], duration=step, loop=0, optimize=True)
    # 보드: 왼쪽 콘셉트, 오른쪽 낮 · 밤 두 줄 × 장면
    cw, ch = 320, 180
    label_h = 26
    parts = [Image.open(p).convert("RGB") for p in CONCEPTS if os.path.exists(p)]
    for im in parts:
        im.thumbnail((420, 2 * (ch + label_h)))
    concept = Image.new("RGB", (max(im.width for im in parts), sum(im.height for im in parts) + 4 * (len(parts) - 1)), (24, 22, 30))
    y = 0
    for im in parts:
        concept.paste(im, (0, y))
        y += im.height + 4
    width = concept.width + 20 + len(SCENES) * (cw + 6)
    height = max(concept.height, 2 * (ch + label_h)) + 50
    canvas = Image.new("RGB", (width, height), (24, 22, 30))
    draw = ImageDraw.Draw(canvas)
    draw.text((10, 8), "젬냥 계약 전 동행 — 콘셉트(왼쪽) · 게임 안 낮(위) · 밤(아래), L_OpenBeta 같은 자리", font=font(18), fill=(240, 232, 245))
    canvas.paste(concept, (10, 40))
    for col, (scene, index, title) in enumerate(SCENES):
        x = concept.width + 20 + col * (cw + 6)
        for row, tag in enumerate(("day", "night")):
            y = 40 + row * (ch + label_h)
            p = pick(tag, scene, index)
            if p:
                im = Image.open(p).convert("RGB").resize((cw, ch))
                canvas.paste(im, (x, y + label_h))
            draw.text((x + 4, y + 3), f"{title} · {'낮' if tag == 'day' else '밤'}", font=font(15), fill=(255, 226, 240))
    canvas.save(os.path.join(OUT, "gemew-companion-board.jpg"), quality=84)
    print("보드 · 장면 · GIF →", OUT)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--map", choices=["day", "night"])
    ap.add_argument("--board", action="store_true")
    a = ap.parse_args()
    if a.map:
        map_shots(a.map)
    if a.board:
        board()
