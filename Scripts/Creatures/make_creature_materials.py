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
    "Erdhenne": dict(MaskHueCenter=0.05, MaskHueWidth=0.04, MaskMinSat=0.60, MaskMinVal=0.18, GlowStrength=0.0, UnmaskedTint=(0.22, 0.21, 0.20),
                     VariantHueShift=0.06, MaskValueScale=1.6),  # fix3 2 판(12-02): 콘셉트 거의 검은 깃 + 금빛 깃 끝 — 마스크는 선형 색(깃 색상 0.046 · 채도 0.86 · 밝기 중앙 0.107)이라 옛 값(0.08 · 밝기 0.55)은 0.2 % 만 잡았다 → 밝은 깃 끝 9 %(밝기 ≥ 0.18)를 금빛(색상 +0.06 · 밝기 1.6 배)으로, 나머지는 0.22 배로 어둡게(0.30 은 아직 밤색)
    "Barometz": dict(GlowStrength=0.0),
    # 유니콘(유적 수호자): 뿔만 금빛으로 은은하게 — **색으로 고른다**(12-05, QA-CRE-222). 눈에는 뿔도 털도 흰빛이지만 선형 색으로 재면 갈린다:
    # 뿔 채도 중앙 0.22 · 밝기 0.73, 털 · 갈기 · 귀 채도 0.06 · 밝기 0.53(색상은 둘 다 0.11 ~ 0.13) → 색상 0.11 ± 0.08 · 채도 ≥ 0.14 · 밝기 ≥ 0.50 이면
    # 뿔 마스크 평균 0.38(홈은 빠져 나선 줄로 빛남) · 뿔 밖 최대 0.05. 채도 0.10 은 굽 위 · 다리의 누런 결(채도 0.11 ~ 0.13)에 걸려 밤에 금빛 금이 보였다.
    # 머리 쪽 자리 상자(12-04 값 RegionMin 0, 0.82, 0.85)는 쓰지 않는다 — 상자는 컴포넌트에 붙어 있어 머리가 움직이면 뿔이 나간다(지침 · 잠 · 돌진 0 %,
    # 걷기 56 %, 리깅 몸은 넓힌 경계 탓에 선 자세에서도 0 %). 대신 **아래 33 % 만 뺀다**(다리 — 정적 메시 1.41 m · 리깅 몸 1.81 m 아래. 산 동작의 뿔은 가장
    # 낮을 때 2.01 m(돌진)라 걸리지 않고, 쓰러지면 꺼진다). 리깅 몸 경계의 위 넓힘(import_rig_bodies.ps1 BoundsExt 120)을 키우면 이 높이도 올라간다.
    # 약한 곳(지쳤을 때 청백색)은 보스 갈래가 GlowTint · GlowStrength 를 바꿔 쓴다. 세기 · 색은 임시 값
    "Unicorn": dict(MaskHueCenter=0.11, MaskHueWidth=0.08, MaskMinSat=0.14, MaskMinVal=0.50, GlowStrength=0.35, GlowTint=(1.0, 0.78, 0.35),
                    RegionMin=(0.0, 0.0, 0.33), RegionMax=(1.0, 1.0, 1.0)),
    # 2026-12-02 남은 16종 마법 층(메인 「② 마법 층 재질」): 낮엔 색 · 밤에 은은하게. UE 는 머리가 +Y(꼬리가 Y 0 쪽)
    # 맥(12-02 메인 「별 점이 너무 작다 · 은하 · 별 발광을 키우고 코 끝 보라 빛」): 텍스처 별 점 대신 절차 별(보라 털 안 — 3D 칸 10 cm 마다 하나, 반지름 ~2.5 cm) +
    # 은하 발광(보라 털이 밝은 곳일수록 — 소용돌이 띠가 떠오른다), 코 끝(앞 8 % · 아래 절반) 보라 빛은 마스크로
    "Baku": dict(MaskHueCenter=0.75, MaskHueWidth=0.5, MaskMinSat=0.0, MaskMinVal=0.0, RegionMin=(0.0, 0.92, 0.15), RegionMax=(1.0, 1.0, 0.65),
                 GlowStrength=3.0, GlowTint=(0.8, 0.5, 1.0), GlowPulse=0.3, GlowPulseSpeed=1.0,
                 StarStrength=4.0, StarScale=0.1, StarSize=0.22, StarTint=(0.85, 0.85, 1.0), GalaxyStrength=0.12, StarHue=0.74, StarHueWidth=0.13),
    "DryadStag": dict(MaskHueCenter=0.08, MaskHueWidth=0.05, MaskMinSat=0.55, MaskMinVal=0.55, GlowStrength=1.0, GlowTint=(1.0, 0.7, 0.3), GlowPulse=0.2, GlowPulseSpeed=1.0),  # 가슴 · 다리 껍질 틈 호박 수액
    "KudaFox": dict(GlowStrength=0.0),  # 바람 리본은 따로 메시(SM_KudaFoxRibbon · M_GrimWindRibbon)
    "KikimoraHeron": dict(MaskHueCenter=0.20, MaskHueWidth=0.07, MaskMinSat=0.25, MaskMinVal=0.20, RegionMin=(0.30, 0.0, 0.38), RegionMax=(0.70, 1.0, 0.80),
                          GlowStrength=0.6, GlowTint=(0.7, 1.0, 0.5), GlowPulse=0.2, GlowPulseSpeed=0.8),  # 3판(12-02): 목 · 가슴에 감긴 올리브 물풀 천 띠(마법 부위 — 새 메시에서 키 0.4 ~ 0.75 · 몸 가운데) 은은한 빛
    "HiisiTortoise": dict(MaskHueCenter=0.11, MaskHueWidth=0.04, MaskMinSat=0.55, MaskMinVal=0.70, GlowStrength=0.3, GlowTint=(1.0, 0.75, 0.35), GlowPulse=0.15, GlowPulseSpeed=0.8,
                          RegionMin=(0.0, 0.0, 0.70), RegionMax=(1.0, 1.0, 1.0)),  # 그루터기 나이테 · 버섯(위 30 %)
    # 12-02 메인 「낮에도 밝은 청록 유리 소용돌이가 비치게」: 안쪽 심(껍데기 청록)을 밝게 · 청록으로(색 바꿈), 빛은 1.5(2.5 는 밤에 바닥까지 비춤) · 무지갯빛은 줄여 얼룩 대신 맑게
    #  마스크는 선형 색으로 잰다 — 껍데기 청록 밝기 sRGB 0.39 ≈ 선형 0.13 이라 MinVal 0.30 에 거의 안 걸렸다(그래서 빛 · 색 바꿈이 안 보였다) → 0.05
    "LouCarcolh": dict(MaskHueCenter=0.48, MaskHueWidth=0.08, MaskMinSat=0.30, MaskMinVal=0.05, GlowStrength=1.5, GlowTint=(0.3, 1.0, 1.0), GlowPulse=0.2, GlowPulseSpeed=0.9,
                       RegionMin=(0.0, 0.0, 0.25), RegionMax=(1.0, 1.0, 1.0),
                       IridStrength=0.8, IridMaskMix=1.0, IridRange=1.0, IridOffset=0.45, RoughnessScale=0.45,
                       VariantHueShift=0.05, MaskValueScale=1.9, MaskDesaturate=-0.2,   # 껍데기 청록(색상 0.46 · 밝기 0.39 로 어두움)을 맑은 청록(≈ 0.5) · 밝게 · 짙게 — 낮에 빛보다 이게 보인다
                       UnmaskedTint=(0.95, 1.12, 0.72)),  # 껍데기 속 물빛 · 시선각 무지갯빛 · 매끈, 몸은 연두 · 호박 쪽(불투명 재질의 근사 — 진짜 반투명은 따로 재질 일)
    "Halcyon": dict(MaskHueCenter=0.50, MaskHueWidth=0.06, MaskMinSat=0.25, MaskMaxSat=0.6, MaskMinVal=0.75, RegionMin=(0.0, 0.0, 0.0), RegionMax=(1.0, 0.42, 0.42),
                    GlowStrength=0.4, GlowTint=(0.6, 1.0, 1.0), GlowPulse=0.3, GlowPulseSpeed=1.2),  # 꼬리깃 끝 물결 무늬(꼬리 쪽 · 아래 — 3판 편 날개 아래 끝이 0.42 ~ 0.48 에 들어 0.42 로 줄임)
    "Siren": dict(IridStrength=0.9, IridRange=2.0, IridOffset=0.55, RoughnessScale=0.6,
                  MaskHueCenter=0.62, MaskHueWidth=0.10, MaskMinSat=0.15, MaskMinVal=0.70, RegionMin=(0.0, 0.0, 0.0), RegionMax=(1.0, 1.0, 0.25),
                  GlowStrength=0.15, GlowTint=(0.8, 0.85, 1.0)),  # 은빛 비늘 · 오팔 시선각 색, 꼬리지느러미 은은한 빛
    "ThunderHawk": dict(MaskHueCenter=0.075, MaskHueWidth=0.05, MaskMinSat=0.70, MaskMinVal=0.06, GlowStrength=1.5, GlowTint=(1.0, 0.85, 0.4), GlowPulse=0.35, GlowPulseSpeed=2.2,
                        RegionMin=(0.0, 0.0, 0.30), RegionMax=(1.0, 1.0, 1.0)),  # 날개 금빛 번개 줄(노란 발은 아래 30 % 라 빼고) · 번쩍임 — 3판(12-02): 마스크는 선형 색으로 잰다 — 새 금빛은 선형 색상 0.068 · 채도 0.93 · 밝기 0.31(sRGB 0.096 · 0.74 · 0.58)이라 옛 값(0.12 · 0.50 · 0.50)이 날개 8 % · 뿔 깃 5 % 만 잡았다 → 0.075 · 0.70 · 0.06 이면 날개 94 % · 뿔 깃 98 % · 검은 깃 0.3 %, 기본색 — 발광 2.5 는 낮에 노랗게 번져 1.5
    # 천둥새(12-02 메인 「밤에 눈만 빛나고 날개 금빛 번개 줄은 안 빛남」): 날개 금빛의 채도 중앙값이 0.44 라 앞 문턱(0.40 · 부드러운 계단)에 반쯤 걸렸다 → 0.22 · 밝기 0.35, 위 60 %(다리 빼고)
    "Thunderbird": dict(MaskHueCenter=0.11, MaskHueWidth=0.06, MaskMinSat=0.22, MaskMinVal=0.35, GlowStrength=2.2, GlowTint=(1.0, 0.85, 0.45), GlowPulse=0.35, GlowPulseSpeed=1.6,
                        RegionMin=(0.0, 0.0, 0.4), RegionMax=(1.0, 1.0, 1.0),
                        IridStrength=1.8, IridRange=0.15, IridOffset=0.42),  # 금빛 깃맥 + 콘셉트의 청록 · 녹색 무지갯빛 깃
    "Karkinos": dict(GlowStrength=0.0, PatternStrength=0.5, PatternScale=0.03, PatternWidth=0.05, PatternTint=(0.3, 1.0, 0.9), GlowPulse=0.3, GlowPulseSpeed=0.9,
                     PatternRegionMin=(0.1, 0.66, 0.0), PatternRegionMax=(0.5, 1.0, 0.5), PatternRegion2Min=(0.0, 0.0, 0.5), PatternRegion2Max=(1.0, 1.0, 0.62)),
    "Otso": dict(PatternStrength=0.08, PatternScale=0.035, PatternWidth=0.035, PatternTint=(1.0, 0.72, 0.28), PatternRegionMin=(0.0, 0.0, 0.05), PatternRegionMax=(1.0, 1.0, 0.62),
                 GlowPulse=0.2, GlowPulseSpeed=0.7,
                 MaskHueCenter=0.80, MaskHueWidth=0.10, MaskMinSat=0.15, MaskMinVal=0.6, RegionMin=(0.0, 0.0, 0.62), RegionMax=(1.0, 1.0, 1.0),
                 GlowStrength=0.4, GlowTint=(0.75, 0.8, 1.0)),  # 털 속 금빛 덩굴 선(절차 무늬 — 등 숲 아래 몸) · 등 버섯 연보라 발광
    "Afanc": dict(MaskHueCenter=0.62, MaskHueWidth=0.06, MaskMinSat=0.50, MaskMinVal=0.40, GlowStrength=1.4, GlowTint=(0.45, 0.7, 1.0), GlowPulse=0.25, GlowPulseSpeed=1.1),  # 골판 틈 파란 물빛
    "Raiju": dict(MaskHueCenter=0.12, MaskHueWidth=0.05, MaskMinSat=0.55, MaskMinVal=0.55, GlowStrength=1.6, GlowTint=(1.0, 0.85, 0.35), GlowPulse=0.4, GlowPulseSpeed=3.0,
                  ),  # 등 금빛 지그재그 · 번쩍임(꼬리는 12-02 블렌더 직접 — 슬롯 「RaijuTail」 은 아래 SLOTS)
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
float3 inside2 = step(PR2Min, r) * step(r, PR2Max);      // 둘째 무늬 영역(카르키노스 큰 집게 + 등딱지 가장자리) — 기본 0 크기 = 없음
float reg = saturate(inside.x * inside.y * inside.z + inside2.x * inside2.y * inside2.z);
e += PatTint * PatStr * saturate(ln) * reg * pulse;
if (StarStr + GalaxyStr > 0.0)
{
    // 맥 — 보라 털(기본색 색상이 StarHue 근처) 안에만 은하 발광 · 3D 칸마다 별 하나(크기 · 반짝임 제각각)
    float4 SK = float4(0.0, -1.0 / 3.0, 2.0 / 3.0, -1.0);
    float4 sp4 = lerp(float4(Base.bg, SK.wz), float4(Base.gb, SK.xy), step(Base.b, Base.g));
    float4 sq4 = lerp(float4(sp4.xyw, Base.r), float4(Base.r, sp4.yzx), step(sp4.x, Base.r));
    float sdd = sq4.x - min(sq4.w, sq4.y);
    float3 bh = float3(abs(sq4.z + (sq4.w - sq4.y) / (6.0 * sdd + 1e-10)), sdd / (sq4.x + 1e-10), sq4.x);
    float ph = abs(frac(bh.x - StarHue + 0.5) - 0.5);
    float pm = saturate((StarHueW - ph) / max(StarHueW * 0.35, 1e-4)) * saturate((bh.y - 0.35) * 6.0);   // 짙은 보라 털만(연보라 안장은 빼고)
    e += Base * pm * GalaxyStr * (0.4 + 2.0 * bh.z * bh.z) * pulse;
    float3 cs = Local * StarScale;
    float3 cc = floor(cs);
    float3 cf = frac(cs);
    float hh = frac(sin(dot(cc, float3(12.9898, 78.233, 37.719))) * 43758.5453);
    float3 co = float3(frac(hh * 7.13), frac(hh * 13.71), frac(hh * 3.37)) * 0.6 + 0.2;
    float sz = StarSize * (0.6 + 0.8 * frac(hh * 91.7));
    float st = pow(saturate(1.0 - length(cf - co) / sz), 2.0) * step(0.45, frac(hh * 29.3));
    float tw = 0.75 + 0.25 * sin(Time * (1.5 + 3.0 * hh) + hh * 40.0);
    e += StarTint * StarStr * st * pm * tw;
}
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
                                        "Local", "BMin", "BMax", "PatS", "PatW", "PatStr", "PatTint", "PRMin", "PRMax", "PR2Min", "PR2Max",
                                        "StarStr", "StarScale", "StarSize", "StarTint", "GalaxyStr", "StarHue", "StarHueW"],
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
    _connect(_vector(m, "PatternRegion2Min", (0, 0, 0), -400, 1100), "RGB", emis, "PR2Min")
    _connect(_vector(m, "PatternRegion2Max", (0, 0, 0), -400, 1180), "RGB", emis, "PR2Max")
    _connect(_scalar(m, "StarStrength", 0.0, -400, 1260), "", emis, "StarStr")
    _connect(_scalar(m, "StarScale", 0.1, -400, 1320), "", emis, "StarScale")
    _connect(_scalar(m, "StarSize", 0.25, -400, 1380), "", emis, "StarSize")
    _connect(_vector(m, "StarTint", (0.9, 0.9, 1.0), -400, 1440), "RGB", emis, "StarTint")
    _connect(_scalar(m, "GalaxyStrength", 0.0, -400, 1520), "", emis, "GalaxyStr")
    _connect(_scalar(m, "StarHue", 0.75, -400, 1580), "", emis, "StarHue")
    _connect(_scalar(m, "StarHueWidth", 0.12, -400, 1640), "", emis, "StarHueW")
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


