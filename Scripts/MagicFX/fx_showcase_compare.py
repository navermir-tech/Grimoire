# Q298 「볼트 전체」 · 어두운 곳의 자동 노출 — 고치기 전 · 후 견줌 그림(같은 촬영 스크립트, FXSHOW_TAG=before|after).
#   FXSHOW_TAG=before python Scripts/MagicFX/fx_showcase.py capture --light bright --only basic,...,volley
#   python Scripts/MagicFX/fx_showcase_compare.py [--only elements,gray,stages,gif,exposure,volley] [--scenes ember,pactum_ventus]
# 결과: docs/public/fx-showcase/q298-fix/ — 문서 docs/systems/magic-fx-showcase.md 「볼트 다듬기 전 · 후」.
import argparse
import json
import os
import re
import sys

from PIL import Image, ImageDraw, ImageOps

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import fx_showcase_boards as B  # noqa: E402

ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
BEFORE = os.path.join(ROOT, "Saved", "FXShowcase-before")
AFTER = os.path.join(ROOT, "Saved", "FXShowcase-after")
OUT = os.path.join(ROOT, "docs", "public", "fx-showcase", "q298-fix")
BOLTS = ["basic", "pactum", "ember", "pactum_terra", "pactum_umbra", "pactum_aqua", "pactum_ventus", "light"]
SIDES = [("전", BEFORE), ("후", AFTER)]


def picks():
    return json.load(open(B.PICKS, encoding="utf-8"))


def cmp_index(pk, scene, light, n, which):
    """견줌 장: picks 의 after_cmp(후) 또는 cmp."""
    d = pk.get(scene, {})
    key = "after_cmp" if which == "후" and "after_cmp" in d else "cmp"
    i = d.get(key, {}).get(light)
    if i is None:
        i = B.pick(pk, scene, light, n)[1]
    return min(i, n - 1)


def stage_indices(pk, scene, light, n, which):
    d = pk.get(scene, {})
    if which == "후" and "after" in d:
        idx = d["after"].get(light, d["after"].get("both"))
        return [min(i, n - 1) for i in idx]
    return B.pick(pk, scene, light, n)


def tag_tile(img, text, color=(255, 210, 90), size=24):
    img = img.copy()
    d = ImageDraw.Draw(img)
    f = B.font(size)
    w = d.textlength(text, font=f)
    d.rectangle([0, 0, w + 16, size + 12], fill=(0, 0, 0))
    d.text((8, 4), text, font=f, fill=color)
    return img


