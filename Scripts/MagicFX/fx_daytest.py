# 볼트 낮 가독성 재기(Q298 「볼트 전체」 3 판, 메인 검토): 1080p · 3 인칭 게임 카메라(팔 2.7 m · 시야 85°)에서
# 낮 큰길 · 밤 초원, 5 · 10 · 20 m 로 쏜 속성 볼트의 화면 위 크기(픽셀)와 배경 대비(밝기 · 색 차)를 잰다.
#   FXSHOW_TAG=before|after python Scripts/MagicFX/fx_daytest.py capture [--only fire,wind]
#   python Scripts/MagicFX/fx_daytest.py measure        # 전 · 후 표(docs/public/fx-showcase/q298-fix/daytest.md) + 그림(daytest.jpg)
# 재는 법: 쏘기 직전 같은 카메라로 「빈 판」을 찍고, 볼트가 나는 동안 · 터진 뒤 장과의 화소 차(RGB 거리 > 24, 3×3 열고 닫기)를
# 이펙트로 본다. 날아감 = 터지기 직전 장(머리가 거의 d m · 꼬리가 다 자람), 터짐 = 터진 뒤 여섯 장 중 가장 넓은 장.
# 크기 = 그 화소 수 · 같은 넓이 원의 지름 · 둘레 상자, 대비 = 그 화소에서 빈 판과의 평균 밝기 차 |ΔL| · 평균 RGB 거리.
# 맵은 -game 으로만 연다(L_OpenBeta 저장 안 함). 1080p PNG 가 많아(약 1 GB) 재고 나면 Saved/FXDayTest-* 를 지운다.
import argparse
import json
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import fx_showcase as S  # noqa: E402

MAP = "/Game/Grimoire/Maps/L_OpenBeta"
GOTO = "Grim.Perf.Goto 23246 2090 -26 -4"
MUZZLE = "23300 2105 2935"
AIM = "-26 -1"
BOLTS = {"fire": "DA_Spell_Ember", "wind": "DA_Spell_Pactum_Ventus", "basic": "DA_Spell_BasicAttack", "arcane": "DA_Spell_Pactum",
         "water": "DA_Spell_Pactum_Aqua", "earth": "DA_Spell_Pactum_Terra", "dark": "DA_Spell_Pactum_Umbra", "light": "DA_Spell_Pactum@Element.Light"}
KNAME = {"fire": "불", "wind": "바람", "basic": "기본", "arcane": "무속성", "water": "물", "earth": "땅", "dark": "어둠", "light": "빛"}
TIMES = {"day": "0.45", "night": "0.02"}
DISTS = [5, 10, 20]
# 배경 셋(4 판, 메인 검토 — 바람 ΔL 이 15 아래로 떨어지는 배경이 없게): 흙길(위 AIM) · 풀밭(오른쪽 25°) · 하늘(위로 12°). 낮 10 m 만.
BGS = {"grass": "-1 -3", "sky": "-26 12"}
SLOMO = 0.1
DT = 0.25          # 실제 초 — 게임 25 ms
FRAMES = 32        # 0.8 게임 초(20 m 를 45 m/s 로 0.44 초 + 터짐)
OUT = os.path.join(S.ROOT, "docs", "public", "fx-showcase", "q298-fix")


def saved(tag):
    return os.path.join(S.ROOT, "Saved", "FXDayTest-" + tag)


def build(base, only):
    cmds = []
    t = 0.0

    def at(sec, c):
        cmds.append(f"Grim.At {sec:.2f} {c}")

    at(t, "GrimSuperCheat 1")
    at(t + 0.2, "DisableAllScreenMessages")
    at(t + 0.4, "grim.Time.DayLength 100000")
    t += 1.0
    for spell in BOLTS.values():       # 첫 사용 컴파일 멈춤을 미리
        at(t, f"Grim.FX.Bolt {spell} {MUZZLE} {AIM} 500")
        t += 0.6
    t += 3.0
    for tod, val in TIMES.items():
        at(t, f"Grim.Creature.Time {val}")
        at(t + 0.5, GOTO)
        t += 12.0
        for key, spell in BOLTS.items():
            if only and key not in only:
                continue
            shots = [(d, AIM, f"{tod}-{key}-{d}m") for d in DISTS]
            if tod == "day":
                shots += [(10, aim, f"{tod}-{key}-10m-{bg}") for bg, aim in BGS.items()]
            for d, aim, name in shots:
                folder = os.path.join(base, name)
                os.makedirs(folder, exist_ok=True)
                for f in os.listdir(folder):
                    os.remove(os.path.join(folder, f))
                p = folder.replace("\\", "/")
                at(t, f"slomo {SLOMO}")
                at(t + 0.6, f"HighResShot 1920x1080 filename={p}/plate")
                t0 = t + 1.2
                at(t0, f"Grim.FX.Bolt {spell} {MUZZLE} {aim} {d * 100}")
                for i in range(FRAMES):
                    at(t0 + 0.05 + i * DT, f"HighResShot 1920x1080 filename={p}/f_{i:03d}")
                t = t0 + 0.05 + FRAMES * DT + 0.5
                at(t, "slomo 1")
                t += 2.5     # 터짐 · 연기가 사라지게
    at(t + 1.0, "quit")
    return cmds, t + 1.0


