# 마법 이펙트 한눈에 — 구현된 마법 이펙트를 모두 같은 구도로 찍고(언리얼 게임 창), 스틸 줄 · GIF · 보드를 만든다.
# 문서: docs/systems/magic-fx-showcase.md · QA: docs/qa/fx.md(QA-FX-015~). 이펙트는 고치지 않는다 — 있는 그대로 찍기만.
#
#   python Scripts/MagicFX/fx_showcase.py buildmap                      # 맵 L_FXShowcase 만들기(커맨드렛)
#   python Scripts/MagicFX/fx_showcase.py capture --light bright        # 밝은 방(스포트라이트 켬)
#   python Scripts/MagicFX/fx_showcase.py capture --light dark          # 어두운 방(ShowFlag.SpotLights 0 — 양초 · 모닥불 · 마법 빛만)
#   python Scripts/MagicFX/fx_showcase.py capture --light bright --only ember,light   # 몇 장면만
#   python Scripts/MagicFX/fx_showcase.py make                          # Saved/FXShowcase → docs/public/fx-showcase/ (스틸 줄 · GIF · 보드)
#
# 맵: /Game/Grimoire/Maps/L_FXShowcase (Scripts/MagicFX/build_fx_showcase_map.py). L_OpenBeta · L_Tower 는 쓰지 않는다.
# 시간표가 길어 -ExecCmds 에 다 넣지 못한다(명령줄 32K) → Saved/FXShowcase/<light>/cmds.txt 에 쓰고 「exec」 로 읽힌다.
# Grim.At 의 시각은 실제 초(코어 티커 — slomo 와 무관). 볼트는 35~90 m/s 라 slomo 0.02 로 비행을 잡고, 맞은 뒤는 0.1 로 남는 것을 본다.
# 언리얼은 이 스크립트가 띄운 PID 만 닫는다(이름으로 죽이지 않는다).
import argparse
import json
import os
import subprocess
import sys
import time

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
UE = r"C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe"
MAP = "/Game/Grimoire/Maps/L_FXShowcase"
# FXSHOW_TAG=before|after 면 Saved/FXShowcase-<tag>/ 에 따로 둔다(Q298 「볼트 전체」 전 · 후 견줌 — fx_showcase_compare.py)
SAVED = os.path.join(ROOT, "Saved", "FXShowcase" + ("-" + os.environ["FXSHOW_TAG"] if os.environ.get("FXSHOW_TAG") else ""))
OUT = os.path.join(ROOT, "docs", "public", "fx-showcase")
RES = "1280x720"

SIDE_CAM = "100 600 140 -3 -90 75"       # 옆: 왼쪽 완드(−100) · 오른쪽 표적(300) — QA-MAG-068 과 같은 거리
TOP_CAM = "330 0 470 -89 -90 110"       # 위: 원뿔 부채꼴(화면 오른쪽 = +X)
STATE_CAM = "-470 0 150 -8 180 62"      # 상태 받침: 오른쪽 양초 · 왼쪽 모닥불
DECAL_CAM = "170 110 150 -8 -40 45"     # 표적 앞면 가까이: 적중 데칼 · 터짐
BOOK_CAM = "60 170 150 -6 -132 45"      # 시전자 앞 왼쪽: 완드 섬광 · 왼손 그리모어 책장 · 문양
BOLT_FROM = "30 0 150 0 0 190"          # 완드 끝 근처에서 +X, 1.9 m 에서 터짐 — 반지름 25 볼트(파크툼)가 표적에 먼저 닿아 사라지기 전에(QA-FX-012 와 같은 값)

