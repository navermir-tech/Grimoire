# 유적 수호자의 공격 예고 재질 M_GrimBoss_Telegraph 를 만든다 / 고친다 — docs/systems/ruin-guardian 「예고」. 이 스크립트가 재질의 정본이다.
#
# 땅에 눕힌 엔진 기본 판(/Engine/BasicShapes/Plane, 100 × 100 cm, UV 0 ~ 1) 하나로 셋을 그린다 — 원(앞발 구르기) · 띠(돌진) · 부채꼴(빛줄기).
#   - 반투명 · 무광(낮의 밝은 바닥에서도 어둡게 덮어 읽히게 — 더하기 빛은 밝은 바닥에서 묻힌다)
#   - 가장자리 띠(진하게) + 안쪽 옅은 바탕 + 안에서 바깥(띠는 앞으로)으로 차오르는 채움. 채움이 가장자리에 닿는 때 = 맞는 때
#   - 바깥에 어두운 테(밝은 바닥 · 밝은 효과 위에서 모양이 보이게)
# 색 · 세기 · 두께는 C++ 가 ini([/Script/Grimoire.GrimBossSettings] 의 Telegraph*)에서 읽어 다이내믹 인스턴스로 넣는다.
#
# 실행: powershell -File Scripts\World\make_boss_telegraph.ps1 (문지기를 거쳐 커맨드릿 — 언리얼 하나)

import unreal

MEL = unreal.MaterialEditingLibrary
EAL = unreal.EditorAssetLibrary
DIR = "/Game/Grimoire/Creatures/Boss"
NAME = "M_GrimBoss_Telegraph"


def log(msg):
    unreal.log("[make_boss_telegraph] " + msg)


def fresh_material():
    path = DIR + "/" + NAME
    if EAL.does_asset_exist(path):
        mat = EAL.load_asset(path)
        MEL.delete_all_material_expressions(mat)
        return mat
    tools = unreal.AssetToolsHelpers.get_asset_tools()
    return tools.create_asset(NAME, DIR, unreal.Material, unreal.MaterialFactoryNew())


def scalar(mat, name, value, y):
    e = MEL.create_material_expression(mat, unreal.MaterialExpressionScalarParameter, -1200, y)
    e.set_editor_property("parameter_name", name)
    e.set_editor_property("default_value", value)
    return e


# 판 위 한 점(cm)의 투명도 · 밝기. Mode 0 = 투명도, 1 = 밝기(어두운 테는 0)
CODE = r"""
float2 q = (UV - 0.5) * 2.0 * float2(PX, PY);
if (Swap > 0.5) { q = q.yx; }
q.x *= Flip;
float edgeDist = -1e6;
float prog = 0.0;
float len = 1.0;
if (Shape < 0.5)
{
    float r = length(q);
    edgeDist = HX - r;
    prog = r / max(HX, 1.0);
    len = HX;
}
else if (Shape < 1.5)
{
    edgeDist = min(HX - abs(q.x), HY - abs(q.y));
    prog = (q.x + HX) / max(2.0 * HX, 1.0);
    len = 2.0 * HX;
}
else
{
    float r = length(q);
    float ang = atan2(q.y, q.x);
    edgeDist = min(HX - r, (Half - abs(ang)) * max(r, 1.0));
    prog = r / max(HX, 1.0);
    len = HX;
}
float a = 0.0;
float bright = 1.0;
if (edgeDist >= 0.0)
{
    a = AreaA;
    if (prog <= Progress) { a = FillA; }
    if (Progress > 0.0 && Progress < 1.0 && abs(prog - Progress) * len < FrontCm) { a = EdgeA; }
    if (edgeDist < EdgeCm) { a = EdgeA; }
}
else if (edgeDist > -OutlineCm)
{
    a = OutlineA;
    bright = 0.0;
}
return Mode < 0.5 ? a : bright;
"""

INPUTS = ["UV", "Shape", "PX", "PY", "HX", "HY", "Half", "Swap", "Flip", "Progress", "EdgeCm", "OutlineCm", "FrontCm",
          "AreaA", "FillA", "EdgeA", "OutlineA", "Mode"]

DEFAULTS = {"Shape": 0.0, "PX": 500.0, "PY": 500.0, "HX": 480.0, "HY": 480.0, "Half": 0.55, "Swap": 0.0, "Flip": 1.0,
            "Progress": 0.5, "EdgeCm": 18.0, "OutlineCm": 12.0, "FrontCm": 10.0, "AreaA": 0.18, "FillA": 0.4,
            "EdgeA": 0.85, "OutlineA": 0.5}


def custom_node(mat, params, uv, mode, y):
    node = MEL.create_material_expression(mat, unreal.MaterialExpressionCustom, -500, y)
    node.set_editor_property("code", CODE)
    node.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT1)
    node.set_editor_property("description", "Telegraph" + ("Alpha" if mode == 0 else "Bright"))
    inputs = []
    for name in INPUTS:
        item = unreal.CustomInput()
        item.set_editor_property("input_name", name)
        inputs.append(item)
    node.set_editor_property("inputs", inputs)
    const = MEL.create_material_expression(mat, unreal.MaterialExpressionConstant, -800, y + 300)
    const.set_editor_property("r", float(mode))
    ok = MEL.connect_material_expressions(uv, "", node, "UV")
    for name in INPUTS[1:-1]:
        ok = MEL.connect_material_expressions(params[name], "", node, name) and ok
    ok = MEL.connect_material_expressions(const, "", node, "Mode") and ok
    if not ok:
        log("!! 사용자 노드 입력 잇기 실패")
    return node


def main():
    mat = fresh_material()
    mat.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
    mat.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    mat.set_editor_property("two_sided", True)
    # 안개 · 노출에 눌리지 않게 — 반투명 안개 끔
    try:
        mat.set_editor_property("use_translucency_vertex_fog", False)
    except Exception:
        pass

    color = MEL.create_material_expression(mat, unreal.MaterialExpressionVectorParameter, -800, -500)
    color.set_editor_property("parameter_name", "Color")
    color.set_editor_property("default_value", unreal.LinearColor(1.0, 0.05, 0.03, 1.0))
    glow = scalar(mat, "Glow", 4.0, -400)

    params = {}
    y = -200
    for name in INPUTS[1:-1]:
        params[name] = scalar(mat, name, DEFAULTS[name], y)
        y += 90
    uv = MEL.create_material_expression(mat, unreal.MaterialExpressionTextureCoordinate, -1200, -300)

    alpha = custom_node(mat, params, uv, 0, -200)
    bright = custom_node(mat, params, uv, 1, 400)

    c1 = MEL.create_material_expression(mat, unreal.MaterialExpressionMultiply, -300, -450)
    MEL.connect_material_expressions(color, "", c1, "A")
    MEL.connect_material_expressions(glow, "", c1, "B")
    c2 = MEL.create_material_expression(mat, unreal.MaterialExpressionMultiply, -150, -350)
    MEL.connect_material_expressions(c1, "", c2, "A")
    MEL.connect_material_expressions(bright, "", c2, "B")
    MEL.connect_material_property(c2, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    MEL.connect_material_property(alpha, "", unreal.MaterialProperty.MP_OPACITY)

    MEL.recompile_material(mat)
    EAL.save_loaded_asset(mat)
    log("저장 " + mat.get_path_name())


main()
