# 양초 · 모닥불 · 등잔 불꽃 재질(M_Grim_Flame)과 양초 밀랍(M_Grim_Wax)을 만든다 — 헤드리스 에디터로 돌린다. 쓰는 곳: Source/Grimoire/Interaction/GrimElementalObject.cpp
#   UnrealEditor-Cmd.exe Grimoire.uproject -run=pythonscript -script=Scripts/Interaction/make_flame_material.py
# 다시 만들 때는 M_Grim_Flame.uasset(밀랍은 M_Grim_Wax.uasset)을 먼저 지운다 — C++ 클래스가 물고 있는 재질은 노드를 지우면 에디터가 죽는다(IsRooted).
# 판 한 장(엔진 Plane)을 카메라 쪽으로 세우고(버텍스), 촛불 · 모닥불 꼴 불꽃을 그린다(픽셀). 텍스처 · 파티클 · 틱이 없다.
# 크기 = 컴포넌트 크기(X = 폭 · Z = 높이, m). 화면 노출에 맞춰 밝기를 되돌려(EyeAdaptationInverse) 낮 · 밤 · 실내에서 같은 불꽃으로 보인다.
import unreal

PATH, NAME = "/Game/Grimoire/Environment/FX", "M_Grim_Flame"
MARGIN = 1.9      # 판이 불꽃보다 이만큼 크다(둘레 빛무리 자리)
mel = unreal.MaterialEditingLibrary

STAND = """
float3 sx = TransformLocalVectorToWorld(Parameters, float3(1, 0, 0));
float3 sz = TransformLocalVectorToWorld(Parameters, float3(0, 0, 1));
float w = length(sx) * 100.0 * Margin, h = length(sz) * 100.0 * Margin;
float3 up = normalize(sz);
float3 right = normalize(cross(up, ToCamera + float3(1e-3, 0, 0)));
return right * ((UV.x - 0.5) * w) + up * ((0.5 - UV.y) * h) - FromPivot;
"""

FLAME = """
float2 p = (UV - 0.5) * Margin; p.y = -p.y;
float t = Time + frac(dot(Pivot, float3(0.013, 0.017, 0.011))) * 20.0;
float y = p.y + 0.5, yc = saturate(y), body, mid, core;
if (Wide > 0.5)      // 모닥불: 위로 흐르는 무늬가 윤곽을 찢는다
{
    float n = 0.0, a = 0.5, s = 1.0;
    for (int k = 0; k < 3; ++k)
    {
        float2 q = float2(p.x * 4.2 * s + k * 7.3, (y * 2.1 - t * 1.5) * s), c = floor(q), f = q - c;
        f = f * f * (3.0 - 2.0 * f);
        float4 h = frac(sin(float4(c.x, c.x + 1.0, c.x, c.x + 1.0) * 127.1 + fmod(float4(c.y, c.y, c.y + 1.0, c.y + 1.0), 289.0) * 311.7) * 43758.5453);
        n += a * lerp(lerp(h.x, h.y, f.x), lerp(h.z, h.w, f.x), f.y);
        a *= 0.5; s *= 2.1;
    }
    n = n / 0.875 - 0.5;
    float x = p.x + n * 0.28 * yc;
    float c = saturate(1.0 - pow(abs(x) / 0.5, 1.6));
    float heat = c * 1.12 - yc * 1.05 + n * 1.5 * smoothstep(0.0, 0.55, yc);
    heat = saturate(heat * smoothstep(-0.02, 0.2, y - 0.5 * x * x) * (1.0 - smoothstep(0.92, 1.15, y))) * smoothstep(0.0, 0.1, c);
    body = smoothstep(0.02, 0.18, heat); mid = smoothstep(0.08, 0.5, heat); core = smoothstep(0.5, 1.0, heat);
}
else                 // 촛불: 밑이 둥글고 끝이 뾰족한 물방울 하나
{
    float x = p.x - (sin(y * 4.5 - t * 5.0) + 0.5 * sin(y * 9.0 - t * 8.3)) * 0.07 * y;
    float f = saturate(1.0 - abs(x) / max(0.9 * sqrt(yc) * pow(1.0 - yc, 0.9), 1e-3)) * step(0.0, y) * step(y, 1.0);
    body = smoothstep(0.0, 0.2, f); mid = smoothstep(0.1, 0.5, f); core = smoothstep(0.3, 0.75, f) * saturate(1.15 - 1.1 * yc);
}
float3 c3 = lerp(lerp(Color * float3(1.2, 0.4, 0.25), Color * float3(2.3, 1.4, 0.8), mid), Color * float3(3.6, 4.4, 6.0), core);
float2 q2 = float2(p.x, (p.y + 0.12) * 0.8);
float halo = pow(saturate(1.0 - length(q2) / (0.5 * Margin)), 3.0) * Halo;
return float4((c3 * body + Color * halo) * Bright, body);
"""