# 장면 목록. kind: bolt(연출만 Grim.FX.Bolt) · fx(Grim.FX.Spawn 묶음) · cast(실제 시전) · state(속성 상태 스틸).
# phases: [(slomo, 장 수, 장 간격 실제 초)] — 첫 장은 방아쇠 0.05초 뒤.
BOLT_PHASES = [(0.02, 16, 0.25), (0.1, 16, 0.3)]
SCENES = [
    # --- 볼트(연출만): 섬광 → 날아감 → 맞음 → 남는 것. 같은 연출 묶음을 쓰는 것은 한 번만 찍는다(fx_showcase_boards.SAME):
    #     이그니스 · 파크툼 이그니스 = 플라미스(VS_Ember), 레스티투오 = 파크툼(VS_Arcane)
    dict(id="basic", kind="bolt", spell="DA_Spell_BasicAttack"),
    dict(id="ember", kind="bolt", spell="DA_Spell_Ember"),
    dict(id="pactum", kind="bolt", spell="DA_Spell_Pactum"),
    dict(id="pactum_aqua", kind="bolt", spell="DA_Spell_Pactum_Aqua"),
    dict(id="pactum_ventus", kind="bolt", spell="DA_Spell_Pactum_Ventus"),
    dict(id="pactum_terra", kind="bolt", spell="DA_Spell_Pactum_Terra"),
    dict(id="pactum_umbra", kind="bolt", spell="DA_Spell_Pactum_Umbra"),
    dict(id="light", kind="bolt", spell="DA_Spell_Pactum@Element.Light"),
    # 발사 빛줄기(원격 지연 당김 0.05초 흉내 — 혼자 · 호스트는 긋지 않는다, Q110). 표적 위로 지나가 벽에서 멈춘다.
    dict(id="launch", kind="bolt", cmd="Grim.FX.Bolt DA_Spell_Ember 30 0 235 0 0 0 0.05", phases=[(0.02, 20, 0.25)]),
    # --- 줄기 · 원뿔(연출만, Grim.FX.Spawn — 실제 시전은 고정 카메라에서 조준이 카메라 쪽으로 간다)
    dict(id="waterjet", kind="fx", cmds=[
        (0.0, "Grim.FX.Spawn DA_Spell_WaterJet Muzzle 30 0 150 0 8 0.5"),
        (0.0, "Grim.FX.Spawn DA_Spell_WaterJet Trail 30 0 150 0 8 3 LaunchSpeed=1400 GravityZ=-980 ArcTime=0.2 EndSplash=1 EndPoint=270,0,170"),
        (1.0, "Grim.FX.Spawn DA_Spell_WaterJet Impact 270 0 170 180 0 1"),
    ], phases=[(0.25, 36, 0.4)]),
    dict(id="breeze", kind="fx", cmds=[
        (0.0, "Grim.FX.Spawn DA_Spell_Breeze Muzzle 30 0 140 0 0 0.5"),
        (0.0, "Grim.FX.Spawn DA_Spell_Breeze Trail 30 0 140 0 0 0 ConeRange=1000 ConeHalfAngle=30"),
        (0.6, "Grim.FX.Spawn DA_Spell_Breeze Impact 260 0 140 180 0"),
    ], phases=[(0.1, 30, 0.3)]),
    dict(id="breeze_top", kind="fx", cam=TOP_CAM, cmds=[
        (0.0, "Grim.FX.Spawn DA_Spell_Breeze Muzzle 30 0 140 0 0 0.5"),
        (0.0, "Grim.FX.Spawn DA_Spell_Breeze Trail 30 0 140 0 0 0 ConeRange=1000 ConeHalfAngle=30"),
        (0.6, "Grim.FX.Spawn DA_Spell_Breeze Impact 260 0 140 180 0"),
    ], phases=[(0.1, 30, 0.3)]),
    # --- 실제 시전(완드 · 책장 · 문양 · 시전 동작 · 적중 큐 · 데칼). Grim.Magic.Cast 는 0.5초(실제) 뒤 누른다.
    dict(id="cast_ember", kind="cast", cmds=[(0.0, "Grim.Magic.Cast Ember GrimTrialTarget")],
         slow_at=0.42, phases=[(0.05, 26, 0.25), (1.0, 3, 2.0)]),
    # 가까이: 시전 순간의 완드 · 책장 · 문양, 표적 앞면의 터짐 · 데칼(불 그을음 · 땅 · 물 — 데칼은 몇 초 뒤 옅어진다)
    dict(id="cast_book", kind="cast", cam=BOOK_CAM, cmds=[(0.0, "Grim.Magic.Cast Ember GrimTrialTarget")],
         slow_at=0.42, phases=[(0.05, 24, 0.2)]),
    dict(id="decal_ember", kind="cast", cam=DECAL_CAM, cmds=[(0.0, "Grim.Magic.Cast Ember GrimTrialTarget")],
         slow_at=0.42, phases=[(0.05, 30, 0.25), (1.0, 6, 1.0)]),
    dict(id="cast_terra", kind="cast", cam=DECAL_CAM, cmds=[(0.0, "Grim.Magic.Cast Pactum_Terra GrimTrialTarget")],
         slow_at=0.42, phases=[(0.05, 30, 0.25), (1.0, 6, 1.0)]),
    dict(id="cast_aqua", kind="cast", cam=DECAL_CAM, cmds=[(0.0, "Grim.Magic.Cast Pactum_Aqua GrimTrialTarget")],
         slow_at=0.42, phases=[(0.05, 30, 0.25), (1.0, 6, 1.0)]),
    # 기본 공격 4연타 — 넷째가 강타(볼트 ×1.6 · 피해 ×3, Q120). 넷째 누름 직전에 느리게.
    dict(id="cast_heavy", kind="cast", cmds=[(0.0, "Grim.Magic.Cast BasicAttack GrimTrialTarget"),
                                              (0.45, "Grim.Magic.Cast BasicAttack GrimTrialTarget"),
                                              (0.9, "Grim.Magic.Cast BasicAttack GrimTrialTarget"),
                                              (1.35, "Grim.Magic.Cast BasicAttack GrimTrialTarget")],
         slow_at=1.8, phases=[(0.05, 20, 0.25)]),
    # 마법 실패(Q64): 쿨다운 중 다시 누름 → GameplayCue.Magic.Fizzle(회색 파티클 — 임시)
    dict(id="fizzle", kind="cast", cmds=[(0.0, "Grim.Magic.Cast Ember GrimTrialTarget"),
                                          (0.25, "Grim.Magic.Cast Ember GrimTrialTarget")],
         slow_at=0.7, phases=[(0.1, 20, 0.25)]),
    # --- M6 갈래 C(기본 목록에는 없다 — --only cast_ember,cast_lapis,cast_fulmen,cast_macula 로 있던 마법 옆에서 견준다)
    #     라피스 = 포물선 돌(VS_Earth), 풀멘 = 번개 줄(VS_Fulmen · NS_Beam_Fulmen — 0.25초 안팎이라 촘촘히), 마쿨라 = 보라 볼트 + 10초 저주 표지
    dict(id="cast_lapis", kind="cast", extra=True, cmds=[(0.0, "Grim.Magic.Cast Lapis GrimTrialTarget")],
         slow_at=0.42, phases=[(0.05, 30, 0.25), (1.0, 3, 1.0)]),
    dict(id="cast_fulmen", kind="cast", extra=True, cmds=[(0.0, "Grim.Magic.Cast Fulmen GrimTrialTarget")],
         slow_at=0.42, phases=[(0.05, 30, 0.2), (1.5, 3, 1.0)]),
    dict(id="cast_macula",kind="cast", extra=True, cmds=[(0.0, "Grim.Magic.Cast Macula GrimTrialTarget")],
         slow_at=0.42, phases=[(0.05, 26, 0.25), (1.0, 6, 1.5)]),
    # 저주 표지는 어빌리티 시스템이 있는 대상에만 걸린다(시험 표적은 없다) — 재칼로프를 2 m 앞 바닥에 세워(제자리 14초) 마쿨라를 맞힌다.
    #   소환은 하늘에서 바닥을 찾아 이 방에서는 지붕 위(Z 554)에 놓인다 → Grim.Magic.Bring 으로 방 바닥에 내린다.
    #   덤프 줄(at=)로 재칼로프 자리와 cursed 를 로그에 남긴다
    dict(id="cast_macula_creature", kind="cast", extra=True, cmds=[(0.0, "Grim.Creature.Spawn Jackalope 1 0 200"),
                                                                 (0.1, "Grim.Magic.Bring GrimCreature 200"),
                                                                 (0.2, "Grim.Taming.Hold Jackalope 14 0 Host"),
                                                                 (1.2, "Grim.Magic.DumpTargets Creature"),
                                                                 (1.5, "Grim.Magic.Cast Macula Creature"),
                                                                 (3.5, "Grim.Magic.DumpTargets Creature")],
         slow_at=1.92, phases=[(0.1, 10, 0.25), (1.0, 8, 1.2)]),
    # --- 속성 상태(양초 · 모닥불): 자극 명령으로 차례로 바꾸고 한 장씩
    dict(id="state", kind="state", cam=STATE_CAM, steps=[
        ("처음", None), ("불 1", "Element.Fire 1"), ("바람 0.5 — 커짐", "Element.Wind 0.5"),
        ("바람 0.5 — 더 커짐", "Element.Wind 0.5"), ("돌풍 3 — 꺼짐", "Element.Wind 3"),
        ("불 1 → 물 1 — 꺼지고 젖음", "Element.Fire 1;Element.Water 1"), ("젖은 채 불 1 — 안 붙음", "Element.Fire 1"),
    ]),
    # --- Q298 견줌용(기본 목록에는 없다 — --only 로): 노출 시간 흐름 · 여러 볼트 동시(성능)
    # 노출: 양초 · 모닥불을 켜 6초 적응 → 돌풍으로 끄고 10초 → 다시 켜고 8초, 0.25초마다 한 장(평균 밝기로 몇 초 걸리는지 잰다)
    dict(id="exposure", kind="timeline", cam=STATE_CAM, extra=True, cmds=[
        (0.0, "Grim.Interaction.Stimulus Element.Fire 1"),
        (7.0, "Grim.Interaction.Stimulus Element.Wind 3"),   # 돌풍으로 끈다 — 물로 끄면 젖어 다시 안 붙는다
        (17.5, "Grim.Interaction.Stimulus Element.Fire 1"),
    ], shots=(6.0, 0.25, 80)),
    # 여러 명이 동시에: 속성 볼트 여덟을 0.3초마다 6초 — GPU 시간(Grim.Perf.Sample, 쏘기 전 · 쏘는 동안) · 화면 · 셰이더 복잡도 한 장씩
    dict(id="volley", kind="timeline", extra=True, cmds=[], volley=True, shots=(0.0, 0.0, 0)),
    # 서클 사다리(Q298): 같은 속성 1 · 3 · 5 서클을 같은 자리에서 차례로(Grim.FX.Bolt 「정의#서클」) — 기본 목록에는 없다
    *[dict(id=f"ladder_{key}_{c}", kind="bolt", extra=True, spell=spell.format(c=c))
      for key, spell in (("fire", "DA_Spell_Ember#{c}"), ("water", "DA_Spell_Pactum_Aqua#{c}"), ("light", "DA_Spell_Pactum#{c}@Element.Light"))
      for c in (1, 3, 5)],
]

