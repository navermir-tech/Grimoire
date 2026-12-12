# 탑 문턱 흥미지점 꾸밈(16차~, docs/dev/tower-poi.md「꾸밈」) 에셋 — tower_poi_place.py 보다 먼저 한 번(다시 돌려도 같다).
#   UnrealEditor-Cmd.exe Grimoire.uproject -run=pythonscript -script="<경로>\Scripts\LevelDesign\tower_poi_assets.py" -unattended -nop4 -nosplash -nullrhi
#   (언리얼은 문지기를 거쳐 — Scripts/LevelDesign/run_place.ps1 -Assets)
# 만드는 것:
#  1. 땅 패치 데칼 M_GrimEnv_GroundDecal + MI 다섯(밟힌 흙 · 길 · 자갈 · 이끼 · 재) — 마스크 art/env/materials/T_GrimEnv_GroundBlob_Mask.png(art/tools/make_ground_masks.py).
#     메시 판은 땅 풀이 뚫고 나오고 가장자리가 칼로 자른 듯해(「붙인 티」) 데칼로 — 땅을 따라 휘고 겹쳐도 깜빡이지 않는다.
#  2. 굴 둔덕 SM_BurrowMound_A · B(art/tools/blender_burrow_mound.py 의 GLB) — 칸 0 흙 = MI_GrimEnv_SoilDark, 칸 1 굴 속 = MI_GrimEnv_HoleDark, 나나이트, 복잡 충돌
#  3. 이 스크립트 몫 폴리지 타입 FT_TowerPoi_*(/Game/Grimoire/LevelDesign/TowerPoi/Foliage) — 다시 놓을 때 이 타입 인스턴스만 걷는다(들판 꾸밈과 섞이지 않게)
import os

import unreal

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
MAT_DIR = "/Game/Grimoire/Environment/Materials"
TEX_DIR = MAT_DIR + "/Textures"
FOL_DIR = "/Game/Grimoire/LevelDesign/TowerPoi/Foliage"
BURROW_DIR = "/Game/Grimoire/Environment/Burrow"
eal = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary
tools = unreal.AssetToolsHelpers.get_asset_tools()
lib = unreal.GrimTerrainEditorLibrary


def log(msg):
    unreal.log(f"tower_poi_assets: {msg}")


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


def binop(m, cls, a, b, x, y, a_out="", b_out=""):
    e = expr(m, cls, x, y)
    mel.connect_material_expressions(a, a_out, e, "A")
    mel.connect_material_expressions(b, b_out, e, "B")
    return e


# ───── 1. 땅 패치 데칼 ─────
task = unreal.AssetImportTask()
task.set_editor_property("filename", os.path.join(ROOT, "art", "env", "materials", "T_GrimEnv_GroundBlob_Mask.png"))
task.set_editor_property("destination_path", TEX_DIR)
task.set_editor_property("automated", True)
task.set_editor_property("replace_existing", True)
task.set_editor_property("save", False)
tools.import_asset_tasks([task])
mask_tex = unreal.load_asset(f"{TEX_DIR}/T_GrimEnv_GroundBlob_Mask")
mask_tex.set_editor_property("srgb", False)
mask_tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_DEFAULT)
mask_tex.set_editor_property("lod_group", unreal.TextureGroup.TEXTUREGROUP_WORLD)
eal.save_loaded_asset(mask_tex, False)

path = f"{MAT_DIR}/M_GrimEnv_GroundDecal"
if eal.does_asset_exist(path):
    m = eal.load_asset(path)
    mel.delete_all_material_expressions(m)
else:
    m = tools.create_asset("M_GrimEnv_GroundDecal", MAT_DIR, unreal.Material, unreal.MaterialFactoryNew())