def capture(tag, only):
    base = saved(tag)
    os.makedirs(base, exist_ok=True)
    cmds, total = build(base, only)
    cmd_file = os.path.join(base, "cmds.txt")
    with open(cmd_file, "w", encoding="utf-8") as f:
        f.write("\n".join(cmds) + "\n")
    log = os.path.join(base, "capture.log")
    start_delay = 45
    line = (f'"{S.UE}" "{os.path.join(S.ROOT, "Grimoire.uproject")}" {MAP} -game -GrimStartingSpells -nosound -unattended '
            f'-nosplash -nop4 -log -windowed -ResX=1920 -ResY=1080 -RenderOffscreen -abslog="{log}" '
            f'-ExecCmds="Grim.At {start_delay} exec {S.exec_path(cmd_file)}"')
    proc = subprocess.Popen(line)
    print(f"[fx_daytest] {tag}: 약 {start_delay + total:.0f} 초 (PID {proc.pid})", flush=True)
    deadline = time.time() + start_delay + total + 400
    while proc.poll() is None and time.time() < deadline:
        time.sleep(3)
    if proc.poll() is None:
        print(f"[fx_daytest] 시간 초과 — PID {proc.pid} 를 닫는다", flush=True)
        proc.kill()
    # 1080p 로 그리고 찍되, 재는 크기(960 × 540)로 줄여 둔다 — 원본 그대로면 한 판에 약 6 GB(디스크가 차서 DDC 가 507 을 냈다)
    from PIL import Image
    for d in sorted(os.listdir(base)):
        p = os.path.join(base, d)
        if os.path.isdir(p):
            pngs = [x for x in os.listdir(p) if x.endswith('.png')]
            for x in pngs:
                im = Image.open(os.path.join(p, x))
                if im.size[0] > 960:
                    im.convert("RGB").resize((960, 540), Image.BILINEAR).save(os.path.join(p, x), compress_level=3)
            print(f"  {d:18s} {len(pngs)} 장")
    return 0


# ---------------------------------------------------------------- 재기

def _load(path, size=(960, 540)):
    import numpy as np
    from PIL import Image
    return np.asarray(Image.open(path).convert("RGB").resize(size, Image.BILINEAR), dtype=np.float32)


def effect_mask(shot, plate, thresh=22.0):
    """빈 판과 달라진 덩이. 두 장을 반지름 2 로 흐린 뒤 RGB 거리 > thresh(아래 18 % HUD 줄 뺌), 7×7 열기 · 5×5 닫기 —
    풀잎 · 나뭇잎이 장마다 조금 흔들려(바람 · 안티에일리어싱) 생기는 가는 잔무늬를 지우고 이펙트 덩이만 남긴다."""
    import numpy as np
    from PIL import Image, ImageFilter

    def blur(a):
        return np.asarray(Image.fromarray(a.astype("uint8")).filter(ImageFilter.GaussianBlur(2)), dtype=np.float32)
    dist = np.sqrt(((blur(shot) - blur(plate)) ** 2).sum(axis=2))
    m = dist > thresh
    h = m.shape[0]
    m[int(h * 0.82):, :] = False
    img = Image.fromarray((m * 255).astype("uint8"))
    img = img.filter(ImageFilter.MinFilter(7)).filter(ImageFilter.MaxFilter(7))   # 열기(잔무늬)
    img = img.filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.MinFilter(5))   # 닫기(구멍)
    raw = np.sqrt(((shot - plate) ** 2).sum(axis=2))
    return np.asarray(img) > 127, raw


