# 탑 구역 숨은 충돌 상자 훑기(12-10 — docs/dev/tower-poi.md#orphans): L_OpenBeta 에서 tower_art_dress.py 가 놓은
# 숨은 충돌 상자(태그 TowerArt · 폴더 TowerArt/Collision)를 모두 찾아, 덮는 메시가 아직 있는지 표로 남긴다.
#
#   UnrealEditor-Cmd.exe Grimoire.uproject -run=pythonscript -script="<경로>\Scripts\LevelDesign\tower_art_orphans.py" -unattended -nop4 -nosplash -nullrhi
#   기본은 읽기만. GRIM_ORPHANS_APPLY=1 이면 아래 둘을 지운다(맵 저장 + 외부 액터 파일 정리 — 되돌리기는 git):
#   ① 고아: 상자 둘레에 보이는 메시가 하나도 없는 숨은 상자
#   ② 탑 문턱 흥미지점(tower_poi_place.py — 라벨 TowerPoi_<POI>_*)이 다시 지은 POI 의 옛 그릇 · 돌무더기 메시(TowerArt/Yard/POI)와 그 숨은 상자
#      — tower_art_dress.py 는 이제 그 자리에 둘을 다시 놓지 않는다
#   결과: Saved/TowerPoi/tower_art_orphans.md · .json
#   GRIM_ORPHANS_EXPECT_NONE=1: 확인용 — 다시 지은 POI 의 옛 상자 · 메시가 하나라도 있으면 「다시 생김」으로 적는다(두 아트 스크립트를 저장 없이 돌린 뒤)
import json
import os

import unreal

MAP_PATH = "/Game/Grimoire/Maps/L_OpenBeta"
APPLY = os.environ.get("GRIM_ORPHANS_APPLY") == "1"
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
OUT = os.path.join(ROOT, "Saved", "TowerPoi")
TAG_OUT = os.environ.get("GRIM_ORPHANS_OUT", "tower_art_orphans")
YARD_POIS = {"Poi_Yard_Brazier": "TA_Tower_Brazier", "Poi_Yard_Cairn": "TA_Tower_Cairn"}
NEAR_SLACK = 100.0          # 상자 가장자리에서 이만큼(cm) 안에 가운데가 있는 메시를 「덮는 메시」로 본다
BIG_MESH = 3000.0           # 상자 가운데가 그 안에 드는 큰 메시(탑 몸 등)는 반크기 이 값(cm)까지만 덮는 것으로 친다


def log(msg):
    unreal.log(f"tower_art_orphans: {msg}")


# GRIM_ORPHANS_NOLOAD=1: 이미 열린(저장 안 한) 맵을 그대로 본다 — tower_art_orphans_verify.py 가 아트 스크립트를 저장 없이 돌린 뒤
if os.environ.get("GRIM_ORPHANS_NOLOAD") != "1" and not unreal.EditorLoadingAndSavingUtils.load_map(MAP_PATH):
    raise RuntimeError("맵을 못 열었다")
subsys = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
# 월드 파티션: 늘 로드되는 것(TowerArt)만 아니라 모든 액터를 올린다 — 안 올리면 탑 문턱 흥미지점 액터가 안 보여 「다시 지은 POI」를 못 알아챈다(12-10 첫 판)
wpbl = unreal.WorldPartitionBlueprintLibrary
descs = wpbl.get_actor_descs()
wpbl.load_actors([d.guid for d in (descs[1] if isinstance(descs, tuple) else descs)])
actors = subsys.get_all_level_actors()


def mesh_path(a):
    m = a.static_mesh_component.static_mesh if isinstance(a, unreal.StaticMeshActor) else None
    return m.get_path_name() if m else ""


def bounds(a):
    o, e = a.get_actor_bounds(False)
    return o, e


def is_block(a):
    return (isinstance(a, unreal.StaticMeshActor) and a.actor_has_tag("TowerArt")
            and str(a.get_folder_path()).startswith("TowerArt/Collision"))


def visible_mesh(a):
    if not isinstance(a, unreal.StaticMeshActor) or a.is_hidden_ed() or a.get_editor_property("hidden"):
        return False
    path = mesh_path(a)
    return bool(path) and not path.startswith("/Engine/BasicShapes/")


blocks = [a for a in actors if is_block(a)]
meshes = [a for a in actors if visible_mesh(a)]
rebuilt = {name for name in YARD_POIS if any(a.get_actor_label().startswith(f"TowerPoi_{name}_") for a in actors)}
log(f"숨은 상자 {len(blocks)} · 보이는 메시 {len(meshes)} · 다시 지은 POI {sorted(rebuilt)}")

