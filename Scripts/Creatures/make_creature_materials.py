# 마법 생물 Tripo 메시의 재질 — docs/art/creature-3d.md 「마법 층」의 「발광 · 색 변이 재질 마스크」.
#  - 마스터 M_GrimCreature: 기본색 · 노멀 · RM(glTF — G 거칠기 · B 금속) + **색으로 고르는 마스크**
#    마스크 = 기본색의 색상(Hue)이 MaskHueCenter ± MaskHueWidth 안 · 채도 ≥ MaskMinSat · 밝기 ≥ MaskMinVal
#           × 몸 안 자리(물체 로컬 경계 상자의 0~1 비율 RegionMin ~ RegionMax — 여우 꼬리 · 멧돼지 등 능선만 고를 때)
#    발광 = 기본색 × 마스크 × GlowStrength × GlowTint, 색 변이 = 마스크 안의 색상을 VariantHueShift 만큼 돌림(재칼로프 뿔 색 변이),
#    마스크 안 채도 · 밝기 낮춤 MaskDesaturate · MaskValueScale(켈피 갈기 — 형광 대신 젖은 물풀).
#    손으로 마스크를 칠하지 않는다 — Tripo 텍스처가 바뀌어도 그대로 맞는다.
#    개체 색(Q254): 마스크 밖 털 전체 = 기본색 × (1 + BodyTintDelta), 마스크 안 색상 = VariantHueShift + InstanceHueShift.
#    개체 값은 MID 가 아니라 **커스텀 프리미티브 데이터**(CPD 0~2 BodyTintDelta · 3 InstanceHueShift · 4 SexPuff)로 게임이 넣는다
#    (AGrimCreature::ApplyMeshVariation) — 개체마다 MID 를 만들면 나나이트 재질 묶음이 개체 수만큼 갈라진다. 안 넣으면 0 = 종 그대로.
#    성별 부위(Q254 「정점 마스크」): 정적 스위치 UseSexPuff 가 켜진 MI(리깅 몸 MI_<종>_Rig)만 정점 색 R × SexPuff(cm) 만큼
#    법선 방향으로 민다 — 꺼진 MI(나나이트 정적 몸)는 WPO 가 없다.
#  - 종마다 MI_<종>(값은 아래 SPECIES), 텍스처 이름을 규칙대로(T_<종>_BC · _N · _RM), Interchange 가 만든 tripo_material 은 지운다.
#   UnrealEditor-Cmd.exe Grimoire.uproject -run=pythonscript -script="<경로>\Scripts\Creatures\make_creature_materials.py" -unattended -nop4 -nosplash -nullrhi
import os

import unreal

eal = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary
tools = unreal.AssetToolsHelpers.get_asset_tools()
ROOT = "/Game/Grimoire/Creatures"
MASTER = f"{ROOT}/Shared/M_GrimCreature"

