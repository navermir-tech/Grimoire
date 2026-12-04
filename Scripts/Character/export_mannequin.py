# 마네킹(체형 A = Manny, 체형 B = Quinn)을 FBX 로 내보낸다 — 옷 조각을 맞추고 가중치를 옮길 때 블렌더가 읽는 기준 몸(docs/systems/customization.md 「아트 파이프라인」).
# 에픽 마네킹 메시라 저장소 밖에만 둔다: $env:GRIM_MANNEQUIN_DIR(기본 C:/Dev/Grimoire-local/mannequin). 저장소에 커밋하지 않는다.
# 확인용 자세(가만히 · 달리기 · 시전)는 애님 FBX 로 함께 내보낸다.
#
# 스켈레탈 메시 FBX 내보내기는 렌더 메시를 읽어 -nullrhi 에서 죽는다 → -Rhi.
#   powershell -File Scripts\Character\run_unreal.ps1 -Script Scripts\Character\export_mannequin.py -Tag export_mannequin -Rhi
import os

import unreal

OUT = os.environ.get("GRIM_MANNEQUIN_DIR", "C:/Dev/Grimoire-local/mannequin")
MESHES = {
    "SKM_Manny": "/Game/Characters/Mannequins/Meshes/SKM_Manny_Simple",
    "SKM_Quinn": "/Game/Characters/Mannequins/Meshes/SKM_Quinn_Simple",
}
ANIM_ROOT = "/Game/Characters/Mannequins/Anims"
eal = unreal.EditorAssetLibrary


def log(msg):
    unreal.log(f"export_mannequin: {msg}")


def export(asset, name):
    path = os.path.join(OUT, name + ".fbx").replace("\\", "/")
    options = unreal.FbxExportOption()
    options.set_editor_property("level_of_detail", False)
    options.set_editor_property("collision", False)
    options.set_editor_property("ascii", False)
    options.set_editor_property("bake_material_inputs", unreal.FbxMaterialBakeMode.DISABLED)
    task = unreal.AssetExportTask()
    task.set_editor_property("object", asset)
    task.set_editor_property("filename", path)
    task.set_editor_property("automated", True)
    task.set_editor_property("prompt", False)
    task.set_editor_property("replace_identical", True)
    task.set_editor_property("options", options)
    ok = unreal.Exporter.run_asset_export_task(task)
    log(f"{'OK' if ok else 'FAIL'} {name} → {path}")


os.makedirs(OUT, exist_ok=True)
for name, path in MESHES.items():
    mesh = eal.load_asset(path)
    if mesh is None:
        log(f"FAIL 없음 {path}")
        continue
    export(mesh, name)

for path in eal.list_assets(ANIM_ROOT, recursive=True):
    asset = eal.load_asset(path)
    if isinstance(asset, unreal.AnimSequence):
        log(f"애님 {path} {asset.get_play_length():.2f}s")
        if asset.get_name() in ("MM_Idle", "MF_Unarmed_Jog_Fwd", "MM_Attack_01"):
            export(asset, asset.get_name())
log("끝")
