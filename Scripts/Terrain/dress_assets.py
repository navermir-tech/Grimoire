# 레벨 아트 1차(시작 구역) 에셋 — Content/Grimoire/Terrain/Dress 에 우리 에셋만 만든다. 팩 에셋(Content/<팩>/)은 고치지 않고 참조만 한다.
# dress_openbeta.py 가 부른다. 돌릴 때마다 지우고 새로 만든다(설정이 이 파일 한곳에 있게 — 손으로 고친 값은 여기에 옮겨 적는다).
#
# 팩 · 고른 까닭은 docs/dev/level-design.md 「8. 레벨 아트 1차」:
# - 지형 재질: StyleHex 지형 텍스처(1K, 붓 터치) + 우리 경사 · 높이 · 레이어 규칙(M_Terrain_Auto 와 같은 레이어 Shore · Path · Forest)
# - 풀 · 꽃 · 풀포기: StyleHex Grass Flowers · Forest Sample 메시 → 랜드스케이프 그래스(GT_Dress_Meadow)
# - 나무 · 덤불 · 바위: StyleHex 메시 → 폴리지 타입 FT_Dress_*
# - 구름: HandPaintedClouds 텍스처 → 우리 빛 받는 반투명 머티리얼(M_Dress_CloudCard — 맑은 밤에는 옅어진다: MPC_Environment.CloudOpacity)
import math

import unreal

DRESS_DIR = "/Game/Grimoire/Terrain/Dress"
eal = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary
asset_tools = unreal.AssetToolsHelpers.get_asset_tools()

SH = "/Game/StyleHex_Studio"
SH_FOREST = f"{SH}/Free_Packs/FREE_Stylized_Forest_Sample"
SH_GRASS = f"{SH}/Free_Packs/FREE_Stylized_Grass_Flowers_Foliage"
SH_ROCKS = f"{SH}/Free_Packs/FREE_Stylized_Rocks_and_Stones"
SH_TERRAIN_TEX = f"{SH}/Shared_Resources/Free_Packs/Shared_Terrain/Shared_Terrain_Textures/Terrain_Textures_FSBF"

TEX = {
    "Grass": f"{SH_TERRAIN_TEX}/T_Fsbf_Terrain_Grass_1_BC",
    "Dirt": f"{SH_TERRAIN_TEX}/T_Fsbf_Terrain_Dirt_1_BC",
    "Dirt2": f"{SH_TERRAIN_TEX}/T_Fsbf_Terrain_Dirt_2_BC",
    "Rock": f"{SH_ROCKS}/Textures/T_Stone_Large_BC",
    "Macro": f"{SH}/Shared_Resources/Free_Packs/Shared_Textures/Nosies/T_Macro_Variation",
}
CLOUD_TEXTURES = [f"/Game/HandPaintedClouds/Textures/Cloud/ghibli_cloud_0{i}" for i in (1, 2, 3)]

# 손으로 놓는 소품(dress_openbeta.py) — 사실적 스캔 · Megaplants 는 Q124 · Q125 판단 자료로 몇 개만
PROPS = {
    "FallenTrunk": [("/Game/BlackCherryBrokenTrunks01/2_Low/Static_Meshes/SM_BlackCherryBrokenTrunk01_LOW", "static"),
                    ("/Game/BlackCherryBrokenTrunks01/2_Low/Static_Meshes/SM_BlackCherryBrokenTrunk02_LOW", "static")],
    # 스캔 그루터기는 하나에 4K 텍스처 4장(약 60 MB) — 저장소 용량 때문에 한 종류만(크기 · 방향으로 다르게)
    "Stump": [("/Game/Stump_Scanned/Meshes/Stump_2_mesh", "static")],
    "Oak": [("/Game/Megaplant_Library/Tree_English_Oak/Tree_English_Oak_Forest_01/Tree_English_Oak_Forest_01_B", "skeletal"),
            ("/Game/Megaplant_Library/Tree_English_Oak/Tree_English_Oak_Forest_01/Tree_English_Oak_Forest_01_C", "skeletal")],
    "Boulder": [(f"{SH_FOREST}/Meshes/Stones/SM_Stone_Boulder_1", "static"), (f"{SH_FOREST}/Meshes/Stones/SM_Stone_3", "static")],
}

# 색 보정(선형) — 텍스처 × 색. 회화풍 팔레트(docs/spec/art-direction.md)에 맞춰 채도를 조금 낮추고 따뜻하게
TINT = {
    "Grass": (0.76, 0.84, 0.5),      # 아트 톤 2차(2026-12-01): 밝은 연두 → 올리브(콘셉트 들판). 앞 값 (0.95, 1.0, 0.82)
    "Dirt": (1.0, 0.92, 0.80),
    "Path": (1.05, 0.95, 0.80),
    "Rock": (0.85, 0.85, 0.88),
    "Sand": (1.25, 1.15, 0.90),
    "Forest": (0.55, 0.60, 0.45),
}

# 풀(랜드스케이프 그래스) — (메시, 밀도 = 10 m × 10 m(100 m²) 당 개수 — 엔진 GrassDensity 단위, 시작 · 끝 컬 cm, 크기 범위). 규칙 10 · 12(docs/systems/performance.md): 풀 끝 50 m, 덤불 · 꽃 120 m, 시작 = 끝의 70 %
GRASS_VARIETIES = [
    (f"{SH_GRASS}/Meshes/SM_Fol_Grass_Clump_1", 55, 3200, 4500, (0.8, 1.2)),
    (f"{SH_GRASS}/Meshes/SM_Fol_Grass_Clump_2", 40, 3200, 4500, (0.8, 1.2)),
    (f"{SH_FOREST}/Meshes/Foliage/SM_Fol_Grass_Clump_1", 35, 3200, 4500, (0.8, 1.1)),
    (f"{SH_FOREST}/Meshes/Foliage/SM_Fol_Grass_Clump_4", 20, 3200, 4500, (0.8, 1.1)),
    (f"{SH_GRASS}/Meshes/SM_Fol_Flower_Clump_1", 3, 4500, 6500, (0.8, 1.2)),
    (f"{SH_GRASS}/Meshes/SM_Fol_Flower_Clump_3", 3, 4500, 6500, (0.8, 1.2)),
    (f"{SH_FOREST}/Meshes/Foliage/SM_Fol_Flower_Clump_1", 4, 4500, 6500, (0.9, 1.3)),
    (f"{SH_FOREST}/Meshes/Foliage/SM_Fol_Flower_Clump_2", 4, 4500, 6500, (0.9, 1.3)),
    (f"{SH_GRASS}/Meshes/SM_Fol_Plant_2", 0.8, 4500, 6500, (0.8, 1.2)),
    (f"{SH_GRASS}/Meshes/SM_Fol_Plant_6", 0.8, 4500, 6500, (0.8, 1.2)),
    (f"{SH_GRASS}/Meshes/SM_Fol_Plant_9", 0.8, 4500, 6500, (0.8, 1.2)),
]

