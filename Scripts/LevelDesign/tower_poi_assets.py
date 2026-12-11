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
    eal.save_loaded_asset(ft, False)
    made += 1
# 재질을 덮어 쓴 타입은 통째로 복사(외딴 꽃나무 분홍 — 들판의 노랑 · 흰 꽃 속에서 약초 밭 표지, 마나꽃 — 빛가루)
for name, src in {"Blossom": "/Game/Grimoire/Dressing/Foliage/FT_Meadow_BlossomPink", "Mana": "/Game/Grimoire/Environment/Tower2/Foliage/FT_TowerSurround_Mana"}.items():
    dst = f"{FOL_DIR}/FT_TowerPoi_{name}"
    if not eal.does_asset_exist(dst):
        if eal.duplicate_asset(src, dst) is None:
            log(f"경고: 복사 못 함 {src}")
            continue
    made += 1
log(f"폴리지 타입 {made}/{len(FT) + 2}")
unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
log("끝")