m.set_editor_property("material_domain", unreal.MaterialDomain.MD_DEFERRED_DECAL)
m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
# 모양: 데칼 UV 그대로 마스크 R · G · B 중 하나(ChannelMask 점곱) × 양. 결: 같은 텍스처 A 를 GrainTiling 배로 되풀어 밝고 어두운 알갱이
uv = expr(m, unreal.MaterialExpressionTextureCoordinate, -1300, 0)
shape_s = expr(m, unreal.MaterialExpressionTextureSampleParameter2D, -1100, 0)
shape_s.set_editor_property("parameter_name", "MaskTex")
shape_s.set_editor_property("texture", mask_tex)
shape_s.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)
mel.connect_material_expressions(uv, "", shape_s, "UVs")
dot = binop(m, unreal.MaterialExpressionDotProduct, shape_s, vector(m, "ChannelMask", (1, 0, 0), -1100, 250), -850, 100, a_out="RGB")
amount = binop(m, unreal.MaterialExpressionMultiply, dot, scalar(m, "Amount", 1.0, -850, 250), -650, 150)
grain_uv = binop(m, unreal.MaterialExpressionMultiply, uv, scalar(m, "GrainTiling", 6.0, -1300, 400), -1100, 400)
grain_s = expr(m, unreal.MaterialExpressionTextureSampleParameter2D, -900, 400)
grain_s.set_editor_property("parameter_name", "GrainTex")
grain_s.set_editor_property("texture", mask_tex)
grain_s.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)
mel.connect_material_expressions(grain_uv, "", grain_s, "UVs")
color = expr(m, unreal.MaterialExpressionLinearInterpolate, -450, -100)
mel.connect_material_expressions(vector(m, "ColorDark", (0.07, 0.05, 0.035), -700, -250), "", color, "A")
mel.connect_material_expressions(vector(m, "ColorLight", (0.20, 0.15, 0.10), -700, -100), "", color, "B")
mel.connect_material_expressions(grain_s, "A", color, "Alpha")
mel.connect_material_property(color, "", unreal.MaterialProperty.MP_BASE_COLOR)
# 알갱이가 많은 곳(자갈)은 덜 거칠다: Roughness = 거칠기 − 알갱이 × 알갱이 윤기
rough = binop(m, unreal.MaterialExpressionSubtract, scalar(m, "Roughness", 0.95, -700, 600),
              binop(m, unreal.MaterialExpressionMultiply, grain_s, scalar(m, "GrainGloss", 0.1, -900, 700), -700, 700, a_out="A"), -450, 600)
mel.connect_material_property(rough, "", unreal.MaterialProperty.MP_ROUGHNESS)
# 가장자리는 알갱이 쪽이 먼저 남는다(풀 사이로 흙이 드문드문): 불투명도 = saturate(모양 × 양 × (0.75 + 0.5 × 알갱이) − 0.1)
edge = binop(m, unreal.MaterialExpressionMultiply, amount,
             binop(m, unreal.MaterialExpressionAdd, scalar(m, "GrainEdgeBase", 0.75, -700, 850),
                   binop(m, unreal.MaterialExpressionMultiply, grain_s, scalar(m, "GrainEdge", 0.5, -900, 950), -700, 950, a_out="A"), -550, 900), -400, 300)
op = expr(m, unreal.MaterialExpressionSaturate, -200, 300)
mel.connect_material_expressions(binop(m, unreal.MaterialExpressionSubtract, edge, scalar(m, "Cut", 0.1, -550, 400), -300, 300), "", op, "")
mel.connect_material_property(op, "", unreal.MaterialProperty.MP_OPACITY)
mel.recompile_material(m)
eal.save_loaded_asset(m, False)

