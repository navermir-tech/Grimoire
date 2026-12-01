# 사과나무 연결(Q282, 2026-12-01): 마법탑 갈래가 L_OpenBeta 에 놓은 사과나무 자리(정적 액터 몸 · 열매 둘 × 그루, 태그 GrimAppleTree · D33Pos —
# Scripts/Environment/apple_trees.py)를 반응 소품 AGrimReactiveProp(PropId D33_AppleTree · D33_AppleTree2 · D33_AppleTree3) 하나씩으로 바꾼다.
# 몸 · 열매 메시는 표(ReactiveProps.csv — make_meadow_tables.py)가 같은 메시를 쓰므로 자리 · 돌림 · 크기만 옮기면 겉이 그대로다.
#   UnrealEditor-Cmd.exe Grimoire.uproject -run=pythonscript -script="<경로>\Scripts\Dressing\attach_apple_trees.py" -unattended -nop4 -nosplash -nullrhi
# 순서: apple_trees.py(자리 · 겉 — 다시 돌리면 태그 GrimAppleTree 액터를 모두 걷고 정적 액터로 다시 세운다) → 이 스크립트. 여러 번 돌려도 같다
# (정적 자리가 없고 반응 소품만 있으면 PropId 만 맞춘다). 바꾼 것은 Saved/AppleTrees/attach.json 과 로그.
import json
import os
import re

import unreal

TAG = "GrimAppleTree"
PROP_TAG = "D33Prop"
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
OUT = os.path.join(ROOT, "Saved", "AppleTrees", "attach.json")
PROP_IDS = {"1": "D33_AppleTree", "2": "D33_AppleTree2", "3": "D33_AppleTree3"}


def log(msg):
    unreal.log(f"attach_apple_trees: {msg}")


unreal.EditorLoadingAndSavingUtils.load_map("/Game/Grimoire/Maps/L_OpenBeta")
subsys = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
wpbl = unreal.WorldPartitionBlueprintLibrary
d = wpbl.get_actor_descs()
wpbl.load_actors([x.guid for x in (d[1] if isinstance(d, tuple) else d)])

tagged = [a for a in subsys.get_all_level_actors() if a and any(str(t) == TAG for t in a.tags)]
groups = {}
for a in tagged:
    m = re.match(r"AppleTree_([^_]+)(?:_(Body|Fruit))?$", a.get_actor_label())
    if not m:
        log(f"경고: 이름을 모르는 사과나무 액터 {a.get_actor_label()} — 건너뜀")
        continue
    groups.setdefault(m.group(1), {})[m.group(2) or "Prop"] = a

content_dir = unreal.Paths.convert_relative_path_to_full(unreal.SystemLibrary.get_project_content_directory())
removed_files = []
result = []
for name, parts in sorted(groups.items()):
    body = parts.get("Body")
    prop = parts.get("Prop")
    if body:
        smc = body.get_component_by_class(unreal.StaticMeshComponent)
        mesh = smc.get_editor_property("static_mesh") if smc else None
        variant = re.search(r"SM_GrimApple(\d)", mesh.get_name() if mesh else "")
        prop_id = PROP_IDS.get(variant.group(1) if variant else "1", "D33_AppleTree")
        loc, rot, scale = body.get_actor_location(), body.get_actor_rotation(), body.get_actor_scale3d()
        if prop is None:
            prop = subsys.spawn_actor_from_class(unreal.GrimReactiveProp, loc, rot)
        prop.set_actor_location(loc, False, True)
        prop.set_actor_rotation(rot, True)
        prop.set_actor_scale3d(scale)
        prop.set_editor_property("prop_id", unreal.Name(prop_id))
        prop.set_actor_label(f"AppleTree_{name}")
        prop.tags = [unreal.Name(TAG), unreal.Name("D33Pos"), unreal.Name(PROP_TAG)]
        prop.set_folder_path("Grimoire/AppleTrees")
        for part in ("Body", "Fruit"):
            old = parts.get(part)
            if not old:
                continue
            try:
                removed_files.append(content_dir + old.get_package().get_path_name().replace("/Game/", "", 1) + ".uasset")
            except Exception:  # noqa: BLE001
                pass
            subsys.destroy_actor(old)
        action = "정적 몸 · 열매 → 반응 소품"
    elif prop:
        prop_id = str(prop.get_editor_property("prop_id"))
        loc, rot, scale = prop.get_actor_location(), prop.get_actor_rotation(), prop.get_actor_scale3d()
        action = "이미 반응 소품"
    else:
        log(f"경고: {name} 에 몸도 소품도 없다")
        continue
    result.append(dict(name=name, prop_id=prop_id, x=round(loc.x), y=round(loc.y), z=round(loc.z, 1), yaw=round(rot.yaw, 1), scale=round(scale.x, 3), action=action))
    log(f"{name}: {prop_id} ({loc.x:.0f}, {loc.y:.0f}, {loc.z:.0f}) 돌림 {rot.yaw:.0f} 크기 {scale.x:.2f} — {action}")

if not unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True):
    log("경고: 저장 실패")
for f in removed_files:
    if os.path.exists(f):
        os.remove(f)
os.makedirs(os.path.dirname(OUT), exist_ok=True)
json.dump(dict(trees=result, removed_files=len(removed_files)), open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
log(f"끝 — 사과나무 {len(result)} 그루, 지운 정적 액터 파일 {len(removed_files)}")
