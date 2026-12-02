# 마법탑 2a 곡면 시험 조각 둘째 판 재질(꾸밈) — 돌마다 색 · 색유리 · 물때 줄 데칼.
#   UnrealEditor-Cmd.exe Grimoire.uproject -run=pythonscript -script="<경로>\Scripts\Environment\make_tower_deco_materials.py" -unattended -nop4 -nosplash -nullrhi
# 앞서 make_ashlar_tile_material.py(타일 재질)를 돌린다. 텍스처는 art/tools/make_tower_deco_textures.py 가 만든다.
# - MI_GrimEnv_StoneTint: MI_GrimEnv_Stone 복사 + UseVertexColor 1(돌 색 = 텍스처 밝기 × 정점 RGB — kit_stone 돌 색 표) · 이끼 · 큰 무늬 · 밑동 때 세게
# - M_GrimEnv_StainedGlass(+ MI_): 반투명 · 양면 · 따뜻한 속빛(Q345 — 다 비치지 않게). 텍스처 A = 불투명도(납틀 1)
# - M_GrimEnv_StreakDecal(+ MI_ 물때 · MI_..Sea 바다 쪽 녹빛 얼룩): 지연 데칼, 마스크 × 양 = 불투명도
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
    unreal.log(f"make_tower_deco_materials: {msg}")


def import_tex(name, srgb=True, comp=None):
    task = unreal.AssetImportTask()
    task.set_editor_property("filename", os.path.join(ROOT, "art", "env", "materials", name + ".png"))
    task.set_editor_property("destination_path", TEX_DIR)
    task.set_editor_property("automated", True)
    task.set_editor_property("replace_existing", True)
    task.set_editor_property("save", False)
    tools.import_asset_tasks([task])
    t = unreal.load_asset(f"{TEX_DIR}/{name}")
    t.set_editor_property("srgb", srgb)
    if comp is not None:
        t.set_editor_property("compression_settings", comp)
    t.set_editor_property("lod_group", unreal.TextureGroup.TEXTUREGROUP_WORLD)
    eal.save_loaded_asset(t, False)
    return t


def fresh_material(name):
    path = f"{MAT_DIR}/{name}"
    if eal.does_asset_exist(path):
        m = eal.load_asset(path)
        mel.delete_all_material_expressions(m)
    else:
        m = tools.create_asset(name, MAT_DIR, unreal.Material, unreal.MaterialFactoryNew())
    return m


def expr(m, cls, x, y):
    return mel.create_material_expression(m, cls, x, y)


def scalar(m, name, v, x, y):
    e = expr(m, unreal.MaterialExpressionScalarParameter, x, y)
    e.set_editor_property("parameter_name", name)
    e.set_editor_property("default_value", v)
    return e


def vector(m, name, c, x, y):
    e = expr(m, unreal.MaterialExpressionVectorParameter, x, y)
    e.set_editor_property("parameter_name", name)
    e.set_editor_property("default_value", unreal.LinearColor(c[0], c[1], c[2], 1.0))
    return e


def mul(m, a, b, x, y, a_out="", b_out=""):
    e = expr(m, unreal.MaterialExpressionMultiply, x, y)
    mel.connect_material_expressions(a, a_out, e, "A")
    mel.connect_material_expressions(b, b_out, e, "B")
    return e


def tex_param(m, name, tex, sampler, x, y):
    e = expr(m, unreal.MaterialExpressionTextureSampleParameter2D, x, y)
    e.set_editor_property("parameter_name", name)
    e.set_editor_property("texture", tex)
    e.set_editor_property("sampler_type", sampler)
    return e


