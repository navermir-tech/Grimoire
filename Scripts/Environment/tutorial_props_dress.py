# 게임 소품 겉모양 덮어쓰기(아트 톤 2차 5단계, 2026-12-01 — docs/art/art-tone-pass2.md 「5」): 맵에 놓인 게임 액터의 기본 도형 메시를
# 맵 인스턴스에서만 아트 메시로 바꾼다(C++ 기본값 · 게임 로직 그대로). 상호작용 · 충돌 · 튜토리얼 판정은 그 컴포넌트에 그대로 남는다.
#   UnrealEditor-Cmd.exe Grimoire.uproject -run=pythonscript -script="<경로>\Scripts\Environment\tutorial_props_dress.py" -unattended -nop4 -nosplash -nullrhi
#   GRIM_PROPS_REVERT=1 이면 기본값(C++)으로 되돌린다. GRIM_PROPS_ONLY=<라벨,라벨> 이면 그 액터만 바꾼다(거점 터 표시도 건너뛴다).
#
# - 마른 풀(AGrimDryGrass — 앞마당 Meadow_DryGrass_* · 화로 터 Poi_Yard_Brazier_DryGrass_*): 몸 → SM_Tut_DryTuft(마른 풀 덤불, 상자 충돌).
#   슬롯 0 은 엔진 기본 재질 — 게임이 짚 색 · 탄 색 · 젖은 색(Color)을 그대로 건다(Q276).
# - 작물 자리(AGrimCropPlot Tut_Crop_*): 몸 → SM_Tut_Planter(나무 틀 화분, 흙 = 슬롯 0 기본 재질 — 젖음 색), 싹 원뿔 → StyleHex 풀.
# - 연금 솥(AGrimCauldron T2_Cauldron): 솥 원기둥 → Megascans 쇠 솥(국물 판 높이 45.5 cm 에 맞춤). 솥 밑 불(AGrimCampfire T2_Cauldron_Fire) → 작은 화로 제단.
# - 앞마당 화로(AGrimCampfire Poi_Yard_Brazier_Brazier): 옛 받침 높이(+0.9 m)에 떠 있던 회색 원판 → 화로 그릇 속 장작(SM_Tower_BrazierLogs — 풀밭 장작 복사본 + 충돌), 불 · 빛도 함께 내려온다.
#   앞을 막던 보이지 않는 상자(TA_Block_Poi_Yard_Brazier)는 그릇 바닥 높이까지만 — 마법이 장작에 닿게.
# - 거점 터 판(StaticMeshActor BaseSite_Slab — 6 × 6 m 연두 판): 게임에서 숨기고 말뚝 · 밧줄 · 깃발 거점 터 표시(SM_Camp_SiteMarker)를 놓는다.
import math
import os

import unreal

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
REVERT = os.environ.get("GRIM_PROPS_REVERT") == "1"
ONLY = {x for x in os.environ.get("GRIM_PROPS_ONLY", "").split(",") if x}
BRAZIER_BED = 58.0          # 화로(SM_Tower_Brazier) 밑동에서 그릇 속 재 바닥까지 cm
KIT = "/Game/Grimoire/Environment/Tower2/{0}/StaticMeshes/{0}"
BASIC_MAT = "/Engine/BasicShapes/BasicShapeMaterial"
SPROUT = "/Game/StyleHex_Studio/Free_Packs/FREE_Stylized_Grass_Flowers_Foliage/Meshes/SM_Fol_Plant_6"
TAG = "TutorialPropsDress"
NOSAVE = os.environ.get("GRIM_DRESS_NOSAVE") == "1"     # 저장 · 에셋 저장 · 파일 지우기 없이 돌려 본다(확인용)


def log(msg):
    unreal.log(f"props_dress: {msg}")


unreal.EditorLoadingAndSavingUtils.load_map("/Game/Grimoire/Maps/L_OpenBeta")
subsys = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
wpbl = unreal.WorldPartitionBlueprintLibrary
d = wpbl.get_actor_descs()
wpbl.load_actors([x.guid for x in (d[1] if isinstance(d, tuple) else d)])
actors = subsys.get_all_level_actors()
reg = unreal.AssetRegistryHelpers.get_asset_registry()