# 폴리지 타입 — 이름: (메시, 시작 · 끝 컬 cm, 막힘, 그림자). 끝 컬 상한: 나무 400 m · 바위 200 m · 덤불 120 m(규칙 10), 그림자는 나무 · 큰 바위만(규칙 11)
FOLIAGE = {
    # 나무 끝 컬 480 m(레벨 디자인 2차 — 300 m 면 먼 언덕이 민둥산으로 보였다. World Partition 스트리밍 512 m 안)
    "FT_Dress_Broadleaf1": (f"{SH_FOREST}/Meshes/Trees/SM_Tree_Broadleaf_1", 36000, 48000, True, True),
    "FT_Dress_Broadleaf2": (f"{SH_FOREST}/Meshes/Trees/SM_Tree_Broadleaf_2", 36000, 48000, True, True),
    "FT_Dress_Birch1": (f"{SH_FOREST}/Meshes/Trees/SM_Tree_Birch_1", 36000, 48000, True, True),
    "FT_Dress_Birch2": (f"{SH_FOREST}/Meshes/Trees/SM_Tree_Birch_2", 36000, 48000, True, True),
    "FT_Dress_Bush1": (f"{SH_FOREST}/Meshes/Foliage/SM_Fol_Bush_1", 8400, 12000, False, False),
    "FT_Dress_Bush2": (f"{SH_FOREST}/Meshes/Foliage/SM_Fol_Bush_2", 8400, 12000, False, False),
    "FT_Dress_Bush3": (f"{SH_GRASS}/Meshes/SM_Fol_Bush_2", 8400, 12000, False, False),
    "FT_Dress_Bush4": (f"{SH_GRASS}/Meshes/SM_Fol_Bush_3", 8400, 12000, False, False),
    "FT_Dress_RockLarge": (f"{SH_ROCKS}/Meshes/SM_Stone_Large_1", 14000, 20000, True, True),
    "FT_Dress_RockCluster1": (f"{SH_ROCKS}/Meshes/SM_Stone_Cluster_1", 14000, 20000, True, True),
    "FT_Dress_RockCluster2": (f"{SH_ROCKS}/Meshes/SM_Stone_Cluster_2", 14000, 20000, True, True),
    "FT_Dress_RockSmall1": (f"{SH_ROCKS}/Meshes/SM_Stone_Small_1", 8400, 12000, True, False),
    "FT_Dress_RockSmall3": (f"{SH_ROCKS}/Meshes/SM_Stone_Small_3", 8400, 12000, True, False),
    "FT_Dress_RockSmall5": (f"{SH_ROCKS}/Meshes/SM_Stone_Small_5", 8400, 12000, True, False),
    # 레벨 디자인 2차: 돌담 돌 · 능선 바위(docs/dev/level-design.md 「9」)
    "FT_Dress_RockSmall2": (f"{SH_ROCKS}/Meshes/SM_Stone_Small_2", 8400, 12000, True, False),
    "FT_Dress_RockSmall4": (f"{SH_ROCKS}/Meshes/SM_Stone_Small_4", 8400, 12000, True, False),
    "FT_Dress_Boulder1": (f"{SH_FOREST}/Meshes/Stones/SM_Stone_Boulder_1", 14000, 20000, True, True),
    "FT_Dress_Boulder2": (f"{SH_FOREST}/Meshes/Stones/SM_Stone_3", 14000, 20000, True, True),
    # 레벨 디자인 3차(docs/dev/level-design.md 「10」): 돌담 돌은 그림자를 드리운다 — 그림자가 없으면 돌이 땅에서 떠 보인다
    "FT_Dress_Wall1": (f"{SH_ROCKS}/Meshes/SM_Stone_Small_1", 9800, 14000, True, True),
    "FT_Dress_Wall2": (f"{SH_ROCKS}/Meshes/SM_Stone_Small_2", 9800, 14000, True, True),
    "FT_Dress_Wall3": (f"{SH_ROCKS}/Meshes/SM_Stone_Small_3", 9800, 14000, True, True),
    "FT_Dress_Wall4": (f"{SH_ROCKS}/Meshes/SM_Stone_Small_4", 9800, 14000, True, True),
    "FT_Dress_Wall5": (f"{SH_ROCKS}/Meshes/SM_Stone_Small_5", 9800, 14000, True, True),
    # 물가 · 샘: 윗면에 이끼가 낀 돌(MOSS_OVERRIDE), 자갈, 흩어진 돌
    "FT_Dress_MossSmall1": (f"{SH_ROCKS}/Meshes/SM_Stone_Small_1", 8400, 12000, True, True),
    "FT_Dress_MossSmall3": (f"{SH_ROCKS}/Meshes/SM_Stone_Small_3", 8400, 12000, True, True),
    "FT_Dress_MossSmall5": (f"{SH_ROCKS}/Meshes/SM_Stone_Small_5", 8400, 12000, True, True),
    "FT_Dress_MossLarge": (f"{SH_ROCKS}/Meshes/SM_Stone_Large_1", 14000, 20000, True, True),
    "FT_Dress_MossCluster": (f"{SH_ROCKS}/Meshes/SM_Stone_Cluster_1", 14000, 20000, True, True),
    "FT_Dress_MossBoulder": (f"{SH_FOREST}/Meshes/Stones/SM_Stone_Boulder_1", 14000, 20000, True, True),
    "FT_Dress_Pebble1": (f"{SH_ROCKS}/Meshes/SM_Stone_Pebble_1", 4200, 6000, False, False),
    "FT_Dress_Pebble2": (f"{SH_ROCKS}/Meshes/SM_Stone_Pebble_2", 4200, 6000, False, False),
    "FT_Dress_Pebble3": (f"{SH_ROCKS}/Meshes/SM_Stone_Pebble_3", 4200, 6000, False, False),
    "FT_Dress_Scatter": (f"{SH_ROCKS}/Meshes/SM_Stone_ScatterPile_1", 5600, 8000, False, False),
    # 고사리 · 넓은 잎 · 갈대처럼 가는 풀 · 풀포기 · 꽃(사이 채우기)
    "FT_Dress_Fern1": (f"{SH_GRASS}/Meshes/SM_Fol_Plant_19", 6300, 9000, False, False),
    # 갈대 — 가는 풀포기를 위로 늘려 쓴다(꽃대가 달린 Plant 메시는 라벤더처럼 보였다)
    "FT_Dress_Reed1": (f"{SH_FOREST}/Meshes/Foliage/SM_Fol_Grass_Clump_5", 6300, 9000, False, False),
    "FT_Dress_Reed2": (f"{SH_FOREST}/Meshes/Foliage/SM_Fol_Grass_Clump_3", 6300, 9000, False, False),
    "FT_Dress_Reed3": (f"{SH_GRASS}/Meshes/SM_Fol_Grass_Clump_3", 6300, 9000, False, False),
    "FT_Dress_Tuft1": (f"{SH_FOREST}/Meshes/Foliage/SM_Fol_Grass_Clump_2", 5600, 8000, False, False),
    "FT_Dress_Tuft2": (f"{SH_GRASS}/Meshes/SM_Fol_Grass_Clump_3", 5600, 8000, False, False),
    "FT_Dress_Flower1": (f"{SH_GRASS}/Meshes/SM_Fol_Flower_Clump_2", 6300, 9000, False, False),
    "FT_Dress_Flower2": (f"{SH_GRASS}/Meshes/SM_Fol_Flower_Clump_4", 6300, 9000, False, False),
    "FT_Dress_Flower3": (f"{SH_FOREST}/Meshes/Foliage/SM_Fol_Flower_Clump_3", 6300, 9000, False, False),
    # 블록아웃 소품(짐수레 · 울타리 · 통나무 · 건초 …) — 액터 수천 개 대신 폴리지 인스턴스(기본 도형 + 단색)
    # 쓰러진 통나무(사이 채우기 — 맵에 이미 쓰던 스캔 2_Low 를 인스턴스로)
    "FT_Dress_Trunk1": ("/Game/BlackCherryBrokenTrunks01/2_Low/Static_Meshes/SM_BlackCherryBrokenTrunk01_LOW", 11200, 16000, True, True),
    "FT_Dress_Trunk2": ("/Game/BlackCherryBrokenTrunks01/2_Low/Static_Meshes/SM_BlackCherryBrokenTrunk02_LOW", 11200, 16000, True, True),
    "FT_Block_Wood": ("/Engine/BasicShapes/Cube", 11200, 16000, True, True),
    "FT_Block_Bark": ("/Engine/BasicShapes/Cube", 11200, 16000, True, True),
    "FT_Block_WoodCyl": ("/Engine/BasicShapes/Cylinder", 11200, 16000, True, True),
    "FT_Block_BarkCyl": ("/Engine/BasicShapes/Cylinder", 11200, 16000, True, True),
    "FT_Block_Hay": ("/Engine/BasicShapes/Cylinder", 11200, 16000, True, True),
    "FT_Block_Sack": ("/Engine/BasicShapes/Sphere", 8400, 12000, False, False),
    "FT_Block_Stone": ("/Engine/BasicShapes/Cube", 11200, 16000, True, True),
    "FT_Block_Mushroom": ("/Engine/BasicShapes/Sphere", 4200, 6000, False, False),
    "FT_Block_Shard": ("/Engine/BasicShapes/Cone", 8400, 12000, False, False),
}
# 블록아웃 소품 색 — 그레이박스 단색 인스턴스(terrain_assets.LANDMARK_COLORS 와 구간 색)
BLOCK_MATERIALS = {"FT_Block_Wood": "MI_Terrain_Wood", "FT_Block_Bark": "MI_Terrain_GiantBark", "FT_Block_WoodCyl": "MI_Terrain_Wood", "FT_Block_BarkCyl": "MI_Terrain_GiantBark",
                   "FT_Block_Hay": "MI_Terrain_Hay", "FT_Block_Sack": "MI_Terrain_Sail", "FT_Block_Stone": "MI_Terrain_Stone", "FT_Block_Mushroom": "MI_Terrain_Bone", "FT_Block_Shard": "MI_Terrain_ManaGlow"}

