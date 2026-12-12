# 탑 문턱 묶음 블록아웃 — L_OpenBeta 에 흥미지점 넷의 덩어리 · 놀이 사물을 놓는다(docs/dev/tower-poi.md, 설계 정본 tower_poi.json).
#
#   UnrealEditor-Cmd.exe Grimoire.uproject -run=pythonscript -script="<경로>\Scripts\LevelDesign\tower_poi_place.py" -unattended -nop4 -nosplash -AllowCommandletRendering
#   (언리얼은 문지기를 거쳐 띄운다 — Scripts/LevelDesign/run_place.ps1)
#   GRIM_TOWER_POI_REVERT=1 이면 이 스크립트가 놓은 것(태그 TowerPoi)을 걷고, 숨긴 그레이박스 POI 블록을 다시 보이게 하고 끝.
#   GRIM_TOWER_POI_DRY=1 이면 맵을 바꾸지 않고 자리 · 검사만 Saved/TowerPoi/report.json 에 적는다.
#
# 무엇을: 흥미지점마다 그 자리의 그레이박스 POI 블록(landmark_greybox.py 가 놓은 폴더 Poi/<묶음>/<이름>)을 게임에서 숨기고,
#   - 덩어리: 기본 도형(엔진 BasicShapes, 회색) · 탑 둘레 키트(선돌 · 돌무더기) — 정적 · 복제 안 함
#   - 놀이: 반응 소품(AGrimReactiveProp, 표의 PropId) · 문(AGrimDungeonDoor — Lamps 가 모두 타면 Body 가 솟음) · 상자(AGrimChest, Chests.csv 행)
#           · 채집 셀(AGrimHarvestCell, 점) — 모두 처음 휴면인 이미 있는 클래스(C++ 새로 없음)
# 검사: 튜토리얼 표지 둘레 · 길 가장자리 · 가르침 띠 소품과 겹치면 report 의 checks 에 FAIL.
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
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tower_poi_dress  # noqa: E402  — 16차 꾸밈(둘레 지형 · 곳 사이)

MAP_PATH = "/Game/Grimoire/Maps/L_OpenBeta"
if os.path.exists(os.path.join(ROOT, "Saved", "TowerPoi", "HOLD")):     # 잠깐 멈춤(다른 차례가 먼저 — 파일을 지우면 다시 놓는다)
    raise RuntimeError("Saved/TowerPoi/HOLD — 놓기 보류")
TAG = "TowerPoi"
REVERT = os.environ.get("GRIM_TOWER_POI_REVERT") == "1"
DRY = os.environ.get("GRIM_TOWER_POI_DRY") == "1"
DESIGN = json.load(open(os.path.join(HERE, "tower_poi.json"), encoding="utf-8"))
RAW = json.load(open(os.path.join(HERE, "..", "Terrain", "openbeta_layout.json"), encoding="utf-8"))
HIDDEN_JSON = os.path.join(HERE, "tower_poi_hidden.json")
REPORT = os.path.join(ROOT, "Saved", "TowerPoi", "report.json")
K2 = "/Game/Grimoire/Environment/Tower2/{0}/StaticMeshes/{0}"
SHAPES = {"Cube": "/Engine/BasicShapes/Cube", "Sphere": "/Engine/BasicShapes/Sphere", "Cylinder": "/Engine/BasicShapes/Cylinder"}
# 튜토리얼 표지 둘레 비움(cm) — tower_surround_place.py 의 KEEP 과 같다
KEEP = {"Tut_Yard": 600, "Tut_CreatureSpot": 800, "Tut_Campfire": 250, "Tut_CampSite": 300, "Tut_BaseSite": 600}
ORIGIN = RAW["WorldOrigin"]
rng = random.Random(20261209)
report = {"placed": [], "hidden": [], "checks": [], "pois": {}}

actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
eal = unreal.EditorAssetLibrary


def log(msg):
    unreal.log(f"tower_poi_place: {msg}")


def m2w(u, v):
    return (v - ORIGIN["Y"]) * 100.0, (u - ORIGIN["X"]) * 100.0


if not unreal.EditorLoadingAndSavingUtils.load_map(MAP_PATH):
    raise RuntimeError(f"맵을 열지 못했다: {MAP_PATH}")
world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
wpbl = unreal.WorldPartitionBlueprintLibrary
descs = wpbl.get_actor_descs()
descs = descs[1] if isinstance(descs, tuple) else descs
wpbl.load_actors([d.guid for d in descs])
all_actors = actors.get_all_level_actors()
by_label = {a.get_actor_label(): a for a in all_actors}


def set_hidden(a, hidden):
    a.modify()      # 고침 표시 — 없으면 커맨드렛 저장에 숨김이 안 들어간다(tower_surround_place.py 12-01)
    a.set_actor_hidden_in_game(hidden)
    a.set_is_temporarily_hidden_in_editor(hidden)
    a.set_actor_enable_collision(not hidden)


