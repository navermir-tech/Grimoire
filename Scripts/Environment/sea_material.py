# 바다 재질(아트 톤 2차 4단계, 2026-12-01 — docs/art/art-tone-pass2.md 「4. 바다」): 해수면 평면 Water_Sea 의 회색 면을 바꾼다.
#   UnrealEditor-Cmd.exe Grimoire.uproject -run=pythonscript -script="<경로>\Scripts\Environment\sea_material.py" -unattended -nop4 -nosplash -nullrhi
#   GRIM_SEA_REVERT=1 이면 예전 재질(M_Terrain_Water)로 돌린다.
#
# 왜 회색이었나: 바다는 엔진 평면 하나(약 8 × 6 km)에 개울용 재질을 입혔다 — UV 0~1 을 몇 km 로 늘려 물결 결이 사라졌다.
# 무엇으로: Water Materials 팩(CC BY 4.0, docs/art/credits.md)의 M_Ocean — 월드 좌표 물결 노멀(가까이 · 멀리 두 배율), 깊이로 색 · 불투명도,
# 해안 물거품(깊이 차), 바다 거품. 회화풍 팔레트(얕은 곳 청록 → 깊은 곳 남청)만 인스턴스로 바꾼다. 평면은 꼭짓점이 넷뿐이라 물결 변위(WPO)는 없다.
import os

import unreal

eal = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary
asset_tools = unreal.AssetToolsHelpers.get_asset_tools()
PACK_OCEAN = "/Game/WaterMaterials/Materials/M_Ocean"
MI_DIR = "/Game/Grimoire/Environment/Sea"
OCEAN_NAME = "M_Grim_Ocean"          # 팩 M_Ocean 의 복사본 + 거리 · 해 높이 줄임(아래 make_ocean)
PARENT = f"{MI_DIR}/{OCEAN_NAME}"
MI_NAME = "MI_Grim_Sea"
OLD = "/Game/Grimoire/Terrain/M_Terrain_Water"
REVERT = os.environ.get("GRIM_SEA_REVERT") == "1"
COLORS = {
    "Colour": (0.075, 0.34, 0.41),          # 얕은 곳 — 콘셉트 곶 아래 청록(0.07 · 0.34 · 0.42 는 남국 바다처럼 떴고, 0.045 · 0.22 · 0.3 은 물결이 안 보이는 회청색)
    "ColourDeep": (0.015, 0.07, 0.16),     # 깊은 곳 — 남청
    "ColourVariation": (0.05, 0.16, 0.2),
}
SCALARS = {
    "Emissive": 0.8,              # 팩 기본 2 는 밤에 바다가 떠 보인다
    "EdgeFoam_Emissive": 0.25,    # 거품은 빛을 안 받는 발광이라 노을 역광에서 흰 줄로 떴다(팩 1.5 → 0.9 → 0.25)
    "SeaFoam_Emissive": 0.08,
    "Opacity": 0.75,
    "CubeMap_Intensity": float(os.environ.get("GRIM_SEA_CUBE", "0.0")),   # 노을 역광: 큐브맵 하늘 반사가 비스듬히 늘어나 흰 줄(팩 0.1 → 0.06 → 0)
    "NearNormal_Flatten": float(os.environ.get("GRIM_SEA_NEARFLAT", "0.5")),    # 0.65 는 낮 얕은 바다가 우윳빛
    # 수평선 흰 줄무늬(메인 지적): 비스듬히 본 가짜 반짝임 텍스처가 길게 늘어졌다 — 끄고(팩 0.5), 먼 노멀을 더 평평하게(팩 0.5) 해 먼 물결 밉 떨림을 줄인다
    "FakeSpec_Intensity": float(os.environ.get("GRIM_SEA_FAKESPEC", "0.0")),
    "FarNormal_Flatten": float(os.environ.get("GRIM_SEA_FARFLAT", "0.5")),       # 0.85 는 먼 바다에 어두운 얼룩
    # 해안 쪽 흰 줄: 팩의 밀려오는 물결 거품(Intensity1~3 = 6 · 1 · 0.5)이 완만한 바다 바닥에서 몇십 m 로 늘어났다
    "Intensity1": float(os.environ.get("GRIM_SEA_WAVE1", "0.4")),   # 노을 역광에서 해안을 따라 흰 줄로 남았다(1.0 → 0.4)
    "Intensity2": 0.2,
    "Intensity3": 0.1,
    "OceanShore_Intensity": 0.15,
    # 우리 복사본에서 더한 것(make_ocean) — 노을 역광 해안 흰 줄 · 수평선 띠 마무리
    "FarFadeStart": 15000.0,      # 이 거리(cm)부터 먼 바다 거품 발광 · 물결 노멀을 줄인다
    "FarFadeWidth": 40000.0,
    "FarEmissive": 0.15,          # 먼 바다 거품 발광 배율
    "FarNormalFade": 0.6,         # 먼 바다 물결 노멀 → 평평 섞임
    "LowSunFoam": 0.03,           # 해빛이 없을 때(밤) 거품 발광 배율(빛을 안 받는 발광이라 노을 · 밤에 흰 줄로 떴다 — 0.15 는 밤 노출 끌어올림에 줄이 보였다)
    "SunFoamFullLux": float(os.environ.get("GRIM_SEA_SUNLUX", "6.0")),       # 닿는 해빛 밝기(휘도, 해 빛 세기 10 기준)가 이만큼이면 발광 그대로 — 낮을수록 LowSunFoam 쪽
}