# 한 메시의 둘째 재질 슬롯(블렌더로 직접 만든 부위 — 자기 텍스처 T_<종>_<부위>_BC · _N · _RM) — 종 → {부위: MI 값}.
#  슬롯은 이름에 부위가 든 것(라이쥬 「RaijuTail」), MI 는 MI_<종>_<부위>(마스터 M_GrimCreature).
SLOTS = {
    # 라이쥬 꼬리(art/tools/blender_tail_rebuild.py): 회색 털 + 옆 윤곽 · 결의 금빛 — 금빛만 골라 맥박 발광, 끝으로 짙게(UE 꼬리 끝은 Y 0 · 위)
    "Raiju": {"Tail": dict(MaskHueCenter=0.12, MaskHueWidth=0.06, MaskMinSat=0.45, MaskMinVal=0.5, GlowStrength=2.0, GlowTint=(1.0, 0.85, 0.35),
                           GlowPulse=0.45, GlowPulseSpeed=3.0, GlowGradAxis=(0.0, -1.0, 0.5), GlowGradPow=0.8)},
    # 볼퍼팅어 비막(art/tools/blender_patagium.py, 12-02): 막 바탕(선형 색상 0.18 · 명도 0.45 ~ 0.67)은 빼고 밝은 혈맥(0.27 · 명도 1)만 — 혈맥 95 % · 바탕 0.2 %
    "Wolpertinger": {"Membrane": dict(MaskHueCenter=0.26, MaskHueWidth=0.07, MaskMinSat=0.35, MaskMinVal=0.75, GlowStrength=0.6, GlowTint=(0.8, 1.0, 0.6),
                                      GlowPulse=0.25, GlowPulseSpeed=1.2)},
}

