# 젬냥 결정 빛(Q355) — 몸 재질에 `CrystalGlow`(벡터 — 기분 색)를 더한다. docs/systems/companion 「결정 빛」.
#
# 결정 고리 · 매달린 구슬은 색 텍스처에만 그려져 있어 마스크 텍스처를 따로 굽는다(bake_gemew_crystal_mask.py — 메시 목 둘레의 매끈한 면):
#   T_Gemew_CrystalMask  R = 결정(1) · 털(0), G = 둘레로 넓게 번진 값
#   발광 = CrystalGlow × CrystalGlowStrength × 결정 밝기(기본색 회색조) × (R + G × CrystalSpill)
# 색은 기분 색이 정하고(기본색에 곱하지 않음 — 분홍 결정 위에서도 여덟 색이 갈리게), 결정 면의 명암만 기본색에서 가져온다.
# 노드는 바탕 재질(MI_Gemew_Body_Rig 의 부모)에 한 번만 만들고, 수치는 MI_Gemew_Body_Rig 에 덮어 쓴다 — 다시 돌리면 수치만 바뀐다.
#
# 실행(에디터를 닫고, 저장소 루트에서 — 먼저 python Scripts/Companion/bake_gemew_crystal_mask.py):
#   & "C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe" "$PWD\Grimoire.uproject" -run=pythonscript -script="$PWD\Scripts\Companion\make_gemew_crystal.py" -unattended -nop4 -nosplash -nullrhi
import os
import unreal

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
MI_PATH = "/Game/Grimoire/Creatures/Gemew/Rig/MI_Gemew_Body_Rig"
TEX_DIR = "/Game/Grimoire/Creatures/Gemew"
TEX_NAME = "T_Gemew_CrystalMask"
MASK_PNG = os.path.join(ROOT, "Saved", "GemewCrystalMask", "T_Gemew_CrystalMask.png")
# MI 에 덮어 쓸 수치(바탕 재질 기본값과 같게 만든다)
SCALARS = {
    "CrystalGlowStrength": 0.7,  # 발광 세기(기분 색 × 결정 밝기 × 이것)
    "CrystalSpill": 0.05,        # 둘레 털에 번진 듯한 물듦(G × 이것)
}
GLOW_DEFAULT = unreal.LinearColor(1.0, 0.72, 0.78, 1.0)  # 기분 색이 칠해지기 전(평온)

MEL = unreal.MaterialEditingLibrary
eal = unreal.EditorAssetLibrary


def log(text):
    unreal.log(f"make_gemew_crystal: {text}")


def import_mask():
    if not os.path.exists(MASK_PNG):
        raise RuntimeError(f"마스크 없음 {MASK_PNG} — 먼저 bake_gemew_crystal_mask.py")
    task = unreal.AssetImportTask()
    task.filename = MASK_PNG
    task.destination_path = TEX_DIR
    task.destination_name = TEX_NAME
    task.replace_existing = True
    task.automated = True
    task.save = False
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    tex = eal.load_asset(f"{TEX_DIR}/{TEX_NAME}")
    tex.set_editor_property("srgb", False)
    tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_MASKS)
    eal.save_loaded_asset(tex, False)
    log(f"마스크 가져옴 {TEX_DIR}/{TEX_NAME}")
    return tex


def node(mat, cls, x, y):
    return MEL.create_material_expression(mat, cls, x, y)


def scalar(mat, name, value, x, y):
    e = node(mat, unreal.MaterialExpressionScalarParameter, x, y)
    e.set_editor_property("parameter_name", name)
    e.set_editor_property("default_value", value)
    e.set_editor_property("group", "Crystal")
    return e


def binop(mat, cls, a, b, x, y, a_out="", b_out=""):
    e = node(mat, cls, x, y)
    MEL.connect_material_expressions(a, a_out, e, "A")
    MEL.connect_material_expressions(b, b_out, e, "B")
    return e


