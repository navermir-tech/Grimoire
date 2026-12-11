# L_OpenBeta 의 떠 있는 개발 글씨(AGrimDevLabel) · 「공사 중」 표시 세기(main 12-11 — 전경 그림의 들판 글씨가 무엇인지). 맵 저장 없음.
#   UnrealEditor-Cmd.exe Grimoire.uproject -run=pythonscript -script="<경로>\Scripts\QA\list_dev_labels.py" -unattended -nop4 -nosplash -nullrhi
import json
import os
from collections import Counter, defaultdict

import unreal

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
OUT = os.path.join(ROOT, "Saved", "QA", "dev_labels.json")

unreal.EditorLoadingAndSavingUtils.load_map("/Game/Grimoire/Maps/L_OpenBeta")
wpbl = unreal.WorldPartitionBlueprintLibrary
descs = wpbl.get_actor_descs()
descs = descs[1] if isinstance(descs, tuple) else descs
wpbl.load_actors([d.guid for d in descs])
rows, groups = [], defaultdict(list)
for a in unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors():
    if not a:
        continue
    cls = a.get_class().get_name()
    folder = str(a.get_folder_path())
    lab = a.get_actor_label()
    tags = [str(t) for t in a.tags]
    if cls == "GrimDevLabel":
        r = {"label": lab, "folder": folder, "tags": tags, "title": str(a.get_editor_property("title")), "body": str(a.get_editor_property("body"))[:80],
             "section": a.get_editor_property("section_label"), "max_m": round(a.get_editor_property("max_visible_distance") / 100), "scale": a.get_editor_property("world_scale"),
             "loc": [round(v) for v in (a.get_actor_location().x, a.get_actor_location().y, a.get_actor_location().z)]}
    elif "공사" in lab or "Construction" in lab or "Fence" in folder or "UnderConstruction" in folder or folder.startswith("DevLabels"):
        r = {"label": lab, "folder": folder, "tags": tags, "class": cls}
    else:
        continue
    rows.append(r)
    groups[(cls, folder.split("/")[0] + "/" + (folder.split("/")[1] if "/" in folder else ""))].append(lab)
os.makedirs(os.path.dirname(OUT), exist_ok=True)
json.dump(rows, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
for (cls, f), labs in sorted(groups.items()):
    unreal.log(f"dev_labels: {cls} | {f} | {len(labs)} | {labs[:4]}")
unreal.log(f"dev_labels: 끝 {len(rows)}")
