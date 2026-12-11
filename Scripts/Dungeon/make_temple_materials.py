# 별빛 신전 하늘 재질 둘(docs/dev/ruin-temple) — 언리얼 커맨드릿 파이썬으로 만든다(맵 빌드 전에 한 번).
#   M_Ruin_CloudSea : 섬 아래 구름 바다. 빛을 받지 않는(언릿) 반투명 — 하늘 구름 카드(M_Dress_CloudCard)는 빛을 받고
#                     맑은 밤에 MPC CloudOpacity 로 사라지므로 던전에서는 쓰지 않는다. 손그림 구름 텍스처를 월드 XY 로 깐다
#   M_Ruin_Horizon  : 지평선 금빛 띠. 언릿 반투명 · 양면 — 메시 원점 높이에서 위 · 아래로 멀어질수록 옅어진다(하늘 구 안쪽에 입힌다).
#                     HeightCm 를 아주 크게 주면 판 전체가 한 색(밑바닥 안개 MI_Ruin_Abyss)
#
#   powershell -File Scripts\Dungeon\make_temple_materials.ps1
import unreal

eal = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary
asset_tools = unreal.AssetToolsHelpers.get_asset_tools()
DIR = "/Game/Grimoire/Environment/Ruin"
CLOUD_TEX = "/Game/HandPaintedClouds/Textures/Cloud/ghibli_cloud_0{}"


def log(text):
    unreal.log(f"[temple_mats] {text}")


def material(name):
    path = f"{DIR}/{name}"
    if eal.does_asset_exist(path):
        m = eal.load_asset(path)
        mel.delete_all_material_expressions(m)
        return m
    return asset_tools.create_asset(name, DIR, unreal.Material, unreal.MaterialFactoryNew())


