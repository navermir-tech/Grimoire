# 탑 실내 빛 다듬기(아트 톤 2차 5단계, 2026-12-01 — docs/art/art-tone-pass2.md 「5」): tower2_apply.py 가 놓은 빛(T2_Light_*)의 값만 맵에서 바꾼다.
# 스샷 모음에서 4층 내 방은 낮에도 캄캄했고(방 빛 8 cd 하나), 연금실은 빛 색(0.62, 1.0, 0.55)과 솥 불(0.5, 1.0, 0.35)로 방 전체가 초록으로 물들었다.
#   UnrealEditor-Cmd.exe Grimoire.uproject -run=pythonscript -script="<경로>\Scripts\Environment\tower_light_tune.py" -unattended -nop4 -nosplash -nullrhi
#   GRIM_LIGHT_REVERT=1 이면 처음 값(tower_light_tune_prev.json)으로.
# tower2_apply.py 를 다시 돌리면 빛이 처음 값으로 돌아오니 이것도 다시 돌린다(탑 파이프라인 끝 — docs/art/tower-interior.md).
import json
import os
import re

import unreal

HERE = os.path.dirname(os.path.abspath(__file__))
PREV = os.path.join(HERE, "tower_light_tune_prev.json")
REVERT = os.environ.get("GRIM_LIGHT_REVERT") == "1"
# (라벨 정규식, 세기 cd · 반경 cm · 색 — None 이면 그대로)
RULES = [
    (r"^T2_Light_F4_Room\d+$", 22.0, 1400.0, (1.0, 0.7, 0.42)),            # 내 방 · 견습생 방: 방 빛 8 → 22, 따뜻하게(방 빛이 있을 때)
    (r"^T2_Light_Candle_Room\d+_\d+$", 12.0, 1000.0, None),                 # 견습생 방은 벽 촛대 빛(4 cd · 5 m)만 있어 낮에도 캄캄했다 → 12 cd · 10 m
    (r"^T2_Light_Chandelier_Room\d+_\d+$", 26.0, 1300.0, None),
    (r"^T2_Light_F\d_(Archive|Gallery|Lounge|Storage|Workshop|CreatureRoom|Study)$", 14.0, 1200.0, None),   # 다른 어두운 방 8 → 14
    (r"^T2_Light_Chandelier_Alchemy_\d+$", 16.0, None, (1.0, 0.78, 0.5)),  # 연금실 샹들리에: 초록 → 따뜻한 호박빛
    (r"^T2_Light_Candle_Alchemy_\d+$", None, None, (1.0, 0.7, 0.42)),
    (r"^T2_Light_Cauldron_Fire$", 4.0, 500.0, (0.72, 1.0, 0.45)),          # 솥 불: 마법 초록은 남기되 약하게(6 → 4 cd, 700 → 500 cm)
]


def log(msg):
    unreal.log(f"light_tune: {msg}")


unreal.EditorLoadingAndSavingUtils.load_map("/Game/Grimoire/Maps/L_OpenBeta")
lights = [a for a in unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors() if a.get_actor_label().startswith("T2_Light_")]
prev = json.load(open(PREV, encoding="utf-8")) if os.path.exists(PREV) else {}
changed = []
for a in lights:
    lab = a.get_actor_label()
    c = a.get_component_by_class(unreal.PointLightComponent)
    if c is None:
        continue
    if REVERT:
        if lab in prev:
            i, r, col = prev[lab]
            a.modify()
            c.modify()
            c.set_intensity(i)
            c.set_attenuation_radius(r)
            c.set_light_color(unreal.LinearColor(*col))
            changed.append(lab)
        continue
    for pat, inten, rad, col in RULES:
        if not re.match(pat, lab):
            continue
        lc = c.get_editor_property("light_color")
        prev.setdefault(lab, [c.get_editor_property("intensity"), c.get_editor_property("attenuation_radius"), [lc.r / 255.0, lc.g / 255.0, lc.b / 255.0, 1.0]])
        a.modify()
        c.modify()
        if inten is not None:
            c.set_intensity(inten)
        if rad is not None:
            c.set_attenuation_radius(rad)
        if col is not None:
            c.set_light_color(unreal.LinearColor(col[0], col[1], col[2], 1.0))
        changed.append(lab)
        break
if REVERT:
    if os.path.exists(PREV):
        os.remove(PREV)
else:
    json.dump(prev, open(PREV, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
if not unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True):
    raise RuntimeError("저장 실패")
log(f"{'되돌림' if REVERT else '바꿈'} {len(changed)}: {changed}")
