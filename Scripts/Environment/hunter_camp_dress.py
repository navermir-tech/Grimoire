# 사냥꾼 야영지 꾸밈(아트 톤 2차 5단계, 2026-12-01 — docs/art/art-tone-pass2.md 「5」): 그레이박스(tower_greybox.py) 기본 원뿔 천막 · 육면체 상자를
# 키트 소품(kit_camp — 천막 셋 · 상자 둘 · 이불 말이 · 통나무 의자 · 가죽 말리는 틀)으로 바꾼다. 게임 액터(Hunter_Campfire · 퀘스트 볼륨)는 그대로.
#   (먼저) blender … blender_tower_kit.py -- art/env/tower2-kit camp ; GRIM_TOWER2=1 GRIM_TOWER_ONLY=SM_Camp_… tower_art_import.py
#   UnrealEditor-Cmd.exe Grimoire.uproject -run=pythonscript -script="<경로>\Scripts\Environment\hunter_camp_dress.py" -unattended -nop4 -nosplash -nullrhi
#   GRIM_CAMP_REVERT=1 이면 꾸밈을 지우고 그레이박스를 다시 보인다.
# 그레이박스 액터는 지우지 않고 게임에서 숨긴다(다른 스크립트 몫 · 다시 만들면 돌아온다). 숨김은 modify() 뒤에(커맨드렛 저장 — 탑 둘레 꾸밈에서 배운 것).
import math
import os

import unreal

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
MESH = "/Game/Grimoire/Environment/Tower2/{0}/StaticMeshes/{0}"
TAG = "HunterCampDress"
REVERT = os.environ.get("GRIM_CAMP_REVERT") == "1"
HIDE = ("Hunter_Tent_", "Hunter_Crate_")


def log(msg):
    unreal.log(f"hunter_camp: {msg}")


unreal.EditorLoadingAndSavingUtils.load_map("/Game/Grimoire/Maps/L_OpenBeta")
world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
subsys = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
wpbl = unreal.WorldPartitionBlueprintLibrary
d = wpbl.get_actor_descs()
wpbl.load_actors([x.guid for x in (d[1] if isinstance(d, tuple) else d)])
actors = subsys.get_all_level_actors()
fire = next(a for a in actors if a.get_actor_label() == "Hunter_Campfire").get_actor_location()

old_files = []
for a in [a for a in actors if a.actor_has_tag(TAG)]:
    pkg = a.get_package().get_name()
    if pkg.startswith("/Game/__ExternalActors__/"):
        old_files.append(os.path.join(ROOT, "Content", *pkg[len("/Game/"):].split("/")) + ".uasset")
    subsys.destroy_actor(a)

greybox = [a for a in actors if a.get_actor_label().startswith(HIDE)]
for a in greybox:
    a.modify()
    a.set_actor_hidden_in_game(not REVERT)
    a.set_actor_enable_collision(REVERT)
log(f"그레이박스 {'보임' if REVERT else '숨김'} {len(greybox)}")


def ground(x, y):
    hit = unreal.SystemLibrary.line_trace_single(world, unreal.Vector(x, y, 60000), unreal.Vector(x, y, -60000), unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, False, [], unreal.DrawDebugTrace.NONE, True)
    t = hit.to_tuple()
    return t[4].z if t[0] else fire.z


def place(name, x, y, yaw, scale=1.0, sink=4.0):
    mesh = unreal.load_asset(MESH.format(name))
    if mesh is None:
        log(f"경고: 메시 없음 {name}")
        return
    a = subsys.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(x, y, ground(x, y) - sink), unreal.Rotator(0, 0, yaw))
    a.static_mesh_component.set_static_mesh(mesh)
    a.set_actor_scale3d(unreal.Vector(scale, scale, scale))
    a.set_actor_label(f"HunterCamp_{name}")
    a.set_folder_path("TowerSite/Hunter/CampDress")
    a.set_editor_property("tags", [unreal.Name(TAG)])
    thin = unreal.load_asset(MESH.format(name + "_Thin"))
    if thin:                                                       # 밧줄 · 말뚝(가는 메시)
        b = subsys.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(x, y, ground(x, y) - sink), unreal.Rotator(0, 0, yaw))
        b.static_mesh_component.set_static_mesh(thin)
        b.set_actor_scale3d(unreal.Vector(scale, scale, scale))
        b.set_actor_label(f"HunterCamp_{name}_Thin")
        b.set_folder_path("TowerSite/Hunter/CampDress")
        b.set_editor_property("tags", [unreal.Name(TAG)])


if not REVERT:
    k = 0
    for a in greybox:
        l = a.get_actor_location()
        to_fire = math.degrees(math.atan2(fire.y - l.y, fire.x - l.x))
        if a.get_actor_label().startswith("Hunter_Tent_"):
            place(f"SM_Camp_Tent_{k % 3}", l.x, l.y, to_fire + 180.0 * 0 + 0.0, 1.0, 6.0)        # 천막 앞(+X)이 모닥불을 본다
            k += 1
        else:
            place(f"SM_Camp_Crate_{int(l.x) % 2}", l.x, l.y, to_fire + 17.0, 1.0, 1.0)
    # 모닥불 둘레: 통나무 의자 둘 · 이불 말이 · 가죽 틀
    for name, r, ang, yaw_off in (("SM_Camp_LogSeat_0", 210, 35, 90), ("SM_Camp_LogSeat_1", 220, 200, 90), ("SM_Camp_Bedroll", 300, 120, 0), ("SM_Camp_DryingRack", 520, 290, 90)):
        x, y = fire.x + r * math.cos(math.radians(ang)), fire.y + r * math.sin(math.radians(ang))
        place(name, x, y, ang + yaw_off, 1.0, 2.0)
if not unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True):
    raise RuntimeError("저장 실패")
gone = sum(1 for p in old_files if os.path.exists(p) and (os.remove(p) or True))
log(f"지난 외부 액터 파일 {gone} 지움 · 끝")