def comp(a, name):
    for c in a.get_components_by_class(unreal.StaticMeshComponent):
        if c.get_name() == name:
            return c
    return None


def cdo_comp(a, name):
    cdo = unreal.get_default_object(a.get_class())
    for c in cdo.get_components_by_class(unreal.StaticMeshComponent):
        if c.get_name() == name:
            return c
    return None


def set_mesh(a, name, mesh, scale, loc_z, slot0_basic=False, extra_mats=None):
    c = comp(a, name)
    if c is None:
        log(f"경고: {a.get_actor_label()} 에 {name} 없음")
        return
    a.modify()
    c.modify()
    if REVERT:
        base = cdo_comp(a, name)
        c.set_static_mesh(base.get_editor_property("static_mesh"))
        c.set_relative_scale3d(base.get_editor_property("relative_scale3d"))
        c.set_relative_location(base.get_editor_property("relative_location"), False, False)
        c.set_editor_property("override_materials", [])
        return
    c.set_static_mesh(mesh)
    c.set_relative_scale3d(unreal.Vector(scale, scale, scale))
    loc = c.get_editor_property("relative_location")
    c.set_relative_location(unreal.Vector(loc.x, loc.y, loc_z), False, False)
    if slot0_basic:
        c.set_material(0, unreal.load_asset(BASIC_MAT))