def expr(m, cls, x, y, **props):
    n = mel.create_material_expression(m, cls, x, y)
    for k, v in props.items():
        n.set_editor_property(k, v)
    return n


def link(a, b, b_in, a_out=""):
    if not mel.connect_material_expressions(a, a_out, b, b_in):
        raise RuntimeError(f"연결 실패 {a.get_name()}.{a_out} → {b.get_name()}.{b_in}")


def custom(m, code, out, inputs, x, y):
    n = expr(m, unreal.MaterialExpressionCustom, x, y, code=code.strip(), output_type=out)
    rows = []
    for name in inputs:
        c = unreal.CustomInput()
        c.set_editor_property("input_name", name)
        rows.append(c)
    n.set_editor_property("inputs", rows)
    for name, src in inputs.items():
        link(src, n, name)
    return n


def scalar(m, name, v, y):
    return expr(m, unreal.MaterialExpressionScalarParameter, -900, y, parameter_name=name, default_value=v)


def new_material(name):
    if unreal.EditorAssetLibrary.does_asset_exist(f"{PATH}/{name}"):
        raise RuntimeError(f"Content/Grimoire/Environment/FX/{name}.uasset 을 지우고 다시 돌린다")
    return unreal.AssetToolsHelpers.get_asset_tools().create_asset(name, PATH, unreal.Material, unreal.MaterialFactoryNew())


def save(m):
    mel.recompile_material(m)
    unreal.EditorAssetLibrary.save_asset(m.get_path_name(), only_if_is_dirty=False)
    unreal.log(f"불꽃 재질 저장 {m.get_path_name()}")


# ───── 불꽃 ─────
m = new_material(NAME)
m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_ALPHA_COMPOSITE)
m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
m.set_editor_property("two_sided", True)

C = unreal.CustomMaterialOutputType
uv = expr(m, unreal.MaterialExpressionTextureCoordinate, -900, -300)
margin = expr(m, unreal.MaterialExpressionConstant, -900, -200, r=MARGIN)
pivot = expr(m, unreal.MaterialExpressionObjectPositionWS, -1200, 500)
world = expr(m, unreal.MaterialExpressionWorldPosition, -1200, 400, world_position_shader_offset=unreal.WorldPositionIncludedOffsets.WPT_EXCLUDE_ALL_SHADER_OFFSETS)
camera = expr(m, unreal.MaterialExpressionCameraPositionWS, -1200, 600)
from_pivot = expr(m, unreal.MaterialExpressionSubtract, -900, 450)
link(world, from_pivot, "A"); link(pivot, from_pivot, "B")
to_camera = expr(m, unreal.MaterialExpressionSubtract, -900, 560)
link(camera, to_camera, "A"); link(pivot, to_camera, "B")
stand = custom(m, STAND, C.CMOT_FLOAT3, {"UV": uv, "Margin": margin, "FromPivot": from_pivot, "ToCamera": to_camera}, -500, 450)
mel.connect_material_property(stand, "", unreal.MaterialProperty.MP_WORLD_POSITION_OFFSET)

