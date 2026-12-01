# 탑 600 m 안 블록아웃 소품 덮어쓰기(아트 톤 2차 5단계, 2026-12-01 — docs/art/art-tone-pass2.md 「5」).
# 레벨 디자인 3차 꾸밈(Scripts/Terrain/ld3_dress.py)은 수레 · 그루터기 · 울타리 · 건초 · 장작 · 옛 야영지 · 표지판을 엔진 기본 도형 폴리지(FT_Block_*)로 놓았다.
# 멀리서 회색 상자처럼 떠 보여(나무틀 가로대 등) 탑 둘레 첫 인상을 깎는다. 원본(ld3_dress)은 그대로 두고, 이 덮어쓰기 단계가 탑 600 m 안 것만:
#   - 무리(4 m 로 이은 인스턴스)를 종류로 가려 → 장작 = 키트 장작 더미, 옛 야영지 = 통나무 의자 + 이불 말이, 나머지(수레 · 그루터기 · 울타리 · 건초 · 표지판)는 뺀다.
#   - 뺀 무리 목록을 tower_block_override.json 에 적는다(같은 자리 다시 놓기 · 되돌리기용). 다시 돌려도 같은 결과(이미 뺀 뒤에는 json 의 대체 소품만 다시 놓는다).
#   UnrealEditor-Cmd.exe Grimoire.uproject -run=pythonscript -script="<경로>\Scripts\Environment\tower_block_override.py" -unattended -nop4 -nosplash -nullrhi
#   GRIM_BLOCK_REVERT=1 이면 대체 소품을 지우고 json 의 인스턴스를 폴리지로 되살린다.
import json
import math
import os
from collections import Counter

import unreal

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
JSON = os.path.join(HERE, "tower_block_override.json")
REVERT = os.environ.get("GRIM_BLOCK_REVERT") == "1"
RADIUS = 60000.0
LINK = 400.0
TAG = "TowerBlockOverride"
FT_DIR = "/Game/Grimoire/Terrain/Dress"
MESH = "/Game/Grimoire/Environment/Tower2/{0}/StaticMeshes/{0}"


def log(msg):
    unreal.log(f"block_override: {msg}")


unreal.EditorLoadingAndSavingUtils.load_map("/Game/Grimoire/Maps/L_OpenBeta")
world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
subsys = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
wpbl = unreal.WorldPartitionBlueprintLibrary
d = wpbl.get_actor_descs()
wpbl.load_actors([x.guid for x in (d[1] if isinstance(d, tuple) else d)])
actors = subsys.get_all_level_actors()
eal = unreal.EditorAssetLibrary
fts = {}
for p in eal.list_assets(FT_DIR, recursive=False, include_folder=False):
    n = p.split("/")[-1].split(".")[0]
    if n.startswith("FT_Block_"):
        fts[n] = eal.load_asset(p)


def key(ft):
    return ft.get_editor_property("mesh").get_path_name(), [m.get_path_name() for m in (ft.get_editor_property("override_materials") or []) if m]


def instances(ft):
    mesh_path, mats = key(ft)
    out = []
    for a in actors:
        if a.get_class().get_name() != "InstancedFoliageActor":
            continue
        for c in a.get_components_by_class(unreal.InstancedStaticMeshComponent):
            m = c.get_editor_property("static_mesh")
            if m is None or m.get_path_name() != mesh_path or [x.get_path_name() for x in (c.get_editor_property("override_materials") or []) if x] != mats:
                continue
            out += [c.get_instance_transform(i, True) for i in range(c.get_instance_count())]
    return out


def tf_json(t):
    r = t.rotation.rotator()
    return [t.translation.x, t.translation.y, t.translation.z, r.roll, r.pitch, r.yaw, t.scale3d.x, t.scale3d.y, t.scale3d.z]


def tf_from(v):
    return unreal.Transform(unreal.Vector(v[0], v[1], v[2]), unreal.Rotator(v[3], v[4], v[5]), unreal.Vector(v[6], v[7], v[8]))


# 지난 대체 소품 걷기
old_files = []
for a in [a for a in actors if a.actor_has_tag(TAG)]:
    pkg = a.get_package().get_name()
    if pkg.startswith("/Game/__ExternalActors__/"):
        old_files.append(os.path.join(ROOT, "Content", *pkg[len("/Game/"):].split("/")) + ".uasset")
    subsys.destroy_actor(a)