# 색은 아트 방향 「따뜻한 밝은 곳 · 푸른 그림자」 — 흙은 붉은 갈색, 이끼는 노란 초록, 재는 푸른 회색
DECALS = {
    "MI_GrimEnv_GroundDirt":   {"ColorDark": (0.055, 0.037, 0.024), "ColorLight": (0.16, 0.11, 0.07), "Amount": 1.15, "GrainTiling": 7.0},
    "MI_GrimEnv_GroundPath":   {"ColorDark": (0.09, 0.07, 0.045), "ColorLight": (0.24, 0.19, 0.13), "Amount": 0.95, "GrainTiling": 9.0},
    "MI_GrimEnv_GroundGravel": {"ColorDark": (0.07, 0.065, 0.06), "ColorLight": (0.33, 0.31, 0.28), "Amount": 1.1, "GrainTiling": 16.0, "GrainGloss": 0.3},
    "MI_GrimEnv_GroundMoss":   {"ColorDark": (0.035, 0.06, 0.015), "ColorLight": (0.12, 0.19, 0.04), "Amount": 0.9, "GrainTiling": 5.0},
    "MI_GrimEnv_GroundAsh":    {"ColorDark": (0.02, 0.02, 0.022), "ColorLight": (0.13, 0.13, 0.14), "Amount": 1.2, "GrainTiling": 8.0},
    # 17d: 들판을 가로지르는 흔적 길 — 들판 풀이 데칼을 받으므로(메인 12-11, 밟힌 풀 · 마법 자국) 풀잎에 찍혀도 읽히는 마른 풀빛 · 옅게
    "MI_GrimEnv_GroundTrail":  {"ColorDark": (0.11, 0.10, 0.045), "ColorLight": (0.30, 0.27, 0.13), "Amount": 0.55, "GrainTiling": 9.0},
}
CHANNELS = {"A": (1, 0, 0), "B": (0, 1, 0), "C": (0, 0, 1)}      # 모양 셋 — 같은 종류가 나란히 놓여도 같은 꼴이 되풀이되지 않게
for base, values in DECALS.items():
    for suffix, ch in CHANNELS.items():
        name = f"{base}_{suffix}"
        p = f"{MAT_DIR}/{name}"
        mi = eal.load_asset(p) if eal.does_asset_exist(p) else tools.create_asset(name, MAT_DIR, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
        mel.set_material_instance_parent(mi, m)
        for k, v in list(values.items()) + [("ChannelMask", ch)]:
            if isinstance(v, tuple):
                mel.set_material_instance_vector_parameter_value(mi, k, unreal.LinearColor(v[0], v[1], v[2], 1.0))
            else:
                mel.set_material_instance_scalar_parameter_value(mi, k, float(v))
        eal.save_loaded_asset(mi, False)
log(f"땅 패치 데칼 재질 + {len(DECALS)} × {len(CHANNELS)}")

# ───── 2. 굴 둔덕 ─────
soil = unreal.load_asset(f"{MAT_DIR}/MI_GrimEnv_SoilDark")
hole = unreal.load_asset(f"{MAT_DIR}/MI_GrimEnv_HoleDark")
if soil is None or hole is None:
    raise RuntimeError("MI_GrimEnv_SoilDark · HoleDark 가 없다 — tower_poi_place.py 를 한 번 돌린 맵이어야 한다")
for name in ("SM_BurrowMound_A", "SM_BurrowMound_B"):
    task = unreal.AssetImportTask()
    task.set_editor_property("filename", os.path.join(ROOT, "art", "env", "burrow-mound", name + ".glb"))
    task.set_editor_property("destination_path", BURROW_DIR)
    task.set_editor_property("destination_name", name)
    task.set_editor_property("automated", True)
    task.set_editor_property("replace_existing", True)
    task.set_editor_property("save", True)
    tools.import_asset_tasks([task])
    imported = [unreal.load_asset(p) for p in task.get_editor_property("imported_object_paths")]
    meshes = [a for a in imported if isinstance(a, unreal.StaticMesh)]
    if not meshes:
        raise RuntimeError(f"{name}: 정적 메시가 안 나왔다 {[str(p) for p in task.get_editor_property('imported_object_paths')]}")
    mesh = meshes[0]
    # 칸 이름(Soil · Hole)으로 우리 재질 — Interchange 가 만든 재질 · 텍스처는 지운다
    mats = mesh.get_editor_property("static_materials")
    for i, sm in enumerate(mats):
        slot = str(sm.get_editor_property("material_slot_name"))
        sm.set_editor_property("material_interface", hole if "Hole" in slot else soil)
        mats[i] = sm
    mesh.set_editor_property("static_materials", mats)
    nanite = mesh.get_editor_property("nanite_settings")
    nanite.set_editor_property("enabled", True)
    mesh.set_editor_property("nanite_settings", nanite)
    body = mesh.get_editor_property("body_setup")
    if body:
        body.set_editor_property("collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)   # 굴 입 · 둔덕 겉 그대로 밟힌다
    eal.save_loaded_asset(mesh, False)
    for p in task.get_editor_property("imported_object_paths"):
        a = unreal.load_asset(p)
        if a and not isinstance(a, unreal.StaticMesh):
            eal.delete_asset(str(p).split(".")[0])
    box = mesh.get_bounding_box()
    size = box.max - box.min
    log(f"{mesh.get_path_name()} 크기 {size.x:.0f}×{size.y:.0f}×{size.z:.0f} cm, 칸 {[str(s.get_editor_property('material_slot_name')) for s in mats]}")

# ───── 2b. 길손의 돌무더기 SM_TravelerCairn(12-12 다시 다듬기 — art/tools/blender_traveler_cairn.py 의 GLB) ─────
# 칸 이름 = 탑 키트 슬롯(Stone · StoneDark → 돌무더기 몫 MI 둘, Wood → MI_GrimEnv_Wood, Banner → 붉은 깃발 MI_GrimEnv_BannerRed — tower_poi_place.py 가 만든 것, 없으면 MI_GrimEnv_Banner)
# 정점 색 R(돌마다 밝기) · G(돌 안 높이 — 이끼 · 때)는 마스터 재질이 쓴다. 나나이트, 복잡 충돌(돌무더기에 올라설 수 있고 깃대 · 천도 막힘)
CAIRN_DIR = "/Game/Grimoire/Environment/Cairn"
# 돌 칸은 돌무더기 몫 MI 둘(탑 돌 MI 의 자식 — 색 · 이끼만): 탑 양피지 돌(Tint 0.9)을 그대로 쓰니 저녁 해에 돌무더기가 하얗게 떠 보였다(12-12 1단계)
#   → 둘레 들 바위 · 모닥불 돌 고리 쪽으로 낮춘 따뜻한 회색 · 위 면 이끼를 늘림
def cairn_mi(name, parent, tint, moss):
    path = f"{MAT_DIR}/{name}"
    mi = eal.load_asset(path) if eal.does_asset_exist(path) else tools.create_asset(name, MAT_DIR, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    mel.set_material_instance_parent(mi, unreal.load_asset(f"{MAT_DIR}/{parent}"))
    mel.set_material_instance_vector_parameter_value(mi, "Tint", unreal.LinearColor(tint[0], tint[1], tint[2], 1.0))
    mel.set_material_instance_scalar_parameter_value(mi, "MossAmount", moss)
    mel.update_material_instance(mi)
    eal.save_loaded_asset(mi, False)
    return mi


cairn_mis = {"Stone": cairn_mi("MI_GrimEnv_CairnStoneLight", "MI_GrimEnv_Stone", (0.58, 0.53, 0.45), 1.0),
             "StoneDark": cairn_mi("MI_GrimEnv_CairnStone", "MI_GrimEnv_StoneDark", (0.43, 0.41, 0.37), 1.0),
             "Wood": unreal.load_asset(f"{MAT_DIR}/MI_GrimEnv_Wood")}
cairn_mis["Banner"] = unreal.load_asset(f"{MAT_DIR}/MI_GrimEnv_BannerRed") or unreal.load_asset(f"{MAT_DIR}/MI_GrimEnv_Banner")
if any(v is None for v in cairn_mis.values()):
    raise RuntimeError(f"돌무더기 재질 없음 {[k for k, v in cairn_mis.items() if v is None]}")
task = unreal.AssetImportTask()
task.set_editor_property("filename", os.path.join(ROOT, "art", "env", "traveler-cairn", "SM_TravelerCairn.glb"))
task.set_editor_property("destination_path", CAIRN_DIR)
task.set_editor_property("destination_name", "SM_TravelerCairn")
task.set_editor_property("automated", True)
task.set_editor_property("replace_existing", True)
task.set_editor_property("save", True)
tools.import_asset_tasks([task])
imported = [unreal.load_asset(p) for p in task.get_editor_property("imported_object_paths")]
meshes = [a for a in imported if isinstance(a, unreal.StaticMesh)]
if not meshes:
    raise RuntimeError(f"SM_TravelerCairn: 정적 메시가 안 나왔다 {[str(p) for p in task.get_editor_property('imported_object_paths')]}")
mesh = meshes[0]
mats = mesh.get_editor_property("static_materials")
for i, sm in enumerate(mats):
    slot = str(sm.get_editor_property("material_slot_name")).split(".")[0]
    if slot not in cairn_mis:
        raise RuntimeError(f"SM_TravelerCairn: 모르는 칸 {slot}")
    sm.set_editor_property("material_interface", cairn_mis[slot])
    mats[i] = sm
mesh.set_editor_property("static_materials", mats)
nanite = mesh.get_editor_property("nanite_settings")
nanite.set_editor_property("enabled", True)
mesh.set_editor_property("nanite_settings", nanite)
body = mesh.get_editor_property("body_setup")
if body:
    body.set_editor_property("collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
eal.save_loaded_asset(mesh, False)
for p in task.get_editor_property("imported_object_paths"):
    a = unreal.load_asset(p)
    if a and not isinstance(a, unreal.StaticMesh):
        eal.delete_asset(str(p).split(".")[0])
box = mesh.get_bounding_box()
size = box.max - box.min
log(f"{mesh.get_path_name()} 크기 {size.x:.0f}×{size.y:.0f}×{size.z:.0f} cm, 칸 {[str(s.get_editor_property('material_slot_name')) for s in mats]}")

# ───── 3. 폴리지 타입(이 스크립트 몫) ─────
# (이름, 메시, 끝 컬 m, 막음, 그림자, 재질 덮기) — 컬은 docs/dev/level-design.md「성능」규칙(풀 45 · 꽃 65 · 덤불 120 · 작은 돌 120 · 바위 200 · 나무 300 m)
SHF = "/Game/StyleHex_Studio/Free_Packs/FREE_Stylized_Grass_Flowers_Foliage/Meshes"
SHR = "/Game/StyleHex_Studio/Free_Packs/FREE_Stylized_Rocks_and_Stones/Meshes"
SHT = "/Game/StyleHex_Studio/Free_Packs/FREE_Stylized_Forest_Sample/Meshes"
TREES = "/Game/Grimoire/Environment/Trees"
K2 = "/Game/Grimoire/Environment/Tower2/{0}/StaticMeshes/{0}"
FT = {
    "Grass1": (f"{SHF}/SM_Fol_Grass_Clump_1", 45, False, False, None),
    "Grass2": (f"{SHF}/SM_Fol_Grass_Clump_2", 45, False, False, None),
    "Grass3": (f"{SHF}/SM_Fol_Grass_Clump_3", 45, False, False, None),
    "Flower1": (f"{SHF}/SM_Fol_Flower_Clump_1", 65, False, False, None),
    "Flower3": (f"{SHF}/SM_Fol_Flower_Clump_3", 65, False, False, None),
    "Flower4": (f"{SHF}/SM_Fol_Flower_Clump_4", 65, False, False, None),
    "Bush2": (f"{SHF}/SM_Fol_Bush_2", 120, False, False, None),
    "Bush3": (f"{SHF}/SM_Fol_Bush_3", 120, False, False, None),
    "Fern": (f"{SHF}/SM_Fol_Plant_19", 90, False, False, None),
    "DryTuft": (K2.format("SM_Tut_DryTuft"), 60, False, False, None),
    "Pebble1": (f"{SHR}/SM_Stone_Pebble_1", 60, False, False, None),
    "Pebble2": (f"{SHR}/SM_Stone_Pebble_2", 60, False, False, None),
    "StoneS1": (f"{SHR}/SM_Stone_Small_1", 120, True, False, None),
    "StoneS3": (f"{SHR}/SM_Stone_Small_3", 120, True, False, None),
    "StoneS5": (f"{SHR}/SM_Stone_Small_5", 120, True, False, None),
    "Slab": (f"{SHR}/SM_Stone_Small_2", 120, False, False, None),          # 납작하게 눌러 디딤돌 · 판석
    "Scatter": (f"{SHR}/SM_Stone_ScatterPile_1", 120, False, False, None),
    "RockL": (f"{SHR}/SM_Stone_Large_1", 200, True, True, None),
    "RockC1": (f"{SHR}/SM_Stone_Cluster_1", 200, True, True, None),
    "RockC2": (f"{SHR}/SM_Stone_Cluster_2", 200, True, True, None),
    "Boulder": (f"{SHT}/Stones/SM_Stone_Boulder_1", 200, True, True, None),
    "Moss": (K2.format("SM_Tower2_MossPatch"), 60, False, False, None),
    "Litter": (K2.format("SM_Tower2_LeafLitter"), 60, False, False, None),
    "Ley": (K2.format("SM_Tower2_LeyStone"), 150, True, True, None),
    "FloatRune": (K2.format("SM_Tower2_FloatRune"), 200, False, True, None),
    "Trunk": ("/Game/BlackCherryBrokenTrunks01/2_Low/Static_Meshes/SM_BlackCherryBrokenTrunk01_LOW", 200, True, True, None),
    "OakMid": (f"{TREES}/SM_GrimOak_Mid1", 300, True, True, None),
    "OakSmall": (f"{TREES}/SM_GrimOak_Small1", 300, True, True, None),
    "OakBush": (f"{TREES}/SM_GrimOak_Bush1", 120, False, True, None),
}
made = 0
for name, (mesh_path, cull_m, block, shadow, mat) in FT.items():
    mesh = unreal.load_asset(mesh_path)
    if mesh is None:
        # 나무는 폴더 아래 한 단 더(…/SM_GrimOak_Mid1/StaticMeshes/…)일 수 있다
        alt = f"{mesh_path}/StaticMeshes/{mesh_path.rsplit('/', 1)[1]}"
        mesh = unreal.load_asset(alt)
    if mesh is None:
        log(f"경고: 메시 없음 {name} {mesh_path} — 건너뜀")
        continue
    ft_path = f"{FOL_DIR}/FT_TowerPoi_{name}"
    ft = lib.create_foliage_type_asset(ft_path, mesh, unreal.load_asset(mat) if mat else None, int(cull_m * 70), int(cull_m * 100), block, shadow)
    if ft is None:
        log(f"경고: 폴리지 타입 못 만듦 {name}")
        continue
    ft.set_editor_property("mesh", mesh)          # 이미 있던 타입도 같은 값으로(함수는 처음 만들 때만 넣는다)
    ci = unreal.Int32Interval()
    ci.set_editor_property("min", int(cull_m * 70))
    ci.set_editor_property("max", int(cull_m * 100))
    ft.set_editor_property("cull_distance", ci)
    ft.set_editor_property("cast_shadow", shadow)
    ft.set_editor_property("receives_decals", False)   # 17d(기본값도 끔 — 못 박기): 이 갈래 꽃 · 덤불 · 고사리 · 돌에 땅 패치 흙빛이 묻지 않게(들판 풀 GT_Dress_Meadow 는 받는다 — 밟힌 풀 · 마법 자국, 메인 12-11)
    eal.save_loaded_asset(ft, False)
    made += 1
# 재질을 덮어 쓴 타입은 통째로 복사(외딴 꽃나무 분홍 — 들판의 노랑 · 흰 꽃 속에서 약초 밭 표지, 마나꽃 — 빛가루)
for name, src in {"Blossom": "/Game/Grimoire/Dressing/Foliage/FT_Meadow_BlossomPink", "Mana": "/Game/Grimoire/Environment/Tower2/Foliage/FT_TowerSurround_Mana"}.items():
    dst = f"{FOL_DIR}/FT_TowerPoi_{name}"
    if not eal.does_asset_exist(dst):
        if eal.duplicate_asset(src, dst) is None:
            log(f"경고: 복사 못 함 {src}")
            continue
    ft = unreal.load_asset(dst)
    if ft:
        ft.set_editor_property("receives_decals", False)
        eal.save_loaded_asset(ft, False)
    made += 1
log(f"폴리지 타입 {made}/{len(FT) + 2}")

# ───── 17d: 꺼진 화로의 가는 연기(큰길에서 돌담 너머로 보이는 자연 단서 — 메인 12-11) ─────
# 입자 = 초당 2.0 × 수명 12~15 s ≈ 27(환경 이펙트 곳당 30 아래). 솜 송이 재질(M_Meadow_Puff — 빛 안 받는 반투명)을 회색 · 옅게.
# 17e: 17d 는 끌림 0.35 가 오름 속도를 40 cm/s 로 묶어 기둥이 3 m 에 그쳐 큰길(그림 10)에서 나무 갓에 가렸다 →
#      끌림 0.1 · 위로 12 cm/s² · 첫 속도 70~95 → 끝 속도 120 cm/s, 14 s 동안 약 14 m 오르며 퍼진다(나무 갓 위로). 가까이(그림 11)는 옅게 시작
# 큰길(제단에서 56 m)에서 보여야 해서 환경 이펙트 거리 컬 60 m(EFT_Grim_Ambient) 대신 그 사본 EFT_Grim_AmbientFar(150 m · 시스템 4)
import sys
sys.path.insert(0, os.path.join(ROOT, "Scripts", "MagicFX"))
import fx_niagara_builder as fx  # noqa: E402
FX_DIR = "/Game/Grimoire/LevelDesign/TowerPoi/FX"
EFT_SRC = "/Game/Grimoire/Environment/FX/EFT_Grim_Ambient"
EFT_FAR = "/Game/Grimoire/Environment/FX/EFT_Grim_AmbientFar"
if not eal.does_asset_exist(EFT_FAR):
    eal.duplicate_asset(EFT_SRC, EFT_FAR)
eft = unreal.load_asset(EFT_FAR)
if eft:
    arr = eft.get_editor_property("system_scalability_settings")
    settings = list(arr.get_editor_property("settings"))
    for st in settings:
        st.set_editor_property("max_distance", 15000.0)
        st.set_editor_property("max_instances", 8)
        st.set_editor_property("max_system_instances", 4)
    arr.set_editor_property("settings", settings)
    eft.set_editor_property("system_scalability_settings", arr)
    eal.save_loaded_asset(eft, False)
puff = unreal.load_asset("/Game/Grimoire/Dressing/Materials/M_Meadow_Puff")
fade = "saturate(min(Particles.NormalizedAge * 6.0, (1.0 - Particles.NormalizedAge) * 1.6))"
smoke = [{
    "template": "Fountain", "name": "Smoke", "loop": "infinite", "rate": 2.0, "lifetime": (12.0, 15.0),
    "size": (60.0, 90.0), "speed": (70.0, 95.0), "cone": 6.0, "axis": (0.18, 0.06, 1), "radius": 15.0, "gravity": 12.0, "drag": 0.1,
    "color": (0.84, 0.83, 0.81, 0.42), "alpha": fade, "grow": "1.0 + Particles.NormalizedAge * 5.0",
    "material": puff.get_path_name() if puff else "", "rotation": True, "spin": 10.0, "local": False,
}]
if puff is None:
    log("경고: M_Meadow_Puff 없음 — 화로 연기 건너뜀")
else:
    fx.build_system(FX_DIR, "NS_TowerPoi_BrazierSmoke", smoke)
    ns = unreal.load_asset(f"{FX_DIR}/NS_TowerPoi_BrazierSmoke")
    if ns and eft:
        ns.set_editor_property("effect_type", eft)
        eal.save_loaded_asset(ns, False)
    log(f"화로 연기: {'있음' if ns else '못 만듦'} · 효과 종류 {'EFT_Grim_AmbientFar' if eft else '없음'}")
    for line in fx.LOG:
        if "!!" in line:
            log("FX " + line)

# ───── 공용인지 확인: 이 묶음이 만든 재질 넷을 누가 쓰나(메인 12-11 질문) ─────
reg = unreal.AssetRegistryHelpers.get_asset_registry()
opts = unreal.AssetRegistryDependencyOptions()
for pkg in ("/Game/Grimoire/Dressing/Materials/MI_Grim_FlowerViolet", "/Game/Grimoire/Environment/Materials/MI_GrimEnv_BannerRed",
            "/Game/Grimoire/Environment/Materials/MI_GrimEnv_HoleDark", "/Game/Grimoire/Environment/Materials/MI_GrimEnv_SoilDark"):
    refs = reg.get_referencers(pkg, opts) or []
    log(f"참조 {pkg.rsplit('/', 1)[1]}: {len(refs)} — " + ", ".join(sorted(str(r) for r in refs))[:900])
unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
log("끝")
