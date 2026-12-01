# 서고지기(Q317 — 「베다」, TowerNpcs.csv Librarian)를 L_OpenBeta 탑 1층 서고에 놓는다(없으면 만들고, 있으면 옮긴다).
# 자리는 평면 자료 Scripts/Tutorial/tower2_plan.py 의 GAMEPLAY["Npc_Librarian"] — 리디자인 뒤 중이층 상점 자리(Q349)로 옮길 때 그 줄만 바꿔 다시 돌린다.
#
#   UnrealEditor-Cmd.exe Grimoire.uproject -run=pythonscript -script="<경로>\Scripts\Factions\place_librarian.py" -unattended -nop4 -nosplash -nullrhi
#
# - World Partition 외부 액터라 새 액터는 파일 하나(Content/__ExternalActors__/…)로 생긴다. **그 액터의 패키지만** 저장한다
#   (다른 액터 · 맵 본체는 저장하지 않는다 — 다른 세션이 같은 맵을 만진다). 저장한 파일 경로를 로그 끝에 적는다.
# - 탑 좌표 → 월드: tower2_apply.py 와 같다(탑은 원점 · 돌리지 않음, 땅 높이 = Tut_Yard, 1층은 F1_RAISE 만큼 올림).
# - 라벨 Npc_Librarian · 태그 Npc_Librarian · 폴더 TowerSite/Tower/Hall(tower2_apply 의 GAMEPLAY 루프가 다음 판에도 이 액터를 찾아 옮긴다).
import os
import sys

import unreal

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(HERE, "..", "Tutorial"))
import tower2_plan as P  # noqa: E402

MAP_PATH = "/Game/Grimoire/Maps/L_OpenBeta"
LABEL = "Npc_Librarian"
NPC_ID = "Librarian"
FOLDER = "TowerSite/Tower/Hall"


def log(msg):
    unreal.log(f"place_librarian: {msg}")


actor_subsystem = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
if not unreal.EditorLoadingAndSavingUtils.load_map(MAP_PATH):
    raise RuntimeError("맵을 열지 못했다")
wpbl = unreal.WorldPartitionBlueprintLibrary
descs = wpbl.get_actor_descs()
if isinstance(descs, tuple):
    descs = descs[1]
wpbl.load_actors([d.guid for d in descs])
actors = actor_subsystem.get_all_level_actors()


def find_label(label):
    hits = [a for a in actors if a.get_actor_label() == label]
    site = [a for a in hits if str(a.get_folder_path()).startswith("TowerSite")]
    return (site or hits or [None])[0]


yard = find_label("Tut_Yard")
if yard is None:
    raise RuntimeError("Tut_Yard 가 없다 — 탑 기준 높이를 못 잡는다")
ground = yard.get_actor_location().z
raise_cm = P.F1_RAISE * 100
x, y, z, yaw = P.GAMEPLAY[LABEL]
fid = P.GAMEPLAY_FLOOR.get(LABEL, "F1")
base = raise_cm if fid == "F1" else P.FLOOR_Z[fid] * 100
location = unreal.Vector(x, y, ground + z + base)
rotation = unreal.Rotator(0, 0, yaw)

npc = None
for a in actors:
    if isinstance(a, unreal.GrimTowerNPC) and (a.get_actor_label() == LABEL or str(a.get_editor_property("npc_id")) == NPC_ID):
        npc = a
        break

if npc is None:
    npc = actor_subsystem.spawn_actor_from_class(unreal.GrimTowerNPC, location, rotation)
    log("새로 만들었다")
else:
    npc.modify()
    log("이미 있다 — 옮긴다")
npc.set_editor_property("npc_id", unreal.Name(NPC_ID))
npc.set_actor_label(LABEL)
npc.set_folder_path(FOLDER)
npc.set_editor_property("tags", [unreal.Name(LABEL)])
npc.set_actor_location_and_rotation(location, rotation, False, True)

package = npc.get_package()
name = package.get_name()
saved = unreal.EditorLoadingAndSavingUtils.save_packages([package], False)
path = os.path.join(ROOT, "Content", *name[len("/Game/"):].split("/")) + ".uasset" if name.startswith("/Game/") else name
log(f"자리 {location} yaw {yaw} · 패키지 {name} · 저장 {saved}")
log(f"SAVED_FILE {path}")