# ───── 지난번 것 걷기 · 숨긴 것 되돌리기 ─────
old_files = []
if not DRY:
    for a in [a for a in all_actors if a.actor_has_tag(TAG)]:
        package = a.get_package().get_name()
        if package.startswith("/Game/__ExternalActors__/"):
            old_files.append(os.path.join(ROOT, "Content", *package[len("/Game/"):].split("/")) + ".uasset")
        actors.destroy_actor(a)
    # 꾸밈 폴리지(이 스크립트 몫 타입 FT_TowerPoi_* 만 — 들판 꾸밈 FT_Meadow_* 등은 건드리지 않는다)
    n_ft = 0
    for asset_path in eal.list_assets(tower_poi_dress.FOL_DIR, False, False):
        ft = unreal.load_asset(asset_path.split(".")[0])
        if ft:
            unreal.InstancedFoliageActor.remove_all_instances(world, ft)
            n_ft += 1
    log(f"꾸밈 폴리지 타입 {n_ft} 인스턴스 걷음")
    hidden_prev = json.load(open(HIDDEN_JSON, encoding="utf-8")) if os.path.exists(HIDDEN_JSON) else []
    for label in hidden_prev:
        if label in by_label:
            set_hidden(by_label[label], False)
    log(f"지난 {TAG} 액터 {len(old_files)}개 걷음 · 숨겼던 {len(hidden_prev)}개 되돌림")
    if REVERT:
        if os.path.exists(HIDDEN_JSON):
            os.remove(HIDDEN_JSON)
        if not unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True):
            raise RuntimeError("저장 실패")
        for path in old_files:
            if os.path.exists(path):
                os.remove(path)
        log("되돌리기 끝")
        raise SystemExit(0)
    all_actors = actors.get_all_level_actors()
    by_label = {a.get_actor_label(): a for a in all_actors}


ground_ref = 5000.0
spawned = []


def ground_at(x, y):
    # 다중 트레이스도 첫 막는 것에서 멈춘다 — 이 스크립트가 놓은 것 · 막은 것(나무 · 소품)을 빼고 다시 쏜다(12-09 「땅 없음 BrazierBase」)
    ignore = list(spawned)
    for _ in range(6):
        hits = unreal.SystemLibrary.line_trace_multi(world, unreal.Vector(x, y, ground_ref + 30000), unreal.Vector(x, y, ground_ref - 30000),
                                                     unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, True, ignore, unreal.DrawDebugTrace.NONE, True)
        blockers = []
        for hit in hits or []:
            t = hit.to_tuple()
            actor = t[9] if len(t) > 9 else None
            if actor and "Landscape" in actor.get_class().get_name():
                return t[4].z
            if actor:
                blockers.append(actor)
        if not blockers:
            return None
        ignore += blockers
    return None


def path_edge_m(u, v):
    best = 1e9
    for p in RAW["Paths"]:
        pts = p["Points"]
        d = min(landmark_greybox._segment_distance(u, v, pts[i]["X"], pts[i]["Y"], pts[i + 1]["X"], pts[i + 1]["Y"]) for i in range(len(pts) - 1))
        best = min(best, d - p["Width"] / 2)
    return best


# 피할 것: 튜토리얼 표지 · 가르침 띠 소품(tower_surround_moved.json 의 이름)
keep = [(by_label[k].get_actor_location(), r) for k, r in KEEP.items() if k in by_label]
teach_names = [k for k in json.load(open(os.path.join(HERE, "..", "Tutorial", "tower_surround_moved.json"), encoding="utf-8")) if not k.startswith("_")]
teach = [by_label[k].get_actor_location() for k in teach_names if k in by_label]
log(f"튜토리얼 표지 {len(keep)} · 가르침 띠 소품 {len(teach)}")


def check(name, x, y, r_cm, on_path_ok=False):
    u, v = y / 100.0 + ORIGIN["X"], x / 100.0 + ORIGIN["Y"]
    why = []
    for loc, kr in keep:
        if math.hypot(loc.x - x, loc.y - y) < kr + r_cm:
            why.append("튜토리얼 표지 둘레")
    for loc in teach:
        if math.hypot(loc.x - x, loc.y - y) < 200 + r_cm:
            why.append("가르침 띠 소품 2 m")
    if not on_path_ok and path_edge_m(u, v) < 1.0 + r_cm / 100.0:
        why.append(f"길 가장자리 {path_edge_m(u, v):.1f} m")
    if why:
        report["checks"].append({"piece": name, "fail": why})
        log(f"FAIL {name}: {', '.join(why)}")


def local(poi, lx, ly):
    """흥미지점 가운데 기준 동(lx) · 북(ly) m → 월드 cm"""
    return m2w(poi["Center"]["X"] + lx, poi["Center"]["Y"] + ly)


def stamp(a, poi, label, folder_extra=""):
    spawned.append(a)
    a.set_actor_label(f"{TAG}_{poi['Name']}_{label}")
    a.set_folder_path(f"{TAG}/{poi['Name']}{folder_extra}")
    tags = [unreal.Name(TAG), unreal.Name(f"{TAG}.{poi['Name']}")]
    a.set_editor_property("tags", tags)
    loc = a.get_actor_location()
    report["placed"].append({"poi": poi["Name"], "label": a.get_actor_label(), "class": a.get_class().get_name(), "x": round(loc.x), "y": round(loc.y), "z": round(loc.z)})
    return a


ENV_MAT = "/Game/Grimoire/Environment/Materials/{0}"
FLOWER_MAT = "/Game/Grimoire/Dressing/Materials/{0}"


def shape(poi, kind, label, lx, ly, sx, sy, sz, z_off=0.0, yaw=0.0, pitch=0.0, sink=0.0, block=True, mat=None):
    """기본 도형 덩어리 — 크기는 m. 바닥(구는 가운데)을 땅에 · sink m 만큼 묻는다"""
    x, y = local(poi, lx, ly)
    g = ground_at(x, y)
    if g is None:
        log(f"경고: 땅 없음 {label}")
        return None
    check(f"{poi['Name']}/{label}", x, y, max(sx, sy) * 50)
    if DRY:
        return None
    zc = g + (sz * 50.0 if kind != "Sphere" else 0.0) + (z_off - sink) * 100.0
    a = actors.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(x, y, zc), unreal.Rotator(roll=0, pitch=pitch, yaw=yaw))
    c = a.static_mesh_component
    c.set_static_mesh(unreal.load_asset(SHAPES[kind]))
    c.set_mobility(unreal.ComponentMobility.STATIC)
    c.set_collision_profile_name("BlockAll" if block else "NoCollision")
    a.set_actor_scale3d(unreal.Vector(sx, sy, sz))
    if mat:       # 엔진 기본 재질(민 회색)은 그림체에서 가장 먼저 눈에 띈다(12-10 메인 검토) — 우리 MI_GrimEnv_*
        c.set_material(0, unreal.load_asset(ENV_MAT.format(mat)))
    return stamp(a, poi, label, "/Blockout")


