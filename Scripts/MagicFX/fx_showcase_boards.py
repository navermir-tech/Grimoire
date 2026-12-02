# fx_showcase.py 가 찍은 장(Saved/FXShowcase/<light>/<장면>/f_###.png)으로 스틸 줄 · GIF · 보드를 만든다 (PIL).
#   python Scripts/MagicFX/fx_showcase.py make            # 전부
#   python Scripts/MagicFX/fx_showcase.py make --only contact   # 장면마다 모든 장을 번호와 함께 한 장에(고를 때 보는 밑그림 — Saved 에만)
# 어느 장을 「시전 · 날아감 · 맞음 · 남는 것」 으로 쓸지는 사람이 밑그림을 보고 fx_showcase_picks.json 에 적는다(장면별 · 방별).
# 결과: docs/public/fx-showcase/ — 휴대 기기에서도 글자가 읽히게 칸 글자 28px 이상, GIF 는 하나에 3 MB 아래.
import json
import os

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
PICKS = os.path.join(HERE, "fx_showcase_picks.json")
FONT = "C:/Windows/Fonts/malgunbd.ttf"
FONT_REG = "C:/Windows/Fonts/malgun.ttf"
GIF_LIMIT = 3 * 1024 * 1024
LIGHTS = [("bright", "밝은 방"), ("dark", "어두운 방")]
STAGES = ["시전", "날아감", "맞음", "남는 것"]

# 장면 이름표: (한국어 이름, 식별자, 속성, 서클, 종류)
LABELS = {
    "basic": ("기본 공격", "BasicAttack", "무속성", 1, "볼트"),
    "ember": ("플라미스", "Ember", "불", 1, "볼트"),
    "pactum": ("파크툼", "Pactum", "무속성", 1, "볼트 · 계약"),
    "pactum_aqua": ("파크툼 아쿠아", "Pactum_Aqua", "물", 2, "볼트 · 계약"),
    "pactum_ventus": ("파크툼 벤투스", "Pactum_Ventus", "바람", 1, "볼트 · 계약"),
    "pactum_terra": ("파크툼 테라", "Pactum_Terra", "땅", 2, "볼트 · 계약"),
    "pactum_umbra": ("파크툼 움브라", "Pactum_Umbra", "어둠(그림자)", 3, "볼트 · 계약"),
    "light": ("빛 볼트(마법 없음)", "VS_Light", "빛", None, "볼트 묶음만"),
    "launch": ("발사 빛줄기", "NS_Bolt_Launch", "불(플라미스)", None, "원격 지연에만"),
    "waterjet": ("아쿠엘", "WaterJet", "물", 1, "줄기(누름)"),
    "breeze": ("벤투스", "Breeze", "바람", 1, "원뿔"),
    "breeze_top": ("벤투스 — 위에서", "Breeze", "바람", 1, "원뿔"),
    "cast_ember": ("실제 시전 — 플라미스", "Ember", "불", 1, "완드 · 책 · 데칼"),
    "cast_book": ("시전 순간 — 완드 · 책장 · 문양", "Ember", "불", 1, "가까이"),
    "decal_ember": ("적중 데칼 — 플라미스", "Ember", "불", 1, "그을음"),
    "cast_terra": ("적중 데칼 — 파크툼 테라", "Pactum_Terra", "땅", 2, "흙 자국"),
    "cast_aqua": ("적중 데칼 — 파크툼 아쿠아", "Pactum_Aqua", "물", 2, "물 자국"),
    "cast_heavy": ("기본 공격 4연타 강타", "BasicAttack", "무속성", 1, "볼트 ×1.6"),
    "fizzle": ("마법 실패", "GameplayCue.Magic.Fizzle", "—", None, "임시 연출"),
    "state": ("속성 상태 — 양초 · 모닥불", "State.Burning · Wet", "—", None, "상태 표시"),
}


def font(size, bold=True):
    return ImageFont.truetype(FONT if bold else FONT_REG, size)


# 옆 카메라 화면(1280 × 720)에서 완드 ~ 표적 둘레만 잘라 쓴다(16:9). 위 · 상태 카메라는 통째로.
SIDE_CROP = (230, 130, 1050, 591)
FULL = ("breeze_top", "state", "cast_book", "decal_ember", "cast_terra", "cast_aqua")


