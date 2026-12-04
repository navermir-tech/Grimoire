# 밤하늘 에셋 — 텍스처 여섯 장(art/sky/textures)과 하늘 돔 재질을 만든다. 쓰는 곳: Source/Grimoire/Environment/GrimNightSkyDome.cpp
#   UnrealEditor-Cmd.exe Grimoire.uproject -run=pythonscript -script="<경로>\Scripts\Environment\make_night_sky_assets.py" -unattended -nop4 -nosplash -nullrhi
#   GRIM_SKY_ONLY=textures 면 텍스처만, materials 면 재질만. 텍스처가 바뀌면 다시 돌리면 된다(재질은 그대로 이어진다).
#
# M_Sky_Night(Unlit · IsSky) → MI_Sky_Night(여느 밤) · MI_Sky_NightAurora(오로라). 오로라 계산은 정적 스위치 뒤에 있어 여느 밤 셰이더에는 아예 없다.
# 식은 art/tools/night_sky_preview.py 와 같다. 세기 · 색 · 달 자리는 게임이 넣는다(UGrimEnvironmentSettings 「Night Sky」).
import os

import unreal

eal = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary
tools = unreal.AssetToolsHelpers.get_asset_tools()
DIR = "/Game/Grimoire/Environment/Sky"
SRC = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()), "art", "sky", "textures")
ONLY = os.environ.get("GRIM_SKY_ONLY", "")

WRAP, CLAMP = unreal.TextureAddress.TA_WRAP, unreal.TextureAddress.TA_CLAMP
# 이름: (sRGB, 가로, 세로)
TEXTURES = {
    "T_Sky_StarTile": (False, WRAP, WRAP),
    "T_Sky_MilkyWay": (True, WRAP, CLAMP),
    "T_Sky_Moon_D": (True, CLAMP, CLAMP),
    "T_Sky_Moon_N": (False, CLAMP, CLAMP),
    "T_Sky_Aurora": (False, WRAP, WRAP),
    "T_Sky_AuroraFlow": (False, WRAP, WRAP),
}

