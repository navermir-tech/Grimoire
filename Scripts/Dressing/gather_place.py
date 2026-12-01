# 첫 얻는 곳 배치(Q335 ① · Q336, 2026-12-01 — docs/spec/items-sources.md) — L_OpenBeta 마탑 구간.
# 금 간 항아리(D07) 12 · 들벌 둥지(D14) 3 = 반응 소품, 허브 18 · 마나초 8 · 수초 12 · 제멋대로 자란 밀 6(D12) · 야생 깨움콩 덤불 6(D34) · 소금 바위 6(D35) = 채집 셀 점.
# 레이아웃의 자리(짐수레 · 사당 · 폐허 · 벌 POI · 물가 · 풍차 밀밭 · 작은 농가 · 탑 곶 남서 바닷가) 둘레에서 시드 고정으로 고른다. 다시 돌리면 지난번 것(태그 GatherDress)을 걷고 같은 자리에.
# meadow_place.py(태그 MeadowDress)와 따로 — 서로의 것을 걷지 않는다.
#
#   & "C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe" "$PWD\Grimoire.uproject" `
#     -run=pythonscript -script="$PWD\Scripts\Dressing\gather_place.py" -unattended -nop4 -nosplash -AllowCommandletRendering
#   GRIM_GATHER_DRY=1 이면 자리만 고르고(맵을 바꾸지 않는다) Saved/GatherPlace/report.json 에 적는다 — 맵 담당 세션에 넘길 좌표.
import json
import math
import os
import random
import sys

sys.dont_write_bytecode = True
import unreal  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(HERE, "..", "Terrain"))
import landmark_greybox  # noqa: E402

MAP_PATH = "/Game/Grimoire/Maps/L_OpenBeta"
LAYOUT_PATH = os.path.join(HERE, "..", "Terrain", "openbeta_layout.json")
TAG = "GatherDress"
SEED = 20261201
DRY = os.environ.get("GRIM_GATHER_DRY") == "1"
TOWER_KEEP_OUT = 240.0      # m — 탑 앞마당 · 튜토리얼 동선(사과나무 셋은 따로)
CELL = 256.0                # 채집 셀 한 변(m) — meadow_place 와 같다

lib = unreal.GrimTerrainEditorLibrary
actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
rng = random.Random(SEED)
report = {"counts": {}, "placed": []}


def log(msg):
    unreal.log(f"gather_place: {msg}")


def first_out(result):
    if isinstance(result, tuple):
        if not result[0]:
            raise RuntimeError("C++ 호출 실패(LogGrimTerrain)")
        return result[1]
    if result is None or result is False:
        raise RuntimeError("C++ 호출 실패(LogGrimTerrain)")
    return result


layout = first_out(lib.load_layout_from_json(LAYOUT_PATH))
first_out(lib.generate_terrain(layout))
with open(LAYOUT_PATH, encoding="utf-8") as f:
    raw = json.load(f)
origin = raw["WorldOrigin"]
sector = raw["Analysis"]["Sector"]["Polygon"]
tower = raw["TowerHill"]["Center"]
POI = {p["Name"]: (p["Center"]["X"], p["Center"]["Y"]) for p in raw.get("Pois", [])}
POND = {p["Name"]: p for p in raw["Ponds"]}
CREEK = {c["Name"]: c for c in raw["Creeks"]}


def m2w(u, v):
    return (v - origin["Y"]) * 100.0, (u - origin["X"]) * 100.0


def w2m(x, y):
    return y / 100.0 + origin["X"], x / 100.0 + origin["Y"]


def ground(u, v):
    x, y = m2w(u, v)
    return lib.get_ground_height(x, y)


def slope(u, v):
    x, y = m2w(u, v)
    return lib.get_slope_degrees(x, y)


def seg(u, v, pts):
    return min(landmark_greybox._segment_distance(u, v, pts[i]["X"], pts[i]["Y"], pts[i + 1]["X"], pts[i + 1]["Y"]) for i in range(len(pts) - 1))


def path_edge(u, v):
    return min(seg(u, v, p["Points"]) - p["Width"] / 2 for p in raw["Paths"])


def water_edge(u, v):
    """물가(개울 · 연못 물 가장자리)까지 m — 물 안이면 음수"""
    best = 1e9
    for c in raw["Creeks"]:
        best = min(best, seg(u, v, c["Points"]) - c["Width"] / 2)
    for p in raw["Ponds"]:
        best = min(best, math.hypot(u - p["Center"]["X"], v - p["Center"]["Y"]) - p["Radius"])
    return best