def mask(mat, src, r, g, b, x, y, src_out=""):
    e = node(mat, unreal.MaterialExpressionComponentMask, x, y)
    for k, on in (("r", r), ("g", g), ("b", b), ("a", False)):
        e.set_editor_property(k, on)
    MEL.connect_material_expressions(src, src_out, e, "")
    return e


def build(mat, tex):
    base = MEL.get_material_property_input_node(mat, unreal.MaterialProperty.MP_BASE_COLOR)
    base_out = MEL.get_material_property_input_node_output_name(mat, unreal.MaterialProperty.MP_BASE_COLOR)
    emis = MEL.get_material_property_input_node(mat, unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    emis_out = MEL.get_material_property_input_node_output_name(mat, unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    if not base:
        raise RuntimeError("기본색 입력이 없다")
    X, Y = -1400, 900
    t = node(mat, unreal.MaterialExpressionTextureSampleParameter2D, X, Y)
    t.set_editor_property("parameter_name", "CrystalMask")
    t.set_editor_property("texture", tex)
    t.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_MASKS)
    t.set_editor_property("group", "Crystal")
    r = mask(mat, t, True, False, False, X + 260, Y)
    g = mask(mat, t, False, True, False, X + 260, Y + 120)
    spill = scalar(mat, "CrystalSpill", SCALARS["CrystalSpill"], X + 260, Y + 220)
    gs = binop(mat, unreal.MaterialExpressionMultiply, g, spill, X + 440, Y + 140)
    m = binop(mat, unreal.MaterialExpressionAdd, r, gs, X + 620, Y + 60)
    # 결정 밝기 = 기본색 회색조(면의 명암만)
    rgb = mask(mat, base, True, True, True, X, Y + 420, base_out)
    lum = node(mat, unreal.MaterialExpressionDesaturation, X + 200, Y + 420)
    MEL.connect_material_expressions(rgb, "", lum, "")
    glow = node(mat, unreal.MaterialExpressionVectorParameter, X + 200, Y + 560)
    glow.set_editor_property("parameter_name", "CrystalGlow")
    glow.set_editor_property("default_value", GLOW_DEFAULT)
    glow.set_editor_property("group", "Crystal")
    glow3 = mask(mat, glow, True, True, True, X + 400, Y + 560)
    strength = scalar(mat, "CrystalGlowStrength", SCALARS["CrystalGlowStrength"], X + 400, Y + 680)
    a = binop(mat, unreal.MaterialExpressionMultiply, glow3, lum, X + 600, Y + 480)
    b = binop(mat, unreal.MaterialExpressionMultiply, a, strength, X + 780, Y + 520)
    out = binop(mat, unreal.MaterialExpressionMultiply, b, m, X + 960, Y + 300)
    if emis:
        out = binop(mat, unreal.MaterialExpressionAdd, emis, out, X + 1140, Y + 200, a_out=emis_out)
    MEL.connect_material_property(out, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    MEL.recompile_material(mat)
    log(f"노드 더함 — {mat.get_path_name()}")


def main():
    mi = eal.load_asset(MI_PATH)
    if not mi:
        raise RuntimeError(f"없음 {MI_PATH}")
    parent = mi.get_editor_property("parent")
    while isinstance(parent, unreal.MaterialInstance):
        parent = parent.get_editor_property("parent")
    log(f"MI {MI_PATH} → 바탕 {parent.get_path_name()}")
    tex = import_mask()
    names = [str(n) for n in MEL.get_vector_parameter_names(parent)]
    if "CrystalGlow" not in names:
        build(parent, tex)
        eal.save_loaded_asset(parent, False)
    for name, value in SCALARS.items():
        MEL.set_material_instance_scalar_parameter_value(mi, name, value)
    MEL.update_material_instance(mi)
    eal.save_loaded_asset(mi, False)
    log("MI 수치 저장 " + ", ".join(f"{k}={v}" for k, v in SCALARS.items()))


main()