def mesh_fit(poi, path, label, lx, ly, size_m, yaw=None, sink=0.1, block=False, height_m=None, scale=None, z_off=0.0):
    """우리 메시 하나 — 가로 큰 쪽이 size_m(높이를 주면 높이로) 되게 크기를 맞춘다. scale 을 주면 그 배율 그대로(사람 키에 맞춰 만든 캠프 키트)"""
    x, y = local(poi, lx, ly)
    g = ground_at(x, y)
    mesh = unreal.load_asset(path)
    if g is None or mesh is None:
        log(f"경고: 땅 · 메시 없음 {label} {path}")
        return None
    check(f"{poi['Name']}/{label}", x, y, size_m * 50)
    if DRY:
        return None
    ext = mesh.get_bounds().box_extent
    s = scale if scale else (height_m * 50.0 / max(ext.z, 1.0)) if height_m else (size_m * 50.0 / max(ext.x, ext.y, 1.0))
    a = actors.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(x, y, g + (z_off - sink) * 100.0), unreal.Rotator(0, 0, rng.uniform(0, 360) if yaw is None else yaw))
    c = a.static_mesh_component
    c.set_static_mesh(mesh)
    c.set_mobility(unreal.ComponentMobility.STATIC)
    if not block:
        c.set_collision_profile_name("NoCollision")
    a.set_actor_scale3d(unreal.Vector(s, s, s))
    return stamp(a, poi, label, "/Blockout")


def kit(poi, mesh_name, label, lx, ly, yaw, scale=1.0, sink=0.3):
    x, y = local(poi, lx, ly)
    g = ground_at(x, y)
    mesh = unreal.load_asset(K2.format(mesh_name))
    if g is None or mesh is None:
        log(f"경고: 땅 · 메시 없음 {label} {mesh_name}")
        return None
    check(f"{poi['Name']}/{label}", x, y, 80)
    if DRY:
        return None
    a = actors.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(x, y, g - sink * 100.0), unreal.Rotator(0, 0, yaw))
    c = a.static_mesh_component
    c.set_static_mesh(mesh)
    c.set_mobility(unreal.ComponentMobility.STATIC)
    a.set_actor_scale3d(unreal.Vector(scale, scale, scale))
    return stamp(a, poi, label, "/Blockout")


def set_prop_extra(a, name, value):
    """자리마다 값(CreaturesOnReward · ExtraRewards) — 그 칸이 없는 빌드면 건너뛰고 알린다"""
    try:
        a.set_editor_property(name, value)
    except Exception as e:
        log(f"{name} 칸 없음 — 건너뜀({e})")