def open_frame(path, scene, size):
    img = Image.open(path).convert("RGB")
    if scene not in FULL:
        img = img.crop(SIDE_CROP)
    return img.resize(size, Image.LANCZOS)


def frames(saved, light, scene):
    d = os.path.join(saved, light, scene)
    if not os.path.isdir(d):
        return []
    return [os.path.join(d, f) for f in sorted(os.listdir(d)) if f.lower().endswith(".png")]


def caption(scene):
    name, ident, element, circle, kind = LABELS[scene]
    c = f"{circle}서클" if circle else "서클 없음"
    return f"{name}", f"{ident} · {element} · {c} · {kind}"


def title_bar(width, text, sub=None, size=34):
    h = size + 22 + (size - 6 if sub else 0)
    bar = Image.new("RGB", (width, h), (20, 20, 26))
    dr = ImageDraw.Draw(bar)
    dr.text((14, 8), text, font=font(size), fill=(240, 240, 240))
    if sub:
        dr.text((14, 12 + size), sub, font=font(size - 12, False), fill=(185, 185, 195))
    return bar


def label_tile(img, text, size=28):
    """칸 위 왼쪽에 반투명 띠 + 글자"""
    img = img.convert("RGB")
    dr = ImageDraw.Draw(img, "RGBA")
    f = font(size)
    w = dr.textlength(text, font=f)
    dr.rectangle([0, 0, w + 20, size + 14], fill=(0, 0, 0, 170))
    dr.text((10, 4), text, font=f, fill=(255, 255, 255))
    return img


def stack(images, gap=6, bg=(20, 20, 26)):
    w = max(i.width for i in images)
    h = sum(i.height for i in images) + gap * (len(images) - 1)
    out = Image.new("RGB", (w, h), bg)
    y = 0
    for i in images:
        out.paste(i, (0, y))
        y += i.height + gap
    return out


