# 자체 꽃 재질 M_GrimFlower(Q205, 2026-12-01 — docs/art/tower-surroundings.md 「꽃 색」).
#
#   python Scripts/Dressing/make_flower_zone_map.py      (색 지도 PNG — 먼저)
#   UnrealEditor-Cmd.exe Grimoire.uproject -run=pythonscript -script="<경로>\Scripts\Dressing\make_flower_material.py" -unattended -nop4 -nosplash -nullrhi
#
# 왜: StyleHex 꽃 재질의 Custom Color 는 꽃잎을 물들이지 못했다(색 꽃밭 D27 이 모두 연보라, 시든 들꽃 D03 이 갈색이 안 남).
# 어떻게: 팩 꽃 아틀라스(T_Flower_Atlas_BC)는 위 줄(V < 0.28)에 꽃송이 셋, 아래에 잎(흰색)이 있다 → UV 줄로 꽃잎을 고른다.
#   꽃잎 = 꽃잎 밝기 × (구역 색 지도 또는 PetalColor), 잎 = 밝기 × LeafColor, Wilt(0~1) 가 둘 다 마른 색으로. 바람은 높이에 비례한 흔들림(WPO).
# 만드는 것(/Game/Grimoire/Dressing/Materials):
#   M_GrimFlower · T_GrimFlower_ZoneMap(art/env/materials) · MI_Meadow_Flower_<색>(부모를 이것으로 — 이름 그대로라 폴리지 타입은 안 바뀐다)
#   MI_Meadow_Wilted(Wilt 1) · MI_Meadow_Bloom(D03 이 핀 모습 — 구역 색) · MI_Grim_FlowerZone(색 지도로 — 탑 뜰 · 하나로 합친 꽃 폴리지) · MI_Grim_FlowerMana(빛나는 꽃)
# make_meadow_assets.py 도 꽃 인스턴스를 이 모듈의 build() 로 만든다(값의 정본은 이 파일).
import json
import os

import unreal

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
MAT_DIR = "/Game/Grimoire/Dressing/Materials"
TEX_DIR = "/Game/Grimoire/Dressing/Textures"
ZONE_PNG = os.path.join(ROOT, "art", "env", "materials", "T_GrimFlower_ZoneMap.png")
LAYOUT = os.path.join(ROOT, "Scripts", "Terrain", "openbeta_layout.json")
SHF = "/Game/StyleHex_Studio/Free_Packs/FREE_Stylized_Forest_Sample"
ATLAS_BC = f"{SHF}/Textures/Foliage/T_Flower_Atlas_BC"
ATLAS_OP = f"{SHF}/Textures/Foliage/T_Flower_Atlas_Opacity"

# 꽃잎 색(선형) — make_flower_zone_map.py 의 COLORS 와 같다
PETALS = {"Pink": (0.95, 0.55, 0.70), "White": (0.98, 0.96, 0.90), "Yellow": (1.0, 0.82, 0.30), "Blue": (0.45, 0.65, 1.0), "Violet": (0.52, 0.30, 0.95)}

eal = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary
asset_tools = unreal.AssetToolsHelpers.get_asset_tools()


def log(msg):
    unreal.log(f"make_flower_material: {msg}")


def _expr(m, cls, x, y):
    return mel.create_material_expression(m, cls, x, y)


def _connect(a, a_out, b, b_in):
    mel.connect_material_expressions(a, a_out, b, b_in)


def _scalar(m, name, v, x, y):
    n = _expr(m, unreal.MaterialExpressionScalarParameter, x, y)
    n.set_editor_property("parameter_name", name)
    n.set_editor_property("default_value", v)
    n.set_editor_property("group", "Grim Flower")
    return n


def _vector(m, name, rgb, x, y):
    n = _expr(m, unreal.MaterialExpressionVectorParameter, x, y)
    n.set_editor_property("parameter_name", name)
    n.set_editor_property("default_value", unreal.LinearColor(rgb[0], rgb[1], rgb[2], 1.0))
    n.set_editor_property("group", "Grim Flower")
    return n