def stats(shot, plate, scale=2.0):
    """scale: 1080p 대비 잰 크기의 배(960 × 540 으로 재면 2) — 픽셀 수치는 1080p 로 되돌려 적는다."""
    import numpy as np
    m, dist = effect_mask(shot, plate)
    n = int(m.sum())
    if n == 0:
        return {"px": 0, "diam": 0.0, "bbox": [0, 0], "dL": 0.0, "dRGB": 0.0}
    ys, xs = np.nonzero(m)
    lum = lambda a: 0.2126 * a[..., 0] + 0.7152 * a[..., 1] + 0.0722 * a[..., 2]  # noqa: E731
    dl = np.abs(lum(shot) - lum(plate))[m].mean()
    return {"px": int(n * scale * scale), "diam": float(2 * (n / 3.14159) ** 0.5 * scale),
            "bbox": [int((xs.max() - xs.min() + 1) * scale), int((ys.max() - ys.min() + 1) * scale)],
            "dL": float(dl), "dRGB": float(dist[m].mean())}


def analyse(folder):
    import numpy as np
    fs = sorted(x for x in os.listdir(folder) if x.startswith("f_") and x.endswith(".png"))
    plate_p = os.path.join(folder, "plate.png")
    if not fs or not os.path.exists(plate_p):
        return None
    plate = _load(plate_p)
    areas, shots = [], []
    for f in fs:
        shot = _load(os.path.join(folder, f))
        m, _ = effect_mask(shot, plate)
        areas.append(int(m.sum()))
        shots.append(f)
    # 터짐 시작 = 넓이가 가장 크게 뛴 장(그 앞 장 = 날아감 마지막)
    # 앞 세 장은 빼고 찾는다 — 둘째 장의 시전 섬광(손 앞 덩이)이 가장 크게 뛰는 장이라 터짐으로 잡혔다
    skip = 3
    jumps = [areas[i] - areas[i - 1] for i in range(skip, len(areas))]
    k = skip + int(np.argmax(jumps)) if jumps else 0
    fly_i = max(skip, k - 2)   # 터짐 두 장 앞 — 바로 앞 장은 터짐 섬광이 먼저 뜨는 때가 있다
    imp_i = k + int(np.argmax(areas[k:k + 6])) if k < len(areas) else k
    fly = stats(_load(os.path.join(folder, shots[fly_i])), plate)
    imp = stats(_load(os.path.join(folder, shots[min(imp_i, len(shots) - 1)])), plate)
    return {"fly": fly, "impact": imp, "fly_frame": shots[fly_i], "impact_frame": shots[min(imp_i, len(shots) - 1)], "areas": areas}


