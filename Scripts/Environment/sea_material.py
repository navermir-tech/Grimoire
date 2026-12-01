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
PARENT = "/Game/WaterMaterials/Materials/M_Ocean"
MI_DIR = "/Game/Grimoire/Environment/Sea"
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
}


def log(msg):
    unreal.log(f"sea_material: {msg}")


def make_mi():
    path = f"{MI_DIR}/{MI_NAME}"
    mi = eal.load_asset(path) if eal.does_asset_exist(path) else asset_tools.create_asset(MI_NAME, MI_DIR, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    parent = eal.load_asset(PARENT)
    if parent is None:
        raise RuntimeError(f"부모 재질 없음 {PARENT} — 워크트리면 Content/WaterMaterials 를 메인 체크아웃에서 복사(docs/dev/market-assets.md)")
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
    seen, todo = set(), [PARENT]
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