# 이끼 돌: 팩 돌 텍스처 + 윗면(월드 법선 Z)에 이끼 색 — 폴리지 타입 덮어쓰기
SH_STONE_MI = f"{SH_ROCKS}/Materials/Mat_Stones"
MOSS_MATERIALS = {   # 이름: 원본 돌 머티리얼 인스턴스(텍스처를 빌린다)
    "MI_Dress_Moss_Small1": f"{SH_STONE_MI}/MI_Stone_Small_1",
    "MI_Dress_Moss_Small3": f"{SH_STONE_MI}/MI_Stone_Small_3",
    "MI_Dress_Moss_Small5": f"{SH_STONE_MI}/MI_Stone_Small_5",
    "MI_Dress_Moss_Large": f"{SH_STONE_MI}/MI_Stone_Large",
    "MI_Dress_Moss_Cluster": f"{SH_STONE_MI}/MI_Stone_Cluster_1",
    "MI_Dress_Moss_Boulder": f"{SH_FOREST}/Materials/Mat_Stones/MI_Stone_Boulder",
}
MOSS_OVERRIDE = {"FT_Dress_MossSmall1": "MI_Dress_Moss_Small1", "FT_Dress_MossSmall3": "MI_Dress_Moss_Small3", "FT_Dress_MossSmall5": "MI_Dress_Moss_Small5",
                 "FT_Dress_MossLarge": "MI_Dress_Moss_Large", "FT_Dress_MossCluster": "MI_Dress_Moss_Cluster", "FT_Dress_MossBoulder": "MI_Dress_Moss_Boulder"}
# 개울 · 연못 물 표면 = Water Materials 팩(tharlevfx, CC BY 4.0 — docs/art/credits.md, Q126)의 M_River 인스턴스.
# Cheaper 판(볼륨 라이팅 · 큐브맵 자체 발광)은 하늘을 반사하지 못해 위에서 보면 흙길처럼 보였다 — 표면 조명인 M_River 를 쓴다.
# 값은 여기에만 둔다 — 부모 기본값은 큰 강 · 큰 메시 기준이라 UV 배율 · 파도 세기 · 색을 숲 개울에 맞춘다.
WATER_PARENT = "/Game/WaterMaterials/Materials/M_River"
WATER_INSTANCE = "MI_Dress_Water"
WATER_SCALARS = {
    # 메시 UV0 = (물길 호 길이 m, 가로 m) — 부모는 UV 0~1 메시 기준이라 크게 줄인다. 큰 물결 = 약 3 m, 잔물결 = 약 2 m
    "River_Tiling": 0.04,
    "River_Speed": 0.8,
    "NormalIntensity": 1.2,
    "EdgeNormal_Tiling": 0.3,
    "EdgeNormal_Speed": 0.5,
    "EdgeNormal_Intensity": 1.0,
    # 파도(WPO) · 흐름 모프는 끈다 — 폭 2 ~ 5 m 개울에서 물가와 부딪히고 정점 연산만 든다
    "Master_Intensity": 0.0,
    "River1_Intensity": 0.0,
    "River1_NormalIntensity": 0.0,
    "River2_Intensity": 0.0,
    "River2_NormalIntensity": 0.0,
    # 물가는 깊이 페이드로 스며들게, 얕은 곳은 바닥이 비친다(이전 M_Dress_Water 와 같은 깊이 감각)
    "FadeDistance": 35.0,
    "Opacity": 0.72,
    "OpacityDeep": 0.96,
}
WATER_COLORS = {   # 회화풍 팔레트 — 짙은 청록(얕은 곳) → 어두운 청록(깊은 곳). 부모 기본은 회색이다
    "Colour": (0.10, 0.30, 0.30),
    "ColourDeep": (0.02, 0.12, 0.16),
}

# 잎 색(레벨 디자인 2차): 팩 기본 잎은 밝은 연두라 땅보다 떠 보인다 — 팩 잎 머티리얼 인스턴스를 부모로 우리 인스턴스를 만들어
# 「Color Base」(그늘 쪽) · 「Color Top」(빛 받는 위쪽)을 콘셉트 아트(짙은 초록 그늘 · 따뜻한 황록 윗면)에 맞춘다. 폴리지 타입 덮어쓰기 재질(슬롯 0 = 잎).
SH_LEAF = f"{SH_FOREST}/Materials/Mat_Trees"
LEAF_MATERIALS = {   # 이름: (부모, Color Base, Color Top, Subsurface)
    "MI_Dress_Leaves_BroadleafDeep": (f"{SH_LEAF}/MI_Tree_Leaves_Broadleaf", (0.010, 0.058, 0.022), (0.105, 0.255, 0.040), (0.012, 0.060, 0.025)),
    "MI_Dress_Leaves_BroadleafOlive": (f"{SH_LEAF}/MI_Tree_Leaves_Broadleaf", (0.024, 0.070, 0.016), (0.165, 0.290, 0.050), (0.020, 0.065, 0.020)),
    "MI_Dress_Leaves_Birch": (f"{SH_LEAF}/MI_Tree_Leaves_Birch_A", (0.040, 0.120, 0.008), (0.170, 0.330, 0.060), (0.018, 0.058, 0.030)),
}
LEAF_OVERRIDE = {"FT_Dress_Broadleaf1": "MI_Dress_Leaves_BroadleafDeep", "FT_Dress_Broadleaf2": "MI_Dress_Leaves_BroadleafOlive",
                 "FT_Dress_Birch1": "MI_Dress_Leaves_Birch", "FT_Dress_Birch2": "MI_Dress_Leaves_Birch"}