def measure():
    sys.stdout.reconfigure(encoding="utf-8")
    import fx_showcase_boards as B
    from PIL import Image
    res = {}
    for tag in ("before", "after"):
        base = saved(tag)
        if not os.path.isdir(base):
            continue
        for d in sorted(os.listdir(base)):
            p = os.path.join(base, d)
            if os.path.isdir(p):
                r = analyse(p)
                if r:
                    res[(tag, d)] = r
    if not res:
        print("잴 것 없음")
        return 1
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "daytest.json"), "w", encoding="utf-8") as f:
        json.dump({"%s/%s" % k: {kk: vv for kk, vv in v.items() if kk != "areas"} for k, v in res.items()}, f, ensure_ascii=False, indent=1)
    # 표
    lines = ["| 장면 | 거리 | 전: 날아감 지름 · ΔL · ΔRGB | 후: 날아감 지름 · ΔL · ΔRGB | 전: 터짐 지름 · 상자 · ΔL · ΔRGB | 후: 터짐 지름 · 상자 · ΔL · ΔRGB |", "|---|---|---|---|---|---|"]
    keys = [k for k in BOLTS if any(d.startswith("day-%s-" % k) or d.startswith("night-%s-" % k) for _, d in res)]
    names = {"%s-%s" % (tod, k): "%s · %s" % ({"day": "낮", "night": "밤"}[tod], KNAME[k]) for tod in ("day", "night") for k in keys}
    for scene in names:
        for dist in DISTS:
            key = f"{scene}-{dist}m"
            b, a = res.get(("before", key)), res.get(("after", key))

            def fly(r):
                return "—" if not r else "%.0f · %.0f · %.0f" % (r["fly"]["diam"], r["fly"]["dL"], r["fly"]["dRGB"])

            def imp(r):
                return "—" if not r else "%.0f · %d×%d · %.0f · %.0f" % (r["impact"]["diam"], r["impact"]["bbox"][0], r["impact"]["bbox"][1], r["impact"]["dL"], r["impact"]["dRGB"])
            lines.append(f"| {names[scene]} | {dist} m | {fly(b)} | {fly(a)} | {imp(b)} | {imp(a)} |")
    md = "\n".join(lines)
    lines += ["", "낮 10 m(카메라 12.7 m — 1 m ≈ 82 px): 1 서클 터짐 지름 1.6 m ≈ 132 px, 그 70 % ≈ 92 px. ▼ = 전보다 지름 또는 ΔL 이 작다.", "",
              "| 낮 10 m 배경 | 전: 날아감 지름 · ΔL · ΔRGB | 후: 날아감 지름 · ΔL · ΔRGB | 전: 터짐 지름 · ΔL · ΔRGB | 후: 터짐 지름 · ΔL · ΔRGB |", "|---|---|---|---|---|"]
    for key, kname in ((k, KNAME[k]) for k in keys):
        for bg, bname in (("", "흙길"), ("-grass", "풀밭"), ("-sky", "하늘")):
            k = f"day-{key}-10m{bg}"
            b, a = res.get(("before", k)), res.get(("after", k))

            def cell(r, part, ref=None):
                """후 칸: 전보다 지름 또는 ΔL 이 작으면 ▼(메인 검토 — 「고치기 전보다 약해지지 않기」)."""
                if not r:
                    return "—"
                text = "%.0f · %.0f · %.0f" % (r[part]["diam"], r[part]["dL"], r[part]["dRGB"])
                if ref and (r[part]["diam"] < ref[part]["diam"] or r[part]["dL"] < ref[part]["dL"]):
                    text = "▼ " + text
                return text
            lines.append(f"| {kname} · {bname} | {cell(b, 'fly')} | {cell(a, 'fly', b)} | {cell(b, 'impact')} | {cell(a, 'impact', b)} |")
    md = "\n".join(lines)
    with open(os.path.join(OUT, "daytest.md"), "w", encoding="utf-8") as f:
        f.write(md + "\n")
    print(md)
    # 그림: 낮 · 10 m 의 날아감 · 터짐(전 | 후), 가운데를 잘라
    tiles = []
    for scene in names:
        for dist in (10,):
            for tag in ("before", "after"):
                r = res.get((tag, f"{scene}-{dist}m"))
                if not r:
                    continue
                folder = os.path.join(saved(tag), f"{scene}-{dist}m")
                for which in ("fly_frame", "impact_frame"):
                    img = Image.open(os.path.join(folder, r[which])).convert("RGB")
                    W, H = img.size
                    img = img.crop((int(W * 0.36), int(H * 0.24), int(W * 0.8), int(H * 0.68))).resize((420, 420 * 9 // 16), Image.LANCZOS)   # 볼트가 지나는 자리
                    st = r["fly" if which == "fly_frame" else "impact"]
                    label = "%s · %s · %s · 지름 %.0f px · ΔL %.0f" % (names[scene], {"before": "전", "after": "후"}[tag],
                                                                 "날아감" if which == "fly_frame" else "터짐", st["diam"], st["dL"])
                    tiles.append(_tag(B, img, label))
    if tiles:
        head = B.title_bar(4 * 420 + 18, "낮에 읽히나 — 1080p 게임 카메라 · 10 m(가운데를 잘라 키움)",
                           "지름 = 빈 판과 달라진 화소 넓이와 같은 원의 지름(1080p 픽셀) · ΔL = 그 화소의 평균 밝기 차(0~255)", 26)
        B.stack([head, B.grid(tiles, 4)], gap=6).save(os.path.join(OUT, "daytest.jpg"), quality=85)
        print(os.path.join(OUT, "daytest.jpg"))
    return 0


def _tag(B, img, text):
    from PIL import ImageDraw
    img = img.copy()
    d = ImageDraw.Draw(img)
    f = B.font(16)
    d.rectangle([0, 0, d.textlength(text, font=f) + 10, 24], fill=(0, 0, 0))
    d.text((5, 2), text, font=f, fill=(255, 210, 90))
    return img


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("capture")
    c.add_argument("--only", default="")
    sub.add_parser("measure")
    a = p.parse_args()
    if a.cmd == "capture":
        return capture(os.environ.get("FXSHOW_TAG", "after"), [x for x in a.only.split(",") if x])
    return measure()


if __name__ == "__main__":
    sys.exit(main())