rows, doomed = [], []
for b in sorted(blocks, key=lambda x: x.get_actor_label()):
    bo, be = bounds(b)
    cover = []
    for m in meshes:
        mo, me = bounds(m)
        dx, dy = abs(mo.x - bo.x), abs(mo.y - bo.y)
        near = dx <= be.x + NEAR_SLACK and dy <= be.y + NEAR_SLACK
        inside = (abs(bo.x - mo.x) <= me.x and abs(bo.y - mo.y) <= me.y and abs(bo.z - mo.z) <= me.z + be.z
                  and max(me.x, me.y) <= BIG_MESH)
        if near or inside:
            cover.append((dx * dx + dy * dy, m))
    cover.sort(key=lambda t: t[0])
    label = b.get_actor_label()
    poi = label[len("TA_Block_"):] if label.startswith("TA_Block_") else ""
    if poi in rebuilt:
        verdict = "다시 지은 POI — 옛 메시와 함께 지움"
    elif not cover:
        verdict = "고아 — 지움"
    else:
        verdict = "덮는 메시 있음 — 둠"
    profile = str(b.static_mesh_component.get_collision_profile_name())
    rows.append({
        "label": label, "name": b.get_name(), "loc": [round(bo.x), round(bo.y), round(bo.z)],
        "size_cm": [round(be.x * 2), round(be.y * 2), round(be.z * 2)], "profile": profile,
        "hidden_in_game": bool(b.get_editor_property("hidden")),
        "covers": [f"{m.get_actor_label()} ({mesh_path(m).split('/')[-1].split('.')[0]})" for _, m in cover[:3]],
        "verdict": verdict,
    })
    if verdict.endswith("지움"):
        doomed.append(b)

# 다시 지은 POI 의 옛 메시(그릇 · 돌무더기)
old_meshes = []
for name in sorted(rebuilt):
    for a in actors:
        if isinstance(a, unreal.StaticMeshActor) and a.get_actor_label().startswith(YARD_POIS[name]) and a.actor_has_tag("TowerArt"):
            o, e = bounds(a)
            old_meshes.append({"poi": name, "label": a.get_actor_label(), "name": a.get_name(), "loc": [round(o.x), round(o.y), round(o.z)],
                               "mesh": mesh_path(a).split("/")[-1].split(".")[0], "verdict": "다시 지은 POI — 지움"})
            doomed.append(a)

if os.environ.get("GRIM_ORPHANS_EXPECT_NONE") == "1":
    again = [r["label"] for r in rows if r["verdict"].startswith("다시 지은")] + [m["label"] for m in old_meshes]
    log(f"확인: 다시 지은 POI 의 옛 상자 · 메시 {len(again)} {'— 다시 생김 ' + str(again) if again else '— 안 생김(통과)'}")

os.makedirs(OUT, exist_ok=True)
with open(os.path.join(OUT, TAG_OUT + ".json"), "w", encoding="utf-8") as f:
    json.dump({"apply": APPLY, "rebuilt": sorted(rebuilt), "blocks": rows, "old_meshes": old_meshes}, f, ensure_ascii=False, indent=1)
lines = ["| 숨은 상자 | 자리(cm) | 크기(cm) | 충돌 | 덮는 메시(가까운 셋) | 판정 |", "|---|---|---|---|---|---|"]
for r in rows:
    lines.append(f"| `{r['label']}` | {r['loc'][0]}, {r['loc'][1]} | {' × '.join(str(v) for v in r['size_cm'])} | {r['profile']} | "
                 f"{' · '.join(r['covers']) or '—'} | {r['verdict']} |")
for m in old_meshes:
    lines.append(f"| `{m['label']}`(메시 {m['mesh']}) | {m['loc'][0]}, {m['loc'][1]} | — | — | — | {m['verdict']} |")
with open(os.path.join(OUT, TAG_OUT + ".md"), "w", encoding="utf-8") as f:
    f.write("\n".join(lines) + "\n")
for line in lines[2:]:
    log(line)

if APPLY and doomed:
    files = []
    for a in doomed:
        package = a.get_package().get_name()
        if package.startswith("/Game/__ExternalActors__/"):
            files.append(os.path.join(ROOT, "Content", *package[len("/Game/"):].split("/")) + ".uasset")
        log(f"지움 {a.get_actor_label()} ({a.get_name()})")
        subsys.destroy_actor(a)
    if not unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True):
        raise RuntimeError("저장 실패")
    gone = sum(1 for p in files if os.path.exists(p) and (os.remove(p) or True))
    log(f"지운 액터 {len(doomed)} · 외부 액터 파일 정리 {gone}")
log("끝")