VOLLEY_SPELLS = ["DA_Spell_BasicAttack", "DA_Spell_Pactum", "DA_Spell_Ember", "DA_Spell_Pactum_Aqua",
                 "DA_Spell_Pactum_Terra", "DA_Spell_Pactum_Ventus", "DA_Spell_Pactum_Umbra", "DA_Spell_Pactum@Element.Light"]


def frame_dir(light, scene_id):
    return os.path.join(SAVED, light, scene_id)


def build_commands(light, scenes):
    """시간표(실제 초) → 명령 줄 목록. 시각은 exec 가 읽힌 때부터."""
    cmds = []
    t = 0.0

    def at(sec, cmd):
        cmds.append(f"Grim.At {sec:.2f} {cmd}")

    # 자리 · 상태: 표적 4 m 앞, 시험 HUD 글자 끔, 생존 수치 고정, 쓸 마법 배우기(서클 3)
    at(t, "Grim.Go Tut_FXShow_Target")
    at(t + 0.2, "GrimSuperCheat 1")
    at(t + 0.3, "DisableAllScreenMessages")
    at(t + 0.5, "Grim.Magic.CircleUp 1")   # 1 = 강제(숙련도 자격 없이)
    at(t + 0.7, "Grim.Magic.CircleUp 1")
    learn = ["BasicAttack", "Pactum_Terra", "Pactum_Aqua"] + [n for n in ("Lapis", "Fulmen", "Macula") if any(s["id"].startswith("cast_" + n.lower()) for s in scenes)]
    for i, name in enumerate(learn):
        at(t + 1.0 + i * 0.8, f"Grim.Magic.SpawnSkillbook {name} 0")
        at(t + 1.4 + i * 0.8, "Grim.Magic.ReadSkillbook")
    t += 1.0 + len(learn) * 0.8 + 0.5
    # FXSHOW_EXTRA="명령;명령" — 값을 바꿔 가며 볼 때(예: Grim.Sky.Set BaseExposureMinEV100 -4)
    for k, extra in enumerate(x for x in os.environ.get("FXSHOW_EXTRA", "").split(";") if x.strip()):
        at(t + k * 0.1, extra.strip())
    if light == "dark":
        at(t, "ShowFlag.SpotLights 0")
    # 처음 쓰는 Niagara 는 컴파일에 1~2초 걸려 첫 장을 놓친다 → 한 번씩 먼저 띄워 둔다(카메라 밖 아래 땅 속 아님 — 같은 자리, 정상 속도)
    for s in scenes:
        if s.get("volley"):
            for spell in VOLLEY_SPELLS:
                at(t, f"Grim.FX.Bolt {spell} {BOLT_FROM}")
                t += 0.4
        if s["kind"] == "bolt":
            at(t, s.get("cmd") or f"Grim.FX.Bolt {s['spell']} {BOLT_FROM}")
            t += 0.4
        elif s["kind"] == "fx":
            for _, c in s["cmds"]:
                at(t, c)
            t += 0.4
    t += 4.0
    at(t, f"Grim.Cam {SIDE_CAM}")
    t += 3.0
    cam = SIDE_CAM
    for s in scenes:
        want_cam = s.get("cam", SIDE_CAM)
        if want_cam != cam:
            at(t, f"Grim.Cam {want_cam}")
            cam = want_cam
            t += 2.0
        d = frame_dir(light, s["id"]).replace("\\", "/")
        n = 0
        if s["kind"] == "state":
            for label, stim in s["steps"]:
                if stim:
                    for k, part in enumerate(stim.split(";")):
                        at(t + k * 1.5, f"Grim.Interaction.Stimulus {part}")
                    t += 1.5 * (len(stim.split(";")) - 1)
                t += 1.6
                at(t, f"HighResShot {RES} filename={d}/f_{n:03d}")
                n += 1
                t += 0.6
            t += 1.0
            continue
        if s.get("volley"):
            # 여덟 명이 함께 연타: 속성 볼트 여덟을 0.3초마다 6초(정상 속도). 쏘기 전 3초 · 쏘는 동안 4초의 GPU 시간(Grim.Perf.Sample → GrimPerf| 줄)
            at(t, "Grim.Perf.Sample volley_idle 3 0")
            t0 = t + 3.5
            for k in range(20):
                for i, spell in enumerate(VOLLEY_SPELLS):
                    at(t0 + k * 0.3, f"Grim.FX.Bolt {spell} 30 {-140 + i * 40} {130 + (k % 2) * 45} 0 0 190")
            at(t0 + 0.5, "Grim.Perf.Sample volley 4 0")       # 스크린숏(멈춤)이 섞이지 않게 찍기 전에 잰다
            at(t0 + 4.7, f"HighResShot {RES} filename={d}/f_000")
            at(t0 + 5.1, "viewmode shadercomplexity")
            at(t0 + 5.5, f"HighResShot {RES} filename={d}/f_001")
            at(t0 + 6.5, "viewmode lit")
            t = t0 + 9.0
            continue
        if s["kind"] == "timeline":
            for off, c in s["cmds"]:
                at(t + off, c)
            start, dt, count = s["shots"]
            for k in range(count):
                at(t + start + k * dt, f"HighResShot {RES} filename={d}/f_{k:03d}")
            t += max([o for o, _ in s["cmds"]] + [start + count * dt]) + 3.0
            continue
        if s["kind"] == "bolt":
            triggers = [(0.0, s.get("cmd") or f"Grim.FX.Bolt {s['spell']} {BOLT_FROM}")]
            phases = s.get("phases", BOLT_PHASES)
            slow_at = 0.0
        else:
            triggers = s["cmds"]
            phases = s["phases"]
            slow_at = s.get("slow_at", 0.0)
        first_slomo = phases[0][0]
        if slow_at <= 0:
            at(t, f"slomo {first_slomo}")
            t0 = t + 0.05
        else:
            t0 = t
        for off, c in triggers:
            at(t0 + off, c)
        cur = t0 + (slow_at if slow_at > 0 else 0.0)
        if slow_at > 0:
            at(cur, f"slomo {first_slomo}")
            cur += 0.05
        for pi, (sl, count, dt) in enumerate(phases):
            if pi > 0:
                at(cur, f"slomo {sl}")
            for _ in range(count):
                at(cur, f"HighResShot {RES} filename={d}/f_{n:03d}")
                n += 1
                cur += dt
        at(cur, "slomo 1")
        t = cur + 3.0
    at(t + 1.0, "quit")
    return cmds, t + 1.0