color = expr(m, unreal.MaterialExpressionVectorParameter, -900, -100, parameter_name="Color", default_value=unreal.LinearColor(1.0, 0.45, 0.05, 1.0))
wide = scalar(m, "Wide", 0.0, 140)
flame = custom(m, FLAME, C.CMOT_FLOAT4, {
    "UV": uv, "Margin": margin, "Time": expr(m, unreal.MaterialExpressionTime, -900, 60), "Pivot": pivot, "Color": color,
    "Wide": wide, "Bright": scalar(m, "Bright", 1.7, 220), "Halo": scalar(m, "Halo", 0.18, 300)}, -500, 0)
rgb = expr(m, unreal.MaterialExpressionComponentMask, -250, 0, r=True, g=True, b=True, a=False)
alpha = expr(m, unreal.MaterialExpressionComponentMask, -250, 150, r=False, g=False, b=False, a=True)
link(flame, rgb, ""); link(flame, alpha, "")
eye = expr(m, unreal.MaterialExpressionEyeAdaptationInverse, -100, 0)
link(expr(m, unreal.MaterialExpressionConstant, -250, -80, r=1.0), eye, "LightValueInput")
# 모닥불은 크고 밝아서 그대로 두면 밤(화면 색이 옅어진다)에 흰색으로 날아간다 → 밝기를 더하지 않고 불 색을 진하게(Deepen) 한다
glow = custom(m, """
float peak = max(max(Flame.r, Flame.g), max(Flame.b, 1e-4));
return pow(max(Flame / peak, 1e-4), 1.0 + Deepen * Wide) * peak * lerp(1.0, Fire, Wide) * InvEye;
""", C.CMOT_FLOAT3, {"InvEye": eye, "Flame": rgb, "Wide": wide, "Deepen": scalar(m, "Deepen", 0.6, 380), "Fire": scalar(m, "Fire", 0.4, 460)}, 50, 0)
mel.connect_material_property(glow, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
mel.connect_material_property(alpha, "", unreal.MaterialProperty.MP_OPACITY)
save(m)

# ───── 양초 밀랍(있으면 그대로 둔다) ─────
if unreal.EditorAssetLibrary.does_asset_exist(f"{PATH}/M_Grim_Wax"):
    raise SystemExit
m = new_material("M_Grim_Wax")
color = expr(m, unreal.MaterialExpressionVectorParameter, -900, -100, parameter_name="Color", default_value=unreal.LinearColor(0.95, 0.92, 0.8, 1.0))
mel.connect_material_property(color, "", unreal.MaterialProperty.MP_BASE_COLOR)
mel.connect_material_property(expr(m, unreal.MaterialExpressionConstant, -300, 100, r=0.45), "", unreal.MaterialProperty.MP_ROUGHNESS)
glow = custom(m, """
float h = saturate((World.z - Centre.z) / max(Radius, 1.0) * 0.5 + 0.5);      // 0 = 밑, 1 = 윗면
return Color * float3(1.0, 0.62, 0.28) * (0.06 + 0.75 * pow(h, 3.0)) * Glow;
""", C.CMOT_FLOAT3, {"World": expr(m, unreal.MaterialExpressionWorldPosition, -900, 200), "Centre": expr(m, unreal.MaterialExpressionObjectPositionWS, -900, 300),
                     "Radius": expr(m, unreal.MaterialExpressionObjectRadius, -900, 400), "Color": color, "Glow": scalar(m, "Glow", 0.0, 500)}, -500, 200)
eye = expr(m, unreal.MaterialExpressionEyeAdaptationInverse, -250, 200)
link(glow, eye, "LightValueInput")
mel.connect_material_property(eye, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
save(m)
