# D33 사과나무 열매 에셋(docs/systems/meadow-dressing.md 「사과나무」) — 초원 꾸밈 에셋 전부를 다시 들이지 않고 이것만.
#
#   "C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b --factory-startup -P art/tools/blender_meadow_kit.py -- Saved/MeadowKit
#   & "C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe" "$PWD\Grimoire.uproject" `
#     -run=pythonscript -script="$PWD\Scripts\Dressing\make_apple_assets.py" -unattended -nop4 -nosplash -AllowCommandletRendering
#
# 만드는 것: SM_Meadow_AppleCluster(블렌더 FBX — 나무 SM_Tree_Broadleaf_2 × 0.6 갓 겉의 사과 22 개) · MI_Meadow_Apple(M_Meadow_Painted 색만).
# make_meadow_assets.py 도 같은 둘을 만든다(전부 다시 돌릴 때). 값은 두 파일이 같아야 한다.
import os

import unreal

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT_DIR = os.path.abspath(os.path.join(HERE, "..", ".."))
KIT_DIR = os.path.join(ROOT_DIR, "Saved", "MeadowKit")
MESH_DIR = "/Game/Grimoire/Dressing/Meshes"
MAT_DIR = "/Game/Grimoire/Dressing/Materials"
NAME = "SM_Meadow_AppleCluster"
MAT = "MI_Meadow_Apple"
APPLE_COLOR = (0.62, 0.05, 0.03)

eal = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary
asset_tools = unreal.AssetToolsHelpers.get_asset_tools()


def log(msg):
    unreal.log_warning(f"make_apple_assets: {msg}")


def make_material():
    painted = unreal.load_asset(f"{MAT_DIR}/M_Meadow_Painted")
    if painted is None:
        raise RuntimeError("M_Meadow_Painted 가 없다 — make_meadow_assets.py 를 먼저")
    path = f"{MAT_DIR}/{MAT}"
    inst = eal.load_asset(path) if eal.does_asset_exist(path) else asset_tools.create_asset(
        MAT, MAT_DIR, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    mel.set_material_instance_parent(inst, painted)
    mel.set_material_instance_vector_parameter_value(inst, "Color", unreal.LinearColor(*APPLE_COLOR, 1.0))
    mel.set_material_instance_scalar_parameter_value(inst, "Roughness", 0.55)
    eal.save_loaded_asset(inst)
    return inst


def import_mesh(material):
    fbx = os.path.join(KIT_DIR, NAME + ".fbx")
    if not os.path.exists(fbx):
        raise RuntimeError(f"{fbx} 가 없다 — 먼저 블렌더로 art/tools/blender_meadow_kit.py")
    t = unreal.AssetImportTask()
    t.set_editor_property("filename", fbx)
    t.set_editor_property("destination_path", MESH_DIR)
    t.set_editor_property("destination_name", NAME)
    t.set_editor_property("replace_existing", True)
    t.set_editor_property("automated", True)
    t.set_editor_property("save", False)
    asset_tools.import_asset_tasks([t])
    mesh = eal.load_asset(f"{MESH_DIR}/{NAME}")
    if not isinstance(mesh, unreal.StaticMesh):
        raise RuntimeError("메시를 못 들여옴")
    mesh.set_material(0, material)
    unreal.EditorStaticMeshLibrary.remove_collisions(mesh)
    nanite = mesh.get_editor_property("nanite_settings")
    nanite.set_editor_property("enabled", False)
    mesh.set_editor_property("nanite_settings", nanite)
    eal.save_loaded_asset(mesh)
    # FBX 가 같이 만든 빈 재질(칸 이름 「Apple」) 지우기
    for asset_path in eal.list_assets(MESH_DIR, False, False):
        asset = eal.load_asset(asset_path)
        if isinstance(asset, (unreal.Material, unreal.MaterialInstance, unreal.Texture)):
            eal.delete_asset(asset_path.split(".")[0])
    b = mesh.get_bounds()
    log(f"{NAME} 크기(cm) {2 * b.box_extent.x:.0f}×{2 * b.box_extent.y:.0f}×{2 * b.box_extent.z:.0f} · 재질 {mesh.get_material(0).get_name()}")


import_mesh(make_material())
log("done")
