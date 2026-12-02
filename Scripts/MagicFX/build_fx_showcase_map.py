# 마법 이펙트 한눈에(docs/systems/magic-fx-showcase) 촬영용 맵 L_FXShowcase 를 엔진 기본 도형으로 새로 만든다.
# 돌릴 때마다 맵의 액터를 지우고 처음부터 다시 만든다 — 다시 돌려도 같은 결과. 손으로 고치지 않는다.
#
#   & "C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe" "$PWD\Grimoire.uproject" `
#     -run=pythonscript -script="$PWD\Scripts\MagicFX\build_fx_showcase_map.py" -unattended -nop4 -nosplash -nullrhi
#
# 배치(cm): L_Tower 수련실(Scripts/Tutorial/tower_greybox.py)과 같은 거리 · 재질 — 표적(GrimTrialTarget) (300, 0, 120),
# 시전자 자리 = 표적 4 m 앞 (−100, 0) 에서 +X 를 본다(Grim.Go Tut_FXShow_Target). 옆 카메라는 +Y 벽 쪽에서 −Y 를 본다.
# 방은 지붕까지 닫혀 있고 방 빛은 스포트라이트만 — 촬영 스크립트가 「ShowFlag.SpotLights 0」 으로 끄면 어두운 방이 된다
# (양초 · 모닥불 불빛은 포인트 라이트라 그대로 남는다). 상태 표시 받침(양초 · 모닥불)은 볼트 화면 밖 서쪽(−X)에 둔다.
import os
import sys

sys.dont_write_bytecode = True
import unreal  # noqa: E402

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "Tutorial"))
import tower_greybox  # noqa: E402

MAP_PATH = "/Game/Grimoire/Maps/L_FXShowcase"
X0, X1 = -1100.0, 1150.0   # 방 서 · 동 벽(안쪽)
Y0, Y1 = -500.0, 650.0     # 방 남 · 북 벽(안쪽) — 옆 카메라는 Y 600 에서 −Y 를 본다
H = 500.0
T = 40.0

level_subsystem = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
actor_subsystem = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
eal = unreal.EditorAssetLibrary

if eal.does_asset_exist(MAP_PATH):
    if not level_subsystem.load_level(MAP_PATH):
        raise RuntimeError(f"load_level 실패: {MAP_PATH}")
    for old_actor in actor_subsystem.get_all_level_actors():
        if not isinstance(old_actor, unreal.WorldSettings):
            actor_subsystem.destroy_actor(old_actor)
elif not level_subsystem.new_level(MAP_PATH):
    raise RuntimeError(f"new_level 실패: {MAP_PATH}")

b = tower_greybox.TowerBuilder()
tower_greybox.build_ground_and_sky(b)   # 땅 · 하늘(GrimSkyController) · 기후(Meadow) — L_Tower 와 같다

# 방: 바닥 · 네 벽 · 지붕(모두 WorldGridMaterial — 수련실과 같은 밝은 회색 격자)
cx, cy = (X0 + X1) / 2, (Y0 + Y1) / 2
w, d = X1 - X0, Y1 - Y0
b.box("FX_Floor", cx, cy, -5, w + 2 * T, d + 2 * T, 10, folder="FXShowcase")
b.box("FX_Wall_S", cx, Y0 - T / 2, H / 2, w + 2 * T, T, H, folder="FXShowcase")
b.box("FX_Wall_N", cx, Y1 + T / 2, H / 2, w + 2 * T, T, H, folder="FXShowcase")
b.box("FX_Wall_W", X0 - T / 2, cy, H / 2, T, d, H, folder="FXShowcase")
b.box("FX_Wall_E", X1 + T / 2, cy, H / 2, T, d, H, folder="FXShowcase")
b.box("FX_Roof", cx, cy, H + 15, w + 2 * T + 40, d + 2 * T + 40, 30, folder="FXShowcase")

# 방 빛: 천장에서 아래로 넓게 비추는 스포트라이트 셋(밝기는 수련실 포인트 라이트 60cd 와 비슷하게)
for i, x in enumerate([-700.0, 100.0, 800.0]):
    spot = b.spawn(unreal.SpotLight, x, 50.0, H - 30, label=f"FX_RoomSpot_{i}", folder="FXShowcase/Lights")
    spot.set_actor_rotation(unreal.Rotator(0.0, -90.0, 0.0), False)  # 피치 −90 = 아래
    comp = spot.get_component_by_class(unreal.SpotLightComponent)
    comp.set_mobility(unreal.ComponentMobility.MOVABLE)
    comp.set_intensity(60.0)
    comp.set_attenuation_radius(2000.0)
    comp.set_editor_property("inner_cone_angle", 50.0)
    comp.set_editor_property("outer_cone_angle", 80.0)

# 시전자 자리 · 표적
b.spawn(unreal.PlayerStart, -100, 0, 100, label="PlayerStart", folder="FXShowcase")
target = b.spawn("/Script/Grimoire.GrimTrialTarget", 300, 0, 120, label="FX_Target", folder="FXShowcase", tags=["Tut_FXShow_Target"])
target.set_editor_property("move_amplitude", unreal.Vector(0, 0, 0))

# 상태 표시 받침: 양초 둘(하나는 처음부터 젖음) · 모닥불 — 서쪽 끝, 볼트 화면 밖
b.box("FX_CandleStand_0", -850, -150, 40, 40, 40, 80, folder="FXShowcase/State")
b.spawn("/Script/Grimoire.GrimCandle", -850, -150, 80, label="FX_Candle", folder="FXShowcase/State", tags=["Tut_FXShow_Candle"])
b.spawn("/Script/Grimoire.GrimCampfire", -850, 150, 0, label="FX_Campfire", folder="FXShowcase/State", tags=["Tut_FXShow_Campfire"])

if not level_subsystem.save_current_level():
    raise RuntimeError("save_current_level 실패")
unreal.log(f"build_fx_showcase_map: saved {MAP_PATH} ({len(b.spawned)} actors)")