# 발광 세기 기준(2026-11-30 메인 검수 — 「켈피 갈기가 한낮에 형광 청록」): 낮에는 거의 색만 보이고 밤에 은은하게 — 콘셉트의
# 「젖은 물풀이 빛을 머금은」 정도. 처음 값(켈피 2 · 검은 개 8 · 멧돼지 · 여우 6)은 밤에 바닥까지 비췄다(Lumen 이 발광을 빛으로 쓴다).
# 확인은 shoot_creature_check.ps1 낮 · -Night 전후 그림(check-<종>-close[-night]-glowbefore/after.jpg).
# 종 → MI 값. Hue 는 0~1(0 빨강 · 0.08 주황 · 0.17 노랑 · 0.33 초록 · 0.5 청록 · 0.66 파랑). Region 은 로컬 경계 상자 비율(X · Y · Z).
SPECIES = {
    "BlackDog": dict(MaskHueCenter=0.05, MaskHueWidth=0.05, MaskMinSat=0.55, MaskMinVal=0.35, GlowStrength=1.2, GlowTint=(1.0, 0.55, 0.25)),
    "Jackalope": dict(MaskHueCenter=0.26, MaskHueWidth=0.09, MaskMinSat=0.25, MaskMinVal=0.35, GlowStrength=0.05, GlowTint=(0.8, 1.0, 0.7)),
    "Kelpie": dict(MaskHueCenter=0.52, MaskHueWidth=0.10, MaskMinSat=0.35, MaskMinVal=0.50, GlowStrength=0.12, GlowTint=(0.65, 0.85, 0.9), MaskDesaturate=0.35, MaskValueScale=0.85),
    "HillBoar": dict(MaskHueCenter=0.09, MaskHueWidth=0.06, MaskMinSat=0.55, MaskMinVal=0.60, GlowStrength=0.8, GlowTint=(1.0, 0.65, 0.35),
                     RegionMin=(0.0, 0.0, 0.62), RegionMax=(1.0, 1.0, 1.0)),
    "FoxfireFox": dict(MaskHueCenter=0.04, MaskHueWidth=0.05, MaskMinSat=0.60, MaskMinVal=0.45, GlowStrength=0.9, GlowTint=(1.0, 0.55, 0.25),
                       RegionMin=(0.0, 0.0, 0.0), RegionMax=(1.0, 0.42, 1.0)),
    "Mandrake": dict(GlowStrength=0.0),
    # 2026-12-01 새 다섯 · 남은 셋(docs/art/creature-3d.md 「2단계 둘째」). 무지갯빛(방울코 · 산산이) · 거울(거울못)은 이 마스터가 아니라 다음 재질 일
    "Shatterling": dict(MaskHueCenter=0.10, MaskHueWidth=0.05, MaskMinSat=0.50, MaskMinVal=0.60, GlowStrength=0.15, GlowTint=(1.0, 0.8, 0.5)),  # 호박 심장 · 금빛 모서리(0.3 은 밤에 모서리가 번쩍 — 12-01 확인 맵)
    "BubbleSnout": dict(GlowStrength=0.0),
    "GeodeWalker": dict(MaskHueCenter=0.80, MaskHueWidth=0.08, MaskMinSat=0.40, MaskMinVal=0.40, GlowStrength=0.35, GlowTint=(0.85, 0.55, 1.0)),  # 보라 정동 · 수정 다리(1.0 은 밤에 바닥까지 보라 — 12-01 확인 맵)
    "MirrorPond": dict(GlowStrength=0.0),
    "EmberThief": dict(MaskHueCenter=0.07, MaskHueWidth=0.05, MaskMinSat=0.60, MaskMinVal=0.50, GlowStrength=1.2, GlowTint=(1.0, 0.6, 0.3)),  # 목주머니 불씨
    "Wolpertinger": dict(MaskHueCenter=0.20, MaskHueWidth=0.06, MaskMinSat=0.30, MaskMinVal=0.45, GlowStrength=0.15, GlowTint=(0.8, 1.0, 0.6)),  # 비막 혈맥
    "Erdhenne": dict(GlowStrength=0.0),
    "Barometz": dict(GlowStrength=0.0),
    # 2026-12-02 남은 16종 마법 층(메인 「② 마법 층 재질」): 낮엔 색 · 밤에 은은하게. UE 는 머리가 +Y(꼬리가 Y 0 쪽)
    "Baku": dict(MaskHueCenter=0.7, MaskHueWidth=0.5, MaskMinSat=0.0, MaskMaxSat=0.22, MaskMinVal=0.80, RegionMin=(0.0, 0.40, 0.25), RegionMax=(1.0, 1.0, 1.0),
                 GlowStrength=2.5, GlowTint=(0.85, 0.85, 1.0), GlowPulse=0.3, GlowPulseSpeed=1.3),  # 남보라 앞몸의 흰 별 점(엉덩이 회백 안장은 영역 밖) · 반짝
    "DryadStag": dict(MaskHueCenter=0.08, MaskHueWidth=0.05, MaskMinSat=0.55, MaskMinVal=0.55, GlowStrength=1.0, GlowTint=(1.0, 0.7, 0.3), GlowPulse=0.2, GlowPulseSpeed=1.0),  # 가슴 · 다리 껍질 틈 호박 수액
    "KudaFox": dict(GlowStrength=0.0),  # 바람 리본은 따로 메시(SM_KudaFoxRibbon · M_GrimWindRibbon)
    "KikimoraHeron": dict(GlowStrength=0.0),
    "HiisiTortoise": dict(MaskHueCenter=0.11, MaskHueWidth=0.04, MaskMinSat=0.55, MaskMinVal=0.70, GlowStrength=0.3, GlowTint=(1.0, 0.75, 0.35), GlowPulse=0.15, GlowPulseSpeed=0.8,
                          RegionMin=(0.0, 0.0, 0.70), RegionMax=(1.0, 1.0, 1.0)),  # 그루터기 나이테 · 버섯(위 30 %)
    "LouCarcolh": dict(MaskHueCenter=0.48, MaskHueWidth=0.08, MaskMinSat=0.30, MaskMinVal=0.30, GlowStrength=1.0, GlowTint=(0.45, 1.0, 0.9), GlowPulse=0.2, GlowPulseSpeed=0.9,
                       RegionMin=(0.0, 0.0, 0.25), RegionMax=(1.0, 1.0, 1.0),
                       IridStrength=1.5, IridMaskMix=1.0, IridRange=1.6, IridOffset=0.40, RoughnessScale=0.45,
                       UnmaskedTint=(0.95, 1.12, 0.72)),  # 껍데기 속 물빛 · 시선각 무지갯빛 · 매끈, 몸은 연두 · 호박 쪽(불투명 재질의 근사 — 진짜 반투명은 따로 재질 일)
    "Halcyon": dict(MaskHueCenter=0.50, MaskHueWidth=0.06, MaskMinSat=0.25, MaskMaxSat=0.6, MaskMinVal=0.75, RegionMin=(0.0, 0.0, 0.0), RegionMax=(1.0, 0.45, 0.45),
                    GlowStrength=0.4, GlowTint=(0.6, 1.0, 1.0), GlowPulse=0.3, GlowPulseSpeed=1.2),  # 꼬리깃 끝 물결 무늬(꼬리 쪽 · 아래)
    "Siren": dict(IridStrength=0.9, IridRange=2.0, IridOffset=0.55, RoughnessScale=0.6,
                  MaskHueCenter=0.62, MaskHueWidth=0.10, MaskMinSat=0.15, MaskMinVal=0.70, RegionMin=(0.0, 0.0, 0.0), RegionMax=(1.0, 1.0, 0.25),
                  GlowStrength=0.15, GlowTint=(0.8, 0.85, 1.0)),  # 은빛 비늘 · 오팔 시선각 색, 꼬리지느러미 은은한 빛
    "ThunderHawk": dict(MaskHueCenter=0.12, MaskHueWidth=0.05, MaskMinSat=0.50, MaskMinVal=0.50, GlowStrength=1.0, GlowTint=(1.0, 0.85, 0.4), GlowPulse=0.35, GlowPulseSpeed=2.2,
                        RegionMin=(0.0, 0.0, 0.30), RegionMax=(1.0, 1.0, 1.0)),  # 날개 금빛 번개 줄(노란 발은 아래 30 % 라 빼고) · 번쩍임
    "Thunderbird": dict(MaskHueCenter=0.11, MaskHueWidth=0.05, MaskMinSat=0.40, MaskMinVal=0.45, GlowStrength=0.9, GlowTint=(1.0, 0.85, 0.45), GlowPulse=0.35, GlowPulseSpeed=1.6,
                        RegionMin=(0.0, 0.0, 0.25), RegionMax=(1.0, 1.0, 1.0),
                        IridStrength=1.8, IridRange=0.15, IridOffset=0.42),  # 금빛 깃맥 + 콘셉트의 청록 · 녹색 무지갯빛 깃
    "Karkinos": dict(MaskHueCenter=0.47, MaskHueWidth=0.09, MaskMinSat=0.15, MaskMinVal=0.20, GlowStrength=1.5, GlowTint=(0.45, 1.0, 0.9), GlowPulse=0.25, GlowPulseSpeed=0.9,
                     PatternStrength=0.22, PatternScale=0.02, PatternWidth=0.05, PatternTint=(0.3, 1.0, 0.9), PatternRegionMin=(0.0, 0.0, 0.35), PatternRegionMax=(1.0, 1.0, 0.9)),  # 껍데기 틈 청록 빛줄
    "Otso": dict(PatternStrength=0.08, PatternScale=0.035, PatternWidth=0.035, PatternTint=(1.0, 0.72, 0.28), PatternRegionMin=(0.0, 0.0, 0.05), PatternRegionMax=(1.0, 1.0, 0.62),
                 GlowPulse=0.2, GlowPulseSpeed=0.7,
                 MaskHueCenter=0.80, MaskHueWidth=0.10, MaskMinSat=0.15, MaskMinVal=0.6, RegionMin=(0.0, 0.0, 0.62), RegionMax=(1.0, 1.0, 1.0),
                 GlowStrength=0.4, GlowTint=(0.75, 0.8, 1.0)),  # 털 속 금빛 덩굴 선(절차 무늬 — 등 숲 아래 몸) · 등 버섯 연보라 발광
    "Afanc": dict(MaskHueCenter=0.62, MaskHueWidth=0.06, MaskMinSat=0.50, MaskMinVal=0.40, GlowStrength=1.4, GlowTint=(0.45, 0.7, 1.0), GlowPulse=0.25, GlowPulseSpeed=1.1),  # 골판 틈 파란 물빛
    "Raiju": dict(MaskHueCenter=0.12, MaskHueWidth=0.05, MaskMinSat=0.55, MaskMinVal=0.55, GlowStrength=1.6, GlowTint=(1.0, 0.85, 0.35), GlowPulse=0.4, GlowPulseSpeed=3.0,
                  GlowGradAxis=(0.0, -1.0, 0.6), GlowGradPow=1.2),  # 금빛 꼬리(뿌리 → 끝 · 위로 짙어짐) · 등 지그재그 · 번쩍임
    "Peryton": dict(MaskHueCenter=0.38, MaskHueWidth=0.15, MaskMinSat=0.08, MaskMinVal=0.35, GlowStrength=1.2, GlowTint=(0.6, 1.0, 0.75),
                    RegionMin=(0.0, 0.0, 0.78), RegionMax=(1.0, 1.0, 1.0), GlowPulse=0.2, GlowPulseSpeed=1.0),  # 뿔 끝 연녹(위 22 %)
    # 폭풍 해파리(블렌더 직접 — art/tools/blender_storm_jelly.py): 우산 안 · 리본의 노란 번개 무늬 맥박 발광 + 막의 프레넬 무지갯빛(반투명 대신 — 나나이트 불투명)
    "StormJelly": dict(MaskHueCenter=0.13, MaskHueWidth=0.06, MaskMinSat=0.45, MaskMinVal=0.6, GlowStrength=1.0, GlowTint=(1.0, 0.85, 0.4),
                       GlowPulse=0.5, GlowPulseSpeed=2.2, IridStrength=0.45, IridRange=1.0, IridOffset=0.55, IridMaskMix=0.0, RoughnessScale=0.8),
}


