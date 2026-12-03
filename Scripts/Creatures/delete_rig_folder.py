# 리깅 몸 가져오기 폴더를 지운다 — 뼈 위계가 달라져 「기존 스켈레톤과 본 트리를 병합할 수 없습니다」가 날 때(import_rig_bodies.ps1 -Clean).
# 예: 불씨여우 새 Rigify 맞춤 — 옛 GLB 에는 무게 없는 정점 때문에 블렌더가 넣은 neutral_bone 이 있었고 새 판에는 없다.
#   $env:GRIM_RIG_DELETE = "/Game/Grimoire/Creatures/FoxfireFox/Rig/SK_FoxfireFox_set;…"
#   UnrealEditor-Cmd.exe Grimoire.uproject -run=pythonscript -script="<경로>\Scripts\Creatures\delete_rig_folder.py" -unattended -nop4 -nosplash -nullrhi
import os

import unreal

eal = unreal.EditorAssetLibrary
for d in [x for x in os.environ.get("GRIM_RIG_DELETE", "").split(";") if x]:
    # 정적 메시 가져오기 폴더(<종>/SM_<종> — StaticMeshes · Textures)도 받는다: 새 메시로 바꿀 때 먼저 지우고 import_creature_mesh.py 로 다시 가져온다(creature-3d.md 「새 3판」)
    if not d.startswith("/Game/Grimoire/Creatures/") or ("/Rig/" not in d and "/SM_" not in d):
        unreal.log_warning(f"delete_rig_folder: 리깅 · 정적 메시 폴더가 아니라 건너뜀 {d}")
        continue
    if eal.does_directory_exist(d):
        ok = eal.delete_directory(d)
        unreal.log(f"delete_rig_folder: {d} 지움 {ok}")
    else:
        unreal.log(f"delete_rig_folder: {d} 없음")