def _const(m, v, x, y):
    n = _expr(m, unreal.MaterialExpressionConstant, x, y)
    n.set_editor_property("r", v)
    return n


def _bin(m, cls, a, b, x, y, a_out="", b_out=""):
    n = _expr(m, cls, x, y)
    _connect(a, a_out, n, "A")
    _connect(b, b_out, n, "B")
    return n


def _mask(m, src, chans, x, y, out=""):
    n = _expr(m, unreal.MaterialExpressionComponentMask, x, y)
    for c in "rgba":
        n.set_editor_property(c, c in chans)
    _connect(src, out, n, "")
    return n


def _lerp(m, a, b, alpha, x, y):
    n = _expr(m, unreal.MaterialExpressionLinearInterpolate, x, y)
    _connect(a, "", n, "A")
    _connect(b, "", n, "B")
    _connect(alpha, "", n, "Alpha")
    return n


def _sat(m, src, x, y):
    n = _expr(m, unreal.MaterialExpressionSaturate, x, y)
    _connect(src, "", n, "")
    return n


def sampler_for(tex):
    """텍스처 설정에 맞는 샘플러(어긋나면 재질이 컴파일되지 않아 기본 재질 — 첫 판의 회색 꽃)"""
    cs = tex.get_editor_property("compression_settings")
    srgb = tex.get_editor_property("srgb")
    T = unreal.TextureCompressionSettings
    S = unreal.MaterialSamplerType
    if cs == T.TC_NORMALMAP:
        return S.SAMPLERTYPE_NORMAL
    if cs == T.TC_MASKS:
        return S.SAMPLERTYPE_MASKS
    if cs in (T.TC_GRAYSCALE, T.TC_ALPHA):
        return S.SAMPLERTYPE_GRAYSCALE if srgb else S.SAMPLERTYPE_LINEAR_GRAYSCALE
    return S.SAMPLERTYPE_COLOR if srgb else S.SAMPLERTYPE_LINEAR_COLOR


def _tex(m, name, tex, sampler, uv, x, y):
    sampler = sampler_for(tex)
    log(f"{name}: {tex.get_name()} 압축 {tex.get_editor_property('compression_settings')} sRGB {tex.get_editor_property('srgb')} → {sampler}")
    n = _expr(m, unreal.MaterialExpressionTextureSampleParameter2D, x, y)
    n.set_editor_property("parameter_name", name)
    n.set_editor_property("texture", tex)
    n.set_editor_property("sampler_type", sampler)
    n.set_editor_property("group", "Grim Flower")
    if uv is not None:
        _connect(uv, "", n, "UVs")
    return n


def import_zone_map():
    t = unreal.AssetImportTask()
    t.set_editor_property("filename", ZONE_PNG)
    t.set_editor_property("destination_path", TEX_DIR)
    t.set_editor_property("automated", True)
    t.set_editor_property("replace_existing", True)
    t.set_editor_property("save", False)
    asset_tools.import_asset_tasks([t])
    tex = eal.load_asset(f"{TEX_DIR}/T_GrimFlower_ZoneMap")
    tex.set_editor_property("address_x", unreal.TextureAddress.TA_CLAMP)
    tex.set_editor_property("address_y", unreal.TextureAddress.TA_CLAMP)
    tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_DEFAULT)
    tex.set_editor_property("mip_gen_settings", unreal.TextureMipGenSettings.TMGS_NO_MIPMAPS)
    tex.set_editor_property("lod_group", unreal.TextureGroup.TEXTUREGROUP_WORLD)
    eal.save_loaded_asset(tex, False)
    return tex