def log(msg):
    unreal.log(f"make_creature_materials: {msg}")


def _expr(m, cls, x, y):
    return mel.create_material_expression(m, cls, x, y)


def _connect(a, a_out, b, b_in):
    if not mel.connect_material_expressions(a, a_out, b, b_in):
        raise RuntimeError(f"연결 실패 {a.get_name()}.{a_out} -> {b.get_name()}.{b_in}")


def _scalar(m, name, v, x, y):
    n = _expr(m, unreal.MaterialExpressionScalarParameter, x, y)
    n.set_editor_property("parameter_name", name)
    n.set_editor_property("default_value", v)
    n.set_editor_property("group", "Grim Mask")
    return n


def _vector(m, name, v, x, y):
    n = _expr(m, unreal.MaterialExpressionVectorParameter, x, y)
    n.set_editor_property("parameter_name", name)
    n.set_editor_property("default_value", unreal.LinearColor(v[0], v[1], v[2], 1.0))
    n.set_editor_property("group", "Grim Mask")
    return n


def _cpd(node, index):
    """커스텀 프리미티브 데이터 칸 — 개체 값(Q254). 컴포넌트가 안 넣으면 0."""
    node.set_editor_property("use_custom_primitive_data", True)
    node.set_editor_property("primitive_data_index", index)
    return node


