# tower_style.json 「materials」 값만 재질 인스턴스에 넣는다(텍스처 · 재질 그래프는 안 건드린다 — 값을 고친 뒤 몇 초에 끝난다).
#   UnrealEditor-Cmd.exe Grimoire.uproject -run=pythonscript -script="<경로>\Scripts\Environment\apply_tower_style.py" -unattended -nop4 -nosplash -nullrhi
# 없는 인스턴스는 「_copy_of」 를 복사해 만든다. GRIM_STYLE_ONLY=<이름,이름> 이면 그것만.
import json
import os

import unreal

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
MAT_DIR = "/Game/Grimoire/Environment/Materials"
eal, mel = unreal.EditorAssetLibrary, unreal.MaterialEditingLibrary
STYLE = json.load(open(os.path.join(ROOT, "art", "tools", "tower_kit", "tower_style.json"), encoding="utf-8"))
ONLY = [x for x in os.environ.get("GRIM_STYLE_ONLY", "").split(",") if x]      # 비우면 전부
for name, vals in STYLE["materials"].items():
    if name.startswith("_") or (ONLY and name not in ONLY):
        continue
    p = f"{MAT_DIR}/{name}"
    if not eal.does_asset_exist(p):
        if "_copy_of" not in vals:
            unreal.log_warning(f"apply_tower_style: {name} 없음")
            continue
        eal.duplicate_asset(f"{MAT_DIR}/{vals['_copy_of']}", p)
    mi = eal.load_asset(p)
    for k, tex in vals.get("_textures", {}).items():          # 텍스처 매개변수 → 우리 텍스처 이름
        mel.set_material_instance_texture_parameter_value(mi, k, eal.load_asset(f"{MAT_DIR}/Textures/{tex}"))
    for k, v in vals.items():
        if k.startswith("_"):
            continue
        if isinstance(v, list):
            mel.set_material_instance_vector_parameter_value(mi, k, unreal.LinearColor(v[0], v[1], v[2], 1.0))
        else:
            mel.set_material_instance_scalar_parameter_value(mi, k, float(v))
    mel.update_material_instance(mi)
    eal.save_loaded_asset(mi, False)
    unreal.log(f"apply_tower_style: {name}")