def solid_copy(src, dest):
    """메시 복사본이 제 면 그대로 막게 한다 — 원본에 충돌이 없으면 마법이 지나가 버린다(불이 안 붙는다)"""
    eal = unreal.EditorAssetLibrary
    m = eal.load_asset(dest) if eal.does_asset_exist(dest) else eal.duplicate_asset(src, dest)
    m.modify()
    m.get_editor_property("body_setup").set_editor_property("collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)      # 상자 충돌은 커맨드렛에서 못 단다
    if not NOSAVE:
        eal.save_loaded_asset(m, False)
    return m


def find_mesh(folder_hint):
    for a in reg.get_assets_by_path(folder_hint, recursive=True):
        if str(a.asset_class_path.asset_name) == "StaticMesh":
            return a.get_asset()
    return None


changed = []
for a in actors:
    cls = a.get_class().get_name()
    lab = a.get_actor_label()
    l = a.get_actor_location()
    if math.hypot(l.x, l.y) > 60000 or (ONLY and lab not in ONLY):
        continue
    if cls == "GrimDryGrass":
        set_mesh(a, "BodyMesh", unreal.load_asset(KIT.format("SM_Tut_DryTuft")), 1.0 + ((abs(int(l.x + l.y)) % 7) - 3) * 0.05, 0.0, slot0_basic=True)
        if not REVERT:
            a.set_actor_rotation(unreal.Rotator(0, 0, (abs(int(l.x * 3 + l.y)) % 360)), False)
        changed.append(lab)
    elif cls == "GrimCropPlot":
        set_mesh(a, "BodyMesh", unreal.load_asset(KIT.format("SM_Tut_Planter")), 1.0, 0.0, slot0_basic=True)
        set_mesh(a, "Sprout", unreal.load_asset(SPROUT), 0.55, 16.0)
        changed.append(lab)
    elif cls == "GrimCauldron":
        pot = find_mesh("/Game/Fab/Megascans/3D/Historic_Medieval_Farm_Cauldron_Iron_05_xiwkcewmw")
        if pot is None:
            log("경고: Megascans 솥 없음")
            continue
        box = pot.get_bounding_box()
        h = box.max.z - box.min.z
        s = 47.0 / max(h, 1.0)                     # 테가 국물 판(45.5 cm) 바로 위
        set_mesh(a, "PotMesh", pot, s, -box.min.z * s)
        log(f"솥: 메시 높이 {h:.0f} cm · 너비 {box.max.x - box.min.x:.0f} cm → 배율 {s:.2f}")
        changed.append(lab)
    elif cls == "GrimCampfire" and lab == "T2_Cauldron_Fire":
        set_mesh(a, "BodyMesh", unreal.load_asset(KIT.format("SM_Tower2_FireAltar")), 0.38, -2.0)
        changed.append(lab)

    elif cls == "GrimCampfire" and lab == "Poi_Yard_Brazier_Brazier":
        bowl = next((b for b in actors if b.get_actor_label().startswith("TA_Tower_Brazier")), None)
        block = next((b for b in actors if b.get_actor_label() == "TA_Block_Poi_Yard_Brazier"), None)
        # 탑 문턱 흥미지점(tower_poi_place.py)이 이 자리를 다시 지었다 — 옛 그릇 · 숨은 상자는 지웠고 이 화로는 숨긴 그레이박스다. 아무것도 만들지 않는다(12-10)
        if any(b.get_actor_label().startswith("TowerPoi_Poi_Yard_Brazier_") for b in actors):
            log("앞마당 화로: 탑 문턱 흥미지점이 지은 자리 — 건너뜀")
            continue
        if bowl is None or block is None:
            log("경고: 화로 메시 · 막는 상자 없음")
            continue
        g = bowl.get_actor_location().z
        set_mesh(a, "BodyMesh", solid_copy("/Game/Grimoire/Dressing/Meshes/SM_Meadow_FireLogs", "/Game/Grimoire/Environment/Tower/SM_Tower_BrazierLogs"), 1.15, 0.0)
        a.set_actor_location(unreal.Vector(l.x, l.y, g + (90.0 if REVERT else BRAZIER_BED + 2.0)), False, True)
        h = 100.0 if REVERT else BRAZIER_BED
        block.modify()
        bl, bs = block.get_actor_location(), block.get_actor_scale3d()
        block.set_actor_scale3d(unreal.Vector(bs.x, bs.y, h / 100.0))
        block.set_actor_location(unreal.Vector(bl.x, bl.y, g + h / 2), False, True)
        changed.append(lab)

# 앞마당 POI 회색 상자(화로 받침 · 벽 ㄱ 자, 돌무더기 야영지): tower_art_dress 가 숨겼는데 충돌이 남아 안 보이는 벽이 서 있었다 —
# 화로 받침은 장작을 통째로 덮어 조준도 불 마법도 닿지 않았다
if not ONLY or "Poi_Yard_Brazier_Brazier" in ONLY:
    for a in actors:
        if isinstance(a, unreal.StaticMeshActor) and a.get_actor_label().startswith(("Poi_Yard_Brazier_", "Poi_Yard_Cairn_")):
            a.modify()
            a.static_mesh_component.modify()
            a.static_mesh_component.set_collision_profile_name("BlockAll" if REVERT else "NoCollision")
            changed.append(a.get_actor_label())

# 거점 터 판 → 표시
old_files = []
for a in [a for a in actors if a.actor_has_tag(TAG) and not ONLY]:
    pkg = a.get_package().get_name()
    if pkg.startswith("/Game/__ExternalActors__/"):
        old_files.append(os.path.join(ROOT, "Content", *pkg[len("/Game/"):].split("/")) + ".uasset")
    subsys.destroy_actor(a)
slab = None if ONLY else next((a for a in actors if a.get_actor_label() == "BaseSite_Slab"), None)
if slab:
    slab.modify()
    slab.set_actor_hidden_in_game(not REVERT)
    if not REVERT:
        l = slab.get_actor_location()
        for name in ("SM_Camp_SiteMarker", "SM_Camp_SiteMarker_Thin"):
            m = unreal.load_asset(KIT.format(name))
            if m is None:
                continue
            b = subsys.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(l.x, l.y, l.z - 2), unreal.Rotator(0, 0, 12))
            b.static_mesh_component.set_static_mesh(m)
            b.set_actor_label(f"BaseSite_{name}")
            b.set_folder_path("TowerSite/Meadow/BaseSite")
            b.set_editor_property("tags", [unreal.Name(TAG)])
    changed.append("BaseSite_Slab")
log(f"{'되돌림' if REVERT else '바꿈'} {len(changed)}: {changed}")
if NOSAVE:
    log("저장 안 함(GRIM_DRESS_NOSAVE) · 끝")
else:
    if not unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True):
        raise RuntimeError("저장 실패")
    gone = sum(1 for p in old_files if os.path.exists(p) and (os.remove(p) or True))
    log(f"지난 외부 액터 파일 {gone} 지움 · 끝")
