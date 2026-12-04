# 캐릭터 조각의 마스터 재질 M_GrimCharacter_Master 를 만든다(산정 A1 — docs/systems/customization.md 「결정 5. 색 = 재질 파라미터」).
#  - 색 칸 벡터 파라미터 이름 = 코드 EGrimAppearanceChannel(Primary · Secondary · Leather · Metal · Lining · Skin · Hair · Eye · Under) — 조립 컴포넌트가 넣는다.
#  - 조각마다 칸 마스크 텍스처(MaskMap R · G · B)가 「어디를 어느 칸 색으로 칠하나」를 정하고, 스칼라 ChannelR · G · B 가 그 칸 번호(0 = 칠하지 않음)다.
#    칠한 색 = 칸 색 × (텍스처 ÷ 그 칸의 평균 텍스처 색 RefR · G · B) — 천 결 · 주름 · 입술 붉은 기가 비율로 남는다.
#  - 조각 인스턴스는 import_outfit_part.py 가 만든다. 다시 돌리면 그래프를 처음부터 다시 만들고 인스턴스는 그대로 산다.
#   powershell -File Scripts\Character\run_unreal.ps1 -Script Scripts\Character\make_character_material.py -Tag material
import unreal

eal = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary
ROOT = "/Game/Grimoire/Characters/Shared"
NAME = "M_GrimCharacter_Master"
CHANNELS = ["Primary", "Secondary", "Leather", "Metal", "Lining", "Skin", "Hair", "Eye", "Under"]  # EGrimAppearanceChannel 1~9 순서

path = f"{ROOT}/{NAME}"
material = eal.load_asset(path) if eal.does_asset_exist(path) else None
if material is None:
    material = unreal.AssetToolsHelpers.get_asset_tools().create_asset(NAME, ROOT, unreal.Material, unreal.MaterialFactoryNew())
mel.delete_all_material_expressions(material)
material.set_editor_property("two_sided", False)
for usage in (unreal.MaterialUsage.MATUSAGE_SKELETAL_MESH, unreal.MaterialUsage.MATUSAGE_MORPH_TARGETS):
    mel.set_base_material_usage(material, usage)


def connect(a, out, b, inp):
    if not mel.connect_material_expressions(a, out, b, inp):
        raise RuntimeError(f"연결 실패 {a.get_name()}.{out} → {b.get_name()}.{inp}")


def param(cls, name, value, x, y, group):
    n = mel.create_material_expression(material, cls, x, y)
    n.set_editor_property("parameter_name", name)
    n.set_editor_property("group", group)
    if value is not None:
        n.set_editor_property("default_value", value)
    return n


def scalar(name, value, y):
    return param(unreal.MaterialExpressionScalarParameter, name, value, -1100, y, "Grim Channel")


def vector(name, rgb, y, group="Grim Colors"):
    return param(unreal.MaterialExpressionVectorParameter, name, unreal.LinearColor(*rgb, 1.0), -1100, y, group)


def texture(name, sampler, default, y):
    n = param(unreal.MaterialExpressionTextureSampleParameter2D, name, None, -1500, y, "Grim Textures")
    n.set_editor_property("sampler_type", sampler)
    n.set_editor_property("texture", unreal.load_asset(default))
    return n


ST = unreal.MaterialSamplerType
base = texture("BaseColorMap", ST.SAMPLERTYPE_COLOR, "/Engine/EngineResources/WhiteSquareTexture", -600)
normal = texture("NormalMap", ST.SAMPLERTYPE_NORMAL, "/Engine/EngineMaterials/DefaultNormal", 0)
orm = texture("RMMap", ST.SAMPLERTYPE_LINEAR_COLOR, "/Engine/EngineResources/WhiteSquareTexture", 300)  # glTF: G 거칠기 · B 금속
mask = texture("MaskMap", ST.SAMPLERTYPE_LINEAR_COLOR, "/Engine/EngineResources/WhiteSquareTexture", 600)  # 칸 번호가 0 이면 흰 마스크도 칠하지 않는다