def exec_path(path):
    """「exec <파일>」 은 경로 앞에 ../../Binaries/ 를 붙인다(작업 폴더 = Engine/Binaries/Win64 → Engine/Binaries 기준) — 절대 경로가 안 먹어 상대 경로로."""
    engine_bin = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(UE))), "Binaries")
    return os.path.relpath(path, engine_bin).replace(os.sep, "/")


def capture(light, only):
    scenes = [s for s in SCENES if (s["id"] in only) if only] or [s for s in SCENES if not s.get("extra")]
    base = os.path.join(SAVED, light)
    os.makedirs(base, exist_ok=True)
    for s in scenes:
        d = frame_dir(light, s["id"])
        os.makedirs(d, exist_ok=True)
        for f in os.listdir(d):
            os.remove(os.path.join(d, f))
    cmds, total = build_commands(light, scenes)
    cmd_file = os.path.join(base, "cmds.txt")
    with open(cmd_file, "w", encoding="utf-8") as f:
        f.write("\n".join(cmds) + "\n")
    log = os.path.join(base, "capture.log")
    start_delay = 18  # 맵 · 셰이더가 뜰 때까지
    # 명령줄은 문자열로 — 목록으로 주면 파이썬이 「"-ExecCmds=…"」 처럼 통째로 따옴표를 쳐 언리얼이 값을 첫 칸에서 자른다.
    line = (f'"{UE}" "{os.path.join(ROOT, "Grimoire.uproject")}" {MAP} -game -GrimStartingSpells -nosound -unattended '
            f'-nosplash -nop4 -log -windowed -ResX=1280 -ResY=720 -RenderOffscreen -abslog="{log}" '
            f'-ExecCmds="Grim.At {start_delay} exec {exec_path(cmd_file)}"')
    proc = subprocess.Popen(line)
    print(f"[fx_showcase] {light}: {len(scenes)} 장면, 약 {start_delay + total:.0f} 초 (PID {proc.pid})", flush=True)
    deadline = time.time() + start_delay + total + 240
    while proc.poll() is None and time.time() < deadline:
        time.sleep(3)
    if proc.poll() is None:
        print(f"[fx_showcase] 시간 초과 — PID {proc.pid} 를 닫는다", flush=True)
        proc.kill()
    missing = 0
    for s in scenes:
        got = len([f for f in os.listdir(frame_dir(light, s["id"])) if f.lower().endswith(".png")])
        print(f"  {s['id']:14s} {got} 장")
        missing += got == 0
    with open(os.path.join(base, "scenes.json"), "w", encoding="utf-8") as f:
        json.dump([s["id"] for s in scenes], f)
    return 1 if missing else 0