# 반투명 유리 부위(따로 메시 — 반투명은 나나이트가 못 그린다): 종 → (메시 이름, MI 값). 몸 텍스처 T_<종>_BC 를 옅게 쓴다.
#  메인 12-02 「달팽이 껍데기 · 해파리 우산을 유리처럼 — 안으로 소용돌이 · 구름이 비쳐야」. 메시는 blender_glass_split.py · blender_storm_jelly.py.
GLASS = {
    # 달팽이(12-02 둘째): 처음 값(연초록 · 가장자리 불투명 0.75)은 낮에 불투명한 초록 껍데기로 보였다 → 맑은 청록 · 정면 0.05 · 가장자리 0.45 · 가장자리 빛 0.8
    "LouCarcolh": ("SM_LouCarcolhShell", dict(GlassTint=(0.4, 0.95, 1.0), TexMix=0.15, OpacityCenter=0.05, OpacityRim=0.45, GlassRoughness=0.03, RimGlow=0.8)),
    "StormJelly": ("SM_StormJellyBell", dict(GlassTint=(0.8, 0.88, 1.0), TexMix=0.15, OpacityCenter=0.08, OpacityRim=0.6, GlassRoughness=0.05, RimGlow=0.35)),
}
GLASS_MASTER = f"{ROOT}/Shared/M_GrimGlass"

