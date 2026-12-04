# 던전 시험(P1) 방 L_DungeonTest — 닫힌 방 하나에 문 · 상자 뚜껑 · 양초 둘 · 기후 볼륨. 다시 돌려도 같은 결과.
#
#   & "C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe" "$PWD\Grimoire.uproject" `
#     -run=pythonscript -script="$PWD\Scripts\World\make_dungeon_test_map.py" -unattended -nop4 -nosplash -nullrhi
#
# 액터 이름을 일부러 정한다: DgnCandle 은 이 맵에만 있는 이름, GrimCandle_0 은 L_M1_Sandbox 의 양초와 **같은 이름**
# — 세이브가 액터 이름으로 적어 부딪히는지 재려고(docs/systems/dungeon 「세이브」).
import unreal

MAP_PATH = "/Game/Grimoire/Maps/L_DungeonTest"

level_subsystem = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
actor_subsystem = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)

if unreal.EditorAssetLibrary.does_asset_exist(MAP_PATH):
    if not level_subsystem.load_level(MAP_PATH):
        raise RuntimeError(f"load_level 실패: {MAP_PATH}")
    for old in actor_subsystem.get_all_level_actors():
        if not isinstance(old, unreal.WorldSettings):
            actor_subsystem.destroy_actor(old)
elif not level_subsystem.new_level(MAP_PATH):
    raise RuntimeError(f"new_level 실패: {MAP_PATH}")

CUBE = unreal.load_asset("/Engine/BasicShapes/Cube")


def place(actor_class, name, location, scale=(1, 1, 1)):
    actor = actor_subsystem.spawn_actor_from_class(actor_class, unreal.Vector(*location))
    actor.set_actor_scale3d(unreal.Vector(*scale))
    actor.set_actor_label(name)
    actor.rename(name)
    return actor


# 방: 안쪽 12 × 12 × 5 m, 벽 1 m. 바닥 윗면이 Z 0.
for name, location, scale in [
    ("DgnFloor", (0, 0, -50), (14, 14, 1)),
    ("DgnCeiling", (0, 0, 550), (14, 14, 1)),
    ("DgnWallN", (650, 0, 250), (1, 14, 5)),
    ("DgnWallS", (-650, 0, 250), (1, 14, 5)),
    ("DgnWallE", (0, 650, 250), (14, 1, 5)),
    ("DgnWallW", (0, -650, 250), (14, 1, 5)),
    ("DgnChestBox", (-300, -300, 30), (1.0, 0.6, 0.6)),
]:
    wall = place(unreal.StaticMeshActor, name, location, scale)
    wall.static_mesh_component.set_static_mesh(CUBE)

place(unreal.GrimDungeonProp, "DgnDoor", (560, 0, 130), (0.2, 1.4, 2.6))
lid = place(unreal.GrimDungeonProp, "DgnChestLid", (-300, -300, 66), (1.0, 0.6, 0.12))
lid.set_editor_property("open_offset", unreal.Vector(0, -40, 30))
place(unreal.GrimCandle, "DgnCandle", (300, 300, 0))
place(unreal.GrimCandle, "GrimCandle_0", (300, -300, 0))

# 추위 값을 자리로 정한다(밖의 낮밤 곡선과 따로). 값은 기후 표의 행이다
region = place(unreal.GrimClimateRegionVolume, "DgnClimate", (0, 0, 250))
region.set_editor_property("region_id", "ShadowValley")
region.set_editor_property("blend_distance", 1.0)
region.get_component_by_class(unreal.BoxComponent).set_box_extent(unreal.Vector(700, 700, 350))

if not level_subsystem.save_current_level():
    raise RuntimeError("save_current_level 실패")
names = [actor.get_name() for actor in actor_subsystem.get_all_level_actors()]
unreal.log(f"make_dungeon_test_map: saved {MAP_PATH} {names}")