def derived_mi(name, parent, vectors=(), scalars=(), folder=None):
    """우리 MI_GrimEnv_* 를 부모로 한 재질 하나(색 · 발광만 바꿈) — 있으면 값만 다시 넣는다. 이름을 돌려준다(shape 의 mat)"""
    if DRY:
        return name
    base = folder or ENV_MAT                     # 꽃 재질은 Dressing/Materials(M_GrimFlower 의 자식)
    folder = base.format("").rstrip("/")
    path = base.format(name)
    mel = unreal.MaterialEditingLibrary
    mi = eal.load_asset(path) if eal.does_asset_exist(path) else unreal.AssetToolsHelpers.get_asset_tools().create_asset(
        name, folder, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    mel.set_material_instance_parent(mi, unreal.load_asset(base.format(parent)))
    for k, v in vectors:
        mel.set_material_instance_vector_parameter_value(mi, k, unreal.LinearColor(v[0], v[1], v[2], 1.0))
    for k, v in scalars:
        mel.set_material_instance_scalar_parameter_value(mi, k, float(v))
    mel.update_material_instance(mi)
    eal.save_loaded_asset(mi, False)
    log(f"재질 {name} ← {parent}")
    return name


# 흥미지점에서 마법으로 푸는 것(불 붙일 화로 · 등잔 · 모닥불, 물 줄 꽃, 태울 굴 어귀 풀, 깰 항아리). 들판의 같은 마른 풀은 퍼즐이 아니다 — 태그 없음
PUZZLE_TAG = "Grim.Target.Puzzle"
PUZZLE_PROPS = {"D20_Campfire", "D04_StoneLamp", "D03_ThirstyFlower", "D03_ThirstyBush", "D02_DryGrass", "D07_CrackedPot"}


def prop(poi, prop_id, label, lx, ly, yaw=None, scale=1.0, journal=None, z_off=0.0):
    x, y = local(poi, lx, ly)
    g = ground_at(x, y)
    if g is None:
        log(f"경고: 땅 없음 {label}")
        return None
    check(f"{poi['Name']}/{label}", x, y, 100)
    if DRY:
        return None
    a = actors.spawn_actor_from_class(unreal.GrimReactiveProp, unreal.Vector(x, y, g + z_off * 100.0), unreal.Rotator(0, 0, rng.uniform(0, 360) if yaw is None else yaw))
    a.set_editor_property("prop_id", prop_id)
    if journal:
        a.set_editor_property("journal_override", journal)
    a.set_actor_scale3d(unreal.Vector(scale, scale, scale))
    stamp(a, poi, label, "/Play")
    if prop_id in PUZZLE_PROPS:    # 퍼즐 표적 — 소프트 락온 조준점 우선(docs/systems/magic.md#aim-priority, ini AimPriorityActorTag)
        a.set_editor_property("tags", list(a.tags) + [unreal.Name(PUZZLE_TAG)])
    return a


# ───── 그레이박스 POI 블록 숨기기(지우지 않음 — 되돌리기는 tower_poi_hidden.json) ─────
hidden = []
for poi in DESIGN["Pois"]:
    cluster = next((p.get("Cluster", "") for p in RAW["Pois"] if p["Name"] == poi["Name"]), "")
    folder = f"Poi/{cluster}/{poi['Name']}"
    marker = f"DevLabels/Poi/{poi['Name']}"      # landmark_greybox.py 의 원판(Footprint) · 기둥(Post) · 떠 있는 글씨 — 지은 자리는 글씨도 걷는다(발견을 미리 알려 줌)
    for a in all_actors:
        if a.actor_has_tag(TAG):
            continue
        path = str(a.get_folder_path())
        if (path.startswith(folder) and not a.actor_has_tag("DevLabel")) or path == marker or path.startswith(marker + "/"):
            hidden.append(a.get_actor_label())
            report["hidden"].append({"poi": poi["Name"], "label": a.get_actor_label(), "class": a.get_class().get_name()})
            if not DRY:
                set_hidden(a, True)
log(f"그레이박스 POI 블록 숨김 {len(hidden)}")

POIS = {p["Name"]: p for p in DESIGN["Pois"]}

# ═════ 1. 꺼진 화로 제단 — 불 셋 ═════
p = POIS["Poi_Yard_Brazier"]
ring_r = 9.0
lamp_hidden_deg = 195.0      # 선돌 뒤에 숨는 등잔(서남서 — 탑에서 오는 쪽에서 가려지게 선돌 바깥)
for k in range(6):
    a_deg = lamp_hidden_deg + k * 60.0
    kit(p, "SM_Tower2_StandingStone_" + ("A" if k % 2 else "B"), f"Stone_{k}", ring_r * math.cos(math.radians(a_deg)), ring_r * math.sin(math.radians(a_deg)),
        a_deg + 90 + rng.uniform(-10, 10), rng.uniform(0.95, 1.15))
shape(p, "Cylinder", "BrazierBase", 0.0, 5.0, 1.8, 1.8, 0.35, sink=0.15, mat="MI_GrimEnv_Flagstone")       # 화로 받침(낮은 원통) — 윗면 땅 위 0.2 m
brazier = prop(p, "D20_Campfire", "Brazier", 0.0, 5.0, scale=1.3, z_off=0.2)
# 17d: 식은 화로에서 가는 연기 — 큰길(56 m)에서 돌담 너머로 보이는 자연 단서(표지판 없이). 에셋은 tower_poi_assets.py(NS_TowerPoi_BrazierSmoke)
smoke_sys = unreal.load_asset("/Game/Grimoire/LevelDesign/TowerPoi/FX/NS_TowerPoi_BrazierSmoke") if not DRY else None
if brazier and smoke_sys:
    bl = brazier.get_actor_location()
    sm = actors.spawn_actor_from_class(unreal.NiagaraActor, unreal.Vector(bl.x, bl.y, bl.z + 45.0), unreal.Rotator(0, 0, 0))
    sm.niagara_component.set_asset(smoke_sys)
    stamp(sm, p, "BrazierSmoke", "/Play")
elif not DRY:
    log("경고: 화로 연기 에셋 없음 — run_place.ps1 -Assets 먼저")
lamp_a = prop(p, "D04_StoneLamp", "LampSeen", 6.5, -1.5, yaw=0)
lamp_b = prop(p, "D04_StoneLamp", "LampHidden", (ring_r + 1.6) * math.cos(math.radians(lamp_hidden_deg)), (ring_r + 1.6) * math.sin(math.radians(lamp_hidden_deg)), yaw=0)
door_spec = next(x for x in p["Pieces"] if x["Use"] == "Door")
rise = door_spec.get("RiseCm", 390)
x, y = local(p, 0.0, -1.0)
g = ground_at(x, y)
check(f"{p['Name']}/Pillar", x, y, 80)
if not DRY and g is not None:
    height = 400.0
    top0 = g - (rise - 90.0)                       # 처음 꼭대기: 땅 아래(솟은 뒤 땅 위 90 cm — 제단 높이. 40 cm 는 「솟았다」가 안 읽혔다, 12-10 메인 검토)
    door = actors.spawn_actor_from_class(unreal.GrimDungeonDoor, unreal.Vector(x, y, top0 - height / 2), unreal.Rotator(0, 0, 0))
    door.set_actor_scale3d(unreal.Vector(1.4, 1.4, height / 100.0))
    door.set_editor_property("open_offset", unreal.Vector(0, 0, rise))
    door.set_editor_property("open_seconds", 3.0)
    door.set_editor_property("lamps", [a for a in (brazier, lamp_a, lamp_b) if a])
    body = door.get_editor_property("body")
    body.set_material(0, unreal.load_asset(ENV_MAT.format("MI_GrimEnv_Stone")))   # 선돌 · 탑 키트와 같은 따뜻한 돌(깎은 돌 쌓기 AshlarTile 은 밝은 하늘색 상자로 읽혔다 — 12-10 메인 검토 8차)
    # 룬 띠(꼭대기 25 cm 아래) · 갓돌 — 몸체에 붙여 함께 솟는다. 충돌 없음(몸체가 막는다)
    rule = unreal.AttachmentRule.KEEP_WORLD
    for label, (sxy, sz, dz, mat) in {"PillarRune": (1.47, 0.14, -25.0, "MI_GrimEnv_Rune"), "PillarCap": (1.58, 0.10, -3.0, "MI_GrimEnv_StoneDark")}.items():
        trim = actors.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(x, y, top0 + dz), unreal.Rotator(0, 0, 0))
        tc = trim.static_mesh_component
        tc.set_static_mesh(unreal.load_asset(SHAPES["Cube"]))
        tc.set_mobility(unreal.ComponentMobility.MOVABLE)
        tc.set_collision_profile_name("NoCollision")
        tc.set_material(0, unreal.load_asset(ENV_MAT.format(mat)))
        trim.set_actor_scale3d(unreal.Vector(sxy, sxy, sz))
        trim.attach_to_component(body, unreal.Name(""), rule, rule, rule, False)
        stamp(trim, p, label, "/Play")
    # 솟을 때 알림(던전 소품 f5982f0e6 의 Open Cue 칸, docs/systems/dungeon.md#door-cue) — 그 칸이 없는 빌드에서는 건너뛴다
    try:
        door.set_editor_property("open_fx", unreal.load_asset("/Game/Grimoire/MagicFX/Bolt/Elements/NS_BoltEl_Light_Impact"))
        door.set_editor_property("open_fx_scale", unreal.Vector(2.0, 2.0, 2.0))
        # 알림 자리 = 문 액터 자리(처음 기둥 가운데 — 땅 아래 rise - 90 + height/2 cm, 몸체만 솟고 액터는 그대로) + 이 값.
        # 다 솟았을 때 상자 위(땅 위 90 + 60 cm)에서 터지게 — 솟기 시작할 때는 플레이어가 아직 숨은 등잔 쪽을 보고 있다(12-10)
        door.set_editor_property("open_cue_offset", unreal.Vector(0, 0, (rise - 90.0) + height / 2 + 150.0))
        door.set_editor_property("open_light_seconds", 1.5)
        door.set_editor_property("open_light_intensity", 45.0)
        door.set_editor_property("open_light_color", unreal.LinearColor(1.0, 0.78, 0.45, 1.0))   # 등잔 불빛과 같은 따뜻한 빛
        door.set_editor_property("open_cue_when", unreal.GrimDoorCueMoment.ON_FULLY_OPEN)
        log("받침 알림: 빛 터짐 ×2 · 빛 45 cd 1.5 초(다 솟았을 때, 상자 위)")
    except Exception as e:
        log(f"받침 알림 칸 없음 — 건너뜀({e})")   # 엔진 큐브 기본 재질은 어두운 민 상자로 보였다(12-10) — 선돌 · 탑과 같은 돌
    stamp(door, p, "Pillar", "/Play")
    # 상자 앞(+X)을 플레이어가 들어오는 선돌 틈(Stone_0 · Stone_5 사이) 쪽으로 — 200° 일 때는 뒤에서 봐서 연 뚜껑이 검은 판 둘로 보였다(12-10)
    gx, gy = local(p, ring_r * math.cos(math.radians(lamp_hidden_deg - 30.0)), ring_r * math.sin(math.radians(lamp_hidden_deg - 30.0)))
    chest_yaw = math.degrees(math.atan2(gy - y, gx - x))
    chest = actors.spawn_actor_from_class(unreal.GrimChest, unreal.Vector(x, y, top0), unreal.Rotator(0, 0, chest_yaw))
    chest.set_editor_property("chest_id", next(x for x in p["Pieces"] if x["Use"] == "Chest")["ChestId"])
    rule = unreal.AttachmentRule.KEEP_WORLD
    chest.attach_to_component(door.get_editor_property("body"), unreal.Name(""), rule, rule, rule, False)   # Actor.K2_AttachToComponent
    stamp(chest, p, "Chest", "/Play")