prev = json.load(open(JSON, encoding="utf-8")) if os.path.exists(JSON) else {"clusters": []}
if REVERT:
    by_ft = {}
    for c in prev["clusters"]:
        for ft, v in c["instances"]:
            by_ft.setdefault(ft, []).append(tf_from(v))
    for ft, tfs in by_ft.items():
        unreal.InstancedFoliageActor.add_instances(world, fts[ft], tfs)
    os.remove(JSON)
    log(f"되살림 {sum(len(v) for v in by_ft.values())}")
else:
    # 600 m 안 인스턴스 → 무리
    pts = []
    keep = {}
    for n, ft in fts.items():
        tfs = instances(ft)
        inside = [t for t in tfs if math.hypot(t.translation.x, t.translation.y) < RADIUS]
        keep[n] = [t for t in tfs if math.hypot(t.translation.x, t.translation.y) >= RADIUS]
        pts += [(n, t) for t in inside]
    parent = list(range(len(pts)))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i
    for i in range(len(pts)):
        for j in range(i + 1, len(pts)):
            a, b = pts[i][1].translation, pts[j][1].translation
            if (a.x - b.x) ** 2 + (a.y - b.y) ** 2 < LINK ** 2:
                parent[find(i)] = find(j)
    groups = {}
    for i in range(len(pts)):
        groups.setdefault(find(i), []).append(i)
    clusters = list(prev["clusters"])
    for g in groups.values():
        kinds = Counter(pts[i][0] for i in g)
        cx = sum(pts[i][1].translation.x for i in g) / len(g)
        cy = sum(pts[i][1].translation.y for i in g) / len(g)
        if kinds["FT_Block_Hay"]:
            kind = "hay"
        elif kinds["FT_Block_BarkCyl"] >= 4 and not kinds["FT_Block_Sack"]:
            kind = "firewood"
        elif kinds["FT_Block_BarkCyl"] and kinds["FT_Block_Sack"]:
            kind = "old_camp"
        elif kinds["FT_Block_BarkCyl"] or kinds["FT_Block_Mushroom"] or kinds["FT_Block_Bark"]:
            kind = "stump"
        elif kinds["FT_Block_WoodCyl"] or kinds["FT_Block_Shard"]:
            kind = "cart"
        elif kinds["FT_Block_Stone"] or kinds["FT_Block_Bone"]:
            kind = "stones"
        else:
            kind = "fence_or_sign"
        clusters.append({"kind": kind, "x": round(cx), "y": round(cy), "n": len(g), "instances": [[pts[i][0], tf_json(pts[i][1])] for i in g]})
    # 걷기: 600 m 밖 것만 남긴다
    removed = 0
    for n, ft in fts.items():
        before = len(instances(ft))
        if before == len(keep[n]):
            continue
        unreal.InstancedFoliageActor.remove_all_instances(world, ft)
        if keep[n]:
            unreal.InstancedFoliageActor.add_instances(world, ft, keep[n])
        removed += before - len(keep[n])
    json.dump({"radius_cm": RADIUS, "clusters": clusters}, open(JSON, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    log(f"뺌 {removed} 인스턴스 · 무리 {len(clusters)} — {Counter(c['kind'] for c in clusters)}")

    def ground(x, y):
        hit = unreal.SystemLibrary.line_trace_single(world, unreal.Vector(x, y, 60000), unreal.Vector(x, y, -60000), unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, False, [], unreal.DrawDebugTrace.NONE, True)
        t = hit.to_tuple()
        return t[4].z if t[0] else 0.0

    def place(name, x, y, yaw):
        mesh = unreal.load_asset(MESH.format(name))
        if mesh is None:
            log(f"경고: 메시 없음 {name}")
            return
        a = subsys.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(x, y, ground(x, y) - 3), unreal.Rotator(0, 0, yaw))
        a.static_mesh_component.set_static_mesh(mesh)
        a.set_actor_label(f"TowerBlock_{name}")
        a.set_folder_path("Environment/TowerBlockOverride")
        a.set_editor_property("tags", [unreal.Name(TAG)])
    placed = 0
    for c in clusters:
        yaw = (c["x"] * 7 + c["y"] * 3) % 360
        if c["kind"] == "firewood":
            place("SM_Tower2_Woodpile", c["x"], c["y"], yaw)
            placed += 1
        elif c["kind"] == "old_camp":
            place("SM_Camp_LogSeat_0", c["x"], c["y"], yaw)
            place("SM_Camp_Bedroll", c["x"] + 160, c["y"] + 60, yaw + 30)
            placed += 2
    log(f"대체 소품 {placed}")
if not unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True):
    raise RuntimeError("저장 실패")
gone = sum(1 for p in old_files if os.path.exists(p) and (os.remove(p) or True))
log(f"지난 외부 액터 파일 {gone} 지움 · 끝")