def build_map():
    """L_FXShowcase 를 커맨드렛으로 만든다(build_fx_showcase_map.py)."""
    os.makedirs(SAVED, exist_ok=True)
    log = os.path.join(SAVED, "build_map.log")
    script = os.path.join(ROOT, "Scripts", "MagicFX", "build_fx_showcase_map.py")
    line = (f'"{UE}" "{os.path.join(ROOT, "Grimoire.uproject")}" -run=pythonscript -script="{script}" '
            f'-unattended -nop4 -nosplash -nullrhi -abslog="{log}"')
    proc = subprocess.Popen(line)
    print(f"[fx_showcase] 맵 만들기 (PID {proc.pid})", flush=True)
    try:
        proc.wait(timeout=900)
    except subprocess.TimeoutExpired:
        proc.kill()
        print("[fx_showcase] 맵 만들기 시간 초과")
        return 1
    ok = any("build_fx_showcase_map: saved" in l for l in open(log, encoding="utf-8", errors="replace"))
    print(f"[fx_showcase] 맵 만들기 exit={proc.returncode} saved={ok}")
    return 0 if ok else 1


def main():
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("buildmap")
    c = sub.add_parser("capture")
    c.add_argument("--light", choices=["bright", "dark"], default="bright")
    c.add_argument("--only", default="")
    c.add_argument("--dry", action="store_true", help="명령 파일만 출력")
    m = sub.add_parser("make")
    m.add_argument("--only", default="")
    a = p.parse_args()
    if a.cmd == "buildmap":
        return build_map()
    if a.cmd == "capture":
        only = [x for x in a.only.split(",") if x]
        if a.dry:
            cmds, total = build_commands(a.light, [s for s in SCENES if (s["id"] in only) if only] or [s for s in SCENES if not s.get("extra")])
            print("\n".join(cmds))
            print(f"# 합계 {total:.0f} 초, 명령 {len(cmds)}")
            return 0
        return capture(a.light, only)
    import fx_showcase_boards  # noqa: E402 — PIL 은 만들기 때만
    return fx_showcase_boards.make(SAVED, OUT, SCENES, [x for x in a.only.split(",") if x])


if __name__ == "__main__":
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    sys.exit(main())
