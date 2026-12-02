# 게임 카메라 컷(Q298 「볼트 전체」 2 판, 메인 검토): L_OpenBeta 낮 큰길 · 밤 초원에서 플레이어 뒤 카메라(따라오는 기본 카메라) 그대로
# 속성 볼트를 쏘아 시전 → 날아감 → 맞음 → 남는 것을 찍는다. 맵은 -game 으로만 연다 — 저장하지 않는다(L_OpenBeta 는 탑 세션 몫).
#   FXSHOW_TAG=after python Scripts/MagicFX/fx_gamecam.py capture [--only fire,wind]
#   python Scripts/MagicFX/fx_gamecam.py make          # → docs/public/fx-showcase/q298-fix/gamecam.jpg
# 볼트는 Grim.FX.Bolt(연출만 — 판정 없음)로 폰 오른손 앞에서 폰이 보는 쪽으로 쏜다. 터짐은 7 m 앞 공중(땅에 닿기 전).
import argparse
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import fx_showcase as S  # noqa: E402

MAP = "/Game/Grimoire/Maps/L_OpenBeta"
SAVED = os.path.join(S.ROOT, "Saved", "FXGameCam" + ("-" + os.environ["FXSHOW_TAG"] if os.environ.get("FXSHOW_TAG") else ""))
OUT = os.path.join(S.ROOT, "docs", "public", "fx-showcase", "q298-fix")
GOTO = "Grim.Perf.Goto 23246 2090 -26 -6"         # 큰길 200 m(성능 측정 path200) — 폰 가운데 (23246, 2090, 2887)
MUZZLE = "23300 2105 2935"                         # 폰 오른손 앞 ≈ 앞 0.6 m · 오른쪽 0.3 m · 위 0.5 m
AIM = "-26 -2"                                     # 요 · 피치(폰이 보는 쪽, 조금 아래)
BOLTS = {"fire": "DA_Spell_Ember", "wind": "DA_Spell_Pactum_Ventus", "basic": "DA_Spell_BasicAttack", "arcane": "DA_Spell_Pactum",
         "water": "DA_Spell_Pactum_Aqua", "earth": "DA_Spell_Pactum_Terra", "dark": "DA_Spell_Pactum_Umbra", "light": "DA_Spell_Pactum@Element.Light"}
KNAME = {"fire": "불(플라미스)", "wind": "바람(파크툼 벤투스)", "basic": "기본 공격", "arcane": "무속성(파크툼)", "water": "물(파크툼 아쿠아)",
         "earth": "땅(파크툼 테라)", "dark": "어둠(파크툼 움브라)", "light": "빛"}
TIMES = {"day": "0.45", "night": "0.02"}
SHOTS = [0.25, 0.9, 1.8, 3.4, 5.5]                 # 방아쇠 뒤 실제 초(slomo 0.05): 시전 · 날아감 둘 · 맞음 · 남는 것


def build(only):
    cmds = []
    t = 0.0

    def at(sec, c):
        cmds.append(f"Grim.At {sec:.2f} {c}")

    at(t, "GrimSuperCheat 1")
    at(t + 0.2, "DisableAllScreenMessages")
    at(t + 0.4, "grim.Time.DayLength 100000")
    # 처음 쓰는 이펙트 컴파일 멈춤을 미리
    t += 1.0
    for spell in BOLTS.values():
        at(t, f"Grim.FX.Bolt {spell} {MUZZLE} {AIM} 700")
        t += 0.5
    t += 3.0
    for tod, val in TIMES.items():
        at(t, f"Grim.Creature.Time {val}")
        at(t + 0.5, GOTO)
        t += 12.0                                   # 노출 · 스트리밍이 가라앉게
        for key, spell in BOLTS.items():
            if only and key not in only:
                continue
            d = os.path.join(SAVED, f"{tod}-{key}").replace("\\", "/")
            os.makedirs(d, exist_ok=True)
            for f in os.listdir(d):
                os.remove(os.path.join(d, f))
            at(t, "slomo 0.05")
            at(t + 0.05, f"Grim.FX.Bolt {spell} {MUZZLE} {AIM} 700")
            for i, s in enumerate(SHOTS):
                at(t + 0.05 + s, f"HighResShot 1280x720 filename={d}/f_{i:03d}")
            t += 0.05 + SHOTS[-1] + 0.6
            at(t, "slomo 1")
            t += 2.5
    at(t + 1.0, "quit")
    return cmds, t + 1.0


