# 옛 마법사 유적 L_Dungeon_OldRuin 의 빈 들머리 — 닫힌 방 하나에 나가는 문 · 등잔 둘을 켜면 열리는 문 · 상자 · 기후 볼륨. 다시 돌려도 같은 결과.
# 진짜 방 여섯은 R 갈래가 이 맵에 채운다(docs/systems/m6-plan 「유적의 방」).
#
#   & "C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe" "$PWD\Grimoire.uproject" `
#     -run=pythonscript -script="$PWD\Scripts\World\make_dungeon_map.py" -unattended -nop4 -nosplash -nullrhi
#
# 레벨의 원점 바닥 = 들어온 사람이 서는 자리(+X 를 본다).
# GrimCandle_0 은 일부러 L_M1_Sandbox 의 양초와 **같은 이름**이다 — 세이브에 던전 것이 섞이지 않는지 재려고(check_dungeon_save.ps1).
import unreal

MAP_PATH = "/Game/Grimoire/Maps/L_Dungeon_OldRuin"

level_subsystem = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
actor_subsystem = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)

if unreal.EditorAssetLibrary.does_asset_exist(MAP_PATH):
    if not level_subsystem.load_level(MAP_PATH):
        raise RuntimeError(f"load_level 실패: {MAP_PATH}")
    for index, old in enumerate(actor_subsystem.get_all_level_actors()):
        if not isinstance(old, unreal.WorldSettings):
            old.rename(f"Old_{index}")  # 없앤 액터도 이름을 쥐고 있어 새 액터가 그 이름을 못 쓴다
            actor_subsystem.destroy_actor(old)
elif not level_subsystem.new_level(MAP_PATH):
    raise RuntimeError(f"new_level 실패: {MAP_PATH}")

CUBE = unreal.load_asset("/Engine/BasicShapes/Cube")
STONE = unreal.load_asset("/Game/Grimoire/Terrain/MI_Terrain_DarkStone")


def place(actor_class, name, location, scale=(1, 1, 1), yaw=0):
    actor = actor_subsystem.spawn_actor_from_class(actor_class, unreal.Vector(*location), unreal.Rotator(0, 0, yaw))
    actor.set_actor_scale3d(unreal.Vector(*scale))
    actor.set_actor_label(name)
    actor.rename(name)
    return actor


# 방: 안쪽 12 × 12 × 5 m, 벽 1 m. 바닥 윗면이 Z 0. 앞벽(N)은 가운데 1.4 × 2.6 m 가 뚫려 있고 그 뒤에 막다른 작은 칸.
for name, location, scale in [
    ("DgnFloor", (100, 0, -50), (16, 14, 1)),
    ("DgnCeiling", (100, 0, 550), (16, 14, 1)),
    ("DgnWallS", (-650, 0, 250), (1, 14, 5)),
    ("DgnWallE", (100, 650, 250), (16, 1, 5)),
    ("DgnWallW", (100, -650, 250), (16, 1, 5)),
    ("DgnWallNL", (650, -385, 250), (1, 6.3, 5)),
    ("DgnWallNR", (650, 385, 250), (1, 6.3, 5)),
    ("DgnWallNTop", (650, 0, 380), (1, 1.4, 2.4)),
    ("DgnWallEnd", (850, 0, 250), (1, 14, 5)),
]:
    wall = place(unreal.StaticMeshActor, name, location, scale)
    wall.static_mesh_component.set_static_mesh(CUBE)
    wall.static_mesh_component.set_material(0, STONE)

place(unreal.GrimDungeonGate, "DgnExit", (-480, 0, 0))
lamps = [place(unreal.GrimCandle, "DgnCandle", (500, 250, 0)), place(unreal.GrimCandle, "GrimCandle_0", (500, -250, 0))]
door = place(unreal.GrimDungeonDoor, "DgnDoor", (620, 0, 130), (0.2, 1.4, 2.6))
door.set_editor_property("lamps", lamps)
chest = place(unreal.GrimChest, "DgnChest", (200, -520, 0), yaw=90)
chest.set_editor_property("chest_id", "OldRuin_Entry")

# 추위 값을 자리로 정한다(밖의 낮밤 곡선과 따로). 값은 기후 표의 Ruin 줄이다
region = place(unreal.GrimClimateRegionVolume, "DgnClimate", (100, 0, 250))
region.set_editor_property("region_id", "Ruin")
region.set_editor_property("blend_distance", 1.0)
region.get_component_by_class(unreal.BoxComponent).set_box_extent(unreal.Vector(900, 800, 350))

# 어두운 방의 자동 노출이 너무 끌어올려 양초 곁이 하얗게 날아가지 않게(실내 공통 하한은 -4). 방을 감싸는 상자
look = place(unreal.PostProcessVolume, "DgnLook", (100, 0, 250), (9, 8, 4))
settings = look.get_editor_property("settings")
settings.set_editor_property("override_auto_exposure_min_brightness", True)
settings.set_editor_property("auto_exposure_min_brightness", -1.0)
look.set_editor_property("settings", settings)
look.set_editor_property("priority", 10.0)

if not level_subsystem.save_current_level():
    raise RuntimeError("save_current_level 실패")
names = [actor.get_name() for actor in actor_subsystem.get_all_level_actors()]
unreal.log(f"make_dungeon_map: saved {MAP_PATH} {names}")