def make_master(zone_tex):
    raw = json.load(open(LAYOUT, encoding="utf-8"))
    size_u = raw["ComponentsX"] * raw["SectionsPerComponent"] * raw["SectionQuads"] * raw["QuadSize"]
    size_v = raw["ComponentsY"] * raw["SectionsPerComponent"] * raw["SectionQuads"] * raw["QuadSize"]
    org = raw["WorldOrigin"]
    path = f"{MAT_DIR}/M_GrimFlower"
    if eal.does_asset_exist(path):
        m = eal.load_asset(path)
        mel.delete_all_material_expressions(m)
    else:
        m = asset_tools.create_asset("M_GrimFlower", MAT_DIR, unreal.Material, unreal.MaterialFactoryNew())
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_MASKED)
    m.set_editor_property("two_sided", True)
    m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_TWO_SIDED_FOLIAGE)
    m.set_editor_property("opacity_mask_clip_value", 0.4)
    m.set_editor_property("used_with_instanced_static_meshes", True)
    X = -2200
    uv = _expr(m, unreal.MaterialExpressionTextureCoordinate, X, 0)
    bc = _tex(m, "BaseTex", eal.load_asset(ATLAS_BC), unreal.MaterialSamplerType.SAMPLERTYPE_COLOR, uv, X + 250, -200)
    op = _tex(m, "OpacityTex", eal.load_asset(ATLAS_OP), unreal.MaterialSamplerType.SAMPLERTYPE_COLOR, uv, X + 250, 300)
    mel.connect_material_property(op, "R", unreal.MaterialProperty.MP_OPACITY_MASK)
    # 밝기(그늘 무늬만 남긴다)
    lum = _expr(m, unreal.MaterialExpressionDesaturation, X + 550, -200)
    _connect(bc, "RGB", lum, "")
    _connect(_const(m, 1.0, X + 400, -80), "", lum, "Fraction")
    lum_r = _mask(m, lum, "r", X + 750, -200)
    # 꽃잎 마스크: V < PetalRowV(아틀라스 위 줄)
    v = _mask(m, uv, "g", X + 250, -500)
    petal = _sat(m, _bin(m, unreal.MaterialExpressionMultiply, _bin(m, unreal.MaterialExpressionSubtract, _scalar(m, "PetalRowV", 0.28, X + 250, -600), v, X + 450, -550),
                         _const(m, 60.0, X + 450, -450), X + 650, -550), X + 850, -550)
    # 구역 색 지도: u = WorldY/100 + OX, v = WorldX/100 + OY → UV(u / SU, 1 − v / SV)
    wp = _expr(m, unreal.MaterialExpressionWorldPosition, X, -1000)
    zu = _bin(m, unreal.MaterialExpressionDivide, _bin(m, unreal.MaterialExpressionAdd, _bin(m, unreal.MaterialExpressionDivide, _mask(m, wp, "g", X + 200, -1050), _const(m, 100.0, X + 200, -950), X + 400, -1050),
                                                        _scalar(m, "ZoneOriginU", float(org["X"]), X + 400, -950), X + 600, -1050), _scalar(m, "ZoneSizeU", float(size_u), X + 600, -950), X + 800, -1050)
    zv0 = _bin(m, unreal.MaterialExpressionDivide, _bin(m, unreal.MaterialExpressionAdd, _bin(m, unreal.MaterialExpressionDivide, _mask(m, wp, "r", X + 200, -1250), _const(m, 100.0, X + 200, -1150), X + 400, -1250),
                                                         _scalar(m, "ZoneOriginV", float(org["Y"]), X + 400, -1150), X + 600, -1250), _scalar(m, "ZoneSizeV", float(size_v), X + 600, -1150), X + 800, -1250)
    zv = _bin(m, unreal.MaterialExpressionSubtract, _const(m, 1.0, X + 800, -1150), zv0, X + 1000, -1200)
    zuv = _expr(m, unreal.MaterialExpressionAppendVector, X + 1150, -1100)
    _connect(zu, "", zuv, "A")
    _connect(zv, "", zuv, "B")
    zone = _tex(m, "ZoneTex", zone_tex, unreal.MaterialSamplerType.SAMPLERTYPE_COLOR, zuv, X + 1300, -1100)
    col = _lerp(m, _vector(m, "PetalColor", PETALS["Pink"], X + 1300, -800), _mask(m, zone, "rgb", X + 1500, -1100), _scalar(m, "UseZoneMap", 0.0, X + 1300, -700), X + 1700, -900)
    # 꽃잎: (밝기 / PetalLumRef) × 색, 시들면 마른 갈색
    lnorm = _expr(m, unreal.MaterialExpressionClamp, X + 1100, -400)
    _connect(_bin(m, unreal.MaterialExpressionDivide, lum_r, _scalar(m, "PetalLumRef", 0.6, X + 900, -350), X + 1000, -400), "", lnorm, "")
    lnorm.set_editor_property("min_default", 0.0)
    lnorm.set_editor_property("max_default", 1.3)
    wilt = _scalar(m, "Wilt", 0.0, X + 1500, 400)
    petal_c = _bin(m, unreal.MaterialExpressionMultiply, col, lnorm, X + 1900, -700)
    petal_w = _bin(m, unreal.MaterialExpressionMultiply, _vector(m, "WiltPetalColor", (0.42, 0.28, 0.14), X + 1700, -500), lnorm, X + 1900, -500)
    petal_f = _lerp(m, petal_c, petal_w, wilt, X + 2100, -600)
    # 잎: 밝기 × LeafColor(아틀라스 잎은 흰색), 시들면 누런 마른 잎
    leaf_c = _bin(m, unreal.MaterialExpressionMultiply, _vector(m, "LeafColor", (0.13, 0.36, 0.08), X + 1700, -200), lum_r, X + 1900, -200)
    leaf_w = _bin(m, unreal.MaterialExpressionMultiply, _vector(m, "WiltLeafColor", (0.36, 0.32, 0.12), X + 1700, 0), lum_r, X + 1900, 0)
    leaf_f = _lerp(m, leaf_c, leaf_w, wilt, X + 2100, -100)
    base = _lerp(m, leaf_f, petal_f, petal, X + 2300, -300)
    mel.connect_material_property(base, "", unreal.MaterialProperty.MP_BASE_COLOR)
    mel.connect_material_property(_bin(m, unreal.MaterialExpressionMultiply, base, _scalar(m, "SubsurfaceAmount", 0.6, X + 2300, -100), X + 2500, -150), "", unreal.MaterialProperty.MP_SUBSURFACE_COLOR)
    mel.connect_material_property(_scalar(m, "Roughness", 0.8, X + 2300, 100), "", unreal.MaterialProperty.MP_ROUGHNESS)
    # 빛나는 꽃(마나초 — 탑 뜰 · 정원): 꽃잎만 EmissiveStrength 로 빛난다(점광 없음 — 드로 콜 · 그림자)
    glow = _bin(m, unreal.MaterialExpressionMultiply, _bin(m, unreal.MaterialExpressionMultiply, petal_f, petal, X + 2300, 250), _scalar(m, "EmissiveStrength", 0.0, X + 2300, 350), X + 2500, 300)
    mel.connect_material_property(glow, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    # 바람: 높이(메시 원점에서 WindHeight cm 까지 0 → 1) × sin(시간 · 자리) × WindAmp(cm), X · Y 두 방향
    opos = _expr(m, unreal.MaterialExpressionObjectPositionWS, X, 800)
    h = _sat(m, _bin(m, unreal.MaterialExpressionDivide, _bin(m, unreal.MaterialExpressionSubtract, _mask(m, wp, "b", X + 200, 700), _mask(m, opos, "b", X + 200, 800), X + 400, 750),
                     _scalar(m, "WindHeight", 45.0, X + 400, 850), X + 600, 750), X + 800, 750)
    t = _bin(m, unreal.MaterialExpressionMultiply, _expr(m, unreal.MaterialExpressionTime, X, 1000), _scalar(m, "WindSpeed", 1.3, X, 1100), X + 200, 1000)
    ph = _bin(m, unreal.MaterialExpressionMultiply, _bin(m, unreal.MaterialExpressionAdd, _mask(m, opos, "r", X + 200, 1200), _mask(m, opos, "g", X + 200, 1300), X + 400, 1250), _const(m, 0.004, X + 400, 1350), X + 600, 1250)
    s1 = _expr(m, unreal.MaterialExpressionSine, X + 800, 1000)
    _connect(_bin(m, unreal.MaterialExpressionAdd, t, ph, X + 700, 1050), "", s1, "")
    s2 = _expr(m, unreal.MaterialExpressionSine, X + 800, 1150)
    _connect(_bin(m, unreal.MaterialExpressionAdd, _bin(m, unreal.MaterialExpressionMultiply, t, _const(m, 0.77, X + 500, 1150), X + 650, 1150), ph, X + 700, 1200), "", s2, "")
    sway = _expr(m, unreal.MaterialExpressionAppendVector, X + 1000, 1050)
    _connect(s1, "", sway, "A")
    _connect(s2, "", sway, "B")
    sway3 = _expr(m, unreal.MaterialExpressionAppendVector, X + 1150, 1050)
    _connect(sway, "", sway3, "A")
    _connect(_const(m, 0.0, X + 1000, 1200), "", sway3, "B")
    wpo = _bin(m, unreal.MaterialExpressionMultiply, _bin(m, unreal.MaterialExpressionMultiply, sway3, h, X + 1300, 1000), _scalar(m, "WindAmp", 3.0, X + 1300, 1150), X + 1500, 1050)
    mel.connect_material_property(wpo, "", unreal.MaterialProperty.MP_WORLD_POSITION_OFFSET)
    mel.recompile_material(m)
    eal.save_loaded_asset(m, False)
    log("M_GrimFlower")
    return m


def make_mi(name, master, vectors=None, scalars=None):
    path = f"{MAT_DIR}/{name}"
    mi = eal.load_asset(path) if eal.does_asset_exist(path) else asset_tools.create_asset(name, MAT_DIR, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    mel.set_material_instance_parent(mi, master)
    mel.clear_all_material_instance_parameters(mi)
    for k, rgb in (vectors or {}).items():
        mel.set_material_instance_vector_parameter_value(mi, k, unreal.LinearColor(rgb[0], rgb[1], rgb[2], 1.0))
    for k, val in (scalars or {}).items():
        mel.set_material_instance_scalar_parameter_value(mi, k, float(val))
    mel.update_material_instance(mi)
    eal.save_loaded_asset(mi, False)
    return mi


def build():
    zone = import_zone_map()
    master = make_master(zone)
    out = {}
    for color in ("Pink", "White", "Yellow", "Blue"):
        out[f"MI_Meadow_Flower_{color}"] = make_mi(f"MI_Meadow_Flower_{color}", master, {"PetalColor": PETALS[color]})
    out["MI_Meadow_Wilted"] = make_mi("MI_Meadow_Wilted", master, None, {"Wilt": 1.0, "UseZoneMap": 1.0})
    out["MI_Meadow_Bloom"] = make_mi("MI_Meadow_Bloom", master, None, {"UseZoneMap": 1.0})
    out["MI_Grim_FlowerZone"] = make_mi("MI_Grim_FlowerZone", master, None, {"UseZoneMap": 1.0})
    # 마나초(빛나는 꽃): 낮에 하얗게 날리지 않게(첫 판 1.6 은 흰 솜처럼 보였다). 12-01 대홀 전망에서 0.7 · 짙은 하늘색이 화단을 「형광 하늘색 판」으로
    # 만들어(art-tone-pass2 「화단」) 색을 조금 누그러뜨리고 빛을 0.4 로 — 밤에는 그래도 빛나는 꽃으로 읽힌다
    out["MI_Grim_FlowerMana"] = make_mi("MI_Grim_FlowerMana", master, {"PetalColor": (0.30, 0.58, 0.92)}, {"EmissiveStrength": 0.4})
    log(f"인스턴스 {len(out)}")
    return out


if __name__ == "__main__":
    build()
    unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
    log("끝")
