# 마법탑 위 몸 타일 마름돌 재질(MI_GrimEnv_AshlarTile — 2a 곡면 시험 조각, Q325 잠정).
#   UnrealEditor-Cmd.exe Grimoire.uproject -run=pythonscript -script="<경로>\Scripts\Environment\make_ashlar_tile_material.py" -unattended -nop4 -nosplash -nullrhi
# 텍스처 art/env/materials/T_GrimEnv_AshlarTile_{BC,N,ORM}.png(굽기 art/tools/blender_ashlar_tile.py → art/tools/make_ashlar_tile_textures.py) 를 가져와
# MI_GrimEnv_Stone(겉켜 메시와 같은 돌)을 부모 · 값 그대로 복사하고 텍스처 셋만 바꾼다. 셸 UV 1 = 2 m → 타일 10 m = UVScale 0.2(굽기는 8 m — 고르게 늘림), 스캔 결 0.5 m = ScanTiles 20.
import os

import unreal

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
MAT_DIR = "/Game/Grimoire/Environment/Materials"
TEX_DIR = MAT_DIR + "/Textures"
eal = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary
tools = unreal.AssetToolsHelpers.get_asset_tools()


def log(msg):
    unreal.log(f"make_ashlar_tile_material: {msg}")


tex = {}
for suf in ("BC", "N", "ORM"):
    name = f"T_GrimEnv_AshlarTile_{suf}"
    task = unreal.AssetImportTask()
    task.set_editor_property("filename", os.path.join(ROOT, "art", "env", "materials", name + ".png"))
    task.set_editor_property("destination_path", TEX_DIR)
    task.set_editor_property("automated", True)
    task.set_editor_property("replace_existing", True)
    task.set_editor_property("save", False)
    tools.import_asset_tasks([task])
    t = unreal.load_asset(f"{TEX_DIR}/{name}")
    if suf == "N":
        t.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_NORMALMAP)
        t.set_editor_property("srgb", False)
        t.set_editor_property("flip_green_channel", True)    # 블렌더 접선 노멀은 OpenGL(+Y)
    elif suf == "ORM":
        t.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_MASKS)
        t.set_editor_property("srgb", False)
    t.set_editor_property("lod_group", unreal.TextureGroup.TEXTUREGROUP_WORLD)
    eal.save_loaded_asset(t, False)
    tex[suf] = t
path = f"{MAT_DIR}/MI_GrimEnv_AshlarTile"
if eal.does_asset_exist(path):
    eal.delete_asset(path)
mi = eal.duplicate_asset(f"{MAT_DIR}/MI_GrimEnv_Stone", path)
mel.set_material_instance_texture_parameter_value(mi, "BaseColorTex", tex["BC"])
mel.set_material_instance_texture_parameter_value(mi, "NormalTex", tex["N"])
mel.set_material_instance_texture_parameter_value(mi, "ORMTex", tex["ORM"])
mel.set_material_instance_scalar_parameter_value(mi, "UVScale", 0.2)      # 2a 둘째 판: 8 m 로 구운 타일을 10 m 로 늘려 깐다(켜 0.71 m · 돌 1.1 ~ 3.8 m — 「멀리서 벽돌 탑」 고침)
mel.set_material_instance_scalar_parameter_value(mi, "ScanTiles", 20.0)   # 스캔 결은 그대로 0.5 m(UVScale × ScanTiles = 4)
mel.set_material_instance_scalar_parameter_value(mi, "NormalStrength", 1.0)
mel.set_material_instance_scalar_parameter_value(mi, "VariationAmount", 0.0)   # 돌마다 변이는 텍스처(ID)에 — 셸 정점 색은 하나
mel.set_material_instance_scalar_parameter_value(mi, "MacroStrength", 0.55)    # 2a 둘째 판: 8 m 타일 되풀이를 큰 무늬(월드 18 m)로 가린다 — 겉켜 MI_GrimEnv_StoneTint 와 같은 값
mel.set_material_instance_scalar_parameter_value(mi, "MossAmount", 1.0)
eal.save_loaded_asset(mi, False)
log(f"끝 — {path}")