report["pois"][p["Name"]] = {"lamps": 3, "rise_cm": rise}

# ═════ 2. 길손의 돌무더기 ═════
p = POIS["Poi_Yard_Cairn"]
# 12-12 다시 다듬기(사용자 「탑 둘레 꾸밈에서 돌무더기 부분이 가장 어색해」, docs/dev/tower-poi.md#cairn):
# 옛 키트 SM_Tower2_Cairn(매끈한 구 여섯 · 1.2 m · 옆으로 삐진 남색 원통) + 따로 선 길 표지 기둥 4.2 m + 맨 원기둥 깃대 · 상자 천 둘이
# 「돌무더기」 셋으로 흩어져 보였다 → 한 덩이 SM_TravelerCairn(단을 둘러 쌓은 돌무더기 2.2 m + 뒤 비탈에 꽂은 깃대 6.4 m · 붉은 천 둘,
# art/tools/blender_traveler_cairn.py). 앞(+X)과 천 넓은 면이 큰길을 본다. 자리 비탈(동 11 · 북 8 cm/m)은 메시에 구워 넣어 낮은 쪽 발치도 땅에 닿는다
CAIRN_MESH = "/Game/Grimoire/Environment/Cairn/SM_TravelerCairn/StaticMeshes/SM_TravelerCairn"
cairn_yaw = math.degrees(math.atan2(1040 - p["Center"]["X"], 545 - p["Center"]["Y"]))   # 돌무더기 → 큰길 점(월드 X = 북) — 메시를 구운 요(−139°)와 같다
rng.uniform(0, 360)        # 옛 돌무더기 요를 뽑던 자리 — 뒤 흥미지점(약초 밭 · 굴)의 난수가 그대로이게 소비만 한다
mesh_fit(p, CAIRN_MESH, "Cairn", 0.0, 0.0, 2.4, yaw=cairn_yaw, sink=0.03, block=True, scale=1.0)
prop(p, "D20_Campfire", "Campfire", 3.0, -2.0)
for k in range(6):     # 모닥불 돌 고리(덩어리)
    a_deg = k * 60.0
    mesh_fit(p, "/Game/Grimoire/Environment/Rocks/SM_Rock_MeadowA/StaticMeshes/SM_Rock_MeadowA", f"FireRing_{k}", 3.0 + 1.0 * math.cos(math.radians(a_deg)), -2.0 + 1.0 * math.sin(math.radians(a_deg)), 0.4, sink=0.05)