def _tex(m, name, x, y, sampler):
    n = _expr(m, unreal.MaterialExpressionTextureSampleParameter2D, x, y)
    n.set_editor_property("parameter_name", name)
    n.set_editor_property("sampler_type", sampler)
    n.set_editor_property("group", "Grim Textures")
    return n


def _custom(m, code, inputs, out_type, x, y, desc):
    n = _expr(m, unreal.MaterialExpressionCustom, x, y)
    n.set_editor_property("code", code)
    n.set_editor_property("output_type", out_type)
    n.set_editor_property("description", desc)
    ins = []
    for nm in inputs:
        ci = unreal.CustomInput()
        ci.set_editor_property("input_name", nm)
        ins.append(ci)
    n.set_editor_property("inputs", ins)
    return n


HSV = """
float4 K = float4(0.0, -1.0 / 3.0, 2.0 / 3.0, -1.0);
float4 p = lerp(float4(C.bg, K.wz), float4(C.gb, K.xy), step(C.b, C.g));
float4 q = lerp(float4(p.xyw, C.r), float4(C.r, p.yzx), step(p.x, C.r));
float d = q.x - min(q.w, q.y);
float e = 1.0e-10;
float3 hsv = float3(abs(q.z + (q.w - q.y) / (6.0 * d + e)), d / (q.x + e), q.x);
"""

MASK_CODE = HSV + """
float dh = abs(frac(hsv.x - Center + 0.5) - 0.5);
float m = saturate((Width - dh) / max(Width * 0.35, 1e-4));
m *= saturate((hsv.y - MinSat) * 8.0) * saturate((hsv.z - MinVal) * 8.0);
m *= saturate((MaxSat - hsv.y) * 8.0);                 // 흰 별 점처럼 채도 낮은 것만(맥) — 기본 1 이면 그대로
float3 r = (Local - BMin) / max(BMax - BMin, 1e-3);
float3 inside = step(RMin, r) * step(r, RMax);
float3 rr = (r - RMin) / max(RMax - RMin, 1e-3);
// 축 방향 그라데이션(라이쥬 꼬리 뿌리 → 끝) — 축이 0 이면 1
float g = dot(GradAxis, GradAxis) > 0.0 ? pow(saturate(dot(rr - 0.5, GradAxis) + 0.5), GradPow) : 1.0;
return m * inside.x * inside.y * inside.z * g;
"""

SHIFT_CODE = HSV + """
hsv.x = frac(hsv.x + Shift * M);
hsv.y *= 1.0 - Desat * M;        // 마스크 안만 채도 낮춤(켈피 갈기 — 형광 대신 젖은 물풀)
hsv.z *= lerp(1.0, ValScale, M); // 마스크 안만 조금 어둡게
float3 rgb = saturate(abs(frac(hsv.xxx + float3(1.0, 2.0 / 3.0, 1.0 / 3.0)) * 6.0 - 3.0) - 1.0);
return hsv.z * lerp(float3(1, 1, 1), rgb, hsv.y);
"""

MAGIC_BASE_CODE = """
float3 c = Base * lerp(UnTint, float3(1, 1, 1), M);       // 마스크 밖 색조(달팽이 몸 연두 · 호박)
float h = frac(Fres * IridRange + IridOffset);
float3 irid = saturate(abs(frac(h + float3(1.0, 2.0 / 3.0, 1.0 / 3.0)) * 6.0 - 3.0) - 1.0);
irid = lerp(float3(1, 1, 1), irid, 0.55);
float k = saturate(IridStrength * Fres * lerp(1.0, M, IridMaskMix));
return lerp(c, c * irid * 1.5 + irid * 0.08, k);
"""