def grid(tiles, cols, gap=6, bg=(20, 20, 26)):
    tw, th = tiles[0].width, tiles[0].height
    rows = (len(tiles) + cols - 1) // cols
    out = Image.new("RGB", (cols * tw + (cols - 1) * gap, rows * th + (rows - 1) * gap), bg)
    for i, t in enumerate(tiles):
        out.paste(t, ((i % cols) * (tw + gap), (i // cols) * (th + gap)))
    return out


def contact(saved, out_dir, scenes):
    os.makedirs(out_dir, exist_ok=True)
    for light, _ in LIGHTS:
        for s in scenes:
            fs = frames(saved, light, s)
            if not fs:
                continue
            tiles = [label_tile(open_frame(f, s, (320, 180)), str(i), 22) for i, f in enumerate(fs)]
            grid(tiles, 8, 3).save(os.path.join(out_dir, f"{light}-{s}.jpg"), quality=82)


def pick(picks, scene, light, n):
    p = picks.get(scene, {})
    idx = p.get(light) or p.get("both")
    if not idx:
        # 고르지 않았으면 고르게 넷
        idx = [0, n // 4, n // 2, n - 1] if n >= 4 else list(range(n))
    return [i for i in idx if i < n]


def still_board(saved, out, scene, picks, tile_w=640):
    """장면 하나: 밝은 방 줄 + 어두운 방 줄, 각 줄에 넷(시전 · 날아감 · 맞음 · 남는 것) — 2 × 2 로 놓아 휴대 기기에서도 크게"""
    th = tile_w * 9 // 16
    blocks = []
    for light, light_name in LIGHTS:
        fs = frames(saved, light, scene)
        if not fs:
            continue
        idx = pick(picks, scene, light, len(fs))
        stages = picks.get(scene, {}).get("stages", STAGES)
        tiles = [label_tile(open_frame(fs[i], scene, (tile_w, th)), f"{light_name} · {stages[k] if k < len(stages) else ''}")
                 for k, i in enumerate(idx)]
        blocks.append(grid(tiles, 2))
    if not blocks:
        return None
    name, sub = caption(scene)
    img = stack([title_bar(blocks[0].width, name, sub)] + blocks)
    path = os.path.join(out, f"{scene}.jpg")
    img.save(path, quality=84)
    return path


def save_gif(tiles_per_frame, path, duration=110):
    """tiles_per_frame: 장마다 PIL 그림. 3 MB 를 넘으면 장을 솎는다."""
    step = 1
    while True:
        seq = tiles_per_frame[::step]
        seq = [f.convert("P", palette=Image.ADAPTIVE, colors=128) for f in seq]
        seq[0].save(path, save_all=True, append_images=seq[1:], duration=duration * step, loop=0, optimize=True)
        if os.path.getsize(path) <= GIF_LIMIT or step >= 4:
            return os.path.getsize(path)
        step += 1


def scene_gif(saved, out, scene, w=400):
    """밝은 방 | 어두운 방 을 나란히 움직이는 GIF"""
    h = w * 9 // 16
    seqs = [frames(saved, light, scene) for light, _ in LIGHTS]
    seqs = [s for s in seqs if s]
    if not seqs:
        return None
    n = min(len(s) for s in seqs)
    name, _ = caption(scene)
    bar = title_bar(w * len(seqs) + 6 * (len(seqs) - 1), f"{name} — 왼쪽 밝은 방 · 오른쪽 어두운 방" if len(seqs) == 2 else name, size=24)
    out_frames = []
    for i in range(n):
        row = grid([open_frame(sq[i], scene, (w, h)) for sq in seqs], len(seqs))
        out_frames.append(stack([bar, row], gap=0))
    path = os.path.join(out, f"{scene}.gif")
    save_gif(out_frames, path)
    return path


def tile_with_caption(img, scene, w, size=26):
    name, sub = caption(scene)
    h = w * 9 // 16
    t = img.resize((w, h)).convert("RGB")  # img 는 best_frame 이 이미 잘라 둔 것
    bar = Image.new("RGB", (w, size * 2 + 18), (20, 20, 26))
    dr = ImageDraw.Draw(bar)
    dr.text((10, 4), name, font=font(size), fill=(240, 240, 240))
    _, ident, element, circle, _ = LABELS[scene]
    dr.text((10, 8 + size), f"{element} · {circle}서클" if circle else element, font=font(size - 6, False), fill=(185, 185, 195))
    return stack([bar, t], gap=0)


def best_frame(saved, light, scene, picks):
    fs = frames(saved, light, scene)
    if not fs:
        return None
    p = picks.get(scene, {})
    i = p.get("hero", {}).get(light) if isinstance(p.get("hero"), dict) else p.get("hero")
    if i is None:
        idx = pick(picks, scene, light, len(fs))
        i = idx[1] if len(idx) > 1 else idx[0]
    return open_frame(fs[min(i, len(fs) - 1)], scene, (820, 461))


def category_board(saved, out, name, title, scenes, picks, cols=3, w=560):
    blocks = []
    for light, light_name in LIGHTS:
        tiles = []
        for s in scenes:
            img = best_frame(saved, light, s, picks)
            if img is not None:
                tiles.append(tile_with_caption(img, s, w))
        if tiles:
            blocks.append(stack([title_bar(cols * w + (cols - 1) * 6, f"{title} — {light_name}", size=30), grid(tiles, cols)]))
    if not blocks:
        return None
    path = os.path.join(out, f"board-{name}.jpg")
    stack(blocks, gap=14).save(path, quality=84)
    return path


def q298(saved, out, picks, w=640):
    """바람 · 빛(+ 물) 볼트를 같은 카메라 · 같은 순간으로 — 방마다 한 줄씩"""
    scenes = ["pactum_ventus", "light", "pactum_aqua"]
    p = picks.get("q298", {})
    blocks = []
    for light, light_name in LIGHTS:
        idx = p.get(light, [6, 10])
        rows = []
        for s in scenes:
            fs = frames(saved, light, s)
            if not fs:
                continue
            rows.append(grid([label_tile(open_frame(fs[min(i, len(fs) - 1)], s, (w, w * 9 // 16)),
                                         f"{LABELS[s][0]} · {light_name} · 발사 뒤 {i * 0.005:.3f}초") for i in idx], len(idx)))
        if rows:
            blocks.append(stack(rows))
    if not blocks:
        return None
    img = stack([title_bar(blocks[0].width, "Q298 — 바람 볼트 · 빛 볼트 · 물 볼트", "같은 카메라 · 같은 거리 · 같은 순간(slomo 0.02 — 한 장 = 게임 0.005초). 위 세 줄 밝은 방, 아래 세 줄 어두운 방")] + blocks)
    img.save(os.path.join(out, "q298-wind-light.jpg"), quality=86)
    # GIF: 2 × 2(위 바람 · 아래 빛, 왼쪽 밝음 · 오른쪽 어둠), 칸 400px
    gw = 400
    seq = {(light, s): frames(saved, light, s) for light, _ in LIGHTS for s in scenes[:2]}
    if all(seq.values()):
        n = min(len(v) for v in seq.values())
        bar = title_bar(2 * gw + 6, "Q298 — 위 바람 · 아래 빛 / 왼쪽 밝은 방 · 오른쪽 어두운 방", size=22)
        fr = []
        for i in range(n):
            tiles = [open_frame(seq[(light, s)][i], s, (gw, gw * 9 // 16)) for s in scenes[:2] for light, _ in LIGHTS]
            fr.append(stack([bar, grid(tiles, 2)], gap=0))
        save_gif(fr, os.path.join(out, "q298-wind-light.gif"))
    return True


# 요약 보드 칸: (제목, 아래 줄, 상태, 그림 출처) — 그림 출처 = (장면, 단계 번호 0~3) 이면 그 장면의 고른 장, None 이면 글자만.
# 상태: 완성 · 임시 · 같은 이펙트 · 없음 · 자리만. 「지금까지 구현된 것」과 「없는 것」을 한 장에서 보이게(메인 2026-12-02).
STATUS_COLOR = {"완성": (60, 150, 90), "임시": (200, 140, 40), "같은 이펙트": (90, 110, 170), "없음": (150, 60, 60), "자리만": (110, 110, 120)}
SUMMARY = [
    ("기본 공격", "무속성 · 1서클 · 볼트", "완성", ("basic", 1)),
    ("기본 공격 4연타 강타", "볼트 ×1.6", "완성", ("cast_heavy", 1)),
    ("플라미스", "불 · 1서클 · 볼트", "완성", ("ember", 1)),
    ("이그니스", "불 · 2서클 — 플라미스와 같은 이펙트", "같은 이펙트", ("ember", 1)),
    ("파크툼 이그니스", "불 · 2서클 — 플라미스와 같은 이펙트", "같은 이펙트", ("ember", 1)),
    ("파크툼", "무속성 · 1서클 · 계약 볼트", "완성", ("pactum", 1)),
    ("레스티투오", "무속성 · 2서클 — 파크툼과 같은 이펙트", "같은 이펙트", ("pactum", 1)),
    ("파크툼 아쿠아", "물 · 2서클 · 물방울 꼬리", "완성", ("pactum_aqua", 1)),
    ("파크툼 벤투스", "바람 · 1서클 · 흐린 줄무늬", "완성", ("pactum_ventus", 1)),
    ("파크툼 테라", "땅 · 2서클 · 돌가루", "완성", ("pactum_terra", 1)),
    ("파크툼 움브라", "어둠 · 3서클 · 연기 가닥", "완성", ("pactum_umbra", 1)),
    ("빛 볼트", "빛 — 마법 없음, 연출 묶음만", "완성", ("light", 1)),
    ("아쿠엘", "물 · 1서클 · 줄기(누름)", "완성", ("waterjet", 1)),
    ("벤투스", "바람 · 1서클 · 원뿔(옆에서)", "완성", ("breeze", 1)),
    ("벤투스 — 위에서", "원뿔 부채꼴", "완성", ("breeze_top", 1)),
    ("완드 섬광", "모든 마법 · 시전 순간", "완성", ("cast_ember", 0)),
    ("책장 넘김 + 문양", "그리모어 · 시전 순간", "완성", ("cast_book", 1)),
    ("적중 데칼", "불 그을음 · 물 · 땅 자국", "완성", ("decal_ember", 3)),
    ("발사 빛줄기", "원격 지연 당김에만(Q110)", "완성", ("launch", 1)),
    ("마법 실패", "엔진 기본 회색 파티클", "임시", ("fizzle", 1)),
    ("양초 · 모닥불 불꽃", "불붙음 1~3 — 원뿔 메시 + 빛", "임시", ("state", 2)),
    ("양초 · 모닥불 젖음", "몸 색만 어두워짐", "임시", ("state", 3)),
    ("생물 · 플레이어 불붙음", "겉모습 없음(피해 · 도망만)", "없음", None),
    ("생물 · 플레이어 젖음", "겉모습 없음", "없음", None),
    ("감전", "번개 속성 상태가 없음", "없음", None),
    ("파크툼 글라키에스", "얼음 · 3서클", "자리만", None),
    ("파크툼 플로라", "풀 · 2서클", "자리만", None),
    ("파크툼 상투스", "신성 · 4서클", "자리만", None),
    ("파크툼 룩스", "빛 · 3서클", "자리만", None),
    ("파크툼 말레디카", "흑마법 · 4서클", "자리만", None),
]


# 칸 하나를 방에 따라 바꾼다: frame = 그 장면의 장 번호(고른 장 대신), note = 칸 아래 띠 글자(메인 검토 2026-12-02)
CELL_OVERRIDE = {
    ("양초 · 모닥불 젖음", "dark"): {"frame": 6, "note": "불이 꺼진 뒤 노출이 늦게 따라와 어둡다 — 젖은 몸 색은 밝은 방 칸"},
    ("적중 데칼", "dark"): {"note": "이 표적(흰 구)에서는 자국이 안 보임"},
    ("적중 데칼", "bright"): {"note": "그을음이 구 왼쪽에 옅게 — 땅 · 물 자국은 안 보임"},
}


def summary_tile(saved, picks, light, cell, w, size=26):
    title, sub, status, src = cell
    h = w * 9 // 16
    over = CELL_OVERRIDE.get((title, light), {})
    if src:
        scene, stage = src
        fs = frames(saved, light, scene)
        if fs:
            idx = pick(picks, scene, light, len(fs))
            i = over.get("frame", idx[min(stage, len(idx) - 1)])
            img = open_frame(fs[min(i, len(fs) - 1)], scene, (w, h))
        else:
            img = Image.new("RGB", (w, h), (45, 45, 52))
    else:
        img = Image.new("RGB", (w, h), (45, 45, 52))
        dr = ImageDraw.Draw(img)
        f = font(int(size * 1.4))
        t = "이펙트 없음" if status == "없음" else "자리만 — 이펙트 없음"
        dr.text(((w - dr.textlength(t, font=f)) / 2, h / 2 - size), t, font=f, fill=(200, 200, 205))
    dr = ImageDraw.Draw(img, "RGBA")
    f = font(size - 4)
    tw = dr.textlength(status, font=f)
    dr.rectangle([w - tw - 22, 0, w, size + 8], fill=STATUS_COLOR[status] + (230,))
    dr.text((w - tw - 11, 2), status, font=f, fill=(255, 255, 255))
    if over.get("note"):
        nf = font(size - 8, False)
        lines, cur = [], ""
        for word in over["note"].split(" "):
            if dr.textlength(cur + word, font=nf) > w - 20:
                lines.append(cur)
                cur = ""
            cur += word + " "
        lines.append(cur)
        top = h - len(lines) * (size - 2) - 10
        dr.rectangle([0, top, w, h], fill=(0, 0, 0, 185))
        for k, line in enumerate(lines):
            dr.text((10, top + 5 + k * (size - 2)), line, font=nf, fill=(255, 225, 150))
    bar = Image.new("RGB", (w, size * 2 + 18), (20, 20, 26))
    bd = ImageDraw.Draw(bar)
    bd.text((10, 4), title, font=font(size), fill=(240, 240, 240))
    bd.text((10, 8 + size), sub, font=font(size - 6, False), fill=(185, 185, 195))
    return stack([bar, img], gap=0)


def notes_block(width, notes, size=26):
    """보드 아래 솔직한 메모 — 본 것 한 줄씩(고치지 않음)"""
    f = font(size, False)
    lines = []
    probe = ImageDraw.Draw(Image.new("RGB", (1, 1)))
    for n in notes:
        cur = "· "
        for word in n.split(" "):
            if probe.textlength(cur + word, font=f) > width - 30:
                lines.append(cur)
                cur = "   "
            cur += word + " "
        lines.append(cur)
    img = Image.new("RGB", (width, 20 + (len(lines) + 1) * (size + 10)), (20, 20, 26))
    dr = ImageDraw.Draw(img)
    dr.text((14, 8), "본 것(고치지 않음)", font=font(size), fill=(240, 200, 120))
    for i, l in enumerate(lines):
        dr.text((14, 14 + (i + 1) * (size + 10)), l, font=f, fill=(225, 225, 230))
    return img


def summary_board(saved, out, picks, light, light_name, cols=4, w=420):
    tiles = [summary_tile(saved, picks, light, c, w) for c in SUMMARY]
    n = {k: sum(1 for c in SUMMARY if c[2] == k) for k in STATUS_COLOR}
    sub = " · ".join(f"{k} {v}" for k, v in n.items())
    width = cols * w + (cols - 1) * 6
    parts = [title_bar(width, f"마법 이펙트 한눈에 — 전체({light_name})", sub), grid(tiles, cols)]
    if picks.get("notes"):
        parts.append(notes_block(width, picks["notes"]))
    img = stack(parts)
    path = os.path.join(out, f"board-all-{light}.jpg")
    img.save(path, quality=84)
    return path


COMPARE = ["basic", "pactum", "ember", "pactum_terra", "pactum_umbra", "pactum_aqua", "pactum_ventus", "light"]


def element_compare(saved, out, picks, cols=4, w=480):
    """속성 볼트 나란히: 같은 카메라 · 같은 slomo, 볼트 머리가 비슷한 자리(길의 2/3쯤)인 장 — 방마다 한 블록"""
    blocks = []
    for light, light_name in LIGHTS:
        tiles = []
        for s in COMPARE:
            fs = frames(saved, light, s)
            if not fs:
                continue
            i = picks.get(s, {}).get("cmp", {}).get(light)
            if i is None:
                idx = pick(picks, s, light, len(fs))
                i = idx[1] if len(idx) > 1 else idx[0]
            tiles.append(tile_with_caption(open_frame(fs[i], s, (w, w * 9 // 16)), s, w, 26))
        if tiles:
            blocks.append(stack([title_bar(cols * w + (cols - 1) * 6, f"볼트 속성 견줌 — {light_name}", "같은 카메라 · 같은 거리 · slomo 0.02 — 칸마다 볼트 머리가 길의 3분의 2쯤", 30), grid(tiles, cols)]))
    if not blocks:
        return None
    parts = blocks
    if picks.get("compare_notes"):
        parts = parts + [notes_block(blocks[0].width, picks["compare_notes"])]
    path = os.path.join(out, "board-bolt-elements.jpg")
    stack(parts, gap=14).save(path, quality=85)
    return path


def make(saved, out, scenes_def, only):
    scenes = [s["id"] for s in scenes_def]
    if "contact" in only:
        contact(saved, os.path.join(saved, "contact"), scenes)
        print("밑그림 →", os.path.join(saved, "contact"))
        return 0
    picks = json.load(open(PICKS, encoding="utf-8")) if os.path.exists(PICKS) else {}
    os.makedirs(out, exist_ok=True)
    if "summary" in only:
        for light, light_name in LIGHTS:
            print(summary_board(saved, out, picks, light, light_name))
        print(element_compare(saved, out, picks))
        q298(saved, out, picks)
        return 0
    for s in scenes:
        if only and s not in only:
            continue
        p = still_board(saved, out, s, picks)
        g = scene_gif(saved, out, s) if s != "state" else None
        print(f"{s:14s} {p and os.path.basename(p)} {g and os.path.basename(g)} {g and os.path.getsize(g) // 1024}KB")
    if only:
        return 0
    bolts = ["basic", "ember", "pactum", "pactum_aqua", "pactum_ventus", "pactum_terra", "pactum_umbra", "light", "launch"]
    category_board(saved, out, "bolts", "볼트 — 날아가는 순간", bolts, picks)
    category_board(saved, out, "other", "줄기 · 원뿔 · 실제 시전 · 실패", ["waterjet", "breeze", "breeze_top", "cast_ember", "cast_book", "decal_ember", "cast_terra", "cast_aqua", "cast_heavy", "fizzle"], picks)
    for light, light_name in LIGHTS:
        summary_board(saved, out, picks, light, light_name)
    element_compare(saved, out, picks)
    q298(saved, out, picks)
    return 0