prop(p, "D21_Page", "MapScrap", 1.5, 1.2, journal="Page_TowerMap")
prop(p, "D07_CrackedPot", "Pot", -2.5, 1.0)
mesh_fit(p, "/Game/Grimoire/Environment/Tower2/SM_Camp_Bedroll/StaticMeshes/SM_Camp_Bedroll", "Bedroll", -1.0, -2.6, 0, yaw=rng.uniform(-20, 20), sink=0.0, scale=1.0)   # 길손의 말아 둔 깔개(0.85 m — 1.9 m 로 키우면 돌 무늬 거대한 원통 · 끈이 파란 원반으로 보였다, 8차)
# 큰길에서 보이는 높은 표지(12-10 메인 검토 — 돌무더기가 낮아 안 보임)는 12-12 부터 돌무더기에 꽂은 깃대 · 천(메시 안) — 따로 선 길 표지 기둥(Marker) · 원기둥 깃대 · 상자 천은 걷었다
rng.uniform(0, 360)        # 옛 길 표지 기둥 요 — 소비만(위와 같은 까닭)
# 천 재질: 깃발 무늬를 회색으로 빼고 붉게 물들여 약하게 빛낸다(8 · 16차 — 역광에서 검은 네모였다). 돌무더기 메시의 Banner 칸이 쓴다(tower_poi_assets.py)
flag_mat = derived_mi("MI_GrimEnv_BannerRed", "MI_GrimEnv_Banner", vectors=[("Tint", (0.85, 0.13, 0.07)), ("EmissiveColor", (1.0, 0.20, 0.09))],
                      scalars=[("Desaturate", 1.0), ("EmissiveStrength", 1.1)])

# ═════ 3. 빛가루 약초 밭 ═════
p = POIS["Poi_PondEast_Herbs"]
border_r = 5.5
for k in range(14):         # 낮은 돌 테(틈 둘 — 드나드는 곳)
    if k in (3, 10):
        continue
    a_deg = k * (360.0 / 14)
    for j in (-0.6, 0.6):    # 낮은 돌 테 = 들 바위 둘씩(회색 긴 상자 → 우리 바위, 12-10 메인 검토)
        b_deg = a_deg + j * (360.0 / 14) / 2.2
        mesh_fit(p, "/Game/Grimoire/Environment/Rocks/SM_Rock_MeadowA/StaticMeshes/SM_Rock_MeadowA", f"Border_{k:02d}_{0 if j < 0 else 1}", border_r * math.cos(math.radians(b_deg)), border_r * math.sin(math.radians(b_deg)), rng.uniform(0.7, 1.0), sink=0.12)
pts = []
for kind, n in (("D12_Managrass", 6), ("D12_Herb", 4)):
    for k in range(n):
        a = rng.uniform(0, math.tau)
        d = rng.uniform(0.8, 4.3)
        x, y = local(p, d * math.cos(a), d * math.sin(a))
        g = ground_at(x, y)
        if g is None:
            continue
        s = rng.uniform(0.85, 1.05)
        pts.append(unreal.GrimHarvestPoint(kind=kind, transform=unreal.Transform(unreal.Vector(x, y, g), unreal.Rotator(0, 0, rng.uniform(0, 360)), unreal.Vector(s, s, s))))
if not DRY and pts:
    x, y = local(p, 0, 0)
    cell = actors.spawn_actor_from_class(unreal.GrimHarvestCell, unreal.Vector(x, y, ground_at(x, y) or 0.0), unreal.Rotator(0, 0, 0))
    cell.set_editor_property("points", pts)
    cell.set_editor_property("is_spatially_loaded", False)
    stamp(cell, p, "HarvestCell", "/Play")
# 들꽃 덤불 셋(D03 변형, ReactiveProps.csv D03_ThirstyBush) — 10차(메인 9차 검토): 들판이 노랑 · 흰 꽃 천지라 노랑 · 흰 덤불이 피어도 묻혔다.
# → 핀 덤불은 들판에 없는 보랏빛(MI_Grim_FlowerViolet)으로 허리 높이, 셋을 한자리(밭 안, 다가오는 길 쪽)에 모아 「밭이 살아났다」로 읽히게.
flower_mat = derived_mi("MI_Grim_FlowerViolet", "MI_Grim_FlowerMana", vectors=[("PetalColor", (0.26, 0.05, 0.85))], scalars=[("EmissiveStrength", 0.5)], folder=FLOWER_MAT)
HERB_APPROACH_UV = (935, 655)        # 약초 밭으로 들어오는 길목(make_tour.py walk_map 마지막 점)
hu, hv = HERB_APPROACH_UV[0] - p["Center"]["X"], HERB_APPROACH_UV[1] - p["Center"]["Y"]
hn = math.hypot(hu, hv)
hu, hv = hu / hn, hv / hn
cx0, cy0 = hu * 1.8 - hv * 2.6, hv * 1.8 + hu * 2.6      # 밭 가운데에서 길 쪽 1.8 m · 옆 2.6 m(F 로 캐는 자리와 겹치지 않게)
# 14차: 셋을 세모(반지름 0.8 m)로 두면 캐는 자리에서 볼 때 앞 덤불의 맞는 상자(1.3 배 — 폭 117 cm · 높이 52 cm)가 뒤 덤불 가운데로 가는
# 시야 선을 막아, 핀 앞 덤불만 물을 세 번 받았다 → 캐는 자리(밭 가운데)에서 보아 옆으로 한 줄, 1.6 m 간격(사이 43 cm)
gn = math.hypot(cx0, cy0)
ru, rv = -cy0 / gn, cx0 / gn                                # 밭 가운데 → 덤불 무더기에 수직(줄 방향)
for k in range(3):
    off = (k - 1) * 1.6
    # 피면 마나초 씨앗을 더 준다(자리 값, C++ ExtraRewards)
    flower = prop(p, "D03_ThirstyBush", f"Thirsty_{k}", cx0 + ru * off, cy0 + rv * off, scale=1.3)
    if flower:
        set_prop_extra(flower, "extra_rewards", "ManagrassSeed:1")