def instance(name, parent):
    path = f"{MAT_DIR}/{name}"
    mi = eal.load_asset(path) if eal.does_asset_exist(path) else tools.create_asset(name, MAT_DIR, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    mel.set_material_instance_parent(mi, parent)
    apply_style(mi, name)                       # 값은 tower_style.json 「materials」
    eal.save_loaded_asset(mi, False)
    return mi


# ── 돌마다 색 ──
p = f"{MAT_DIR}/MI_GrimEnv_StoneTint"
st = eal.load_asset(p) if eal.does_asset_exist(p) else eal.duplicate_asset(f"{MAT_DIR}/MI_GrimEnv_Stone", p)   # 지우지 않는다 — 없을 때만 만든다
apply_style(st, "MI_GrimEnv_StoneTint")
eal.save_loaded_asset(st, False)
log("MI_GrimEnv_StoneTint")

# ── 놋쇠 띠 룬(RuneBlue 와 같은 푸른 빛, 낮에 흰 점으로 튀지 않게 약하게) ──
p = f"{MAT_DIR}/MI_GrimEnv_RuneInlay"
ri = eal.load_asset(p) if eal.does_asset_exist(p) else eal.duplicate_asset(f"{MAT_DIR}/MI_GrimEnv_RuneBlue", p)
apply_style(ri, "MI_GrimEnv_RuneInlay")
eal.save_loaded_asset(ri, False)
log("MI_GrimEnv_RuneInlay")

# ── 색유리 ──
gtex = import_tex("T_GrimEnv_StainedGlass_BC", srgb=True, comp=unreal.TextureCompressionSettings.TC_DEFAULT)
m = fresh_material("M_GrimEnv_StainedGlass")
m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
m.set_editor_property("translucency_lighting_mode", unreal.TranslucencyLightingMode.TLM_SURFACE)
m.set_editor_property("two_sided", True)
t = tex_param(m, "GlassTex", gtex, unreal.MaterialSamplerType.SAMPLERTYPE_COLOR, -900, 0)
mel.connect_material_property(mul(m, t, scalar(m, "BaseDim", 0.45, -700, -120), -500, -100, a_out="RGB"), "", unreal.MaterialProperty.MP_BASE_COLOR)
glow = mul(m, mul(m, t, vector(m, "GlowColor", (1.0, 0.78, 0.5), -700, 120), -500, 120, a_out="RGB"), scalar(m, "GlowStrength", 0.8, -500, 240), -300, 160)
mel.connect_material_property(glow, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
op = expr(m, unreal.MaterialExpressionSaturate, -300, 320)
mel.connect_material_expressions(mul(m, t, scalar(m, "OpacityScale", 1.0, -700, 380), -500, 340, a_out="A"), "", op, "")
mel.connect_material_property(op, "", unreal.MaterialProperty.MP_OPACITY)
for prop, v, y in ((unreal.MaterialProperty.MP_ROUGHNESS, 0.15, 480), (unreal.MaterialProperty.MP_SPECULAR, 0.6, 560)):
    c = expr(m, unreal.MaterialExpressionConstant, -300, y)
    c.set_editor_property("r", v)
    mel.connect_material_property(c, "", prop)
mel.recompile_material(m)
eal.save_loaded_asset(m, False)
instance("MI_GrimEnv_StainedGlass", m)
log("M_GrimEnv_StainedGlass")

# ── 물때 줄 데칼 ──
stex = import_tex("T_GrimEnv_Streak_Mask", srgb=False, comp=unreal.TextureCompressionSettings.TC_GRAYSCALE)
m = fresh_material("M_GrimEnv_StreakDecal")
m.set_editor_property("material_domain", unreal.MaterialDomain.MD_DEFERRED_DECAL)
m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
# 데칼 UV: U = 상자 로컬 Z(위로 0 → 1), V = 로컬 Y — 텍스처를 그 꼴로 돌려 저장한다(make_tower_deco_textures.py)
t = tex_param(m, "StreakTex", stex, unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_GRAYSCALE, -900, 200)   # sRGB 끈 G8 은 Linear Grayscale(아니면 컴파일 실패 → 엔진 기본 데칼이 그려진다)
mel.connect_material_property(vector(m, "StreakColor", (0.13, 0.12, 0.10), -500, -100), "", unreal.MaterialProperty.MP_BASE_COLOR)
op = expr(m, unreal.MaterialExpressionSaturate, -300, 200)
mel.connect_material_expressions(mul(m, t, scalar(m, "Amount", 2.0, -700, 320), -500, 220, a_out="R"), "", op, "")
mel.connect_material_property(op, "", unreal.MaterialProperty.MP_OPACITY)
c = expr(m, unreal.MaterialExpressionConstant, -300, 400)
c.set_editor_property("r", 0.85)
mel.connect_material_property(c, "", unreal.MaterialProperty.MP_ROUGHNESS)
mel.recompile_material(m)
eal.save_loaded_asset(m, False)
instance("MI_GrimEnv_StreakDecal", m)
instance("MI_GrimEnv_StreakDecalSea", m)
log("M_GrimEnv_StreakDecal")
log("끝")