def capture(only):
    os.makedirs(SAVED, exist_ok=True)
    cmds, total = build(only)
    cmd_file = os.path.join(SAVED, "cmds.txt")
    with open(cmd_file, "w", encoding="utf-8") as f:
        f.write("\n".join(cmds) + "\n")
    log = os.path.join(SAVED, "capture.log")
    start_delay = 45   # 큰 맵이 뜨고 셰이더가 가라앉을 때까지
    line = (f'"{S.UE}" "{os.path.join(S.ROOT, "Grimoire.uproject")}" {MAP} -game -GrimStartingSpells -nosound -unattended '
            f'-nosplash -nop4 -log -windowed -ResX=1280 -ResY=720 -RenderOffscreen -abslog="{log}" '
            f'-ExecCmds="Grim.At {start_delay} exec {S.exec_path(cmd_file)}"')
    proc = subprocess.Popen(line)
    print(f"[fx_gamecam] 약 {start_delay + total:.0f} 초 (PID {proc.pid})", flush=True)
    deadline = time.time() + start_delay + total + 300
    while proc.poll() is None and time.time() < deadline:
        time.sleep(3)
    if proc.poll() is None:
        print(f"[fx_gamecam] 시간 초과 — PID {proc.pid} 를 닫는다", flush=True)
        proc.kill()
    for d in sorted(os.listdir(SAVED)):
        p = os.path.join(SAVED, d)
        if os.path.isdir(p):
            print(f"  {d:12s} {len([x for x in os.listdir(p) if x.endswith('.png')])} 장")
    return 0


def make(only=None, out_name="gamecam.jpg"):
    import fx_showcase_boards as B
    from PIL import Image
    rows = []
    labels = ["시전", "날아감", "날아감", "맞음", "남는 것"]
    w = 340
    for tod, tod_name in (("day", "낮 큰길"), ("night", "밤 초원")):
        for key, key_name in ((k, KNAME[k]) for k in BOLTS if not only or k in only):
            for tag, tag_name in (("before", "전"), ("after", "후")):
                d = os.path.join(S.ROOT, "Saved", f"FXGameCam-{tag}", f"{tod}-{key}")
                if not os.path.isdir(d):
                    continue
                fs = sorted(os.path.join(d, x) for x in os.listdir(d) if x.endswith(".png"))
                if not fs:
                    continue
                tiles = []
                for i, f in enumerate(fs[:5]):
                    img = Image.open(f).convert("RGB")
                    W, H = img.size
                    img = img.crop((int(W * 0.2), int(H * 0.12), int(W * 0.8), int(H * 0.72)))   # 폰 · 볼트 길 둘레만(16:9)
                    img = img.resize((w, w * 9 // 16), Image.LANCZOS)
                    tiles.append(img)
                tiles[0] = _tag(B, tiles[0], f"{tod_name} · {key_name} · {tag_name}")
                rows.append(B.grid(tiles, 5, gap=4))
    if not rows:
        print("그림 없음")
        return 1
    head = B.title_bar(rows[0].width, "게임 카메라 — 플레이어 뒤에서 쏜 불 · 바람(L_OpenBeta, 저장 안 함)",
                       "칸: " + " → ".join(labels) + " · slomo 0.05 · Grim.FX.Bolt(연출만), 7 m 앞 공중에서 터짐 · 가운데를 잘라 키움", 26)
    path = os.path.join(OUT, out_name)
    B.stack([head] + rows, gap=5).save(path, quality=85)
    print(path)
    return 0


def _tag(B, img, text):
    from PIL import ImageDraw
    img = img.copy()
    d = ImageDraw.Draw(img)
    f = B.font(18)
    d.rectangle([0, 0, d.textlength(text, font=f) + 12, 28], fill=(0, 0, 0))
    d.text((6, 3), text, font=f, fill=(255, 210, 90))
    return img


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("capture")
    c.add_argument("--only", default="")
    mk = sub.add_parser("make")
    mk.add_argument("--only", default="")
    mk.add_argument("--out", default="gamecam.jpg")
    a = p.parse_args()
    if a.cmd == "capture":
        return capture([x for x in a.only.split(",") if x])
    return make([x for x in a.only.split(",") if x], a.out)


if __name__ == "__main__":
    sys.exit(main())
