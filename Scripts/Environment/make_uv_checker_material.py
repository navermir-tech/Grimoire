# UV 검사용 체커 재질(M_Grim_UVChecker) — 키트 메시의 UV 가 고르게 놓였는지 근접 그림으로 본다(docs/art/tower-redesign.md 「UV 늘어남」).
#   UnrealEditor-Cmd.exe Grimoire.uproject -run=pythonscript -script="<경로>\Scripts\Environment\make_uv_checker_material.py" -unattended -nop4 -nosplash -nullrhi
# 텍스처 art/env/dev/T_Grim_UVChecker.png(8 × 8 칸 + 칸마다 동그라미 — 늘어나면 타원으로 보인다). 키트 1 UV = 2 m 라 한 칸 25 cm.
# 레벨에 놓지 않는다 — tower3_shots.py 가 근접 그림을 찍을 때만 잠깐 덮어씌운다(맵 저장 없음).
import os

import unreal

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
DIR = "/Game/Grimoire/Environment/Materials/Dev"
eal = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary
tools = unreal.AssetToolsHelpers.get_asset_tools()

task = unreal.AssetImportTask()
task.set_editor_property("filename", os.path.join(ROOT, "art", "env", "dev", "T_Grim_UVChecker.png"))
task.set_editor_property("destination_path", DIR)
task.set_editor_property("automated", True)
task.set_editor_property("replace_existing", True)
task.set_editor_property("save", True)
tools.import_asset_tasks([task])
tex = unreal.load_asset(f"{DIR}/T_Grim_UVChecker")
path = f"{DIR}/M_Grim_UVChecker"
m = eal.load_asset(path) if eal.does_asset_exist(path) else tools.create_asset("M_Grim_UVChecker", DIR, unreal.Material, unreal.MaterialFactoryNew())
mel.delete_all_material_expressions(m)
tc = mel.create_material_expression(m, unreal.MaterialExpressionTextureCoordinate, -700, 0)
sc = mel.create_material_expression(m, unreal.MaterialExpressionScalarParameter, -700, 140)
sc.set_editor_property("parameter_name", "UVScale")
sc.set_editor_property("default_value", 1.0)
mul = mel.create_material_expression(m, unreal.MaterialExpressionMultiply, -500, 40)
mel.connect_material_expressions(tc, "", mul, "A")
mel.connect_material_expressions(sc, "", mul, "B")
ts = mel.create_material_expression(m, unreal.MaterialExpressionTextureSample, -300, 0)
ts.set_editor_property("texture", tex)
mel.connect_material_expressions(mul, "", ts, "UVs")
mel.connect_material_property(ts, "RGB", unreal.MaterialProperty.MP_BASE_COLOR)
r = mel.create_material_expression(m, unreal.MaterialExpressionConstant, -300, 260)
r.set_editor_property("r", 0.8)
mel.connect_material_property(r, "", unreal.MaterialProperty.MP_ROUGHNESS)
mel.recompile_material(m)
eal.save_loaded_asset(m, False)
unreal.log("make_uv_checker_material: 끝")
