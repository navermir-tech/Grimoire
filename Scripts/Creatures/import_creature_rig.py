# 마법 생물 리깅 메시(Tripo 자동 리깅 → art/tools/blender_rig_cleanup.py)를 언리얼 스켈레탈 메시 · 스켈레톤 · 애님으로 가져온다
# — docs/art/creature-3d.md 「리깅 시범」. 재질은 같은 종의 MI_<종>(정적 메시와 같은 Tripo 텍스처 배치가 아니라 리토폴로지 뒤 새 UV 라
# 리깅 GLB 의 자체 재질 · 텍스처를 그대로 쓴다 — 지금은 시범).
#   $env:GRIM_RIG_GLB="C:\...\SK_BlackDog_walk.glb"; $env:GRIM_RIG_DEST="BlackDog/Rig"
#   UnrealEditor-Cmd.exe Grimoire.uproject -run=pythonscript -script="<경로>\Scripts\Creatures\import_creature_rig.py" -unattended -nop4 -nosplash -nullrhi
import os

import unreal

ROOT = "/Game/Grimoire/Creatures"
eal = unreal.EditorAssetLibrary


def log(msg):
    unreal.log(f"import_creature_rig: {msg}")


src = os.environ["GRIM_RIG_GLB"]
dest = f"{ROOT}/{os.environ['GRIM_RIG_DEST']}"
task = unreal.AssetImportTask()
task.set_editor_property("filename", src)
task.set_editor_property("destination_path", dest)
task.set_editor_property("automated", True)
task.set_editor_property("replace_existing", True)
task.set_editor_property("save", True)
unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
for p in task.get_editor_property("imported_object_paths"):
    a = unreal.load_asset(p)
    extra = ""
    if isinstance(a, unreal.SkeletalMesh):
        b = a.get_bounds()
        extra = f" 경계 반지름 {b.sphere_radius:.0f} · 상자 {b.box_extent}"
    elif isinstance(a, unreal.AnimSequence):
        extra = f" 길이 {a.get_play_length():.2f} s"
    log(f"{type(a).__name__} {p}{extra}")
for p in eal.list_assets(dest, recursive=True):
    log(f"자산 {p}")
unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