# 별 · 은하수 · 달 둘(cd/m²). 밉은 화소 하나의 각으로 직접 정한다 — 면 경계 · 좌우 이음매에 선이 안 생긴다
SKY = """
const float3 D = normalize(-Parameters.CameraVector);
const float Pix = max(max(length(ddx(D)), length(ddy(D))), 1e-6);

// 세상 방향 → 별 방향: 해 · 달과 같은 축으로 돈다
const float3 L = float3(dot(D, SkyEast), dot(D, SkyUp), dot(D, cross(SkyEast, SkyUp)));
const float Lon = atan2(L.y, L.x) / 6.2831853 + SkyTurn;
const float Lat = asin(clamp(L.z, -1.0, 1.0));
float2 LonSC; sincos(Lon * 6.2831853, LonSC.x, LonSC.y);
const float3 Q = float3(cos(Lat) * LonSC.y, cos(Lat) * LonSC.x, L.z);

// 별 밭: 정육면체 여섯 면 × 2 × 2 장
const float3 A = abs(Q);
const int Axis = A.x >= A.y && A.x >= A.z ? 0 : (A.y >= A.z ? 1 : 2);
const float Major = Axis == 0 ? Q.x : (Axis == 1 ? Q.y : Q.z);
float2 Face = float2(Axis == 0 ? Q.y : Q.x, Axis == 2 ? Q.y : Q.z) / abs(Major);
Face = atan(Face) * 1.2732395 * 0.5 + 0.5;
const float3 Tile = StarTile.SampleLevel(StarTileSampler, Face * 2.0 + (Axis * 2 + (Major > 0.0 ? 1 : 0)) * float2(0.37, 0.61), log2(Pix * 2607.0) - 0.5).rgb;
const float4 Way = MilkyWayMap.SampleLevel(MilkyWayMapSampler, float2(Lon, 0.5 - Lat / 3.1415927), log2(Pix * 652.0));

const float3 Haze = Way.rgb * MilkyWay;
const float3 StarTint = lerp(float3(0.62, 0.78, 1.0), float3(0.95, 0.93, 1.0), Tile.g);
const float Pale = smoothstep(-0.35, 0.35, sin(frac(Lon) * 151.0) * sin((0.5 - Lat / 3.1415927) * 83.0));
float3 Out = StarTint * (Tile.r * Stars * (1.0 + 1.5 * dot(Way.rgb, 0.3333)))
	+ lerp(float3(0.36, 0.60, 1.0), float3(0.80, 0.76, 1.0), Pale) * (Way.a * BrightStars)
	+ Haze * (1.0 - Powder + Powder * Tile.b / 0.12);

const float3 Where[2] = { MoonDirection, SecondMoonDirection };
const float3 Shine[2] = { MoonColor, SecondMoonColor };
const float3 Glow[2] = { MoonHaloColor, SecondMoonHaloColor };
const float Radius[2] = { MoonRadius, SecondMoonRadius };
const float Phase[2] = { MoonPhase, SecondMoonPhase };
[unroll] for (int I = 0; I < 2; ++I)
{
	const float Away = length(D - Where[I]) / (2.0 * max(Radius[I], 1e-4));      // 달 지름으로 잰 거리
	float Cover = 0.0;
	[branch] if (Away < 0.56)
	{
		const float3 Right = normalize(cross(float3(0, 0, 1), Where[I]));
		const float R = sin(Radius[I]) * 1.02;
		const float2 P = float2(dot(D, Right), dot(D, cross(Where[I], Right))) / R;
		const float2 UV = float2(P.x, -P.y) * 0.5 + 0.5;
		const float Mip = log2(Pix * 512.0 / R);
		const float4 Face2 = MoonMap.SampleLevel(MoonMapSampler, UV, Mip);
		const float3 N = MoonNormal.SampleLevel(MoonNormalSampler, UV, Mip).rgb * 2.0 - 1.0;
		const float3 Light = float3(sin(Phase[I] * 6.2831853), 0.0, -cos(Phase[I] * 6.2831853));
		const float3 Ball = float3(P * 1.02, sqrt(saturate(1.0 - dot(P, P) * 1.04)));
		const float Lit = smoothstep(-0.02, 0.42, dot(N, Light)) * smoothstep(-0.08, 0.16, dot(Ball, Light));
		Cover = Face2.a;
		// 그늘 쪽은 별만 가리고 은하수 빛은 남긴다 — 하늘보다 검은 원판이 되지 않게
		Out = Out * (1.0 - Cover) + Cover * (Face2.rgb * Shine[I] * (Lit + 0.012) + Haze * (1.0 - Lit) * 0.8);
	}
	Out += Glow[I] * ((1.0 - Cover) * (exp(-max(Away - 0.5, 0.0) * 2.6) * 0.020 + exp(-Away * 0.7) * 0.004));
}
// 대기 빛: 달빛 받은 하늘을 짙은 남색으로 눌러 별이 보이게. 하늘빛 캡처에는 그대로 넣어 땅 밝기가 안 변한다
return Out * smoothstep(-0.04, 0.0, D.z) + Air * (View.RenderingReflectionCaptureMask > 0.0 ? float3(1, 1, 1) : AirColor);
"""

# 오로라: 하늘 높이 사이를 몇 걸음 걸어 바닥 그림을 위로 끌어올린다
AURORA = """
const float3 D = normalize(-Parameters.CameraVector);
[branch] if (D.z < 0.045) { return 0; }
const float Pix = max(max(length(ddx(D)), length(ddy(D))), 1e-6);
float2 Turn; sincos(radians(AuroraYaw), Turn.x, Turn.y);
const float2 Flat = float2(D.x * Turn.y + D.y * Turn.x, D.y * Turn.y - D.x * Turn.x) / D.z;
const float T = View.GameTime * AuroraSpeed;
const int Steps = (int)AuroraSteps;
const float Jitter = InterleavedGradientNoise(Parameters.SvPosition.xy, View.StateFrameIndexMod8);
float3 Sum = 0;
float3 Veil = 0;
[loop] for (int I = 0; I < Steps; ++I)
{
	const float K = (I + Jitter) / Steps;                        // 0 아랫단 ~ 1 꼭대기
	const float Height = (1.0 + AuroraTall * K * sqrt(K)) * AuroraScale;
	const float2 P = Flat * Height + float2(AuroraOffsetX, AuroraOffsetY);
	const float Mip = log2(Pix * 1024.0 * Height / (D.z * D.z));
	const float3 F = FlowMap.SampleLevel(FlowMapSampler, float2(P.y * 1.3 + T * 0.35, P.x * 1.3 - T * 0.2), Mip).rgb;
	const float3 C = CurtainMap.SampleLevel(CurtainMapSampler, float2(P.y + (F.x - 0.5) * 0.03 + T * 0.05, P.x + (F.y + F.z - 1.0) * AuroraBend), Mip).rgb;
	const float Foot = 0.02 + 0.40 * C.z * F.z;                  // 아래 끝은 자리마다 다른 높이에서 천천히 켜진다
	const float Profile = smoothstep(Foot - 0.05, Foot + AuroraFoot, K) * exp(-K * AuroraFall) * (1.0 - smoothstep(0.7, 1.0, K));
	const float Ray = 0.28 + 1.3 * C.z * sqrt(C.z);
	const float H = min(K * 1.1, 0.999) * 3.0;                   // 아래 → 꼭대기 네 색
	const float3 Hue = H < 1.0 ? lerp(AuroraLow, AuroraMid, smoothstep(0.0, 1.0, H)) : (H < 2.0 ? lerp(AuroraMid, AuroraHigh, smoothstep(1.0, 2.0, H)) : lerp(AuroraHigh, AuroraTop, smoothstep(2.0, 3.0, H)));
	Sum += Hue * (C.x * (0.35 + 0.65 * C.y) * Profile * Ray);
	// 커튼 둘레에 번지는 빛 — 첫 걸음의 값으로 한 번만
	if (I == 0) { Veil = (AuroraLow * 0.55 + AuroraHigh * 0.45) * ((0.25 + C.y * F.z * 1.5) * AuroraGlow); }
}
// 먼 커튼은 눌러 가까운 큰 띠가 주인공이 되게
return (Sum * (20.0 / Steps) + Veil) * (smoothstep(0.045, 0.16, D.z) * lerp(AuroraFar, 1.0, smoothstep(0.16, 0.42, D.z)));
"""