report["pois"][p["Name"]] = {"harvest_points": len(pts)}

# ═════ 4. 재칼로프 굴 ═════
p = POIS["Poi_Pond_Burrow"]
# 8차: 둔덕이 반들한 거대한 돌 알, 굴 구멍 원판이 비스듬히 선 뚜껑으로 읽혔고, 어귀 풀이 둔덕 너머라 나온 재칼로프가 가려졌다(메인 검토).
# → 낮은 흙 둔덕(묻힌 타원체 + 풀 더미) · 둔덕 앞쪽 비탈에 박힌 검은 구멍 · 그 앞(다가오는 길 쪽)에 마른 풀. 둔덕은 다가오는 쪽에서 옆으로 늘어서 서로 가리지 않는다.
APPROACH_UV = (872, 500)             # 굴로 들어오는 길목(make_tour.py 의 walk_map 마지막 점)
du, dv = APPROACH_UV[0] - p["Center"]["X"], APPROACH_UV[1] - p["Center"]["Y"]
dn = math.hypot(du, dv)
du, dv = du / dn, dv / dn            # 다가오는 쪽(지역 lx = u, ly = v)
pu, pv = -dv, du                     # 옆
face_yaw = math.degrees(math.atan2(du, dv))      # 월드 X = v, Y = u
side_yaw = math.degrees(math.atan2(pu, pv))
hole_mat = derived_mi("MI_GrimEnv_HoleDark", "MI_GrimEnv_StoneDark", vectors=[("Tint", (0.02, 0.015, 0.012))], scalars=[("MossAmount", 0.0)])
# 10차(메인 9차 검토): 매끈한 베이지 빵 덩어리 · 풀 안 보임 · 구멍이 둔덕 위 검은 호 → 어두운 흙 · 둘레 아래 풀 · 한쪽이 솟은 등 · 다가오는 쪽 옆면의 40~50 cm 구멍
# MI_GrimEnv_Soil 은 이미 Tint 0.36 · 0.26 · 0.18(돌 결 · 탈색 0.3) — 같은 값 근처로는 그대로 베이지였다(10차). 탈색을 다 하고 어둡게, 결(Macro)을 세게
soil_mat = derived_mi("MI_GrimEnv_SoilDark", "MI_GrimEnv_Soil", vectors=[("Tint", (0.15, 0.10, 0.065))], scalars=[("Desaturate", 1.0), ("MacroStrength", 0.8), ("MossAmount", 0.3)])
# 16차(남은 메모 「둔덕 두 겹」): 타원체 셋 · 원판 구멍 블록아웃 → 블렌더로 짠 한 덩이 둔덕 메시(art/tools/blender_burrow_mound.py — 메타볼로 녹인 몸 ·
# 솟은 등 · 앞 비탈, 불리언으로 둔덕 속까지 판 굴). 굴 입은 메시 +X(원점에서 1.85 m · 높이 22 cm) — 다가오는 쪽을 보게 요 = face_yaw.
# 둘레 풀 · 마른 풀 · 돌은 tower_poi_dress.py(폴리지 인스턴스)
BURROW_MOUNDS = [(0.0, 0.0, 1.0), (5.0, 1.2, 0.8), (-4.8, 0.9, 0.75)]
burrow_dir = (du, dv)
HOLE_LOCAL = (1.85, 0.0, 0.22)       # m — 메시 지역(굴 입 가운데)
for k, (off_side, off_back, s) in enumerate(BURROW_MOUNDS):
    lx, ly = pu * off_side - du * off_back, pv * off_side - dv * off_back
    sgn = 1 if k % 2 == 0 else -1

    def at_m(a, b):           # 둔덕 지역(옆 a · 앞 b, m) → 흥미지점 지역 좌표
        return lx + pu * a + du * b, ly + pv * a + dv * b

    mound = mesh_fit(p, f"/Game/Grimoire/Environment/Burrow/SM_BurrowMound_{'AB'[k % 2]}/StaticMeshes/SM_BurrowMound_{'AB'[k % 2]}", f"Mound_{k}", lx, ly, 0, yaw=face_yaw, sink=0.08 * s, block=True, scale=s)
    if mound:
        mound.static_mesh_component.set_collision_profile_name("BlockAll")
    # 굴 입 자리(각본 make_tour 가 겨누는 점) — 액터 없이 보고에만
    hx, hy = at_m(0.0, HOLE_LOCAL[0] * s)
    wx, wy = local(p, hx, hy)
    gz = ground_at(wx, wy)
    if gz is not None:
        report["placed"].append({"poi": p["Name"], "label": f"{TAG}_{p['Name']}_Hole_{k}", "class": "Point", "x": round(wx), "y": round(wy),
                                 "z": round(gz + (HOLE_LOCAL[2] - 0.08) * s * 100.0)})
    # 마른 풀은 굴 입 앞이 아니라 옆 — 10차엔 앞을 가려 구멍이 안 보였다
    x_, y_ = at_m(-0.95 * sgn * s, 2.3 * s)
    grass = prop(p, "D02_DryGrass", f"DryGrass_{k}", x_, y_)
    if grass:      # 다 타면 굴에서 재칼로프가 튀어나와(겁 많음) 멈칫했다 달아난다 — 자리 값, C++ CreaturesOnReward(플레이어 쪽에 나옴, ini CreatureSpawn*)
        set_prop_extra(grass, "creatures_on_reward", "Jackalope:1")

