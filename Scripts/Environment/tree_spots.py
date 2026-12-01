# 나무 검수 촬영 자리 뽑기(2026-12-01 — 나무 검수 2판). 맵은 고치지 않는다(읽기만).
#   UnrealEditor-Cmd.exe Grimoire.uproject -run=pythonscript -script="<경로>\Scripts\Environment\tree_spots.py" -unattended -nop4 -nosplash -nullrhi
#   → Saved/TreeCheck/tree_instances.json : 탑 600 m 안 참나무 폴리지 인스턴스(종 · 자리 · 크기)와 사과나무 액터
import json
import os

import unreal

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
OUT = os.path.join(ROOT, "Saved", "TreeCheck")
os.makedirs(OUT, exist_ok=True)
unreal.EditorLoadingAndSavingUtils.load_map("/Game/Grimoire/Maps/L_OpenBeta")
subsys = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
wpbl = unreal.WorldPartitionBlueprintLibrary
d = wpbl.get_actor_descs()
wpbl.load_actors([x.guid for x in (d[1] if isinstance(d, tuple) else d)])
rows = []
for a in subsys.get_all_level_actors():
    if isinstance(a, unreal.InstancedFoliageActor):
        for comp in a.get_components_by_class(unreal.InstancedStaticMeshComponent):
            mesh = comp.get_editor_property("static_mesh")
            if not mesh or "GrimOak_" not in mesh.get_name():
                continue
            kind = mesh.get_name().replace("SM_GrimOak_", "")
            for i in range(comp.get_instance_count()):
                t = comp.get_instance_transform(i, True)
                rows.append(dict(kind=kind, x=round(t.translation.x), y=round(t.translation.y), z=round(t.translation.z), yaw=round(t.rotation.rotator().yaw), s=round(t.scale3d.z, 2)))
    elif a.get_actor_label().startswith("AppleTree") or "GrimAppleTree" in [str(x) for x in a.tags]:
        comp = a.get_component_by_class(unreal.StaticMeshComponent)
        mesh = comp.get_editor_property("static_mesh") if comp else None
        if mesh and "_Fruit" not in mesh.get_name():
            p = a.get_actor_location()
            rows.append(dict(kind=mesh.get_name().replace("SM_Grim", ""), x=round(p.x), y=round(p.y), z=round(p.z), yaw=round(a.get_actor_rotation().yaw), s=round(a.get_actor_scale3d().z, 2), label=a.get_actor_label()))
json.dump(rows, open(os.path.join(OUT, "tree_instances.json"), "w"), indent=0)
unreal.log(f"tree_spots: {len(rows)} 그루 → {OUT}")