def make_leaf_materials():
    out = {}
    for name, (parent, base, top, sss) in LEAF_MATERIALS.items():
        mi = _existing_or_new(name, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
        mel.set_material_instance_parent(mi, _load(parent))
        for param, rgb in (("Color Base", base), ("Color Top", top), ("Subsurface Color", sss)):
            mel.set_material_instance_vector_parameter_value(mi, param, unreal.LinearColor(rgb[0], rgb[1], rgb[2], 1.0))
        eal.save_loaded_asset(mi)
        out[name] = mi
    return out


# 생성기 식생 규칙 → 폴리지 타입 고르기(레벨 디자인 2차). pick(종 값 0~1, 월드 x, y) — 종 값은 생성기 Variant(같은 종끼리 무리 짓는 노이즈).
# 부품 크기는 규칙 크기(레이아웃 MinScale ~ MaxScale)에 곱한다. 메시 크기 1 = 나무 약 14 m.
def _hash01(x, y):
    return (abs(math.sin(x * 0.000123 + y * 0.000731) * 43758.5453)) % 1.0


def _pick_tree(var, x, y):
    # 자작나무 숲덩이(종 값 낮음) · 섞인 띠 · 활엽수 숲 — 같은 종이 무리 짓고 경계에서 섞인다
    if var < 0.33 or (var < 0.45 and _hash01(x, y) < 0.5):
        return "FT_Dress_Birch1" if _hash01(y, x) < 0.55 else "FT_Dress_Birch2"
    return "FT_Dress_Broadleaf1" if _hash01(y, x) < 0.6 else "FT_Dress_Broadleaf2"


def _pick_dark(var, x, y):
    return "FT_Dress_Broadleaf2" if var < 0.7 else "FT_Dress_Broadleaf1"


def _pick_bush(var, x, y):
    if var < 0.5:
        return "FT_Dress_Bush1" if _hash01(x, y) < 0.5 else "FT_Dress_Bush2"
    return "FT_Dress_Bush3" if _hash01(x, y) < 0.6 else "FT_Dress_Bush4"


def _pick_rock(var, x, y):
    h = _hash01(x, y)
    if var < 0.35:
        return ["FT_Dress_RockSmall1", "FT_Dress_RockSmall3", "FT_Dress_RockSmall5", "FT_Dress_RockSmall2"][int(h * 4) % 4]
    if var < 0.75:
        return "FT_Dress_RockCluster1" if h < 0.5 else "FT_Dress_RockCluster2"
    return "FT_Dress_RockLarge" if h < 0.6 else "FT_Dress_Boulder1"


RULE_SWAP = {
    "Tree": (_pick_tree, 0.66),
    "DarkTree": (_pick_dark, 0.62),
    "Bush": (_pick_bush, 0.75),
    "Rock": (_pick_rock, 0.9),
}


def _path(name):
    return f"{DRESS_DIR}/{name}"


def _material(name):
    """있으면 노드를 모두 지우고 다시 짠다(맵이 참조 중이라 에셋을 지우지 않는다), 없으면 새로"""
    path = _path(name)
    if eal.does_asset_exist(path):
        m = eal.load_asset(path)
        mel.delete_all_material_expressions(m)
        return m
    return asset_tools.create_asset(name, DRESS_DIR, unreal.Material, unreal.MaterialFactoryNew())


def _existing_or_new(name, cls, factory):
    path = _path(name)
    if eal.does_asset_exist(path):
        return eal.load_asset(path)
    return asset_tools.create_asset(name, DRESS_DIR, cls, factory)


def _load(path):
    asset = unreal.load_asset(path)
    if asset is None:
        raise RuntimeError(f"dress_assets: 팩 에셋이 없다 — {path} (워크트리면 Content/<팩> 정션, docs/dev/market-assets.md)")
    return asset


def _expr(m, cls, x, y):
    return mel.create_material_expression(m, cls, x, y)


def _connect(src, src_out, dst, dst_in):
    if not mel.connect_material_expressions(src, src_out, dst, dst_in):
        raise RuntimeError(f"머티리얼 연결 실패: {src.get_name()}.{src_out} -> {dst.get_name()}.{dst_in}")


def _scalar(m, name, value, x, y):
    node = _expr(m, unreal.MaterialExpressionScalarParameter, x, y)
    node.set_editor_property("parameter_name", name)
    node.set_editor_property("default_value", value)
    return node


def _vec(m, name, rgb, x, y):
    node = _expr(m, unreal.MaterialExpressionVectorParameter, x, y)
    node.set_editor_property("parameter_name", name)
    node.set_editor_property("default_value", unreal.LinearColor(rgb[0], rgb[1], rgb[2], 1.0))
    mask = _expr(m, unreal.MaterialExpressionComponentMask, x + 200, y)
    for ch, on in (("r", True), ("g", True), ("b", True), ("a", False)):
        mask.set_editor_property(ch, on)
    _connect(node, "", mask, "")
    return mask


def _bin(m, cls, a, b, x, y, a_out="", b_out=""):
    node = _expr(m, cls, x, y)
    _connect(a, a_out, node, "A")
    _connect(b, b_out, node, "B")
    return node


def _lerp(m, a, b, alpha, x, y, a_out="", b_out=""):
    node = _expr(m, unreal.MaterialExpressionLinearInterpolate, x, y)
    _connect(a, a_out, node, "A")
    _connect(b, b_out, node, "B")
    _connect(alpha, "", node, "Alpha")
    return node


def _ramp(m, value, start_name, start, width_name, width, x, y):
    s = _scalar(m, start_name, start, x, y)
    w = _scalar(m, width_name, width, x, y + 80)
    sub = _bin(m, unreal.MaterialExpressionSubtract, value, s, x + 200, y)
    div = _bin(m, unreal.MaterialExpressionDivide, sub, w, x + 350, y)
    sat = _expr(m, unreal.MaterialExpressionSaturate, x + 500, y)
    _connect(div, "", sat, "")
    return sat


def _mask(m, src, channels, x, y):
    node = _expr(m, unreal.MaterialExpressionComponentMask, x, y)
    for ch in ("r", "g", "b", "a"):
        node.set_editor_property(ch, ch in channels)
    _connect(src, "", node, "")
    return node


def _coords(m, scale_m, x, y):
    """랜드스케이프 좌표 UV — 칸이 1 m 라 scale_m 마다 한 번 반복"""
    node = _expr(m, unreal.MaterialExpressionLandscapeLayerCoords, x, y)
    node.set_editor_property("mapping_scale", float(scale_m))
    return node


def _tex(m, path, uv, x, y):
    node = _expr(m, unreal.MaterialExpressionTextureSample, x, y)
    node.set_editor_property("texture", _load(path))
    node.set_editor_property("sampler_source", unreal.SamplerSourceMode.SSM_WRAP_WORLD_GROUP_SETTINGS)   # 공유 샘플러 — 랜드스케이프 샘플러 16 개 한도
    if uv is not None:
        _connect(uv, "", node, "UVs")
    return node


def _expr_sat(m, src, x, y):
    node = _expr(m, unreal.MaterialExpressionSaturate, x, y)
    _connect(src, "", node, "")
    return node


def _layer(m, name, x, y):
    node = _expr(m, unreal.MaterialExpressionLandscapeLayerSample, x, y)
    node.set_editor_property("parameter_name", name)
    node.set_editor_property("preview_weight", 0.0)
    return node


def _painted(m, tex_node, tint_name, tint, desat, x, y):
    """텍스처 RGB → 채도 낮춤 → 색 보정"""
    d = _expr(m, unreal.MaterialExpressionDesaturation, x, y)
    _connect(tex_node, "RGB", d, "")
    _connect(desat, "", d, "Fraction")
    return _bin(m, unreal.MaterialExpressionMultiply, d, _vec(m, tint_name, tint, x, y + 120), x + 250, y)


# 풀 메시 색(아트 톤 2차, 2026-12-01 — 넓은 밝은 연두 잔디가 「캐주얼 게임」 인상의 가장 큰 원인): 팩 재질 인스턴스를 부모로 올리브 · 황록 · 마른 풀 금빛.
# 이름: (부모, {벡터 매개 변수: 색})
GRASS_MATERIALS = {
    "MI_Dress_Grass_Olive": (f"{SH_GRASS}/Materials/Mat_Foliage/MI_Fol_Grass_AlphaCut", {"Top Color": (0.2, 0.26, 0.08), "Base Color": (0.055, 0.09, 0.035)}),
    "MI_Dress_Grass_OliveAtlas": (f"{SH_FOREST}/Materials/Mat_Foliage/MI_Fol_Grass_Atlas", {"Top Color": (0.23, 0.29, 0.07), "Base Color": (0.065, 0.11, 0.045)}),
    "MI_Dress_Grass_Dry": (f"{SH_FOREST}/Materials/Mat_Foliage/MI_Fol_Grass_Atlas", {"Top Color": (0.4, 0.33, 0.11), "Base Color": (0.13, 0.11, 0.04)}),
    "MI_Dress_Plant_Olive": (f"{SH_GRASS}/Materials/Mat_Foliage/MI_Fol_Foliage_Atlas", {"Custom Color": (0.12, 0.27, 0.07)}),
}
# 풀 종류(GRASS_VARIETIES 의 순서 번호) → 덮어쓸 재질. 숲 팩 풀 둘 가운데 하나는 마른 풀 금빛(풀밭 속 얼룩)
GRASS_OVERRIDE = {0: "MI_Dress_Grass_Olive", 1: "MI_Dress_Grass_Olive", 2: "MI_Dress_Grass_OliveAtlas", 3: "MI_Dress_Grass_Dry",
                  4: "MI_Dress_Plant_Olive", 5: "MI_Dress_Plant_Olive", 8: "MI_Dress_Plant_Olive", 9: "MI_Dress_Plant_Olive", 10: "MI_Dress_Plant_Olive"}


def make_grass_materials():
    out = {}
    for name, (parent, vectors) in GRASS_MATERIALS.items():
        mi = _existing_or_new(name, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
        mel.set_material_instance_parent(mi, _load(parent))
        mel.clear_all_material_instance_parameters(mi)
        for k, (r, g, b) in vectors.items():
            mel.set_material_instance_vector_parameter_value(mi, k, unreal.LinearColor(r, g, b, 1.0))
        mel.update_material_instance(mi)
        eal.save_loaded_asset(mi)
        out[name] = mi
    return out


def make_grass_type(name="GT_Dress_Meadow"):
    factory = getattr(unreal, "LandscapeGrassTypeFactory", None)
    grass = _existing_or_new(name, unreal.LandscapeGrassType, factory() if factory else None)
    varieties = []
    gmats = make_grass_materials()
    for idx, (mesh_path, density, cull_start, cull_end, (smin, smax)) in enumerate(GRASS_VARIETIES):
        v = unreal.GrassVariety()
        v.set_editor_property("grass_mesh", _load(mesh_path))
        d = unreal.PerPlatformFloat()
        d.set_editor_property("default", density)
        v.set_editor_property("grass_density", d)
        dq = unreal.PerQualityLevelFloat()   # 풀 품질 단계를 켠 프로젝트면 이쪽을 쓴다 — 같은 값
        dq.set_editor_property("default", density)
        v.set_editor_property("grass_density_quality", dq)
        s = unreal.PerPlatformInt()
        s.set_editor_property("default", cull_start)
        e = unreal.PerPlatformInt()
        e.set_editor_property("default", cull_end)
        v.set_editor_property("start_cull_distance", s)
        v.set_editor_property("end_cull_distance", e)
        v.set_editor_property("scaling", unreal.GrassScaling.UNIFORM)
        v.set_editor_property("scale_x", unreal.FloatInterval(smin, smax))
        if idx in GRASS_OVERRIDE:
            v.set_editor_property("override_materials", [gmats[GRASS_OVERRIDE[idx]]])
        smin, smax = smin * 0.8, smax * 1.15                  # 아트 톤 2차: 풀 크기 변화를 넓힌다(고른 잔디 → 키가 다른 포기)
        v.set_editor_property("scale_x", unreal.FloatInterval(smin, smax))
        v.set_editor_property("random_rotation", True)
        v.set_editor_property("align_to_surface", True)
        v.set_editor_property("cast_dynamic_shadow", False)   # 규칙 11 — 풀은 그림자 끔
        v.set_editor_property("cast_contact_shadow", False)
        varieties.append(v)
    grass.set_editor_property("grass_varieties", varieties)
    eal.save_loaded_asset(grass)
    return grass


def make_landscape_material(grass_type, name="M_Terrain_Dress"):
    """M_Terrain_Auto 와 같은 규칙(경사 · 높이 · 레이어 Shore · Path · Forest · 풀 출력)에 StyleHex 지형 텍스처를 입힌다"""
    m = _material(name)

    # 경사 · 높이
    normal = _expr(m, unreal.MaterialExpressionVertexNormalWS, -3200, 0)
    slope = _expr(m, unreal.MaterialExpressionOneMinus, -2800, 0)
    _connect(_mask(m, normal, "b", -3000, 0), "", slope, "")
    world_z = _mask(m, _expr(m, unreal.MaterialExpressionWorldPosition, -3200, 400), "b", -3000, 400)
    # 레벨 디자인 3차: 급사면 바위 띠가 바위로 읽히게 바위 시작을 약 45° → 40° 로 낮췄다(언덕 비탈 28° 까지는 풀)
    rock = _ramp(m, slope, "RockSlopeStart", 0.235, "RockSlopeWidth", 0.09, -2600, -200)
    dirt = _ramp(m, slope, "DirtSlopeStart", 0.14, "DirtSlopeWidth", 0.09, -2600, 0)
    high = _ramp(m, world_z, "HighStart", 9000.0, "HighWidth", 4000.0, -2600, 400)

    # 큰 얼룩(타일 반복 숨김) — 80 m · 23 m 두 배율
    macro_a = _tex(m, TEX["Macro"], _coords(m, 80, -2600, 700), -2300, 700)
    macro_b = _tex(m, TEX["Macro"], _coords(m, 23, -2600, 900), -2300, 900)
    macro = _bin(m, unreal.MaterialExpressionMultiply, macro_a, macro_b, -2050, 800, "R", "G")
    macro_strength = _scalar(m, "MacroStrength", 0.55, -2050, 1000)
    one = _expr(m, unreal.MaterialExpressionConstant, -2050, 1080)
    one.set_editor_property("r", 1.0)
    macro_mul = _lerp(m, one, _bin(m, unreal.MaterialExpressionAdd, macro, _scalar(m, "MacroLift", 0.75, -1900, 1100), -1800, 900), macro_strength, -1600, 900)

    desat = _scalar(m, "Desaturate", 0.22, -2300, 1300)      # 0.12 → 0.22(아트 톤 2차)
    # 풀: 5 m · 17 m 두 배율을 얼룩으로 섞는다
    g1 = _tex(m, TEX["Grass"], _coords(m, 5, -2600, 1400), -2300, 1400)
    g2 = _tex(m, TEX["Grass"], _coords(m, 17, -2600, 1600), -2300, 1600)
    g_mix = _lerp(m, g1, g2, macro_a, -2000, 1500, "RGB", "RGB")
    grass = _bin(m, unreal.MaterialExpressionMultiply, g_mix, _vec(m, "GrassTint", TINT["Grass"], -2000, 1700), -1750, 1500)
    grass_d = _expr(m, unreal.MaterialExpressionDesaturation, -1550, 1500)
    _connect(grass, "", grass_d, "")
    _connect(desat, "", grass_d, "Fraction")

    # 아트 톤 2차(2026-12-01, docs/art/art-tone-pass2.md 「지면 색 변화」): 넓은 풀밭에 얼룩 — 마른 풀 금빛(큰 얼룩 · 완만한 비탈 · 등성이),
    # 낮은 땅 짙은 풀, 아래에서 길 가장자리 맨흙 · 바위 둘레 이끼. 모두 매개 변수(머티리얼 인스턴스 · 이 표에서 고친다)
    noise = _expr(m, unreal.MaterialExpressionNoise, -2300, 1150)          # 월드 좌표 절차 노이즈(약 50 m 얼룩) — 텍스처 채널 값 범위를 몰라 얼룩이 거의 안 나왔다(첫 판)
    noise.set_editor_property("scale", 0.00022)
    noise.set_editor_property("levels", 3)
    noise.set_editor_property("output_min", 0.0)
    noise.set_editor_property("output_max", 1.0)
    noise.set_editor_property("quality", 1)
    # 위치 입력을 비우면 노이즈가 월드 좌표를 쓴다
    dry_patch = _ramp(m, noise, "DryPatchStart", 0.52, "DryPatchWidth", 0.22, -1900, 1150)
    dry_slope = _ramp(m, slope, "DrySlopeStart", 0.035, "DrySlopeWidth", 0.06, -2600, -400)
    dry_ridge = _ramp(m, world_z, "DryHighStart", 6000.0, "DryHighWidth", 3000.0, -2600, 600)
    dry_mask = _bin(m, unreal.MaterialExpressionMultiply,
                    _bin(m, unreal.MaterialExpressionMax, _bin(m, unreal.MaterialExpressionMax, dry_patch, _bin(m, unreal.MaterialExpressionMultiply, dry_slope, _scalar(m, "DrySlopeAmount", 0.7, -1700, -300), -1550, -350), -1400, -300),
                         _bin(m, unreal.MaterialExpressionMultiply, dry_ridge, _scalar(m, "DryHighAmount", 0.6, -1700, 600), -1550, 600), -1300, 0),
                    _scalar(m, "DryAmount", 0.85, -1300, 100), -1150, 0)
    lush_low = _expr(m, unreal.MaterialExpressionOneMinus, -1700, 700)
    _connect(_ramp(m, world_z, "LushBelow", 2800.0, "LushWidth", 1600.0, -2000, 700), "", lush_low, "")
    dirt_c = _painted(m, _tex(m, TEX["Dirt"], _coords(m, 4, -2600, 1900), -2300, 1900), "DirtTint", TINT["Dirt"], desat, -2000, 1900)
    path_c = _painted(m, _tex(m, TEX["Dirt2"], _coords(m, 3, -2600, 2200), -2300, 2200), "PathTint", TINT["Path"], desat, -2000, 2200)
    rock_c = _painted(m, _tex(m, TEX["Rock"], _coords(m, 7, -2600, 2500), -2300, 2500), "RockTint", TINT["Rock"], desat, -2000, 2500)
    sand_c = _bin(m, unreal.MaterialExpressionMultiply, path_c, _vec(m, "SandTint", TINT["Sand"], -1750, 2800), -1500, 2700)
    forest_c = _bin(m, unreal.MaterialExpressionMultiply, dirt_c, _vec(m, "ForestTint", TINT["Forest"], -1750, 3000), -1500, 2950)

    high_half = _bin(m, unreal.MaterialExpressionMultiply, high, _scalar(m, "HighDirtAmount", 0.6, -1800, 450), -1550, 420)
    dirt_mask = _bin(m, unreal.MaterialExpressionMax, dirt, high_half, -1400, 300)
    dry_c = _bin(m, unreal.MaterialExpressionMultiply, grass_d, _vec(m, "DryGrassTint", (1.32, 1.0, 0.56), -1500, 1250), -1350, 1250)
    lush_c = _bin(m, unreal.MaterialExpressionMultiply, grass_d, _vec(m, "LushTint", (0.7, 0.84, 0.58), -1500, 1350), -1350, 1350)
    g_lush = _lerp(m, grass_d, lush_c, _bin(m, unreal.MaterialExpressionMultiply, lush_low, _scalar(m, "LushAmount", 0.6, -1500, 800), -1350, 800), -1250, 1400)
    g_var = _lerp(m, g_lush, dry_c, dry_mask, -1250, 1500)
    c1 = _lerp(m, g_var, dirt_c, dirt_mask, -1200, 1500)
    forest_layer = _layer(m, "Forest", -1400, 3200)
    c2 = _lerp(m, c1, forest_c, forest_layer, -1000, 1600)
    moss_edge = _bin(m, unreal.MaterialExpressionSubtract, _ramp(m, slope, "MossStart", 0.17, "MossWidth", 0.05, -2600, -600), rock, -1000, -600)
    moss_c = _bin(m, unreal.MaterialExpressionMultiply, grass_d, _vec(m, "MossTint", (0.48, 0.6, 0.38), -1100, 1650), -950, 1650)
    c2b = _lerp(m, c2, moss_c, _expr_sat(m, _bin(m, unreal.MaterialExpressionMultiply, moss_edge, _scalar(m, "MossAmount", 0.8, -1000, -500), -900, -550), -850, -550), -850, 1650)
    c3 = _lerp(m, c2b, rock_c, rock, -800, 1700)
    shore_layer = _layer(m, "Shore", -1000, 3400)
    c4 = _lerp(m, c3, sand_c, shore_layer, -600, 1800)
    path_layer = _layer(m, "Path", -800, 3600)
    path_edge = _expr_sat(m, _bin(m, unreal.MaterialExpressionMultiply, path_layer, _scalar(m, "PathEdgeWiden", 2.5, -700, 3700), -600, 3650), -500, 3650)
    c4b = _lerp(m, c4, dirt_c, _bin(m, unreal.MaterialExpressionMultiply, path_edge, _scalar(m, "PathEdgeAmount", 0.7, -600, 3750), -450, 3700), -450, 1850)
    c5 = _lerp(m, c4b, path_c, path_layer, -400, 1900)
    final = _bin(m, unreal.MaterialExpressionMultiply, c5, macro_mul, -200, 1900)
    mel.connect_material_property(final, "", unreal.MaterialProperty.MP_BASE_COLOR)
    mel.connect_material_property(_scalar(m, "Roughness", 0.95, -200, 2100), "", unreal.MaterialProperty.MP_ROUGHNESS)
    mel.connect_material_property(_scalar(m, "Specular", 0.25, -200, 2200), "", unreal.MaterialProperty.MP_SPECULAR)

    # 풀 출력: 풀밭 = (1 - 바위)(1 - 흙)(1 - 모래)(1 - 길)(1 - 계곡 숲)
    weight = None
    for i, msk in enumerate([rock, dirt_mask, shore_layer, path_layer, forest_layer]):
        inv = _expr(m, unreal.MaterialExpressionOneMinus, 0, 2400 + i * 80)
        _connect(msk, "", inv, "")
        weight = inv if weight is None else _bin(m, unreal.MaterialExpressionMultiply, weight, inv, 200, 2400 + i * 80)
    out = _expr(m, unreal.MaterialExpressionLandscapeGrassOutput, 500, 2500)
    gi = unreal.GrassInput()
    gi.set_editor_property("name", "Meadow")
    gi.set_editor_property("grass_type", grass_type)
    out.set_editor_property("grass_types", [gi])
    _connect(weight, "", out, "Meadow")

    mel.recompile_material(m)
    eal.save_loaded_asset(m)
    return m


def make_environment_parameters():
    """재질들이 함께 읽는 환경 값(게임은 AGrimSkyController 가 넣는다). 있으면 그대로 — 다시 만들면 재질의 연결 id 가 어긋난다"""
    path = "/Game/Grimoire/Environment/MPC_Environment"
    if eal.does_asset_exist(path):
        return eal.load_asset(path)
    mpc = asset_tools.create_asset("MPC_Environment", "/Game/Grimoire/Environment", unreal.MaterialParameterCollection, unreal.MaterialParameterCollectionFactoryNew())
    cloud = unreal.CollectionScalarParameter()
    cloud.set_editor_property("parameter_name", "CloudOpacity")
    cloud.set_editor_property("default_value", 1.0)
    mpc.set_editor_property("scalar_parameters", [cloud])
    eal.save_loaded_asset(mpc)
    return mpc


def make_cloud_material(name="M_Dress_CloudCard"):
    """손그림 구름 카드 — 빛을 받는 반투명(해 · 달 빛으로 밤에 어두워진다 — GrimSkyController 와 따로 놀지 않게)"""
    m = _material(name)
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
    m.set_editor_property("two_sided", True)
    m.set_editor_property("translucency_lighting_mode", unreal.TranslucencyLightingMode.TLM_VOLUMETRIC_NON_DIRECTIONAL)
    tex = _expr(m, unreal.MaterialExpressionTextureSampleParameter2D, -800, 0)
    tex.set_editor_property("parameter_name", "CloudTex")
    tex.set_editor_property("texture", _load(CLOUD_TEXTURES[0]))
    color = _bin(m, unreal.MaterialExpressionMultiply, tex, _vec(m, "Tint", (1.0, 0.98, 0.95), -800, 300), -400, 0, "RGB")
    mel.connect_material_property(color, "", unreal.MaterialProperty.MP_BASE_COLOR)
    opacity = _bin(m, unreal.MaterialExpressionMultiply, tex, _scalar(m, "Opacity", 0.9, -800, 500), -400, 300, "A")
    night = _expr(m, unreal.MaterialExpressionCollectionParameter, -800, 650)
    night.set_editor_property("collection", make_environment_parameters())
    night.set_editor_property("parameter_name", "CloudOpacity")
    opacity = _bin(m, unreal.MaterialExpressionMultiply, opacity, night, -200, 300)
    mel.connect_material_property(opacity, "", unreal.MaterialProperty.MP_OPACITY)
    mel.recompile_material(m)
    eal.save_loaded_asset(m)
    instances = []
    for i, tex_path in enumerate(CLOUD_TEXTURES):
        mi = _existing_or_new(f"MI_Dress_Cloud_{i + 1:02d}", unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
        mel.set_material_instance_parent(mi, m)
        mel.set_material_instance_texture_parameter_value(mi, "CloudTex", _load(tex_path))
        eal.save_loaded_asset(mi)
        instances.append(mi)
    return instances


def make_moss_materials():
    """윗면(월드 법선 Z)에 이끼가 낀 돌 — 텍스처는 팩 돌 인스턴스에서 빌리고, 이끼 색 · 범위는 파라미터"""
    m = _material("M_Dress_MossRock")
    m.set_editor_property("used_with_instanced_static_meshes", True)
    base = _expr(m, unreal.MaterialExpressionTextureSampleParameter2D, -1600, 0)
    base.set_editor_property("parameter_name", "Base Color")
    base.set_editor_property("texture", _load(f"{SH_ROCKS}/Textures/T_Stone_Large_BC"))
    normal = _expr(m, unreal.MaterialExpressionTextureSampleParameter2D, -1600, 300)
    normal.set_editor_property("parameter_name", "Normal Map")
    normal.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL)
    normal.set_editor_property("texture", _load("/Engine/EngineMaterials/DefaultNormal"))
    # 이끼 얼룩(월드 XY 3 m) — 돌마다 같은 무늬가 되지 않게
    world = _expr(m, unreal.MaterialExpressionWorldPosition, -1900, 700)
    uv = _bin(m, unreal.MaterialExpressionDivide, _mask(m, world, "rg", -1700, 700), _scalar(m, "MossPatchCm", 260.0, -1700, 820), -1500, 700)
    macro = _expr(m, unreal.MaterialExpressionTextureSample, -1300, 700)
    macro.set_editor_property("texture", _load(TEX["Macro"]))
    _connect(uv, "", macro, "UVs")
    up = _mask(m, _expr(m, unreal.MaterialExpressionVertexNormalWS, -1500, 1000), "b", -1300, 1000)
    top = _ramp(m, up, "MossStart", 0.05, "MossWidth", 0.4, -1100, 1000)
    patch = _ramp(m, _mask(m, macro, "r", -1200, 780), "MossPatchStart", 0.12, "MossPatchWidth", 0.3, -1100, 700)
    mask = _bin(m, unreal.MaterialExpressionMultiply, top, patch, -500, 900)
    tinted = _bin(m, unreal.MaterialExpressionMultiply, base, _vec(m, "RockTint", (0.82, 0.80, 0.76), -1300, 100), -1000, 0, "RGB")
    moss = _bin(m, unreal.MaterialExpressionMultiply, macro, _vec(m, "MossColor", (0.34, 0.5, 0.08), -1000, 400), -700, 400, "RGB")
    color = _lerp(m, tinted, moss, mask, -300, 200)
    mel.connect_material_property(color, "", unreal.MaterialProperty.MP_BASE_COLOR)
    mel.connect_material_property(normal, "RGB", unreal.MaterialProperty.MP_NORMAL)
    mel.connect_material_property(_scalar(m, "Roughness", 0.9, -300, 500), "", unreal.MaterialProperty.MP_ROUGHNESS)
    mel.connect_material_property(_scalar(m, "Specular", 0.2, -300, 600), "", unreal.MaterialProperty.MP_SPECULAR)
    mel.recompile_material(m)
    eal.save_loaded_asset(m)
    out = {}
    for name, source_path in MOSS_MATERIALS.items():
        mi = _existing_or_new(name, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
        mel.set_material_instance_parent(mi, m)
        source = _load(source_path)
        for param in ("Base Color", "Normal Map"):
            tex = mel.get_material_instance_texture_parameter_value(source, param)
            if tex is not None:
                mel.set_material_instance_texture_parameter_value(mi, param, tex)
        eal.save_loaded_asset(mi)
        out[name] = mi
    return out


def make_water_material(name=WATER_INSTANCE):
    """개울 · 연못 물 표면(BuildWaterSurfaceMesh 메시 전용) — 팩 재질 M_River 의 인스턴스. 부모의 물결은 UV0 를 따라 흐른다(메시 UV0 = 호 길이 m).
    정점 색 R = 흐름(개울 1 · 연못 0)이 부모의 잔물결 세기(`SubtleNoise_Variation`)에 더해져 개울은 고르게, 연못은 얼룩지게 일렁인다.
    부모는 한 면만 그리는데 물속에서 올려다볼 수 있어 양면을 켠다"""
    mi = _existing_or_new(name, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    mel.set_material_instance_parent(mi, _load(WATER_PARENT))
    mel.clear_all_material_instance_parameters(mi)   # 값이 표에 있는 것만 남게
    for param, value in WATER_SCALARS.items():
        mel.set_material_instance_scalar_parameter_value(mi, param, value)
    for param, (r, g, b) in WATER_COLORS.items():
        mel.set_material_instance_vector_parameter_value(mi, param, unreal.LinearColor(r, g, b, 1.0))
    overrides = mi.get_editor_property("base_property_overrides")
    overrides.set_editor_property("override_two_sided", True)
    overrides.set_editor_property("two_sided", True)
    mi.set_editor_property("base_property_overrides", overrides)
    mel.update_material_instance(mi)
    eal.save_loaded_asset(mi)
    return mi


def make_spring_ripple_material(name="M_Dress_SpringRipple"):
    """샘 물머리: 가운데서 번지는 동심원(빛 받지 않음) — 물이 솟는 것처럼 보이게. 평면 원판 UV 가운데가 물머리"""
    m = _material(name)
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
    m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    uv = _expr(m, unreal.MaterialExpressionTextureCoordinate, -1500, 0)
    center = _expr(m, unreal.MaterialExpressionConstant2Vector, -1500, 150)
    center.set_editor_property("r", 0.5)
    center.set_editor_property("g", 0.5)
    dist = _expr(m, unreal.MaterialExpressionDistance, -1300, 0)
    _connect(uv, "", dist, "A")
    _connect(center, "", dist, "B")
    r = _bin(m, unreal.MaterialExpressionMultiply, dist, _scalar(m, "RingCount", 34.0, -1300, 200), -1100, 0)
    t = _bin(m, unreal.MaterialExpressionMultiply, _expr(m, unreal.MaterialExpressionTime, -1300, 300), _scalar(m, "RingSpeed", 3.4, -1300, 400), -1100, 300)
    phase = _bin(m, unreal.MaterialExpressionSubtract, r, t, -900, 150)
    sine = _expr(m, unreal.MaterialExpressionSine, -700, 150)
    _connect(phase, "", sine, "")
    one = _expr(m, unreal.MaterialExpressionConstant, -700, 300)
    one.set_editor_property("r", 1.0)
    positive = _bin(m, unreal.MaterialExpressionMultiply, _bin(m, unreal.MaterialExpressionAdd, sine, one, -500, 150), _scalar(m, "HalfScale", 0.5, -500, 300), -300, 150)
    ring = _expr(m, unreal.MaterialExpressionPower, -100, 150)
    _connect(positive, "", ring, "Base")
    ring.set_editor_property("const_exponent", 10.0)
    edge = _expr(m, unreal.MaterialExpressionOneMinus, -500, 450)
    _connect(_bin(m, unreal.MaterialExpressionMultiply, dist, _scalar(m, "EdgeScale", 2.05, -700, 500), -600, 450), "", edge, "")
    fade = _expr(m, unreal.MaterialExpressionSaturate, -300, 450)
    _connect(edge, "", fade, "")
    opacity = _bin(m, unreal.MaterialExpressionMultiply, _bin(m, unreal.MaterialExpressionMultiply, ring, fade, 100, 200), _scalar(m, "Strength", 0.55, 100, 350), 300, 200)
    mel.connect_material_property(opacity, "", unreal.MaterialProperty.MP_OPACITY)
    mel.connect_material_property(_vec(m, "RingColor", (0.75, 0.9, 0.95), 100, 0), "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    mel.recompile_material(m)
    eal.save_loaded_asset(m)
    return m


def make_foliage_types():
    """폴리지 타입 — 팩 메시 그대로(머티리얼 덮어쓰기 없음). 컬 · 그림자는 FOLIAGE 표대로 매번 맞추고, 충돌은 처음 만들 때 정한다"""
    out = {}
    leaves = make_leaf_materials()
    moss = make_moss_materials()
    for name, (mesh_path, cull_start, cull_end, block, shadow) in FOLIAGE.items():
        ft = unreal.GrimTerrainEditorLibrary.create_foliage_type_asset(_path(name), _load(mesh_path), None, cull_start, cull_end, block, shadow)
        if ft is None:
            raise RuntimeError(f"폴리지 타입을 만들지 못했다: {name}")
        ft.set_editor_property("mesh", _load(mesh_path))
        ft.set_editor_property("cull_distance", unreal.Int32Interval(cull_start, cull_end))
        ft.set_editor_property("cast_shadow", shadow)
        if name in LEAF_OVERRIDE:
            ft.set_editor_property("override_materials", [leaves[LEAF_OVERRIDE[name]]])
        elif name in MOSS_OVERRIDE:
            ft.set_editor_property("override_materials", [moss[MOSS_OVERRIDE[name]]])
        elif name in BLOCK_MATERIALS:
            ft.set_editor_property("override_materials", [_load(f"/Game/Grimoire/Terrain/{BLOCK_MATERIALS[name]}")])
        eal.save_loaded_asset(ft)
        out[name] = ft
    return out


def make_all(rebuild_landscape=True):
    """rebuild_landscape=False 면 지형 재질 · 풀 타입은 있는 것을 그대로 쓴다(맵의 랜드스케이프가 이미 쓰는 중 — dress_openbeta.py 참고)"""
    a = {}
    if rebuild_landscape or not eal.does_asset_exist(_path("M_Terrain_Dress")):
        a["grass"] = make_grass_type()
        a["landscape"] = make_landscape_material(a["grass"])
    else:
        a["grass"] = eal.load_asset(_path("GT_Dress_Meadow"))
        a["landscape"] = eal.load_asset(_path("M_Terrain_Dress"))
    a["clouds"] = make_cloud_material()
    a["water"] = make_water_material()
    a["ripple"] = make_spring_ripple_material()
    a["foliage"] = make_foliage_types()
    return a