def elements_board(pk, gray=False, w=420):
    """속성 볼트 여덟 — 칸마다 위 = 전, 아래 = 후. 방마다 한 블록. gray 면 흑백(색 없이도 갈리는지)."""
    blocks = []
    for light, light_name in B.LIGHTS:
        tiles = []
        for s in BOLTS:
            pair = []
            for which, saved in SIDES:
                fs = B.frames(saved, light, s)
                if not fs:
                    continue
                img = B.open_frame(fs[cmp_index(pk, s, light, len(fs), which)], s, (w, w * 9 // 16))
                if gray:
                    img = ImageOps.grayscale(img).convert("RGB")
                pair.append(tag_tile(img, which))
            if len(pair) == 1:   # 아직 안 고친 속성(다음 묶음) — 칸 크기를 맞추는 자리표
                blank = Image.new("RGB", (w, w * 9 // 16), (40, 40, 46))
                pair.append(tag_tile(blank, "후 — 다음 묶음", color=(170, 170, 180)))
            if pair:
                tiles.append(B.tile_with_caption(B.stack(pair, gap=3), s, w, 24))
        if tiles:
            title = "볼트 속성 견줌 — %s%s" % (light_name, " · 흑백" if gray else "")
            sub = "칸마다 위 = 고치기 전, 아래 = 고친 뒤 · 같은 카메라 · slomo 0.02"
            blocks.append(B.stack([B.title_bar(4 * w + 3 * 6, title, sub, 30), B.grid(tiles, 4)]))
    if not blocks:
        return None
    path = os.path.join(OUT, "elements-gray.jpg" if gray else "elements.jpg")
    B.stack(blocks, gap=14).save(path, quality=85)
    return path


def stages_board(pk, scene, w=360):
    """한 볼트의 시전 → 날아감 → 맞음 → 남는 것: 밝은 방 전 · 후, 어두운 방 전 · 후 네 줄."""
    rows = []
    for light, light_name in B.LIGHTS:
        for which, saved in SIDES:
            fs = B.frames(saved, light, scene)
            if not fs:
                continue
            idx = stage_indices(pk, scene, light, len(fs), which)
            tiles = [B.open_frame(fs[i], scene, (w, w * 9 // 16)) for i in idx]
            tiles[0] = tag_tile(tiles[0], "%s · %s" % (light_name, which))
            rows.append(B.grid(tiles, len(tiles)))
    if not rows:
        return None
    name, sub = B.caption(scene)
    head = B.title_bar(rows[0].width, name + " — 고치기 전 · 후", sub + " · 시전 → 날아감 → 맞음 → 남는 것(줄마다 방 · 전후)", 30)
    path = os.path.join(OUT, "stages-%s.jpg" % scene)
    B.stack([head] + rows, gap=6).save(path, quality=85)
    return path


def pair_gif(scene, light="bright", w=360):
    """전 | 후 나란히 GIF(같은 장 번호)."""
    fb, fa = B.frames(BEFORE, light, scene), B.frames(AFTER, light, scene)
    n = min(len(fb), len(fa))
    if not n:
        return None
    frames = []
    for i in range(n):
        a = tag_tile(B.open_frame(fb[i], scene, (w, w * 9 // 16)), "전", size=20)
        b = tag_tile(B.open_frame(fa[i], scene, (w, w * 9 // 16)), "후", size=20)
        frames.append(B.grid([a, b], 2, gap=4))
    path = os.path.join(OUT, "gif-%s-%s.gif" % (scene, light))
    B.save_gif(frames, path)
    return path


def timeline(saved, start=6.0, dt=0.25):
    """노출 장면의 (초, 평균 밝기) — 장이 몇 개 빠지면 번호로 시각을 셀 수 없어 파일 시각으로 잰다(첫 장 = start 초)."""
    fs = B.frames(saved, "dark", "exposure")
    if not fs:
        return [], []
    t0 = os.path.getmtime(fs[0])
    return [start + os.path.getmtime(f) - t0 for f in fs], fs


def resample(ts, vs, start=6.0, dt=0.25, end=26.0):
    out = []
    t = start
    j = 0
    while t <= end:
        while j + 1 < len(ts) and ts[j + 1] <= t:
            j += 1
        out.append(vs[j])
        t += dt
    return out


def clip_ratio(path, level=250):
    """하이라이트가 날아간 화소 비율(%) — 밝기 ≥ level. 아래 18 %(HUD 줄)는 뺀다."""
    img = Image.open(path).convert("L")
    w, h = img.size
    img = img.crop((0, 0, w, int(h * 0.82))).resize((480, 222))
    hist = img.histogram()
    return 100.0 * sum(hist[level:]) / max(1, sum(hist))


def mean_luma(path):
    img = Image.open(path).convert("L").resize((320, 180))
    hist = img.histogram()
    return sum(i * c for i, c in enumerate(hist)) / max(1, sum(hist))


def exposure_board(dt=0.25, start=6.0, w=320):
    """불을 끄고 켤 때 노출이 따라오는 시간: 평균 밝기 곡선(전 · 후) + 장 몇 개."""
    curves = {}
    shots = {}
    for which, saved in SIDES:
        ts, fs = timeline(saved, start, dt)
        if fs:
            curves[which] = resample(ts, [mean_luma(f) for f in fs], start, dt)
            shots[which] = (ts, fs)
    if not curves:
        return None, {}
    W, H, pad = 1200, 420, 60
    plot = Image.new("RGB", (W, H), (24, 24, 30))
    d = ImageDraw.Draw(plot)
    n = max(len(c) for c in curves.values())
    vmax = max(max(c) for c in curves.values()) * 1.1 + 1
    x = lambda i: pad + (W - 2 * pad) * i / max(1, n - 1)  # noqa: E731
    y = lambda v: H - pad - (H - 2 * pad) * v / vmax  # noqa: E731
    d.line([(pad, H - pad), (W - pad, H - pad)], fill=(120, 120, 130))
    for sec in range(0, int(n * dt) + 1, 2):
        xi = x(sec / dt)
        d.line([(xi, H - pad), (xi, H - pad + 6)], fill=(160, 160, 170))
        d.text((xi - 10, H - pad + 10), "%ds" % (start + sec), font=B.font(18, False), fill=(200, 200, 210))
    for t_ev, label in ((7.0, "돌풍으로 끔"), (17.5, "다시 불")):
        xi = x((t_ev - start) / dt)
        d.line([(xi, pad - 20), (xi, H - pad)], fill=(110, 110, 160), width=2)
        d.text((xi + 6, pad - 24), label, font=B.font(20), fill=(170, 170, 230))
    colors = {"전": (230, 120, 90), "후": (110, 210, 140)}
    stats = {}
    for which, c in curves.items():
        d.line([(x(i), y(v)) for i, v in enumerate(c)], fill=colors[which], width=4)
        stats[which] = settle_stats(c, dt, start)
    lx = W - pad - 260
    for k, (which, col) in enumerate(colors.items()):
        if which in stats:
            s = stats[which]
            d.rectangle([lx, pad + k * 34, lx + 24, pad + k * 34 + 20], fill=col)
            d.text((lx + 34, pad + k * 34 - 4), "%s: 꺼진 뒤 %.1f초 · 켠 뒤 %.1f초" % (which, s["off"], s["on"]), font=B.font(20), fill=(230, 230, 230))
    head = B.title_bar(W, "어두운 방 — 양초 · 모닥불을 끄고 켤 때 화면 평균 밝기", "선 = 0.25초마다 한 장의 평균 밝기(0~255) · 숫자 = 끈 · 켠 뒤 최종 밝기의 90 %에 닿기까지", 28)
    rows = [head, plot]
    for which, (ts, fs) in shots.items():
        times = [6.5, 7.5, 8.5, 10.0, 16.5, 18.0]
        tiles = []
        for t_s in times:
            i = min(range(len(ts)), key=lambda k: abs(ts[k] - t_s))
            tiles.append(tag_tile(B.open_frame(fs[i], "state", (w, w * 9 // 16)), "%s %.1fs" % (which, t_s), size=20))
        rows.append(B.grid(tiles, len(tiles)))
    path = os.path.join(OUT, "exposure.jpg")
    B.stack(rows, gap=8).save(path, quality=85)
    return path, stats


def settle_stats(c, dt, start):
    """끈 뒤 · 켠 뒤: 사건에서 최종 밝기 둘레(±max(4, 10 %))에 들어가 머물기까지 초, 그리고 그동안의 가장 어두운 · 밝은 값."""
    def settle(t0, t1):
        i0, i1 = int((t0 - start) / dt), min(len(c) - 1, int((t1 - start) / dt))
        seg = c[i0:i1 + 1]
        if len(seg) < 6:
            return float("nan"), 0, 0
        final = sum(seg[-4:]) / 4
        band = max(4.0, 0.1 * final)
        k_last = 0
        for k, v in enumerate(seg):
            if abs(v - final) > band:
                k_last = k + 1
        return k_last * dt, min(seg), max(seg)
    off, off_lo, _ = settle(7.0, 17.25)
    on, _, on_hi = settle(17.5, start + (len(c) - 1) * dt)
    return {"off": off, "on": on, "off_darkest": round(off_lo, 1), "on_brightest": round(on_hi, 1), "off_final": round(c[int((17.0 - start) / dt)], 1)}


def perf_samples(log):
    """Grim.Perf.Sample 줄(GrimPerf|name=volley_idle|…|gpu_ms=…) → {이름: {game_ms, gpu_ms, frame_ms, hitches, max_ms}}."""
    out = {}
    if not os.path.exists(log):
        return out
    for line in open(log, encoding="utf-8", errors="replace"):
        if "GrimPerf|name=" not in line:
            continue
        kv = dict(x.split("=", 1) for x in line.strip().split("GrimPerf|", 1)[1].split("|") if "=" in x)
        out[kv["name"]] = {k: float(kv[k]) for k in ("frame_ms", "game_ms", "gpu_ms", "max_ms", "hitches") if k in kv}
    return out


def volley_board(w=600):
    rows = []
    gpu = {}
    for which, saved in SIDES:
        for light, light_name in B.LIGHTS:
            fs = B.frames(saved, light, "volley")
            gpu[(which, light)] = perf_samples(os.path.join(saved, light, "capture.log"))
            if len(fs) >= 2:
                a = tag_tile(B.open_frame(fs[0], "volley", (w, w * 9 // 16)), "%s · %s" % (which, light_name), size=22)
                b = tag_tile(B.open_frame(fs[1], "volley", (w, w * 9 // 16)), "셰이더 복잡도", size=22)
                rows.append(B.grid([a, b], 2))
    if not rows:
        return None, gpu
    head = B.title_bar(rows[0].width, "여러 명이 동시에 — 속성 볼트 여덟 × 두 줄(16발)", "왼쪽 = 화면, 오른쪽 = 셰이더 복잡도(초록 → 빨강 · 흰색 = 겹친 반투명이 많다)", 28)
    path = os.path.join(OUT, "volley.jpg")
    B.stack([head] + rows, gap=6).save(path, quality=85)
    return path, gpu


NIGHT = os.path.join(ROOT, "Saved", "NightShots")
NIGHT_SCENES = [("day", "낮 큰길"), ("dusk-b", "해넘이"), ("dusk-d", "어스름"), ("meadow", "밤 초원"), ("ember-hit", "밤 · 불씨 터짐"),
                ("tower", "밤 · 탑 문 앞"), ("campfire", "밤 · 모닥불 곁"), ("room-night", "탑 안 · 밤"), ("room-day", "탑 안 · 낮")]


def night_board(w=420):
    """실제 게임(L_OpenBeta — 저장 안 함, Scripts/Environment/shoot_night.ps1 -OutDir Saved/NightShots): 장면마다 전 | 후 + 평균 밝기."""
    tiles = []
    for key, label in NIGHT_SCENES:
        pair = []
        for which, tag in (("전", "before"), ("후", "after")):
            path = os.path.join(NIGHT, "night-%s-%s.jpg" % (key, tag))
            if not os.path.exists(path):
                continue
            img = Image.open(path).convert("RGB").resize((w, w * 9 // 16), Image.LANCZOS)
            pair.append(tag_tile(img, "%s · 밝기 %.0f · 날아감 %.1f%%" % (which, mean_luma(path), clip_ratio(path)), size=20))
        if len(pair) == 2:
            row = B.grid(pair, 2, gap=3)
            tiles.append(B.stack([B.title_bar(row.width, label, None, 24), row], gap=0))
    if not tiles:
        return None
    head = B.title_bar(tiles[0].width * 3 + 12, "실제 게임 장면 — 노출 고치기 전 · 후(L_OpenBeta, 저장 안 함)", "밤 화면(Q101) 기준을 깨지 않는지 — 같은 자리 · 같은 시각, 평균 밝기 0~255 · 날아감 = 밝기 250 이상 화소 %(HUD 줄 뺌)", 28)
    path = os.path.join(OUT, "night-scenes.jpg")
    B.stack([head, B.grid(tiles, 3)], gap=6).save(path, quality=85)
    return path


def campfire_board(tags=(("before", "전"), ("after", "국소 노출 0.6 만"), ("fireA", "0.6 + 불빛 70 cd · 7 m"), ("fireB", "0.6 + 불빛 50 cd · 6 m(정한 값)")), w=420):
    """모닥불 곁 하이라이트: 밤 국소 노출 하이라이트 대비(NightHighlightContrast) 값별 — 모닥불 · 밤 초원 · 불씨 · 탑 앞."""
    rows = []
    for key, label in (("campfire", "밤 · 모닥불 곁"), ("meadow", "밤 초원"), ("tower", "밤 · 탑 문 앞")):
        tiles = []
        for tag, tag_name in tags:
            path = os.path.join(NIGHT, "night-%s-%s.jpg" % (key, tag))
            if os.path.exists(path):
                img = Image.open(path).convert("RGB").resize((w, w * 9 // 16), Image.LANCZOS)
                tiles.append(tag_tile(img, "%s · 밝기 %.0f · 날아감 %.1f%%" % (tag_name, mean_luma(path), clip_ratio(path)), size=18))
        if tiles:
            row = B.grid(tiles, len(tiles), gap=4)
            rows.append(B.stack([B.title_bar(row.width, label, None, 22), row], gap=0))
    if not rows:
        return None
    head = B.title_bar(rows[0].width, "밤 국소 노출 — 모닥불 곁이 하얗게 날아가는 것", "장면 노출(밤 하한)은 그대로, 불 곁처럼 한 곳만 밝은 자리만 누른다 · 날아감 = 밝기 250 이상 화소 %", 26)
    path = os.path.join(OUT, "campfire.jpg")
    B.stack([head] + rows, gap=6).save(path, quality=85)
    return path


def ladder_board(fly_i=5, impact_i=14, w=380):
    """서클 사다리(Q298): 같은 속성 1 · 3 · 5 서클 — 날아감 · 터짐 두 장씩(밝은 방, 같은 카메라). 장 번호는 bolt 장면 시간표 그대로."""
    rows = []
    for key, name in (("fire", "불(플라미스)"), ("water", "물(파크툼 아쿠아)"), ("light", "빛")):
        tiles = []
        for c in (1, 3, 5):
            fs = B.frames(AFTER, "bright", f"ladder_{key}_{c}")
            if not fs:
                continue
            for i, label in ((fly_i, "날아감"), (impact_i, "터짐")):
                img = B.open_frame(fs[min(i, len(fs) - 1)], "basic", (w, w * 9 // 16))
                tiles.append(tag_tile(img, "%s · %d서클 · %s" % (name, c, label), size=18))
        if tiles:
            rows.append(B.grid(tiles, len(tiles), gap=4))
    if not rows:
        return None
    head = B.title_bar(rows[0].width, "서클 사다리 — 같은 속성 1 · 3 · 5 서클(Grim.FX.Bolt 「정의#서클」)",
                       "CircleVisualScale 1 · 1.64 · 2.45 — 머리 55 · 90 · 135 cm, 터짐 반지름 80 · 125 · 180 cm(크기 · 터짐 속도 · 자리)", 26)
    path = os.path.join(OUT, "ladder.jpg")
    B.stack([head] + rows, gap=6).save(path, quality=85)
    return path


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser()
    p.add_argument("--only", default="")
    p.add_argument("--scenes", default=",".join(BOLTS))
    a = p.parse_args()
    only = [x for x in a.only.split(",") if x]
    scenes = [x for x in a.scenes.split(",") if x]
    os.makedirs(OUT, exist_ok=True)
    pk = picks()
    want = lambda k: not only or k in only  # noqa: E731
    if want("elements"):
        print(elements_board(pk))
    if want("gray"):
        print(elements_board(pk, gray=True))
    if want("stages"):
        for s in scenes:
            print(stages_board(pk, s))
    if want("gif"):
        for s in scenes:
            g = pair_gif(s)
            print(g, g and os.path.getsize(g) // 1024, "KB")
    if want("exposure"):
        path, stats = exposure_board()
        print(path, json.dumps(stats, ensure_ascii=False))
    if want("night"):
        print(night_board())
    if want("ladder"):
        print(ladder_board())
    if want("campfire"):
        print(campfire_board())
    if want("volley"):
        path, gpu = volley_board()
        print(path)
        for k, v in gpu.items():
            print(" ", k, v)


if __name__ == "__main__":
    main()
