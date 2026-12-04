# 대홀에 남은 흠 둘만 맵에서 고친다(L_OpenBeta, 다시 돌려도 같다) — 탑 전체를 다시 놓는 tower3_apply.py 를 돌리지 않으려고.
#   1) 가운데 등 하나(원판이 서는 9 m 높이 한가운데) → 셋으로 나눔(값 tower3_plan.HALL_LAMPS)
#   2) 옛 탑 둘레에 떠 있던 룬 돌 가운데 새 기단 벽에 박힌 것을 걷는다(언덕 것은 남긴다)
#   UnrealEditor-Cmd.exe Grimoire.uproject -run=pythonscript -script="<경로>\Scripts\Tutorial\tower3_hall_patch.py" -unattended -nop4 -nosplash -nullrhi
import math
import os
import sys

import unreal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tower3_plan as P  # noqa: E402

FT = "/Game/Grimoire/Environment/Tower2/Foliage/FT_TowerSurround_FloatRune"
if not unreal.EditorLoadingAndSavingUtils.load_map("/Game/Grimoire/Maps/L_OpenBeta"):
    raise RuntimeError("맵을 열지 못했다")
world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
wpbl = unreal.WorldPartitionBlueprintLibrary
descs = wpbl.get_actor_descs()
wpbl.load_actors([d.guid for d in (descs[1] if isinstance(descs, tuple) else descs)])
sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
actors = {a.get_actor_label(): a for a in sub.get_all_level_actors() if a}
z0 = actors["Tut_Yard"].get_actor_location().z - P.GROUND_Z * 100

r, bearings, z = P.HALL_LAMPS["center_at"]
hall = actors["Light_Hall"]
base = hall.get_component_by_class(unreal.PointLightComponent)
for k, b in enumerate(bearings):
    x, y = P.pxy(r, b)
    label = f"T3_Light_HallCenter_{b:.0f}"
    lamp = hall if k == 0 else actors.get(label) or sub.spawn_actor_from_class(unreal.PointLight, unreal.Vector(x, y, z0 + z))
    lamp.modify()
    lamp.set_actor_location(unreal.Vector(x, y, z0 + z), False, True)
    comp = lamp.get_component_by_class(unreal.PointLightComponent)
    comp.modify()
    if k:
        comp.set_mobility(unreal.ComponentMobility.MOVABLE)
        comp.set_editor_property("intensity_units", base.get_editor_property("intensity_units"))
        comp.set_editor_property("light_color", base.light_color)
        comp.set_attenuation_radius(1600.0)
        comp.set_cast_shadows(True)
        lamp.set_actor_label(label)
        lamp.set_folder_path("Tower3/Lights")
        lamp.set_editor_property("tags", [unreal.Name("Tower3")])
        lamp.set_editor_property("is_spatially_loaded", False)
    comp.set_intensity(P.HALL_LAMPS["center"])
    unreal.log(f"tower3_hall_patch: 등 {lamp.get_actor_label()} ({x:.0f} {y:.0f} {z0 + z:.0f}) 세기 {comp.intensity:.0f}")

ft = unreal.load_asset(FT)
mesh = ft.get_editor_property("mesh")
keep, drop = [], 0
for a in sub.get_all_level_actors():
    if a.get_class().get_name() != "InstancedFoliageActor":
        continue
    for c in a.get_components_by_class(unreal.InstancedStaticMeshComponent):
        if c.get_editor_property("static_mesh") != mesh:
            continue
        for i in range(c.get_instance_count()):
            t = c.get_instance_transform(i, True)
            if math.hypot(t.translation.x, t.translation.y) < (P.TALUS_R0 + 1.0) * 100:
                drop += 1
            else:
                keep.append(t)
if drop:
    unreal.InstancedFoliageActor.remove_all_instances(world, ft)
    if keep:
        unreal.InstancedFoliageActor.add_instances(world, ft, keep)
unreal.log(f"tower3_hall_patch: 벽에 박힌 룬 돌 {drop} 걷음 · {len(keep)} 남김")
if not unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True):
    raise RuntimeError("저장 실패")
unreal.log("tower3_hall_patch: 끝")