CODE = """
float3 C[10] = { float3(0,0,0), Primary, Secondary, Leather, Metal, Lining, Skin, Hair, Eye, Under };
// 물들인 천은 표의 색보다 바래 보인다: 로브 · 안감은 채도를, 밝은 천(양피지 스톨)은 밝기를 누른다
int Dyed[3] = { 1, 5, 2 };
for (int d = 0; d < 3; ++d)
{
	float3 Dye = C[Dyed[d]];
	float Luma = dot(Dye, float3(0.2126, 0.7152, 0.0722));
	C[Dyed[d]] = lerp(Dye, Luma.xxx, d < 2 ? ClothFade : 0.0) * (1.0 - 0.4 * Luma);
}
// 아주 밝은 피부는 햇빛에서 하얗게 날아간다: 밝기 0.45 위만 색을 짙게 하고 낮춘다(중간 · 어두운 피부는 그대로)
float SkinLuma = dot(Skin, float3(0.2126, 0.7152, 0.0722));
C[6] = lerp(Skin, pow(max(Skin, 0.001), 1.3) * 0.78, saturate((SkinLuma - 0.45) / 0.22));
float3 Out = BC;
float3 M = saturate(Mask);
float3 Ref[3] = { RefR, RefG, RefB };
float Ch[3] = { ChannelR, ChannelG, ChannelB };
for (int i = 0; i < 3; ++i)
{
	int Index = (int)(Ch[i] + 0.5);
	if (Index > 0)
	{
		float3 Detail = clamp(BC / max(Ref[i], 0.004), 0.0, DetailMax);
		Out = lerp(Out, C[Index] * Detail, M[i]);
	}
}
return saturate(Out);
"""
node = mel.create_material_expression(material, unreal.MaterialExpressionCustom, -500, -300)
node.set_editor_property("code", CODE)
node.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT3)
node.set_editor_property("description", "GrimChannelTint")
names = ["BC", "Mask"] + CHANNELS + ["RefR", "RefG", "RefB", "ChannelR", "ChannelG", "ChannelB", "DetailMax", "ClothFade"]
inputs = []
for n in names:
    i = unreal.CustomInput()
    i.set_editor_property("input_name", n)
    inputs.append(i)
node.set_editor_property("inputs", inputs)
connect(base, "RGB", node, "BC")
connect(mask, "RGB", node, "Mask")
y = -900
for c in CHANNELS:
    connect(vector(c, (0.5, 0.5, 0.5), y), "", node, c)
    y += 130
for k in "RGB":
    connect(vector(f"Ref{k}", (0.5, 0.5, 0.5), y, "Grim Channel"), "", node, f"Ref{k}")
    connect(scalar(f"Channel{k}", 0.0, y + 70), "", node, f"Channel{k}")
    y += 200
connect(scalar("DetailMax", 2.5, y), "", node, "DetailMax")
connect(scalar("ClothFade", 0.45, y + 40), "", node, "ClothFade")

MP = unreal.MaterialProperty
mel.connect_material_property(node, "", MP.MP_BASE_COLOR)
mel.connect_material_property(normal, "RGB", MP.MP_NORMAL)
rough = mel.create_material_expression(material, unreal.MaterialExpressionMultiply, -400, 300)
rs = scalar("RoughnessScale", 1.0, y + 100)
connect(orm, "G", rough, "A")
connect(rs, "", rough, "B")
mel.connect_material_property(rough, "", MP.MP_ROUGHNESS)
metal = mel.create_material_expression(material, unreal.MaterialExpressionMultiply, -400, 450)
ms = scalar("MetallicScale", 1.0, y + 180)
connect(orm, "B", metal, "A")
connect(ms, "", metal, "B")
mel.connect_material_property(metal, "", MP.MP_METALLIC)

mel.layout_material_expressions(material)
mel.recompile_material(material)
eal.save_loaded_asset(material, False)
found = [str(n) for n in mel.get_vector_parameter_names(material)]
missing = [c for c in CHANNELS if c not in found]
unreal.log(f"make_character_material: {'OK' if not missing else 'FAIL'} 벡터 {found} · 빠진 칸 {missing}")
