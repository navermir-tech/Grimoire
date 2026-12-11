# L_OpenBeta 의 숨긴 걷기 충돌(YardFix_*) 액터와 그 외부 액터 패키지 — 고침을 다시 돌린 뒤 옛 파일이 남아 겹치지 않는지. 맵 저장 없음.
#   UnrealEditor-Cmd.exe Grimoire.uproject -run=pythonscript -script="<경로>\Scripts\QA\list_yardfix.py" -unattended -nop4 -nosplash -nullrhi
import unreal

unreal.EditorLoadingAndSavingUtils.load_map("/Game/Grimoire/Maps/L_OpenBeta")
wpbl = unreal.WorldPartitionBlueprintLibrary
descs = wpbl.get_actor_descs()
descs = descs[1] if isinstance(descs, tuple) else descs
n = 0
for d in descs:
    lab = str(d.label) if hasattr(d, "label") else ""
    if lab.startswith("YardFix_"):
        n += 1
        unreal.log(f"yardfix_list: 설명 {lab} | {d.actor_package if hasattr(d, 'actor_package') else ''} | {d.guid}")
wpbl.load_actors([d.guid for d in descs])
for a in unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors():
    if a and a.get_actor_label().startswith("YardFix_"):
        unreal.log(f"yardfix_list: 액터 {a.get_actor_label()} | {a.get_outermost().get_name()}")
unreal.log(f"yardfix_list: 설명 수 {n}")