def base_ok(u, v, low_ok=False):
    if not landmark_greybox.point_in_polygon(u, v, sector) or math.hypot(u - tower["X"], v - tower["Y"]) < TOWER_KEEP_OUT:
        return False
    h = ground(u, v)
    if h < (40.0 if low_ok else 400.0):
        return False
    if path_edge(u, v) < 2.5:
        return False
    if any(math.hypot(u - l["Center"]["X"], v - l["Center"]["Y"]) < 25 for l in raw.get("Landmarks", [])):
        return False
    return all(math.hypot(u - s["Center"]["X"], v - s["Center"]["Y"]) >= s["Radius"] + 4 for s in raw.get("BaseSites", []))


class Grid:
    def __init__(self, size=20.0):
        self.size, self.cells = size, {}

    def add(self, u, v, r=0.0, data=None):
        self.cells.setdefault((int(u // self.size), int(v // self.size)), []).append((u, v, r, data))

    def near(self, u, v, radius):
        k = int(math.ceil(radius / self.size))
        cu, cv = int(u // self.size), int(v // self.size)
        for i in range(cu - k, cu + k + 1):
            for j in range(cv - k, cv + k + 1):
                for item in self.cells.get((i, j), ()):
                    if math.hypot(item[0] - u, item[1] - v) <= radius + item[2]:
                        yield item

    def any_near(self, u, v, radius):
        return next(self.near(u, v, radius), None) is not None


# ───── 맵 · 이미 있는 것 ─────
if not unreal.EditorLoadingAndSavingUtils.load_map(MAP_PATH):
    raise RuntimeError(f"맵을 열지 못했다: {MAP_PATH}")
world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
wpbl = unreal.WorldPartitionBlueprintLibrary
descs = wpbl.get_actor_descs()
descs = descs[1] if isinstance(descs, tuple) else descs
wpbl.load_actors([d.guid for d in descs])

old_files = []
if not DRY:
    for a in [a for a in actors.get_all_level_actors() if a.actor_has_tag(TAG)]:
        package = a.get_package().get_name()
        if package.startswith("/Game/__ExternalActors__/"):
            old_files.append(os.path.join(ROOT, "Content", *package[len("/Game/"):].split("/")) + ".uasset")
        actors.destroy_actor(a)
    log(f"지난 {TAG} 액터 {len(old_files)}개 걷음")

trees, rocks, placed = Grid(30.0), Grid(10.0), Grid(20.0)
for ifa in [a for a in actors.get_all_level_actors() if isinstance(a, unreal.InstancedFoliageActor)]:
    for comp in ifa.get_components_by_class(unreal.InstancedStaticMeshComponent):
        mesh = comp.get_editor_property("static_mesh")
        name = mesh.get_name() if mesh else ""
        is_tree = name.startswith("SM_Tree_") or "Oak" in name or "GrimOak" in name
        is_rock = name.startswith("SM_Stone_") or "Boulder" in name or "Trunk" in name or name in ("Cube", "Cylinder", "Sphere", "Cone")
        if not (is_tree or is_rock):
            continue
        for i in range(comp.get_instance_count()):
            t = comp.get_instance_transform(i, True)
            t = t[1] if isinstance(t, tuple) else t
            u, v = w2m(t.translation.x, t.translation.y)
            if not landmark_greybox.point_in_polygon(u, v, sector):
                continue
            if is_tree:
                trees.add(u, v, 0.0, t.scale3d.z)
            else:
                rocks.add(u, v, max(0.4, t.scale3d.x * (0.9 if "Small" in name or "Pebble" in name else 2.0)), name)
# 놓인 액터(사과나무 · 꾸밈 소품 · 채집 셀 점)와 겹치지 않게
for a in actors.get_all_level_actors():
    if a.actor_has_tag("MeadowDress") or a.actor_has_tag("GrimAppleTree"):
        loc = a.get_actor_location()
        u, v = w2m(loc.x, loc.y)
        placed.add(u, v, 2.0 if a.actor_has_tag("GrimAppleTree") else 1.0, "old")
log(f"나무 {sum(len(c) for c in trees.cells.values())} · 바위 {sum(len(c) for c in rocks.cells.values())} · 놓인 것 {sum(len(c) for c in placed.cells.values())}")


def free(u, v, r=2.0, tree_margin=1.5):
    return not placed.any_near(u, v, r) and not rocks.any_near(u, v, 1.0) and not trees.any_near(u, v, tree_margin)


def ring_points(cu, cv, r0, r1, seed, n=400):
    r = random.Random(SEED + seed)
    for _ in range(n):
        a, d = r.uniform(0, math.tau), r.uniform(r0, r1)
        yield cu + d * math.cos(a), cv + d * math.sin(a)


points = []     # (kind, u, v, yaw, scale, z_off_cm)
props = []      # (prop_id, u, v, yaw, scale, z_off_cm, label)


def take(kind, anchors, count, test, spacing, scale=(0.9, 1.1), z_off=0.0, prop=False, r=2.0, seed=0):
    """anchors = [(u, v, r0, r1, n)] — 앵커마다 n 개씩, 모자라면 다음 앵커가 채운다"""
    got = 0
    for ai, (au, av, r0, r1, n) in enumerate(anchors):
        mine = 0
        for u, v in ring_points(au, av, r0, r1, seed * 100 + ai):
            if got >= count or mine >= n:
                break
            if not test(u, v) or not free(u, v, r) or slope(u, v) > 28:
                continue
            same = [(p[1], p[2]) for p in points if p[0] == kind] + [(p[1], p[2]) for p in props if p[0] == kind]
            if any(math.hypot(u - a, v - b) < spacing for a, b in same):
                continue
            entry = (kind, u, v, rng.uniform(0, 360), rng.uniform(*scale), z_off)
            (props if prop else points).append(entry + ((f"Gather_{kind}_{got:02d}",) if prop else ()))
            placed.add(u, v, r, kind)
            got += 1
            mine += 1
    report["counts"][kind] = got
    if got < count:
        log(f"경고: {kind} {got}/{count} 만 놓음")


dry_land = lambda u, v: base_ok(u, v) and water_edge(u, v) > 4          # noqa: E731
# D07 금 간 항아리 12 — 짐수레 · 사당 · 폐허 · 방앗간 오두막 둘레(스펙: 짐수레 · 사당 · 폐허 둘레)
take("D07_CrackedPot", [(*POI["Poi_Meadow_Cart"], 4, 12, 3), (*POI["Poi_Road_Shrine"], 3, 10, 2), (*POI["Poi_Float_Ruin"], 6, 16, 2),
                        (*POI["Poi_Windmill_Hut"], 6, 16, 3), (*POI["Poi_Beacon_Chest"], 6, 16, 2)],
     12, dry_land, 2.5, scale=(0.95, 1.1), prop=True, r=1.2, seed=1)
# D12 허브 18 — 탑 연못 동쪽 허브 POI 6 + 구간의 나무 그늘(줄기 2~6 m) 12
tree_list = [item for cell in trees.cells.values() for item in cell]
random.Random(SEED + 3).shuffle(tree_list)
shade = []
for tu, tv, _, _ in tree_list:
    if len(shade) >= 60:
        break
    if base_ok(tu, tv) and water_edge(tu, tv) > 6:
        shade.append((tu, tv, 2.0, 6.0, 1))
herb_poi = POI["Poi_PondEast_Herbs"]
take("D12_Herb", [(*herb_poi, 2, 16, 6)] + shade, 18,
     lambda u, v: dry_land(u, v) and (trees.any_near(u, v, 7.0) or math.hypot(u - herb_poi[0], v - herb_poi[1]) < 17), 4, seed=2)
# D12 마나초 8 — 탑 서쪽 연못 둘레 · 탑 개울(물가 2~10 m)
pond = POND["Pond_TowerWest"]
brook = CREEK["Creek_TowerBrook"]["Points"]
near_water = lambda lo, hi: (lambda u, v: base_ok(u, v, low_ok=True) and lo <= water_edge(u, v) <= hi)   # noqa: E731
take("D12_Managrass", [(pond["Center"]["X"], pond["Center"]["Y"], pond["Radius"] + 2, pond["Radius"] + 10, 4)]
     + [(p["X"], p["Y"], 3, 12, 1) for p in brook[::3]], 8, near_water(2.0, 10.0), 8, scale=(0.8, 1.0), seed=4)
# D12 수초 12 — 갈대 POI · 같은 연못 · 탑 개울 물가(가장자리 0~2.5 m)
take("D12_Waterweed", [(*POI["Poi_Pond_Reeds"], 2, 14, 4), (pond["Center"]["X"], pond["Center"]["Y"], pond["Radius"] - 1, pond["Radius"] + 3, 4)]
     + [(p["X"], p["Y"], 0, 6, 1) for p in brook[1::3]], 12, near_water(-0.5, 2.5), 6, scale=(0.7, 0.9), seed=5)
# 작은 농가 · 풍차 농가 — 사과나무 농가 자리와 같은 곳(SF · F)
small_farm = (1205.0, 575.0)
take("D12_Grain", [(*POI["Poi_Windmill_Field"], 14, 26, 4), (*small_farm, 6, 18, 2)], 6, dry_land, 5, scale=(0.9, 1.15), seed=6)
take("D34_WakeBeanBush", [(*small_farm, 6, 20, 2), (*POI["Poi_Windmill_Hut"], 8, 18, 2), (*POI["Poi_Windmill_Field"], 18, 30, 2)],
     6, dry_land, 6, scale=(0.45, 0.6), seed=7)
# D35 소금 바위 6 — 탑 곶 남서 바닷가(땅 0.4~4.5 m — 물 바로 위 갯바위)
coast = lambda u, v: landmark_greybox.point_in_polygon(u, v, sector) and 40.0 <= ground(u, v) <= 450.0 and path_edge(u, v) > 2   # noqa: E731
take("D35_SaltRock", [(900.0, 250.0, 0, 70, 3), (840.0, 270.0, 0, 70, 3), (960.0, 240.0, 0, 70, 3)], 6, coast, 6, scale=(0.35, 0.55), z_off=-8.0, seed=8)
# D14 들벌 둥지 3 — 벌 POI 둘레의 큰 나무 줄기(높이 1.8 m, 줄기에서 0.7 m)
bee = POI["Poi_Meadow_Bees"]
nests = 0
for tu, tv, _, sz in sorted(trees.near(bee[0], bee[1], 140.0), key=lambda t: math.hypot(t[0] - bee[0], t[1] - bee[1])):
    if nests >= 3:
        break
    if any(math.hypot(tu - p[1], tv - p[2]) < 25 for p in props if p[0] == "D14_BeeNest") or not base_ok(tu, tv):
        continue
    a = rng.uniform(0, math.tau)
    props.append(("D14_BeeNest", tu + 0.7 * math.cos(a), tv + 0.7 * math.sin(a), math.degrees(a), 1.0, 180.0, f"Gather_D14_BeeNest_{nests:02d}"))
    nests += 1
report["counts"]["D14_BeeNest"] = nests

# ───── 놓기 ─────
for prop_id, u, v, yaw, scale, z_off, label in props:
    x, y = m2w(u, v)
    z = ground(u, v) + z_off
    report["placed"].append({"id": prop_id, "label": label, "u": round(u, 1), "v": round(v, 1), "x": round(x), "y": round(y), "z": round(z), "yaw": round(yaw), "scale": round(scale, 2)})
    if DRY:
        continue
    actor = actors.spawn_actor_from_class(unreal.GrimReactiveProp, unreal.Vector(x, y, z), unreal.Rotator(0, 0, yaw))
    actor.set_editor_property("prop_id", prop_id)
    actor.set_actor_scale3d(unreal.Vector(scale, scale, scale))
    actor.set_actor_label(label)
    actor.set_folder_path(f"GatherDress/{prop_id}")
    actor.set_editor_property("tags", [unreal.Name(TAG), unreal.Name(f"{TAG}.{prop_id.split('_')[0]}")])
cells = {}
xs = [p["X"] for p in sector]
ys = [p["Y"] for p in sector]
for kind, u, v, yaw, scale, z_off in points:
    key = (int((u - min(xs)) // CELL), int((v - min(ys)) // CELL))
    x, y = m2w(u, v)
    z = ground(u, v) + z_off
    report["placed"].append({"id": kind, "cell": f"{key[0]}_{key[1]}", "u": round(u, 1), "v": round(v, 1), "x": round(x), "y": round(y), "z": round(z), "yaw": round(yaw), "scale": round(scale, 2)})
    if not DRY:
        t = unreal.Transform(unreal.Vector(x, y, z), unreal.Rotator(0, 0, yaw), unreal.Vector(scale, scale, scale))
        cells.setdefault(key, []).append(unreal.GrimHarvestPoint(kind=kind, transform=t))
for (cu, cv), pts in sorted(cells.items()):
    u = min(xs) + (cu + 0.5) * CELL
    v = min(ys) + (cv + 0.5) * CELL
    x, y = m2w(u, v)
    cell = actors.spawn_actor_from_class(unreal.GrimHarvestCell, unreal.Vector(x, y, ground(u, v)), unreal.Rotator(0, 0, 0))
    cell.set_editor_property("points", pts)
    cell.set_actor_label(f"Gather_HarvestCell_{cu}_{cv}")
    cell.set_folder_path("GatherDress/HarvestCells")
    cell.set_editor_property("tags", [unreal.Name(TAG), unreal.Name(f"{TAG}.Cell")])
    cell.set_editor_property("is_spatially_loaded", False)
report["counts"]["cells"] = len(cells)

if not DRY:
    if not unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True):
        raise RuntimeError("저장 실패")
    for path in old_files:
        if os.path.exists(path):
            os.remove(path)
out_dir = os.path.join(ROOT, "Saved", "GatherPlace")
os.makedirs(out_dir, exist_ok=True)
with open(os.path.join(out_dir, "report.json"), "w", encoding="utf-8") as f:
    json.dump(report, f, ensure_ascii=False, indent=1)
log(("(자리만 — 맵 안 바꿈) " if DRY else "") + "개수 " + ", ".join(f"{k}={v}" for k, v in sorted(report["counts"].items())))