# ═════ 큰길 → 돌무더기 시선 트기(12-12) ═════
# 메인 「큰길에서 돌무더기가 안 보인다」 — tower_poi_sight.py 로 재 보니 큰길에서 가장 가까운 토막(24~32 m)의 시선을 오솔길 들머리의
# 작은 참나무 하나(FT_GrimOak_Small1, 높이 8.9 m — 스크립트 없이 놓인 들판 나무)가 혼자 가렸다. 그 나무만 길 옆으로 10 m(북쪽 — 탑에서
# 오는 길손이 들머리를 지난 뒤 쪽) 옮긴다. 폴리지 API 는 「타입 전부 걷기 · 더하기」뿐이라 그 타입 인스턴스를 모두 모아 다시 더한다
# (자리 · 크기 · 요는 그대로, 하나만 옮김). 다시 돌려도 같다 — 옛 자리에 없고 새 자리에 있으면 「이미 옮김」.
BLOCK_TREE_FT = "/Game/Grimoire/Environment/Trees/FT_GrimOak_Small1"
BLOCK_TREE_MESH = "SM_GrimOak_Small1"
BLOCK_TREE_FROM = (19699.0, 4811.0)
BLOCK_TREE_TO = (20654.0, 4513.0)        # 큰길 → 돌무더기 선에 수직으로 10 m · 큰길에서 17 m
tree_ft = unreal.load_asset(BLOCK_TREE_FT)
if tree_ft and not DRY:
    # 이 갈래 폴리지(FT_TowerPoi_*)는 위에서 다 걷었다 — 남은 같은 메시 인스턴스는 모두 FT_GrimOak_Small1 몫
    trs = []
    for ifa in unreal.GameplayStatics.get_all_actors_of_class(world, unreal.InstancedFoliageActor):
        for c in ifa.get_components_by_class(unreal.InstancedStaticMeshComponent):
            m = c.get_editor_property("static_mesh")
            if m and m.get_name() == BLOCK_TREE_MESH:
                for i in range(c.get_instance_count()):
                    t = c.get_instance_transform(i, True)
                    trs.append(t[1] if isinstance(t, tuple) else t)
    near = lambda t, p: math.hypot(t.translation.x - p[0], t.translation.y - p[1]) < 150.0      # noqa: E731
    k_from = [k for k, t in enumerate(trs) if near(t, BLOCK_TREE_FROM)]
    if len(k_from) == 1:
        t = trs[k_from[0]]
        g0, g1 = ground_at(*BLOCK_TREE_FROM), ground_at(*BLOCK_TREE_TO)
        dz = (t.translation.z - g0) if g0 is not None else -20.0
        trs[k_from[0]] = unreal.Transform(unreal.Vector(BLOCK_TREE_TO[0], BLOCK_TREE_TO[1], g1 + dz), t.rotation.rotator(), t.scale3d)
        unreal.InstancedFoliageActor.remove_all_instances(world, tree_ft)
        unreal.InstancedFoliageActor.add_instances(world, tree_ft, trs)
        log(f"시선 트기: {BLOCK_TREE_MESH} 하나 {BLOCK_TREE_FROM} → {BLOCK_TREE_TO}(땅 {g1:.0f}, 묻힘 {dz:.0f} cm) · 같은 타입 {len(trs)} 개 다시 더함")
        report["sight_tree_moved"] = {"from": BLOCK_TREE_FROM, "to": BLOCK_TREE_TO, "instances": len(trs)}     # checks 는 FAIL 만 — 넣지 않는다
    elif not k_from and any(near(t, BLOCK_TREE_TO) for t in trs):
        log(f"시선 트기: 이미 옮김({BLOCK_TREE_TO}) · 같은 타입 {len(trs)} 개")
    else:
        log(f"경고: 시선 트기 — 옛 자리 나무 {len(k_from)} 개(1 이어야), 건너뜀")
elif not tree_ft:
    log(f"경고: {BLOCK_TREE_FT} 없음 — 시선 트기 건너뜀")

# ═════ 꾸밈(16차~) — 둘레 지형 · 곳 사이 ═════
tower_poi_dress.run(globals())

# ───── 저장 · 보고 ─────
if not DRY:
    json.dump(hidden, open(HIDDEN_JSON, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    if not unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True):
        raise RuntimeError("저장 실패")
    for path in old_files:
        if os.path.exists(path):
            os.remove(path)
os.makedirs(os.path.dirname(REPORT), exist_ok=True)
json.dump(report, open(REPORT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
log(("(자리만 — 맵 안 바꿈) " if DRY else "") + f"놓음 {len(report['placed'])} · 숨김 {len(report['hidden'])} · FAIL {len(report['checks'])}")