MAGIC_EMIS_CODE = """
float pulse = 1.0 + Pulse * sin(Time * PulseSpeed);
float3 e = Base * M * GlowStr * GlowTint * pulse;
float3 r = (Local - BMin) / max(BMax - BMin, 1e-3);
float3 inside = step(PRMin, r) * step(r, PRMax);
float a = Local.x * PatS, b = Local.y * PatS, cz = Local.z * PatS;
float v = sin(a * 1.3 + sin(cz * 0.7) * 2.2 + sin(b * 0.5) * 1.5);
float w = sin(b * 1.1 + sin(a * 0.8) * 2.0 + cz * 0.4);
float ln = saturate(1.0 - abs(v) / PatW) + 0.7 * saturate(1.0 - abs(w) / PatW);   // 「line」은 HLSL 예약어(지오메트리 셰이더) — 쓰면 마스터 전체가 컴파일 실패로 기본 재질이 된다
e += PatTint * PatStr * saturate(ln) * inside.x * inside.y * inside.z * pulse;
return e;
"""


def make_master(any_tex):
    if eal.does_asset_exist(MASTER):
        m = eal.load_asset(MASTER)
        mel.delete_all_material_expressions(m)
    else:
        m = tools.create_asset("M_GrimCreature", f"{ROOT}/Shared", unreal.Material, unreal.MaterialFactoryNew())
    # 게임(-game)에서 쓰는 곳 — 없으면 「missing usage flag Nanite! Default Material will be used」(2026-11-30 확인 맵)
    m.set_editor_property("used_with_nanite", True)
    m.set_editor_property("used_with_static_lighting", True)
    m.set_editor_property("used_with_skeletal_mesh", True)  # 리깅 몸(Q253) — MI_<종>_Rig
    bc = _tex(m, "BaseColor", -1400, -300, unreal.MaterialSamplerType.SAMPLERTYPE_COLOR)
    bc.set_editor_property("texture", any_tex["BC"])
    nrm = _tex(m, "Normal", -1400, 100, unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL)
    nrm.set_editor_property("texture", any_tex["N"])
    rm = _tex(m, "RM", -1400, 400, unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)
    rm.set_editor_property("texture", any_tex["RM"])
    mel.connect_material_property(nrm, "RGB", unreal.MaterialProperty.MP_NORMAL)
    mel.connect_material_property(rm, "B", unreal.MaterialProperty.MP_METALLIC)

    local = _expr(m, unreal.MaterialExpressionLocalPosition, -1400, 800)
    bounds = _expr(m, unreal.MaterialExpressionObjectLocalBounds, -1400, 900)
    mask = _custom(m, MASK_CODE, ["C", "Center", "Width", "MinSat", "MinVal", "Local", "BMin", "BMax", "RMin", "RMax", "MaxSat", "GradAxis", "GradPow"],
                   unreal.CustomMaterialOutputType.CMOT_FLOAT1, -900, 400, "GrimColorMask")
    _connect(bc, "RGB", mask, "C")
    _connect(_scalar(m, "MaskHueCenter", 0.05, -1150, 500), "", mask, "Center")
    _connect(_scalar(m, "MaskHueWidth", 0.05, -1150, 560), "", mask, "Width")
    _connect(_scalar(m, "MaskMinSat", 0.5, -1150, 620), "", mask, "MinSat")
    _connect(_scalar(m, "MaskMinVal", 0.4, -1150, 680), "", mask, "MinVal")
    _connect(local, "", mask, "Local")
    _connect(bounds, "Min", mask, "BMin")
    _connect(bounds, "Max", mask, "BMax")
    _connect(_vector(m, "RegionMin", (0, 0, 0), -1150, 1000), "RGB", mask, "RMin")
    _connect(_vector(m, "RegionMax", (1, 1, 1), -1150, 1100), "RGB", mask, "RMax")
    _connect(_scalar(m, "MaskMaxSat", 1.0, -1150, 740), "", mask, "MaxSat")
    _connect(_vector(m, "GlowGradAxis", (0, 0, 0), -1150, 1200), "RGB", mask, "GradAxis")
    _connect(_scalar(m, "GlowGradPow", 1.0, -1150, 1280), "", mask, "GradPow")

    shifted = _custom(m, SHIFT_CODE, ["C", "Shift", "M", "Desat", "ValScale"], unreal.CustomMaterialOutputType.CMOT_FLOAT3, -600, -300, "GrimVariantHue")
    _connect(bc, "RGB", shifted, "C")
    hue_sum = _expr(m, unreal.MaterialExpressionAdd, -750, -200)
    _connect(_scalar(m, "VariantHueShift", 0.0, -900, -230), "", hue_sum, "A")
    _connect(_cpd(_scalar(m, "InstanceHueShift", 0.0, -900, -170), 3), "", hue_sum, "B")
    _connect(hue_sum, "", shifted, "Shift")
    _connect(_scalar(m, "MaskDesaturate", 0.0, -900, -140), "", shifted, "Desat")
    _connect(_scalar(m, "MaskValueScale", 1.0, -900, -80), "", shifted, "ValScale")
    _connect(mask, "", shifted, "M")
    # 털 전체 색조 곱(마스크 밖만) — 개체 색(Q254)
    tint = _expr(m, unreal.MaterialExpressionLinearInterpolate, -400, -300)
    one = _expr(m, unreal.MaterialExpressionConstant3Vector, -750, -60)
    one.set_editor_property("constant", unreal.LinearColor(1, 1, 1, 1))
    tint_mul = _expr(m, unreal.MaterialExpressionAdd, -550, -150)
    _connect(_cpd(_vector(m, "BodyTintDelta", (0, 0, 0), -750, -150), 0), "RGB", tint_mul, "A")
    _connect(one, "", tint_mul, "B")
    _connect(tint_mul, "", tint, "A")
    _connect(one, "", tint, "B")
    _connect(mask, "", tint, "Alpha")
    tinted = _expr(m, unreal.MaterialExpressionMultiply, -250, -300)
    _connect(shifted, "", tinted, "A")
    _connect(tint, "", tinted, "B")
    # 마법 층(2026-12-02 남은 16종): 마스크 밖 색조 · 시선각 무지갯빛(천둥새 깃 · 세이렌 오팔 · 달팽이 껍데기) — 기본값이면 그대로
    fres = _expr(m, unreal.MaterialExpressionFresnel, -600, -600)
    fres.set_editor_property("exponent", 3.0)
    magic_base = _custom(m, MAGIC_BASE_CODE, ["Base", "M", "Fres", "UnTint", "IridStrength", "IridRange", "IridOffset", "IridMaskMix"],
                         unreal.CustomMaterialOutputType.CMOT_FLOAT3, -150, -450, "GrimMagicBase")
    _connect(tinted, "", magic_base, "Base")
    _connect(mask, "", magic_base, "M")
    _connect(fres, "", magic_base, "Fres")
    _connect(_vector(m, "UnmaskedTint", (1, 1, 1), -450, -700), "RGB", magic_base, "UnTint")
    _connect(_scalar(m, "IridStrength", 0.0, -450, -620), "", magic_base, "IridStrength")
    _connect(_scalar(m, "IridRange", 1.0, -450, -560), "", magic_base, "IridRange")
    _connect(_scalar(m, "IridOffset", 0.45, -450, -500), "", magic_base, "IridOffset")
    _connect(_scalar(m, "IridMaskMix", 0.0, -450, -440), "", magic_base, "IridMaskMix")
    mel.connect_material_property(magic_base, "", unreal.MaterialProperty.MP_BASE_COLOR)
    rough = _expr(m, unreal.MaterialExpressionMultiply, -1100, 500)
    _connect(rm, "G", rough, "A")
    _connect(_scalar(m, "RoughnessScale", 1.0, -1250, 560), "", rough, "B")
    mel.connect_material_property(rough, "", unreal.MaterialProperty.MP_ROUGHNESS)

    # 성별 부위 부풀림(Q254 정점 마스크) — 정적 스위치가 꺼진 MI 는 WPO 없음(나나이트 정적 몸 비용 그대로)
    vc = _expr(m, unreal.MaterialExpressionVertexColor, -900, 1300)
    nrm_ws = _expr(m, unreal.MaterialExpressionVertexNormalWS, -900, 1400)
    puff = _expr(m, unreal.MaterialExpressionMultiply, -650, 1300)
    _connect(vc, "R", puff, "A")
    _connect(_cpd(_scalar(m, "SexPuff", 0.0, -900, 1500), 4), "", puff, "B")
    puff_v = _expr(m, unreal.MaterialExpressionMultiply, -450, 1350)
    _connect(puff, "", puff_v, "A")
    _connect(nrm_ws, "", puff_v, "B")
    sw = _expr(m, unreal.MaterialExpressionStaticSwitchParameter, -250, 1350)
    sw.set_editor_property("parameter_name", "UseSexPuff")
    sw.set_editor_property("default_value", False)
    sw.set_editor_property("group", "Grim Mask")
    zero = _expr(m, unreal.MaterialExpressionConstant3Vector, -450, 1450)
    _connect(puff_v, "", sw, "True")
    _connect(zero, "", sw, "False")
    mel.connect_material_property(sw, "", unreal.MaterialProperty.MP_WORLD_POSITION_OFFSET)

    # 발광 = 마스크 × 세기 × 색 × 맥박 + 절차 무늬(오초 털 속 금빛 덩굴 선 — 영역 안만)
    t = _expr(m, unreal.MaterialExpressionTime, -600, 300)
    emis = _custom(m, MAGIC_EMIS_CODE, ["Base", "M", "GlowStr", "GlowTint", "Time", "Pulse", "PulseSpeed",
                                        "Local", "BMin", "BMax", "PatS", "PatW", "PatStr", "PatTint", "PRMin", "PRMax"],
                   unreal.CustomMaterialOutputType.CMOT_FLOAT3, -100, 300, "GrimMagicEmissive")
    _connect(tinted, "", emis, "Base")
    _connect(mask, "", emis, "M")
    _connect(_scalar(m, "GlowStrength", 0.0, -400, 420), "", emis, "GlowStr")
    _connect(_vector(m, "GlowTint", (1, 1, 1), -400, 480), "RGB", emis, "GlowTint")
    _connect(t, "", emis, "Time")
    _connect(_scalar(m, "GlowPulse", 0.0, -400, 560), "", emis, "Pulse")
    _connect(_scalar(m, "GlowPulseSpeed", 1.5, -400, 620), "", emis, "PulseSpeed")
    _connect(local, "", emis, "Local")
    _connect(bounds, "Min", emis, "BMin")
    _connect(bounds, "Max", emis, "BMax")
    _connect(_scalar(m, "PatternScale", 0.05, -400, 680), "", emis, "PatS")
    _connect(_scalar(m, "PatternWidth", 0.08, -400, 740), "", emis, "PatW")
    _connect(_scalar(m, "PatternStrength", 0.0, -400, 800), "", emis, "PatStr")
    _connect(_vector(m, "PatternTint", (1.0, 0.75, 0.3), -400, 860), "RGB", emis, "PatTint")
    _connect(_vector(m, "PatternRegionMin", (0, 0, 0), -400, 940), "RGB", emis, "PRMin")
    _connect(_vector(m, "PatternRegionMax", (1, 1, 1), -400, 1020), "RGB", emis, "PRMax")
    mel.connect_material_property(emis, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    mel.recompile_material(m)
    eal.save_loaded_asset(m, False)
    return m


# 따로 만든 반투명 부위 — 종 → (메시 이름, 색, 발광, 불투명도). 메시는 import_creature_mesh.py 의 KIND=ribbon 으로 가져온다.
#  대롱여우: 콘셉트의 「꼬리 끝에서 흘러나오는 옅은 연두 바람 결」 — 낮에는 옅은 비단 띠, 밤에는 은은하게.
RIBBONS = {
    "KudaFox": ("SM_KudaFoxRibbon", (0.3, 0.95, 0.55), 0.9, 0.85),   # 첫 값(연한 0.62 · 1 · 0.72, 불투명 0.55)은 낮 흰 바닥에서 안 보였다
}
RIBBON_MASTER = f"{ROOT}/Shared/M_GrimWindRibbon"

RIBBON_OPACITY_CODE = """
float edge = saturate(1.0 - abs(UV.x - 0.5) * 2.0);
edge = edge * edge * (3.0 - 2.0 * edge);
float fade = saturate(UV.y * 8.0) * pow(saturate(1.0 - UV.y), 1.3);   // 뿌리(꼬리 속)에서 떠오르고 끝으로 사라진다
float flow = 0.55 + 0.45 * sin((UV.y * Streaks - Time * Speed) * 6.2832 + UV.x * 2.0);
return saturate(edge * fade * flow) * Opacity;
"""
RIBBON_EMIS_CODE = """
float flow = 0.7 + 0.3 * sin((UV.y * Streaks - Time * Speed) * 6.2832 + UV.x * 2.0);
return Tint * Glow * flow;
"""
RIBBON_WPO_CODE = """
float s = sin(Time * Speed * 2.0 + UV.y * 6.0 + UV.x);
return float3(s * 0.6, s * 0.3, cos(Time * Speed * 1.7 + UV.y * 5.0)) * UV.y * UV.y * Sway;   // 뿌리는 그대로 · 끝만 흔들림(cm)
"""


def make_wind_ribbon():
    """반투명 · 비조명 · 양면 리본 재질 — v(뿌리 0 → 끝 1)로 사라지고, 결이 끝 쪽으로 흐르고, 끝만 WPO 로 흔들린다."""
    if eal.does_asset_exist(RIBBON_MASTER):
        m = eal.load_asset(RIBBON_MASTER)
        mel.delete_all_material_expressions(m)
    else:
        m = tools.create_asset("M_GrimWindRibbon", f"{ROOT}/Shared", unreal.Material, unreal.MaterialFactoryNew())
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
    m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    m.set_editor_property("two_sided", True)
    uv = _expr(m, unreal.MaterialExpressionTextureCoordinate, -900, 0)
    t = _expr(m, unreal.MaterialExpressionTime, -900, 120)
    op = _custom(m, RIBBON_OPACITY_CODE, ["UV", "Time", "Streaks", "Speed", "Opacity"], unreal.CustomMaterialOutputType.CMOT_FLOAT1, -400, 200, "Ribbon opacity")
    em = _custom(m, RIBBON_EMIS_CODE, ["UV", "Time", "Streaks", "Speed", "Tint", "Glow"], unreal.CustomMaterialOutputType.CMOT_FLOAT3, -400, 0, "Ribbon emissive")
    wp = _custom(m, RIBBON_WPO_CODE, ["UV", "Time", "Speed", "Sway"], unreal.CustomMaterialOutputType.CMOT_FLOAT3, -400, 400, "Ribbon sway")
    streaks = _scalar(m, "RibbonStreaks", 2.5, -900, 240)
    speed = _scalar(m, "RibbonSpeed", 0.6, -900, 300)
    for node in (op, em, wp):
        _connect(uv, "", node, "UV")
        _connect(t, "", node, "Time")
        _connect(speed, "", node, "Speed")
    _connect(streaks, "", op, "Streaks")
    _connect(streaks, "", em, "Streaks")
    _connect(_scalar(m, "RibbonOpacity", 0.55, -900, 360), "", op, "Opacity")
    _connect(_vector(m, "RibbonTint", (0.62, 1.0, 0.72), -900, 420), "RGB", em, "Tint")
    _connect(_scalar(m, "RibbonGlow", 1.2, -900, 500), "", em, "Glow")
    _connect(_scalar(m, "RibbonSway", 3.0, -900, 560), "", wp, "Sway")
    mel.connect_material_property(em, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    mel.connect_material_property(op, "", unreal.MaterialProperty.MP_OPACITY)
    mel.connect_material_property(wp, "", unreal.MaterialProperty.MP_WORLD_POSITION_OFFSET)
    mel.recompile_material(m)
    eal.save_loaded_asset(m, False)
    return m


def apply_ribbons(only):
    master = make_wind_ribbon()
    for sp, (mesh_name, tint, glow, opacity) in RIBBONS.items():
        if only and sp not in only:
            continue
        mesh_path = f"{ROOT}/{sp}/{mesh_name}/StaticMeshes/{mesh_name}"
        if not eal.does_asset_exist(mesh_path):
            log(f"{sp}: 리본 메시 없음 {mesh_path} — 건너뜀")
            continue
        mi_path = f"{ROOT}/{sp}/MI_{sp}_Ribbon"
        mi = eal.load_asset(mi_path) if eal.does_asset_exist(mi_path) else tools.create_asset(f"MI_{sp}_Ribbon", f"{ROOT}/{sp}", unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
        mel.set_material_instance_parent(mi, master)
        mel.set_material_instance_vector_parameter_value(mi, "RibbonTint", unreal.LinearColor(tint[0], tint[1], tint[2], 1.0))
        mel.set_material_instance_scalar_parameter_value(mi, "RibbonGlow", float(glow))
        mel.set_material_instance_scalar_parameter_value(mi, "RibbonOpacity", float(opacity))
        eal.save_loaded_asset(mi, False)
        mesh = eal.load_asset(mesh_path)
        mesh.set_material(0, mi)
        eal.save_loaded_asset(mesh, False)
        log(f"{sp}: 리본 {mesh_path} ← {mi_path}")


def species_textures(sp):
    base = f"{ROOT}/{sp}/SM_{sp}"
    found = {}
    for path in eal.list_assets(f"{base}/Textures", recursive=False):
        a = eal.load_asset(path)
        if not isinstance(a, unreal.Texture2D):
            continue
        n = a.get_name().lower()
        key = "BC" if n.endswith("basecolor") or n.endswith("_bc") else "N" if n.endswith("normal") or n.endswith("_n") else "RM" if n.endswith("_rm") else None
        if not key:
            continue
        want = f"{base}/Textures/T_{sp}_{key}"
        if a.get_path_name().split(".")[0] != want:
            eal.rename_asset(a.get_path_name().split(".")[0], want)
            a = eal.load_asset(want)
        found[key] = a
    return found


def main():
    # GRIM_CREATURE_ONLY=Baku,Otso 면 그 종의 MI 만 다시 쓴다(마스터는 늘 다시 만든다 — 새 매개 변수는 기본값이 「그대로」)
    only = [x for x in os.environ.get("GRIM_CREATURE_ONLY", "").split(",") if x]
    texs = {sp: species_textures(sp) for sp in SPECIES if not only or sp in only or sp == "BlackDog"}
    master = make_master(texs["BlackDog"])
    for sp, values in SPECIES.items():
        if only and sp not in only:
            continue
        t = texs[sp]
        mesh = eal.load_asset(f"{ROOT}/{sp}/SM_{sp}/StaticMeshes/SM_{sp}")
        mi_path = f"{ROOT}/{sp}/MI_{sp}"
        mi = eal.load_asset(mi_path) if eal.does_asset_exist(mi_path) else tools.create_asset(f"MI_{sp}", f"{ROOT}/{sp}", unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
        mel.set_material_instance_parent(mi, master)
        mel.set_material_instance_texture_parameter_value(mi, "BaseColor", t["BC"])
        mel.set_material_instance_texture_parameter_value(mi, "Normal", t["N"])
        mel.set_material_instance_texture_parameter_value(mi, "RM", t["RM"])
        for k, v in values.items():
            if isinstance(v, tuple):
                mel.set_material_instance_vector_parameter_value(mi, k, unreal.LinearColor(v[0], v[1], v[2], 1.0))
            else:
                mel.set_material_instance_scalar_parameter_value(mi, k, float(v))
        eal.save_loaded_asset(mi, False)
        old = mesh.get_material(0)
        mesh.set_material(0, mi)
        eal.save_loaded_asset(mesh, False)
        if old and old.get_path_name().split(".")[0].startswith(f"{ROOT}/{sp}/SM_{sp}/Materials/"):
            eal.delete_asset(old.get_path_name().split(".")[0])
        box = mesh.get_bounding_box()
        log(f"{sp}: MI {mi.get_path_name()} · 경계 {box.min} ~ {box.max}")
    apply_ribbons(only)
    unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)


main()