def instance(name, parent, scalars=None, vectors=None, textures=None):
    path = f"{DIR}/{name}"
    mi = eal.load_asset(path) if eal.does_asset_exist(path) else asset_tools.create_asset(
        name, DIR, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    mel.set_material_instance_parent(mi, parent)
    for key, value in (scalars or {}).items():
        mel.set_material_instance_scalar_parameter_value(mi, key, value)
    for key, rgb in (vectors or {}).items():
        mel.set_material_instance_vector_parameter_value(mi, key, unreal.LinearColor(rgb[0], rgb[1], rgb[2], 1.0))
    for key, tex in (textures or {}).items():
        mel.set_material_instance_texture_parameter_value(mi, key, unreal.load_asset(tex))
    eal.save_loaded_asset(mi)
    log(f"인스턴스 {name}")
    return mi


def expr(m, cls, x, y):
    return mel.create_material_expression(m, cls, x, y)


def connect(src, src_out, dst, dst_in):
    # 출력 이름이 판마다 다르다(WorldPosition 은 첫 출력이 「XYZ」 — 12-10 「」 로는 안 붙음) → 빈 이름이 안 되면 XYZ 로 한 번 더
    outs = [src_out] + ([] if src_out else ["XYZ"])
    if not any(mel.connect_material_expressions(src, o, dst, dst_in) for o in outs):
        raise RuntimeError(f"연결 실패 {src.get_name()}.{src_out} -> {dst.get_name()}.{dst_in}")


def scalar(m, name, value, x, y):
    node = expr(m, unreal.MaterialExpressionScalarParameter, x, y)
    node.set_editor_property("parameter_name", name)
    node.set_editor_property("default_value", value)
    return node


def vec(m, name, rgb, x, y):
    node = expr(m, unreal.MaterialExpressionVectorParameter, x, y)
    node.set_editor_property("parameter_name", name)
    node.set_editor_property("default_value", unreal.LinearColor(rgb[0], rgb[1], rgb[2], 1.0))
    mask = expr(m, unreal.MaterialExpressionComponentMask, x + 220, y)
    for ch, on in (("r", True), ("g", True), ("b", True), ("a", False)):
        mask.set_editor_property(ch, on)
    connect(node, "", mask, "")
    return mask


def binop(m, cls, a, b, x, y, a_out="", b_out=""):
    node = expr(m, cls, x, y)
    connect(a, a_out, node, "A")
    connect(b, b_out, node, "B")
    return node


def mask(m, src, channels, x, y, src_out=""):
    node = expr(m, unreal.MaterialExpressionComponentMask, x, y)
    for ch in "rgba":
        node.set_editor_property(ch, ch in channels)
    connect(src, src_out, node, "")
    return node


def unlit_translucent(m):
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
    m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    m.set_editor_property("two_sided", True)


# ── 구름 바다 ────────────────────────────────────────────────────────────────
m = material("M_Ruin_CloudSea")
unlit_translucent(m)
world = expr(m, unreal.MaterialExpressionWorldPosition, -1400, 0)
xy = mask(m, world, "rg", -1200, 0)
tile = scalar(m, "TileCm", 60000.0, -1200, 120)
uv = binop(m, unreal.MaterialExpressionDivide, xy, tile, -1000, 0)
tex = expr(m, unreal.MaterialExpressionTextureSampleParameter2D, -800, 0)
tex.set_editor_property("parameter_name", "CloudTex")
tex.set_editor_property("texture", unreal.load_asset(CLOUD_TEX.format(1)))
connect(uv, "", tex, "UVs")
tint = vec(m, "Tint", (0.55, 0.5, 0.75), -800, 300)
glow = scalar(m, "Glow", 1.0, -800, 420)
color = binop(m, unreal.MaterialExpressionMultiply, tex, tint, -400, 0, "RGB")
color = binop(m, unreal.MaterialExpressionMultiply, color, glow, -200, 0)
mel.connect_material_property(color, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
opacity = binop(m, unreal.MaterialExpressionMultiply, tex, scalar(m, "Opacity", 0.85, -800, 560), -400, 300, "A")
mel.connect_material_property(opacity, "", unreal.MaterialProperty.MP_OPACITY)
mel.recompile_material(m)
eal.save_loaded_asset(m)
log("M_Ruin_CloudSea")

# ── 지평선 띠: 메시 원점 높이에서 위 · 아래로 HeightCm 만큼 가며 옅어진다(Power 로 휘게) ───────────────
h = material("M_Ruin_Horizon")
unlit_translucent(h)
world = expr(h, unreal.MaterialExpressionWorldPosition, -1400, 0)
obj = expr(h, unreal.MaterialExpressionObjectPositionWS, -1400, 200)
wz = mask(h, world, "b", -1200, 0)
oz = mask(h, obj, "b", -1200, 200)
local = binop(h, unreal.MaterialExpressionSubtract, wz, oz, -1000, 100)
absz = expr(h, unreal.MaterialExpressionAbs, -900, 100)
connect(local, "", absz, "")
frac = binop(h, unreal.MaterialExpressionDivide, absz, scalar(h, "HeightCm", 6000.0, -1000, 260), -800, 100)
sat = expr(h, unreal.MaterialExpressionSaturate, -600, 100)
connect(frac, "", sat, "")
inv = expr(h, unreal.MaterialExpressionOneMinus, -450, 100)
connect(sat, "", inv, "")
fade = expr(h, unreal.MaterialExpressionPower, -300, 100)  # 입력 이름이 Base · Exponent
connect(inv, "", fade, "Base")
power = scalar(h, "Power", 2.0, -450, 260)
if not any(mel.connect_material_expressions(power, "", fade, pin) for pin in ("Exp", "Exponent", "B")):
    raise RuntimeError("Power 지수 입력에 잇지 못함")
low = vec(h, "LowColor", (1.0, 0.55, 0.22), -800, 400)
high = vec(h, "HighColor", (0.45, 0.3, 0.6), -800, 560)
lerp = expr(h, unreal.MaterialExpressionLinearInterpolate, -300, 400)
connect(high, "", lerp, "A")
connect(low, "", lerp, "B")
connect(fade, "", lerp, "Alpha")
glow = binop(h, unreal.MaterialExpressionMultiply, lerp, scalar(h, "Glow", 2.0, -300, 600), -100, 400)
mel.connect_material_property(glow, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
opacity = binop(h, unreal.MaterialExpressionMultiply, fade, scalar(h, "Opacity", 0.9, -300, 760), -100, 200)
mel.connect_material_property(opacity, "", unreal.MaterialProperty.MP_OPACITY)
mel.recompile_material(h)
eal.save_loaded_asset(h)
log("M_Ruin_Horizon")

# ── 인스턴스: 구름 층 셋(위 · 가운데 · 아래 — 위로 갈수록 금빛 · 옅게) · 지평선 띠 · 밑바닥 안개 ────────
instance("MI_Ruin_CloudSea_Top", m, {"TileCm": 45000.0, "Glow": 1.6, "Opacity": 0.55}, {"Tint": (1.0, 0.72, 0.45)}, {"CloudTex": CLOUD_TEX.format(2)})
instance("MI_Ruin_CloudSea_Mid", m, {"TileCm": 70000.0, "Glow": 1.1, "Opacity": 0.75}, {"Tint": (0.75, 0.55, 0.7)}, {"CloudTex": CLOUD_TEX.format(1)})
instance("MI_Ruin_CloudSea_Low", m, {"TileCm": 90000.0, "Glow": 0.7, "Opacity": 0.95}, {"Tint": (0.4, 0.38, 0.7)}, {"CloudTex": CLOUD_TEX.format(3)})
instance("MI_Ruin_Horizon", h, {"HeightCm": 9000.0, "Power": 2.2, "Glow": 2.5, "Opacity": 0.95},
         {"LowColor": (1.0, 0.5, 0.18), "HighColor": (0.5, 0.25, 0.55)})
instance("MI_Ruin_Abyss", h, {"HeightCm": 400000.0, "Power": 1.0, "Glow": 0.35, "Opacity": 1.0},
         {"LowColor": (0.16, 0.12, 0.3), "HighColor": (0.16, 0.12, 0.3)})

# ── 월드 정렬 돌 · 벽돌: 무늬 한 장 크기가 조각 크기와 상관없이 같다(조각마다 UV 로 늘어나 벽돌 크기가 달라 보였다 — 12-10 메인 검토) ──
#   엔진 함수 WorldAlignedTexture · WorldAlignedNormal(세 방향 투영). 텍스처는 저장소에 있는 우리 것(T_GrimEnv_AshlarTile · Stone)
WAT = unreal.load_asset("/Engine/Functions/Engine_MaterialFunctions01/Texturing/WorldAlignedTexture")
WAN = unreal.load_asset("/Engine/Functions/Engine_MaterialFunctions01/Texturing/WorldAlignedNormal")
TEX = "/Game/Grimoire/Environment/Materials/Textures/T_GrimEnv_{}"


def connect_any(src, src_out, dst, names):
    outs = [src_out] + ([] if src_out else ["XYZ"])
    if not any(mel.connect_material_expressions(src, o, dst, n) for o in outs for n in list(names) + [""]):
        raise RuntimeError(f"연결 실패 {src.get_name()} -> {dst.get_name()} {names}")


def world_tex(m, fn, tex_param, default_tex, size, x, y, sampler=None):
    call = expr(m, unreal.MaterialExpressionMaterialFunctionCall, x, y)
    call.set_editor_property("material_function", fn)
    obj = expr(m, unreal.MaterialExpressionTextureObjectParameter, x - 400, y)
    obj.set_editor_property("parameter_name", tex_param)
    obj.set_editor_property("texture", unreal.load_asset(default_tex))
    if sampler:
        obj.set_editor_property("sampler_type", sampler)
    connect_any(obj, "", call, ("TextureObject", "TextureObject (T2d)"))
    connect_any(size, "", call, ("TextureSize", "TextureSize (V3)"))
    return call


w = material("M_Ruin_WorldTex")
tile = scalar(w, "TileCm", 800.0, -1400, 300)
ones = expr(w, unreal.MaterialExpressionConstant3Vector, -1400, 450)
ones.set_editor_property("constant", unreal.LinearColor(1, 1, 1, 1))
size = binop(w, unreal.MaterialExpressionMultiply, tile, ones, -1200, 350)
bc = world_tex(w, WAT, "BaseTex", TEX.format("AshlarTile_BC"), size, -800, 0)
nrm = world_tex(w, WAN, "NormalTex", TEX.format("AshlarTile_N"), size, -800, 400, unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL)
# 낡음(12-10 메인 검토 — 「새로 쌓은 벽돌 담」처럼 깨끗했다): ⑤ 바랜 사암 · 회색 쪽으로 빼고 ② 줄눈(어두운 곳)을 더 어둡게
desat = expr(w, unreal.MaterialExpressionDesaturation, -500, 0)
connect_any(bc, "XYZ Texture", desat, ("", "Input"))
connect_any(scalar(w, "Desat", 0.55, -700, 120), "", desat, ("Fraction",))
mortar = expr(w, unreal.MaterialExpressionPower, -350, 0)
connect_any(desat, "", mortar, ("Base",))
connect_any(scalar(w, "MortarPow", 1.45, -500, 120), "", mortar, ("Exp", "Exponent"))
tint = vec(w, "Tint", (1.0, 1.0, 1.0), -350, 160)
color = binop(w, unreal.MaterialExpressionMultiply, mortar, tint, -150, 0)
# ① 돌마다 밝기 흔들림 — 월드 자리 노이즈(벽돌 한 장 남짓 크기)
wp = expr(w, unreal.MaterialExpressionWorldPosition, -1400, 700)
noise = expr(w, unreal.MaterialExpressionNoise, -1200, 700)
noise.set_editor_property("scale", 0.012)
noise.set_editor_property("output_min", 0.0)
noise.set_editor_property("output_max", 1.0)
noise.set_editor_property("levels", 2)
connect_any(wp, "", noise, ("Position",))
var_lo = scalar(w, "VarLow", 0.72, -1200, 850)
var = expr(w, unreal.MaterialExpressionLinearInterpolate, -1000, 700)
connect(var_lo, "", var, "A")
connect(scalar(w, "VarHigh", 1.12, -1200, 950), "", var, "B")
connect(noise, "", var, "Alpha")
color = binop(w, unreal.MaterialExpressionMultiply, color, var, 0, 0)
# ③ 아래쪽 30 % 때 · 물얼룩 — 오브젝트 원점(가운데)에서 높이를 재고 경계 높이로 나눈다
obj = expr(w, unreal.MaterialExpressionObjectPositionWS, -1400, 1100)
bounds = expr(w, unreal.MaterialExpressionObjectBounds, -1400, 1250)
wz = mask(w, wp, "b", -1200, 1050)
oz = mask(w, obj, "b", -1200, 1150)
bz = mask(w, bounds, "b", -1200, 1250)
local = binop(w, unreal.MaterialExpressionSubtract, wz, oz, -1000, 1100)
half = binop(w, unreal.MaterialExpressionMultiply, bz, scalar(w, "Half", 0.5, -1200, 1350), -1000, 1250)
from_bottom = binop(w, unreal.MaterialExpressionAdd, local, half, -800, 1100)
band = binop(w, unreal.MaterialExpressionMultiply, bz, scalar(w, "GrimeHeight", 0.3, -1000, 1400), -800, 1300)
gfrac = binop(w, unreal.MaterialExpressionDivide, from_bottom, band, -600, 1100)
gsat = expr(w, unreal.MaterialExpressionSaturate, -450, 1100)
connect(gfrac, "", gsat, "")
grime = expr(w, unreal.MaterialExpressionLinearInterpolate, -300, 1100)
connect(scalar(w, "GrimeDark", 0.5, -450, 1250), "", grime, "A")
connect(scalar(w, "One", 1.0, -450, 1350), "", grime, "B")
connect(gsat, "", grime, "Alpha")
color = binop(w, unreal.MaterialExpressionMultiply, color, grime, 150, 0)
# ④ 윗면 이끼 · 먼지 — 월드 노멀 Z
vn = expr(w, unreal.MaterialExpressionVertexNormalWS, -1400, 1600)
nz = mask(w, vn, "b", -1200, 1600)
up = binop(w, unreal.MaterialExpressionSubtract, nz, scalar(w, "MossStart", 0.55, -1200, 1700), -1000, 1600)
upk = binop(w, unreal.MaterialExpressionMultiply, up, scalar(w, "MossSharp", 3.0, -1000, 1700), -800, 1600)
usat = expr(w, unreal.MaterialExpressionSaturate, -650, 1600)
connect(upk, "", usat, "")
mamt = binop(w, unreal.MaterialExpressionMultiply, usat, scalar(w, "MossAmount", 0.6, -650, 1700), -500, 1600)
mossy = expr(w, unreal.MaterialExpressionLinearInterpolate, 300, 0)
connect(color, "", mossy, "A")
connect(vec(w, "MossColor", (0.16, 0.2, 0.09), 100, 200), "", mossy, "B")
connect(mamt, "", mossy, "Alpha")
color = mossy
mel.connect_material_property(color, "", unreal.MaterialProperty.MP_BASE_COLOR)
mel.connect_material_property(nrm, "XYZ Texture", unreal.MaterialProperty.MP_NORMAL)
mel.connect_material_property(scalar(w, "Roughness", 0.85, -400, 300), "", unreal.MaterialProperty.MP_ROUGHNESS)
mel.recompile_material(w)
eal.save_loaded_asset(w)
log("M_Ruin_WorldTex")
# 마름돌 벽돌 — 텍스처 한 장(굽기 8 m)에 벽돌이 여러 줄이라 TileCm 이 벽돌 한 장 크기를 정한다(그림으로 맞춘다)
instance("MI_Ruin_WorldAshlar", w, {"TileCm": 600.0, "Desat": 0.85, "MortarPow": 1.7, "VarLow": 0.6, "GrimeDark": 0.35, "MossAmount": 0.75}, {"Tint": (0.86, 0.84, 0.78)},
         {"BaseTex": TEX.format("AshlarTile_BC"), "NormalTex": TEX.format("AshlarTile_N")})
instance("MI_Ruin_WorldStone", w, {"TileCm": 400.0, "MortarPow": 1.2}, {"Tint": (0.9, 0.87, 0.82)},
         {"BaseTex": TEX.format("Stone_BC"), "NormalTex": TEX.format("Stone_N")})
log("끝")