def log(msg):
    unreal.log(f"sea_material: {msg}")


def _node(m, cls, x, y):
    return mel.create_material_expression(m, cls, x, y)


def _param(m, name, default, x, y):
    n = _node(m, unreal.MaterialExpressionScalarParameter, x, y)
    n.set_editor_property("parameter_name", name)
    n.set_editor_property("default_value", SCALARS.get(name, default))
    n.set_editor_property("group", "Grim")
    return n


def _op(m, cls, a, b, x, y, a_pin="", b_pin=""):
    n = _node(m, cls, x, y)
    mel.connect_material_expressions(a, a_pin, n, "A")
    mel.connect_material_expressions(b, b_pin, n, "B")
    return n


def make_ocean():
    """팩 M_Ocean 을 우리 폴더로 복사하고 출력 핀 앞에 줄임을 끼운다(팩 그래프 속은 건드리지 않는다 — 매번 새로 복사).
    - 발광(거품: 밀려오는 물결 · 해안 · 바다 거품) × 해빛 배율 × 먼 거리 배율. 발광은 빛을 안 받아 노을 역광 · 밤에 흰 줄로 떴다.
    - 노멀: 먼 거리에서 평평 쪽으로 — 먼 물결 밉 떨림이 수평선에 띠를 만들었다.
    거리 = 화면 깊이(PixelDepth), 해빛 = 하늘 대기 해빛 밝기(SkyAtmosphereLightIlluminance — 밤 0)."""
    path = f"{MI_DIR}/{OCEAN_NAME}"
    if eal.does_asset_exist(path):
        eal.delete_asset(path)
    m = asset_tools.duplicate_asset(OCEAN_NAME, MI_DIR, eal.load_asset(PACK_OCEAN))
    if os.environ.get("GRIM_SEA_PURECOPY") == "1":                 # 시험: 고치지 않은 복사본
        eal.save_loaded_asset(m, False)
        log(f"{path}: 그대로 복사(시험)")
        return m
    emis = mel.get_material_property_input_node(m, unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    normal = mel.get_material_property_input_node(m, unreal.MaterialProperty.MP_NORMAL)
    x, y = 600, -600
    # 먼 거리 섞임 0~1
    depth = _node(m, unreal.MaterialExpressionPixelDepth, x, y)
    far = _op(m, unreal.MaterialExpressionSubtract, depth, _param(m, "FarFadeStart", 15000.0, x, y + 80), x + 200, y)
    far = _op(m, unreal.MaterialExpressionDivide, far, _param(m, "FarFadeWidth", 40000.0, x + 200, y + 80), x + 400, y)
    fade = _node(m, unreal.MaterialExpressionSaturate, x + 600, y)
    mel.connect_material_expressions(far, "", fade, "")
    # 해빛 0~1: 그 자리에 닿는 해빛 밝기(SkyAtmosphereLightIlluminance — 대기 투과 포함). 밤에는 해 빛을 숨기므로(GrimSkyController — SetVisibility)
    # 0 이 되고 노을에는 저절로 줄어든다. 첫 판은 해 방향(SkyAtmosphereLightDirection) z 였는데, 해를 숨긴 밤에는 기본 방향이 나와
    # 발광이 그대로였다(밤 해안 흰 줄 — 불투명도 · 노멀 시험이 다 헛짚었다)
    illum = _node(m, unreal.MaterialExpressionSkyAtmosphereLightIlluminance, x, y + 250)
    lumw = _node(m, unreal.MaterialExpressionConstant3Vector, x, y + 330)
    lumw.set_editor_property("constant", unreal.LinearColor(0.3, 0.59, 0.11, 0))
    lum = _op(m, unreal.MaterialExpressionDotProduct, illum, lumw, x + 200, y + 250)
    up = _op(m, unreal.MaterialExpressionDivide, lum, _param(m, "SunFoamFullLux", 6.0, x + 200, y + 330), x + 400, y + 250)
    up_s = _node(m, unreal.MaterialExpressionSaturate, x + 600, y + 250)
    mel.connect_material_expressions(up, "", up_s, "")
    one = _node(m, unreal.MaterialExpressionConstant, x + 600, y + 400)
    one.set_editor_property("r", 1.0)
    sun_k = _node(m, unreal.MaterialExpressionLinearInterpolate, x + 800, y + 250)
    mel.connect_material_expressions(_param(m, "LowSunFoam", 0.15, x + 600, y + 330), "", sun_k, "A")
    mel.connect_material_expressions(one, "", sun_k, "B")
    mel.connect_material_expressions(up_s, "", sun_k, "Alpha")
    far_k = _node(m, unreal.MaterialExpressionLinearInterpolate, x + 800, y)
    mel.connect_material_expressions(one, "", far_k, "A")
    mel.connect_material_expressions(_param(m, "FarEmissive", 0.15, x + 600, y + 80), "", far_k, "B")
    mel.connect_material_expressions(fade, "", far_k, "Alpha")
    k = _op(m, unreal.MaterialExpressionMultiply, sun_k, far_k, x + 1000, y + 100)
    # 밝은 몫(양수 — 거품 빛)에만 배율. 팩 발광에는 깊은 물을 어둡게 하는 음수 몫도 있어 통째로 곱하면 낮 바다가 옅어졌다
    # (2026-12-01 — 그대로 복사본 · 팩 부모는 낮 색이 같고 배율을 건 복사본만 옅었다)
    zero = _node(m, unreal.MaterialExpressionConstant, x + 1000, y + 200)
    zero.set_editor_property("r", 0.0)
    pos = _op(m, unreal.MaterialExpressionMax, emis, zero, x + 1100, y + 150)
    neg = _op(m, unreal.MaterialExpressionMin, emis, zero, x + 1100, y + 220)
    emis_out = _op(m, unreal.MaterialExpressionAdd, _op(m, unreal.MaterialExpressionMultiply, pos, k, x + 1200, y + 100), neg, x + 1300, y + 150)
    mel.connect_material_property(emis_out, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    # (불투명도 거품 몫에 같은 배율을 걸어 본 시험은 밤 줄을 못 지우고 낮 얕은 바다가 우윳빛 — 되돌렸다, 2026-12-01)
    # 먼 노멀 평평
    flat = _node(m, unreal.MaterialExpressionConstant3Vector, x + 800, y + 550)
    flat.set_editor_property("constant", unreal.LinearColor(0, 0, 1, 0))
    n_far = _op(m, unreal.MaterialExpressionMultiply, fade, _param(m, "FarNormalFade", 0.6, x + 800, y + 650), x + 1000, y + 600)
    n_alpha = n_far          # (해가 낮을 때 노멀을 평평하게 한 시험은 밤 줄을 못 지우고 낮 · 노을 얕은 바다가 우윳빛 — 되돌렸다)
    n_out = _node(m, unreal.MaterialExpressionLinearInterpolate, x + 1200, y + 550)
    mel.connect_material_expressions(normal, "", n_out, "A")
    mel.connect_material_expressions(flat, "", n_out, "B")
    mel.connect_material_expressions(n_alpha, "", n_out, "Alpha")
    mel.connect_material_property(n_out, "", unreal.MaterialProperty.MP_NORMAL)
    mel.recompile_material(m)
    eal.save_loaded_asset(m, False)
    log(f"{path}: 팩 복사 + 거품 발광 × 해 높이 × 먼 거리, 먼 노멀 평평")
    return m


def make_mi():
    path = f"{MI_DIR}/{MI_NAME}"
    mi = eal.load_asset(path) if eal.does_asset_exist(path) else asset_tools.create_asset(MI_NAME, MI_DIR, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    parent = eal.load_asset(PACK_OCEAN) if os.environ.get("GRIM_SEA_PACKPARENT") == "1" else make_ocean()   # 시험: 팩 재질을 바로 부모로(우리 복사본과 견주기)
    if parent is None:
        raise RuntimeError(f"부모 재질 없음 {PACK_OCEAN} — 워크트리면 Content/WaterMaterials 를 메인 체크아웃에서 복사(docs/dev/market-assets.md)")
    mel.set_material_instance_parent(mi, parent)
    mel.clear_all_material_instance_parameters(mi)
    for k, (r, g, b) in COLORS.items():
        mel.set_material_instance_vector_parameter_value(mi, k, unreal.LinearColor(r, g, b, 1.0))
    for k, v in SCALARS.items():
        mel.set_material_instance_scalar_parameter_value(mi, k, v)
    mel.update_material_instance(mi)
    eal.save_loaded_asset(mi, False)
    reg = unreal.AssetRegistryHelpers.get_asset_registry()
    opts = unreal.AssetRegistryDependencyOptions(True, True, True, True, True)
    seen, todo = set(), [PACK_OCEAN]
    while todo:                                          # 커밋할 팩 파일 목록(git add -f)
        p = todo.pop()
        if p in seen or not p.startswith("/Game/WaterMaterials"):
            continue
        seen.add(p)
        todo += [str(d) for d in (reg.get_dependencies(p, opts) or [])]
    log("팩 의존: " + " ".join(sorted(seen)))
    return mi


def import_grid():
    """격자 평면(art/env/sea/SM_Grim_SeaGrid.glb — 1 × 1 m, 128 × 128 칸). 팩 바다 재질은 반투명이라 꼭짓점마다 빛 · 안개를 셈한다 —
    엔진 평면(꼭짓점 넷)에서는 바다 전체가 먼 안개 색이 됐다(2026-12-01 첫 시험)"""
    src = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "art", "env", "sea", "SM_Grim_SeaGrid.glb")
    task = unreal.AssetImportTask()
    task.set_editor_property("filename", os.path.abspath(src))
    task.set_editor_property("destination_path", MI_DIR)
    task.set_editor_property("destination_name", "SM_Grim_SeaGrid")
    task.set_editor_property("automated", True)
    task.set_editor_property("replace_existing", True)
    task.set_editor_property("save", False)
    asset_tools.import_asset_tasks([task])
    paths = list(task.get_editor_property("imported_object_paths"))
    mesh = next((unreal.load_asset(p) for p in paths if isinstance(unreal.load_asset(p), unreal.StaticMesh)), None)
    for p in paths:
        a = unreal.load_asset(p)
        if isinstance(a, (unreal.MaterialInterface, unreal.Texture)):
            eal.delete_asset(p.split(".")[0])
    nanite = mesh.get_editor_property("nanite_settings")
    nanite.set_editor_property("enabled", False)
    mesh.set_editor_property("nanite_settings", nanite)
    unreal.EditorStaticMeshLibrary.remove_collisions(mesh)
    eal.save_loaded_asset(mesh, False)
    box = mesh.get_bounding_box()
    log(f"격자: {box.max.x - box.min.x:.0f} × {box.max.y - box.min.y:.0f} × {box.max.z - box.min.z:.0f} cm")
    return mesh


unreal.EditorLoadingAndSavingUtils.load_map("/Game/Grimoire/Maps/L_OpenBeta")
sea = next(a for a in unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors() if a.get_actor_label() == "Water_Sea")
comp = sea.get_component_by_class(unreal.StaticMeshComponent)
mat = eal.load_asset(OLD) if REVERT else make_mi()
sea.modify()
comp.modify()
comp.set_static_mesh(unreal.load_asset("/Engine/BasicShapes/Plane") if REVERT else import_grid())
comp.set_material(0, mat)
if not unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True):
    raise RuntimeError("저장 실패")
log(f"Water_Sea ← {mat.get_path_name()}")
