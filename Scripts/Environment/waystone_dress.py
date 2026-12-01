# 길 표지 기둥 겉 덮어쓰기(아트 톤 2차 5단계 보탬, 2026-12-01 — docs/art/art-tone-pass2.md 「5」): 레벨 디자인 그레이박스
# Waystone_NN(Scripts/Terrain/section_dress.py — 큰길 70 m 마다, 육면체 기둥 · 갓 · 놋쇠 고리 원기둥 · 노란 공)을 탑 600 m 안에서
# 키트 메시 SM_Camp_Waystone(art/tools/tower_kit/kit_camp.py — 깎은 돌 세 단 · 갓돌 · 놋쇠 고리 · 푸른 룬 구슬)으로 바꾼다.
#   blender -b --factory-startup -P art/tools/blender_tower_kit.py -- art/env/tower2-kit camp   (키트)
#   GRIM_TOWER2=1 GRIM_TOWER_ONLY=SM_Camp_Waystone 로 Scripts/Environment/tower_art_import.py (가져오기)
#   UnrealEditor-Cmd.exe Grimoire.uproject -run=pythonscript -script="<경로>\Scripts\Environment\waystone_dress.py" -unattended -nop4 -nosplash -nullrhi
#   GRIM_WAYSTONE_REVERT=1 이면 되돌린다.
# 그레이박스는 지우지 않고 게임에서 숨긴다(충돌은 그대로 — tower_art_dress.py 와 같은 규칙, 태그 TowerArtHidden). 키트 메시는 충돌 없음.
import math
import os
import re

import unreal

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
REVERT = os.environ.get("GRIM_WAYSTONE_REVERT") == "1"
MESH = "/Game/Grimoire/Environment/Tower2/SM_Camp_Waystone/StaticMeshes/SM_Camp_Waystone"
TAG, HIDDEN_TAG = "WaystoneDress", "TowerArtHidden"
RADIUS = 60000.0


def log(msg):
    unreal.log(f"waystone_dress: {msg}")


unreal.EditorLoadingAndSavingUtils.load_map("/Game/Grimoire/Maps/L_OpenBeta")
world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
subsys = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
wpbl = unreal.WorldPartitionBlueprintLibrary
d = wpbl.get_actor_descs()
wpbl.load_actors([x.guid for x in (d[1] if isinstance(d, tuple) else d)])
actors = subsys.get_all_level_actors()

# 지난 키트 액터 걷기(다시 돌려도 같은 결과)
old_files = []
for a in [a for a in actors if a and a.actor_has_tag(TAG)]:
    pkg = a.get_package().get_name()
    if pkg.startswith("/Game/__ExternalActors__/"):
        old_files.append(os.path.join(ROOT, "Content", *pkg[len("/Game/"):].split("/")) + ".uasset")
    subsys.destroy_actor(a)
actors = [a for a in subsys.get_all_level_actors() if a]


def ground(x, y):
    hit = unreal.SystemLibrary.line_trace_single(world, unreal.Vector(x, y, 60000), unreal.Vector(x, y, -60000), unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, False, [], unreal.DrawDebugTrace.NONE, True)
    t = hit.to_tuple()
    if not t[0]:
        return None
    return t[4].z if t[9] and "Landscape" in t[9].get_class().get_name() else None


groups = {}
for a in actors:
    m = re.match(r"^(Waystone_\d+)_(Post|Cap|BrassRing|BrassOrb)$", a.get_actor_label())
    if m and "Waystones" in str(a.get_folder_path()):
        groups.setdefault(m.group(1), {})[m.group(2)] = a
mesh = unreal.load_asset(MESH)
if mesh is None and not REVERT:
    raise RuntimeError(f"키트 메시 없음 {MESH} — tower_art_import.py(GRIM_TOWER2=1 GRIM_TOWER_ONLY=SM_Camp_Waystone) 먼저")
done = []
for name, parts in sorted(groups.items()):
    post = parts.get("Post")
    if post is None:
        continue
    p = post.get_actor_location()
    if math.hypot(p.x, p.y) > RADIUS:
        continue
    for a in parts.values():
        a.modify()
        a.set_actor_hidden_in_game(not REVERT)
        tags = [t for t in a.tags if str(t) != HIDDEN_TAG]
        if not REVERT:
            tags.append(unreal.Name(HIDDEN_TAG))
        a.set_editor_property("tags", tags)
    if REVERT:
        done.append(name)
        continue
    z = ground(p.x, p.y)
    z = (z if z is not None else p.z) - 5
    yaw = post.get_actor_rotation().yaw
    k = subsys.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(p.x, p.y, z), unreal.Rotator(0, 0, yaw))
    k.static_mesh_component.set_static_mesh(mesh)
    k.static_mesh_component.set_collision_profile_name("NoCollision")
    k.set_actor_label(f"{name}_Art")
    k.set_folder_path("TowerArt/Yard/Waystones")
    k.set_editor_property("tags", [unreal.Name(TAG), unreal.Name("TowerArt")])
    done.append(name)
log(f"{'되돌림' if REVERT else '바꿈'} {len(done)} / 그레이박스 {len(groups)}: {done}")
if not unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True):
    raise RuntimeError("저장 실패")
gone = sum(1 for f in old_files if os.path.exists(f) and (os.remove(f) or True))
log(f"지난 외부 액터 파일 {gone} 지움 · 끝")
