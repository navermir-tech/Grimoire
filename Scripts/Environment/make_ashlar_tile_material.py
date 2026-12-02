# 마법탑 위 몸 타일 마름돌 재질(MI_GrimEnv_AshlarTile — 2a 곡면 시험 조각, Q325 잠정).
#   UnrealEditor-Cmd.exe Grimoire.uproject -run=pythonscript -script="<경로>\Scripts\Environment\make_ashlar_tile_material.py" -unattended -nop4 -nosplash -nullrhi
# 텍스처 art/env/materials/T_GrimEnv_AshlarTile_{BC,N,ORM}.png(굽기 art/tools/blender_ashlar_tile.py → art/tools/make_ashlar_tile_textures.py) 를 가져와
# MI_GrimEnv_Stone(겉켜 메시와 같은 돌)을 부모 · 값 그대로 복사하고 텍스처 셋만 바꾼다. 셸 UV 1 = 2 m → 타일 10 m = UVScale 0.2(굽기는 8 m — 고르게 늘림), 스캔 결 0.5 m = ScanTiles 20.
import json
import os

import unreal

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
MAT_DIR = "/Game/Grimoire/Environment/Materials"
TEX_DIR = MAT_DIR + "/Textures"
eal = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary
tools = unreal.AssetToolsHelpers.get_asset_tools()


STYLE = json.load(open(os.path.join(ROOT, "art", "tools", "tower_kit", "tower_style.json"), encoding="utf-8"))   # 재질 값의 정본(docs 「바꾸는 곳 표」)


def apply_style(mi, name):
    """tower_style.json 「materials」[name] 값을 재질 인스턴스에 넣는다(수 = 스칼라, [R, G, B] = 색). 표에 없는 값은 건드리지 않는다"""
    for k, v in STYLE["materials"].get(name, {}).items():
        if k.startswith("_"):
            continue
        if isinstance(v, list):
            mel.set_material_instance_vector_parameter_value(mi, k, unreal.LinearColor(v[0], v[1], v[2], 1.0))
        else:
            mel.set_material_instance_scalar_parameter_value(mi, k, float(v))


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
# 지우지 않는다(Q325 — 손으로 고친 값 · 참조를 지킨다). 없을 때만 MI_GrimEnv_Stone 을 복사해 만들고, 값은 tower_style.json 에서
mi = eal.load_asset(path) if eal.does_asset_exist(path) else eal.duplicate_asset(f"{MAT_DIR}/MI_GrimEnv_Stone", path)
mel.set_material_instance_texture_parameter_value(mi, "BaseColorTex", tex["BC"])
mel.set_material_instance_texture_parameter_value(mi, "NormalTex", tex["N"])
mel.set_material_instance_texture_parameter_value(mi, "ORMTex", tex["ORM"])
apply_style(mi, "MI_GrimEnv_AshlarTile")     # UVScale 0.2(8 m 굽기 → 10 m) · ScanTiles · Tint · 이끼 · 큰 무늬 — 값은 tower_style.json
eal.save_loaded_asset(mi, False)
log(f"끝 — {path}")