SKY_SCALARS = {"SkyTurn": 0, "Stars": 0.45, "BrightStars": 0.6, "MilkyWay": 0.24, "Powder": 0.28,
               "MoonRadius": 0.0183, "SecondMoonRadius": 0.0122, "MoonPhase": 0.5, "SecondMoonPhase": 0.4}
SKY_VECTORS = {"SkyEast": (0, 1, 0), "SkyUp": (0.42, 0, 0.91), "MoonDirection": (0.5, 0, 0.866), "SecondMoonDirection": (0.3, 0.6, 0.74),
               "MoonColor": (0.2, 0.18, 0.15), "SecondMoonColor": (0.17, 0.04, 0.014), "AirColor": (1, 1, 1), "MoonHaloColor": (0.7, 0.77, 0.9), "SecondMoonHaloColor": (0.38, 0.09, 0.03)}
# 접힘 두 단계(Q432 시안 — art/tools/make_night_sky.py 의 FOLD 와 짝): 해가 진 뒤 처음 보이는 자리
OFFSET = {"little": (0.30, 0.20), "more": (0.30, 0.90)}[os.environ.get("GRIM_AURORA_FOLD") or "little"]
AURORA_SCALARS = {"AuroraSpeed": 0.01, "AuroraSteps": 20, "AuroraYaw": -90, "AuroraTall": 2.2, "AuroraFall": 2.8, "AuroraScale": 0.085,
                  "AuroraOffsetX": OFFSET[0], "AuroraOffsetY": OFFSET[1], "AuroraFar": 0.22, "AuroraBend": 0.12, "AuroraFoot": 0.18, "AuroraGlow": 0.033}
AURORA_VECTORS = {"AuroraLow": (0.012, 0.3, 0.108), "AuroraMid": (0.009, 0.234, 0.24), "AuroraHigh": (0.114, 0.06, 0.3), "AuroraTop": (0.3, 0.06, 0.186)}


def import_textures():
    for name, (srgb, u, v) in TEXTURES.items():
        task = unreal.AssetImportTask()
        for key, value in {"filename": os.path.join(SRC, name + ".png"), "destination_path": DIR, "destination_name": name,
                           "automated": True, "replace_existing": True, "save": False}.items():
            task.set_editor_property(key, value)
        tools.import_asset_tasks([task])
        tex = eal.load_asset(f"{DIR}/{name}")
        if tex is None:
            raise RuntimeError(f"가져오기 실패 {name}")
        for key, value in {"compression_settings": unreal.TextureCompressionSettings.TC_BC7, "srgb": srgb, "address_x": u, "address_y": v,
                           "lod_group": unreal.TextureGroup.TEXTUREGROUP_SKYBOX, "never_stream": True}.items():
            tex.set_editor_property(key, value)
        eal.save_loaded_asset(tex, False)
        unreal.log(f"[밤하늘] 텍스처 {name} {tex.blueprint_get_size_x()}x{tex.blueprint_get_size_y()}")


def node(m, cls, x, y, **props):
    n = mel.create_material_expression(m, cls, x, y)
    for key, value in props.items():
        n.set_editor_property(key, value)
    return n