# Fres = 프레넬 노드(지수 1 · 정면 0 → 시선각 1). 정면은 거의 비치고 가장자리만 진하게 · 살짝 빛나게
GLASS_CODE = """
float f = pow(saturate(Fres), 3.0);
float3 c = lerp(Tint, Tex * Tint * 1.6, TexMix);
Opacity = lerp(OpC, OpR, f);
Emis = Tint * RimGlow * f;
return c;
"""


def make_glass():
    """유리 겉껍질 — 반투명 · 표면 포워드 셰이딩(반사 하이라이트), 가운데는 거의 비치고 시선각(프레넬)으로 진해진다."""
    if eal.does_asset_exist(GLASS_MASTER):
        m = eal.load_asset(GLASS_MASTER)
        mel.delete_all_material_expressions(m)
    else:
        m = tools.create_asset("M_GrimGlass", f"{ROOT}/Shared", unreal.Material, unreal.MaterialFactoryNew())
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
    m.set_editor_property("translucency_lighting_mode", unreal.TranslucencyLightingMode.TLM_SURFACE_PER_PIXEL_LIGHTING)
    tex = _tex(m, "BaseColor", -1000, 0, unreal.MaterialSamplerType.SAMPLERTYPE_COLOR)
    fres = _expr(m, unreal.MaterialExpressionFresnel, -1000, 300)
    fres.set_editor_property("exponent", 1.0)
    fres.set_editor_property("base_reflect_fraction", 0.0)
    g = _custom(m, GLASS_CODE, ["Tex", "Fres", "Tint", "TexMix", "OpC", "OpR", "RimGlow"], unreal.CustomMaterialOutputType.CMOT_FLOAT3, -400, 0, "GrimGlass")
    outs = []
    for nm in ("Opacity", "Emis"):
        o = unreal.CustomOutput()
        o.set_editor_property("output_name", nm)
        o.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT1 if nm == "Opacity" else unreal.CustomMaterialOutputType.CMOT_FLOAT3)
        outs.append(o)
    g.set_editor_property("additional_outputs", outs)
    _connect(tex, "RGB", g, "Tex")
    _connect(fres, "", g, "Fres")
    _connect(_vector(m, "GlassTint", (0.7, 0.9, 1.0), -1000, 400), "RGB", g, "Tint")
    _connect(_scalar(m, "TexMix", 0.3, -1000, 480), "", g, "TexMix")
    _connect(_scalar(m, "OpacityCenter", 0.1, -1000, 540), "", g, "OpC")
    _connect(_scalar(m, "OpacityRim", 0.7, -1000, 600), "", g, "OpR")
    _connect(_scalar(m, "RimGlow", 0.2, -1000, 660), "", g, "RimGlow")
    mel.connect_material_property(g, "", unreal.MaterialProperty.MP_BASE_COLOR)
    mel.connect_material_property(g, "Opacity", unreal.MaterialProperty.MP_OPACITY)
    mel.connect_material_property(g, "Emis", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    mel.connect_material_property(_scalar(m, "GlassRoughness", 0.06, -400, 300), "", unreal.MaterialProperty.MP_ROUGHNESS)
    mel.connect_material_property(_scalar(m, "GlassSpecular", 0.9, -400, 360), "", unreal.MaterialProperty.MP_SPECULAR)
    mel.recompile_material(m)
    eal.save_loaded_asset(m, False)
    return m


def _set_values(mi, values):
    for k, v in values.items():
        if isinstance(v, tuple):
            mel.set_material_instance_vector_parameter_value(mi, k, unreal.LinearColor(v[0], v[1], v[2], 1.0))
        else:
            mel.set_material_instance_scalar_parameter_value(mi, k, float(v))


def apply_glass(only):
    master = make_glass()
    for sp, (mesh_name, values) in GLASS.items():
        if only and sp not in only:
            continue
        mesh_path = f"{ROOT}/{sp}/{mesh_name}/StaticMeshes/{mesh_name}"
        tex_path = f"{ROOT}/{sp}/SM_{sp}/Textures/T_{sp}_BC"
        if not eal.does_asset_exist(mesh_path) or not eal.does_asset_exist(tex_path):
            log(f"{sp}: 유리 메시 · 텍스처 없음 {mesh_path} — 건너뜀")
            continue
        mi_path = f"{ROOT}/{sp}/MI_{sp}_Glass"
        mi = eal.load_asset(mi_path) if eal.does_asset_exist(mi_path) else tools.create_asset(f"MI_{sp}_Glass", f"{ROOT}/{sp}", unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
        mel.set_material_instance_parent(mi, master)
        mel.set_material_instance_texture_parameter_value(mi, "BaseColor", eal.load_asset(tex_path))
        _set_values(mi, values)
        eal.save_loaded_asset(mi, False)
        mesh = eal.load_asset(mesh_path)
        mesh.set_material(0, mi)
        eal.save_loaded_asset(mesh, False)
        log(f"{sp}: 유리 {mesh_path} ← {mi_path}")


def apply_slots(sp, mesh, master):
    """둘째 재질 슬롯 — 슬롯 이름에 부위가 든 것을 찾아 MI_<종>_<부위>(자기 텍스처)."""
    for part, values in SLOTS.get(sp, {}).items():
        idx = next((i for i, sm in enumerate(mesh.static_materials) if part.lower() in str(sm.material_slot_name).lower()), None)
        if idx is None:
            log(f"{sp}: 슬롯 「{part}」 없음 — 건너뜀")
            continue
        base = f"{ROOT}/{sp}/SM_{sp}/Textures"
        tex = {}
        for path in eal.list_assets(base, recursive=False):
            a = eal.load_asset(path)
            n = a.get_name().lower() if a else ""
            if isinstance(a, unreal.Texture2D) and f"_{part.lower()}_" in n:
                tex["BC" if n.endswith("_bc") else "N" if n.endswith("_n") else "RM" if n.endswith("_rm") else "?"] = a
        if not all(k in tex for k in ("BC", "N", "RM")):
            log(f"{sp}: 「{part}」 텍스처 모자람 {list(tex)} — 건너뜀")
            continue
        tex["N"].set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_NORMALMAP)
        tex["N"].set_editor_property("srgb", False)
        tex["RM"].set_editor_property("srgb", False)
        for t in tex.values():
            eal.save_loaded_asset(t, False)
        mi_path = f"{ROOT}/{sp}/MI_{sp}_{part}"
        mi = eal.load_asset(mi_path) if eal.does_asset_exist(mi_path) else tools.create_asset(f"MI_{sp}_{part}", f"{ROOT}/{sp}", unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
        mel.set_material_instance_parent(mi, master)
        mel.set_material_instance_texture_parameter_value(mi, "BaseColor", tex["BC"])
        mel.set_material_instance_texture_parameter_value(mi, "Normal", tex["N"])
        mel.set_material_instance_texture_parameter_value(mi, "RM", tex["RM"])
        _set_values(mi, values)
        eal.save_loaded_asset(mi, False)
        old = mesh.get_material(idx)
        mesh.set_material(idx, mi)
        if old and old.get_path_name().split(".")[0].startswith(f"{ROOT}/{sp}/SM_{sp}/Materials/"):
            eal.delete_asset(old.get_path_name().split(".")[0])
        log(f"{sp}: 슬롯 {idx} 「{part}」 ← {mi_path}")


def species_textures(sp):
    base = f"{ROOT}/{sp}/SM_{sp}"
    found = {}
    for path in eal.list_assets(f"{base}/Textures", recursive=False):
        a = eal.load_asset(path)
        if not isinstance(a, unreal.Texture2D):
            continue
        n = a.get_name().lower()
        if any(f"_{part.lower()}_" in n for part in SLOTS.get(sp, {})):   # 둘째 슬롯 부위 텍스처(T_Raiju_Tail_BC)는 몸 것이 아니다
            continue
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
    # GRIM_CREATURE_KEEP_MASTER=1: 마스터 셋(M_GrimCreature · M_GrimWindRibbon · M_GrimGlass)을 다시 만들지 않고 있는 것을 쓴다 — MI 값만 바꿀 때
    # (마스터를 다시 저장하면 내용이 같아도 파일이 바뀌어 매번 되돌려야 했다, 12-05). 리본 · 유리 MI 도 건너뛴다
    keep = os.environ.get("GRIM_CREATURE_KEEP_MASTER") == "1" and eal.does_asset_exist(MASTER)
    texs = {sp: species_textures(sp) for sp in SPECIES if not only or sp in only or sp == "BlackDog"}
    master = eal.load_asset(MASTER) if keep else make_master(texs["BlackDog"])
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
        if keep and old and old.get_path_name() == mi.get_path_name() and not SLOTS.get(sp):
            log(f"{sp}: 메시 재질 그대로 — 메시는 다시 저장하지 않음")
        else:
            mesh.set_material(0, mi)
            apply_slots(sp, mesh, master)
            eal.save_loaded_asset(mesh, False)
        if old and old.get_path_name().split(".")[0].startswith(f"{ROOT}/{sp}/SM_{sp}/Materials/"):
            eal.delete_asset(old.get_path_name().split(".")[0])
        box = mesh.get_bounding_box()
        log(f"{sp}: MI {mi.get_path_name()} · 경계 {box.min} ~ {box.max}")
    if not keep:
        apply_ribbons(only)
        apply_glass(only)
    unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)


main()