def link(a, b, pin):
    if not mel.connect_material_expressions(a, "", b, pin):
        raise RuntimeError(f"연결 실패 {a.get_name()} → {b.get_name()}.{pin}")


def custom(m, code, x, y, textures, scalars, vectors, group, sources=None):
    """HLSL 노드 하나와 그 입력(텍스처 · 스칼라 · 벡터 파라미터)."""
    sources = dict(sources or {})
    row = y
    for pin, tex in textures.items():
        asset = eal.load_asset(f"{DIR}/{tex}")
        sampler = unreal.MaterialSamplerType.SAMPLERTYPE_COLOR if TEXTURES[tex][0] else unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR
        sources[pin] = node(m, unreal.MaterialExpressionTextureObjectParameter, x - 700, row, parameter_name=pin, texture=asset, sampler_type=sampler, group=group)
        row += 120
    for name, value in scalars.items():
        sources[name] = node(m, unreal.MaterialExpressionScalarParameter, x - 700, row, parameter_name=name, default_value=value, group=group)
        row += 80
    for name, value in vectors.items():
        sources[name] = node(m, unreal.MaterialExpressionVectorParameter, x - 400, row, parameter_name=name, default_value=unreal.LinearColor(*value, 0), group=group)
        row += 80
    n = node(m, unreal.MaterialExpressionCustom, x, y, code=code.strip(), output_type=unreal.CustomMaterialOutputType.CMOT_FLOAT3)
    inputs = []
    for name in sources:
        item = unreal.CustomInput()
        item.set_editor_property("input_name", name)
        inputs.append(item)
    n.set_editor_property("inputs", inputs)
    for name, src in sources.items():
        link(src, n, name)
    return n


def add(m, a, b, x, y):
    n = node(m, unreal.MaterialExpressionAdd, x, y)
    link(a, n, "A")
    link(b, n, "B")
    return n


def make_material():
    path = f"{DIR}/M_Sky_Night"
    if eal.does_asset_exist(path):
        m = eal.load_asset(path)
        mel.delete_all_material_expressions(m)
    else:
        m = tools.create_asset("M_Sky_Night", DIR, unreal.Material, unreal.MaterialFactoryNew())
    m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    m.set_editor_property("is_sky", True)
    m.set_editor_property("two_sided", True)
    # 돔이 보이는 동안 엔진은 하늘을 안 그린다 → 대기 빛과 지는 해 원반을 여기서 더한다
    air = node(m, unreal.MaterialExpressionSkyAtmosphereViewLuminance, -1000, -1000)
    disk = node(m, unreal.MaterialExpressionSkyAtmosphereLightDiskLuminance, -600, -1000)
    sky = custom(m, SKY, -600, -800, {"StarTile": "T_Sky_StarTile", "MilkyWayMap": "T_Sky_MilkyWay", "MoonMap": "T_Sky_Moon_D", "MoonNormal": "T_Sky_Moon_N"},
                 SKY_SCALARS, SKY_VECTORS, "Sky", {"Air": air})
    aurora = custom(m, AURORA, -600, 1400, {"CurtainMap": "T_Sky_Aurora", "FlowMap": "T_Sky_AuroraFlow"}, AURORA_SCALARS, AURORA_VECTORS, "Aurora")
    none = node(m, unreal.MaterialExpressionConstant3Vector, -600, 1250)
    switch = node(m, unreal.MaterialExpressionStaticSwitchParameter, -250, 1300, parameter_name="UseAurora", default_value=False, group="Aurora")
    link(aurora, switch, "True")
    link(none, switch, "False")
    out = add(m, add(m, disk, sky, -250, -900), switch, 50, 0)
    mel.connect_material_property(out, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    mel.recompile_material(m)
    eal.save_loaded_asset(m, False)
    for name, on in (("MI_Sky_Night", False), ("MI_Sky_NightAurora", True)):
        p = f"{DIR}/{name}"
        mi = eal.load_asset(p) if eal.does_asset_exist(p) else tools.create_asset(name, DIR, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
        mel.set_material_instance_parent(mi, m)
        mel.set_material_instance_static_switch_parameter_value(mi, "UseAurora", on)
        mel.update_material_instance(mi)
        eal.save_loaded_asset(mi, False)
        unreal.log(f"[밤하늘] 재질 {p} UseAurora={on}")


if ONLY != "materials":
    import_textures()
if ONLY != "textures":
    make_material()
unreal.log("[밤하늘] 끝")
