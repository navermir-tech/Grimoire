# 마법탑 둘레 꾸밈(Q200, 2026-12-01 — docs/art/tower-surroundings.md): 탑에서 0~300 m 를 게임에서 가장 빽빽하고 판타지다운 곳으로.
#
#   tower2_apply.py · tower_yard_ground.py 다음에:
#   UnrealEditor-Cmd.exe Grimoire.uproject -run=pythonscript -script="<경로>\Scripts\Tutorial\tower_surround_place.py" -unattended -nop4 -nosplash -nullrhi
#   되돌리기: GRIM_TOWER_SURROUND_REVERT=1 — 이 스크립트의 액터(태그 TowerSurround) · 폴리지(FT_TowerSurround_*)를 지우고 옮긴 초원 소품을 제자리로.
#
# 띠: 0~50 m 마탑의 뜰(광장 · 화로 제단 · 우물 · 벤치 · 화단 · 장작 · 이야기 돌 · 떠 있는 룬 돌 · 황금 잎 나무),
#     50~150 m 정원과 길(마나 길 판석 · 떠 있는 돌 무리 · 빛나는 꽃 · 꽃 띠 · 나무 덩이 · 가르침 띠 불 · 물 · 바람),
#     150~300 m 가장자리(선돌 원 · 큰 고목 · 꽃 무리).
# 성능(그릴 것 · 복제 늘리지 않기): 단단한 소품은 모두 나나이트 키트(비-나나이트 드로 콜 밖), 되풀이되는 것은 폴리지(HISM),
#   독특한 것만 복제하지 않는 StaticMeshActor(정적). 꽃 색은 한 재질이 위치로 고른다(M_GrimFlower 색 지도) — 색마다 타입을 나누지 않는다.
#   반응 소품(복제)은 새로 만들지 않고, 가르침 띠는 가장 가까운 초원 소품 셋(D02 · D03 · D01)을 옮겨 온다.
# 시야: 보는 자리(아래 VIEWS)마다 탑 쪽 ±12° 원뿔 안에서 꼭대기가 「눈높이 → 탑 몸(땅 + 15 m)」 선보다 높은 것은 두지 않는다(탑 몸이 늘 보인다) — 결과는 Saved/TowerSurround/report.json(check_tower_sightlines.py 가 읽는다).
# 시드 고정: 다시 돌려도 같다.
import json
import math
import os
import random
import sys

import unreal

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import tower2_plan as P  # noqa: E402

ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
MAP_PATH = "/Game/Grimoire/Maps/L_OpenBeta"
TAG = "TowerSurround"
FT_DIR = "/Game/Grimoire/Environment/Tower2/Foliage"
K2 = "/Game/Grimoire/Environment/Tower2/{0}/StaticMeshes/{0}"
SHF = "/Game/StyleHex_Studio/Free_Packs/FREE_Stylized_Forest_Sample"
DMAT = "/Game/Grimoire/Dressing/Materials"
REVERT = os.environ.get("GRIM_TOWER_SURROUND_REVERT") == "1"
REPORT = os.path.join(ROOT, "Saved", "TowerSurround", "report.json")
rng = random.Random(20261201)

# 보는 자리(월드 cm — shoot_openbeta.ps1 tower2far 와 같다): 탑 쪽 ±CONE° 안에는 키 큰 것을 두지 않는다
VIEWS = {"yard": (9000, 600), "road": (21000, 3000), "300": (29000, -7500), "600": (42000, 42000)}
CONE = 12.0
TALL_CM = 200.0
# 튜토리얼 표지 둘레 비움(cm)
KEEP = {"Tut_Yard": 600, "Tut_CreatureSpot": 800, "Tut_Campfire": 250, "Tut_CampSite": 300, "Tut_BaseSite": 600}


def log(msg):
    unreal.log(f"tower_surround_place: {msg}")


if not unreal.EditorLoadingAndSavingUtils.load_map(MAP_PATH):
    raise RuntimeError("맵을 열지 못했다")
world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
actor_subsystem = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
eal = unreal.EditorAssetLibrary
lib = unreal.GrimTerrainEditorLibrary
wpbl = unreal.WorldPartitionBlueprintLibrary
descs = wpbl.get_actor_descs()
if isinstance(descs, tuple):
    descs = descs[1]
wpbl.load_actors([d.guid for d in descs])
actors = actor_subsystem.get_all_level_actors()
by_label = {a.get_actor_label(): a for a in actors}

# ───── 지난 판 걷기 · 옮긴 초원 소품 되돌리기 ─────
MOVED_JSON = os.path.join(HERE, "tower_surround_moved.json")
moved_prev = json.load(open(MOVED_JSON, encoding="utf-8")) if os.path.exists(MOVED_JSON) else {}
hidden_prev = moved_prev.pop("_hidden", [])
for label, loc in moved_prev.items():
    a = by_label.get(label)
    if a:
        a.set_actor_location(unreal.Vector(*loc), False, False)
for a in actors:
    if a.get_actor_label() in hidden_prev:
        a.modify()      # 표시를 바꾸기 전에 고침 표시 — 없으면 커맨드렛 저장에 안 들어간다(12-01 첫 판: 숨김이 저장되지 않았다)
        a.set_actor_hidden_in_game(False)
        a.set_is_temporarily_hidden_in_editor(False)
        for c in a.get_components_by_class(unreal.PrimitiveComponent):
            c.set_visibility(True, True)
old_files = []      # 외부 액터 파일은 저장 뒤 직접 지운다(커맨드렛에서 destroy 만 하면 남아 다음 판과 겹친다)
for a in [a for a in actors if a.actor_has_tag(TAG)]:
    package = a.get_package().get_name()
    if package.startswith("/Game/__ExternalActors__/"):
        old_files.append(os.path.join(ROOT, "Content", *package[len("/Game/"):].split("/")) + ".uasset")
    actor_subsystem.destroy_actor(a)


def remove_old_files():
    gone = sum(1 for p in old_files if os.path.exists(p) and (os.remove(p) or True))
    log(f"지난 외부 액터 파일 {gone} 지움")
for path in eal.list_assets(FT_DIR, recursive=False, include_folder=False) if eal.does_directory_exist(FT_DIR) else []:
    if "FT_TowerSurround_" in path:
        old = eal.load_asset(path)
        if old is not None and old.get_class().get_name().startswith("FoliageType"):
            unreal.InstancedFoliageActor.remove_all_instances(world, old)
if REVERT:
    if os.path.exists(MOVED_JSON):
        os.remove(MOVED_JSON)
    unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
    remove_old_files()
    log("되돌림 끝")
    raise SystemExit(0)
actors = actor_subsystem.get_all_level_actors()
by_label = {a.get_actor_label(): a for a in actors}

ground0 = by_label["Tut_Yard"].get_actor_location().z


def ground_at(x, y):
    hits = unreal.SystemLibrary.line_trace_multi(world, unreal.Vector(x, y, ground0 + 20000), unreal.Vector(x, y, ground0 - 20000),
                                                 unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, True, [], unreal.DrawDebugTrace.NONE, True)
    for hit in hits or []:
        t = hit.to_tuple()
        actor = t[9] if len(t) > 9 else None
        if actor and "Landscape" in actor.get_class().get_name():
            return t[4].z
    return None


def slope_at(x, y, d=150.0):
    zs = [ground_at(x + dx, y + dy) for dx, dy in ((d, 0), (-d, 0), (0, d), (0, -d))]
    if any(z is None for z in zs):
        return 90.0
    return math.degrees(math.atan(max(abs(zs[0] - zs[1]), abs(zs[2] - zs[3])) / (2 * d)))


# ───── 피할 것: 탑 · 현관 · 길 · 튜토리얼 표지 · 이미 놓인 앞마당 소품 ─────
R_OUT = (P.R_BASE + 0.6) * 100
markers = {k: by_label[k].get_actor_location() for k in KEEP if k in by_label}
log("표지 " + ", ".join(f"{k}=({v.x:.0f},{v.y:.0f}) r {math.hypot(v.x, v.y) / 100:.1f} m" for k, v in markers.items()))
posts = sorted([a.get_actor_location() for a in actors if a.get_actor_label().startswith("Lantern_") and a.get_actor_label().endswith("_Post")], key=lambda v: v.x)
pairs = []
for i in range(len(posts) - 1):
    a, b = posts[i], posts[i + 1]
    if abs(a.x - b.x) < 400 and abs(a.y - b.y) > 300:
        pairs.append(((a.x + b.x) / 2, (a.y + b.y) / 2, abs(a.y - b.y) / 2))
pairs = sorted(set(pairs))
porch_x = (P.r_out(0) + 6.5) * 100
ROAD_END = (pairs[-1][0] + 600) if pairs else 9500


def road(x):
    pts = [(porch_x, 0.0, 260.0)] + [(px, py, max(220.0, hw - 120)) for px, py, hw in pairs]
    if x <= pts[0][0]:
        return pts[0][1], pts[0][2]
    for (x0, y0, w0), (x1, y1, w1) in zip(pts, pts[1:]):
        if x0 <= x <= x1:
            t = (x - x0) / max(x1 - x0, 1.0)
            return y0 + (y1 - y0) * t, w0 + (w1 - w0) * t
    return pts[-1][1], pts[-1][2]


def on_road(x, y, pad=100.0):
    """현관 앞 큰길(석등 줄) — 그 뒤 초원 길은 맵의 길 액터가 아니라 지형 흙길이라 석등 줄까지만 본다"""
    if x < porch_x - 300 or x > ROAD_END + 3000:
        return False
    cy, hw = road(min(x, ROAD_END))
    return abs(y - cy) < hw + pad


fixed = [a.get_actor_location() for a in actors
         if (str(a.get_folder_path()).startswith(("TowerSite", "Tower2/Yard", "Yard", "Meadow")) or a.actor_has_tag("Tower2") or a.actor_has_tag("TowerYard3"))
         and math.hypot(a.get_actor_location().x, a.get_actor_location().y) > R_OUT]
claimed = []      # (x, y, 반지름) — 이 스크립트가 놓은 것


EYE = 180.0          # 보는 눈높이(cm)
TOWER_KEEP_Z = 1500.0  # 탑 몸은 땅에서 이 높이 위가 늘 보여야 한다(cm)
_view_z = {}


def blocks_view(x, y, h):
    """보는 자리에서 탑으로 가는 선 ±CONE° 안, 그 사이에 있고, 꼭대기가 「눈 → 탑 몸(땅 + 15 m)」 선보다 높으면 가린다"""
    tz = ground0 + TOWER_KEEP_Z
    for name, (vx, vy) in VIEWS.items():
        if name not in _view_z:
            _view_z[name] = (ground_at(vx, vy) or ground0) + EYE
        dx, dy = -vx, -vy
        px, py = x - vx, y - vy
        d_t, d_p = math.hypot(dx, dy), math.hypot(px, py)
        if d_p < 1 or d_p > d_t:
            continue
        if (dx * px + dy * py) / (d_t * d_p) <= math.cos(math.radians(CONE)):
            continue
        top = (ground_at(x, y) or ground0) + h
        if (top - _view_z[name]) / d_p > (tz - _view_z[name]) / d_t:
            return name
    return None


def free(x, y, rad, tall=False, near_fixed=150.0, h=900.0):
    r = math.hypot(x, y)
    if r < R_OUT + rad:
        return False
    if abs(y) < 700 and 0 < x < porch_x + 200 and r < (P.R_BASE + 8.5) * 100:        # 현관 · 계단
        return False
    if on_road(x, y, rad):
        return False
    for k, v in markers.items():
        if math.hypot(x - v.x, y - v.y) < KEEP[k] + rad:
            return False
    if any(math.hypot(x - p.x, y - p.y) < near_fixed + rad for p in fixed):
        return False
    if any(math.hypot(x - cx, y - cy) < cr + rad for cx, cy, cr in claimed):
        return False
    if tall and blocks_view(x, y, h):
        return False
    return True


def why(x, y, rad, tall=False, near_fixed=150.0, h=900.0):
    """free 가 왜 거절했나(로그용)"""
    r = math.hypot(x, y)
    if r < R_OUT + rad:
        return "탑"
    if abs(y) < 700 and 0 < x < porch_x + 200 and r < (P.R_BASE + 8.5) * 100:
        return "현관"
    if on_road(x, y, rad):
        return "길"
    for k, v in markers.items():
        if math.hypot(x - v.x, y - v.y) < KEEP[k] + rad:
            return k
    for a in actors:
        p = a.get_actor_location()
        if (str(a.get_folder_path()).startswith(("TowerSite", "Tower2/Yard", "Yard", "Meadow")) or a.actor_has_tag("Tower2") or a.actor_has_tag("TowerYard3"))                 and math.hypot(p.x, p.y) > R_OUT and math.hypot(x - p.x, y - p.y) < near_fixed + rad:
            return "있는 것 " + a.get_actor_label()
    if any(math.hypot(x - cx, y - cy) < cr + rad for cx, cy, cr in claimed):
        return "이미 놓은 것"
    if tall and blocks_view(x, y, h):
        return "탑을 가림(" + blocks_view(x, y, h) + ")"
    return "?"


report = {"placed": [], "views": VIEWS, "cone": CONE, "tall_cm": TALL_CM, "eye_cm": EYE, "tower_keep_z_cm": TOWER_KEEP_Z}


def spawn(mesh_name, x, y, yaw, scale=1.0, z_off=0.0, label="", tall=False, height_cm=0.0, sink=0.0):
    z = ground_at(x, y)
    if z is None:
        return None
    mesh = unreal.load_asset(K2.format(mesh_name))
    if mesh is None:
        log(f"경고: 메시 없음 {mesh_name}")
        return None
    a = actor_subsystem.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(x, y, z + z_off - sink), unreal.Rotator(0, 0, yaw))
    c = a.static_mesh_component
    c.set_static_mesh(mesh)
    c.set_mobility(unreal.ComponentMobility.STATIC)
    a.set_actor_scale3d(unreal.Vector(scale, scale, scale))
    a.set_actor_label(label or f"TowerSurround_{mesh_name.replace('SM_Tower2_', '')}")
    a.set_folder_path("Tower2/Surround")
    a.set_editor_property("tags", [unreal.Name(TAG)])
    report["placed"].append({"mesh": mesh_name, "x": round(x), "y": round(y), "z": round(z + z_off), "tall": tall, "h": round(height_cm), "label": a.get_actor_label()})
    return a


# ───── 폴리지 타입(이 스크립트 몫만) ─────
def foliage_type(name, mesh_path, cull, shadow, materials=None):
    mesh = unreal.load_asset(mesh_path)
    if mesh is None:
        log(f"경고: 메시 없음 {mesh_path}")
        return None
    path = f"{FT_DIR}/FT_TowerSurround_{name}"
    ft = eal.load_asset(path) if eal.does_asset_exist(path) else lib.create_foliage_type_asset(path, mesh, None, cull[0], cull[1], shadow, False)
    ft.set_editor_property("mesh", mesh)
    ft.set_editor_property("cull_distance", unreal.Int32Interval(cull[0], cull[1]))
    ft.set_editor_property("cast_shadow", shadow)
    if materials:
        ft.set_editor_property("override_materials", [unreal.load_asset(m) for m in materials])
    eal.save_loaded_asset(ft)
    unreal.InstancedFoliageActor.remove_all_instances(world, ft)
    return ft


def gold_material():
    """황금 잎 나무 재질(콘셉트 왼쪽 위 액자 나무) — 팩 활엽수 잎 재질의 색만(D26 꽃나무와 같은 방법)"""
    path = f"{DMAT}/MI_Tower_TreeGold"
    mel = unreal.MaterialEditingLibrary
    mi = eal.load_asset(path) if eal.does_asset_exist(path) else unreal.AssetToolsHelpers.get_asset_tools().create_asset(
        "MI_Tower_TreeGold", DMAT, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    mel.set_material_instance_parent(mi, unreal.load_asset(f"{SHF}/Materials/Mat_Trees/MI_Tree_Leaves_Broadleaf"))
    for k, c in {"Color Base": (0.32, 0.15, 0.02), "Color Top": (1.0, 0.64, 0.12), "Subsurface Color": (0.45, 0.22, 0.02)}.items():
        mel.set_material_instance_vector_parameter_value(mi, k, unreal.LinearColor(c[0], c[1], c[2], 1.0))
    eal.save_loaded_asset(mi)


gold_material()
FT = {
    # 꽃: 팩 꽃 메시 + 자체 꽃 재질(색은 위치 — 탑 둘레 보라, 그 밖 구역 색). 그림자 없음, 120 m 에서 끔
    "Flower1": foliage_type("Flower1", f"{SHF}/Meshes/Foliage/SM_Fol_Flower_Clump_1", (9000, 12000), False, [f"{DMAT}/MI_Grim_FlowerZone"]),
    "Flower3": foliage_type("Flower3", f"{SHF}/Meshes/Foliage/SM_Fol_Flower_Clump_3", (9000, 12000), False, [f"{DMAT}/MI_Grim_FlowerZone"]),
    "Mana": foliage_type("Mana", f"{SHF}/Meshes/Foliage/SM_Fol_Flower_Clump_1", (9000, 12000), False, [f"{DMAT}/MI_Grim_FlowerMana"]),
    # 나나이트 키트(비-나나이트 드로 콜 밖): 마나 길 판석 · 떠 있는 룬 돌
    "Ley": foliage_type("Ley", K2.format("SM_Tower2_LeyStone"), (0, 0), False),
    "FloatRune": foliage_type("FloatRune", K2.format("SM_Tower2_FloatRune"), (0, 0), True),
    # 나무: 팩 활엽수(D26 꽃나무와 같은 메시) — 황금 잎 · 초록
    "TreeGold": foliage_type("TreeGold", f"{SHF}/Meshes/Trees/SM_Tree_Broadleaf_2", (0, 0), True,
                             [f"{DMAT}/MI_Tower_TreeGold", f"{SHF}/Materials/Mat_Trees/MI_Tree_Broadleaf_Trunk"]),
}
inst = {k: [] for k in FT}


def add_inst(kind, x, y, scale, yaw=None, z_off=0.0, pitch=0.0, roll=0.0, sink=1.0):
    z = ground_at(x, y)
    if z is None:
        return False
    inst[kind].append(unreal.Transform(unreal.Vector(x, y, z + z_off - sink), unreal.Rotator(roll, pitch, yaw if yaw is not None else rng.uniform(0, 360)), unreal.Vector(scale, scale, scale)))
    return True



# ═════ 0~50 m — 마탑의 뜰 ═════
camp = markers.get("Tut_Campfire")
cx, cy = (camp.x, camp.y) if camp else (porch_x + 900, 400)
d_wall = math.hypot(cx, cy) - R_OUT
plaza_scale = max(0.55, min(1.0, (d_wall - 120) / 1100))
spawn("SM_Tower2_Plaza", cx, cy, rng.uniform(0, 360), plaza_scale, z_off=0.0, sink=2.0)
spawn("SM_Tower2_FireAltar", cx, cy, 22.5, 1.0, sink=1.0)
log(f"광장 · 제단: 모닥불 ({cx:.0f}, {cy:.0f}), 탑 벽에서 {d_wall / 100:.1f} m, 광장 배율 {plaza_scale:.2f}")
# 제단과 겹치는 1판 모닥불 돌 고리만 게임에서 숨긴다 — 되돌리기 때 다시 보인다(지우지 않는다: 다른 스크립트 몫).
# 1판 둥근 마당판(TA_Tower_Court — 놋쇠 선이 밤에 빛남) · 화단(라벤더 · 흰 수국 — 콘셉트 화단)은 둔다: 12-01 숨겨 보니 광장보다 콘셉트에 가까웠다.
HIDE_PREFIXES = ("TA_CampStone", "Yard_CampStone")
KEEP_FIRST = [a for a in actors if a.get_actor_label().startswith(("TA_Tower_Court", "TA_Tower_FlowerBed"))]   # 바닥 겹 걷기에 쓴다
hidden = []
for a in actors:
    lab = a.get_actor_label()
    if lab.startswith(HIDE_PREFIXES):
        l = a.get_actor_location()
        if math.hypot(l.x - cx, l.y - cy) < 1100 * plaza_scale + 600:
            a.modify()
            a.set_actor_hidden_in_game(True)
            for c in a.get_components_by_class(unreal.PrimitiveComponent):
                c.set_visibility(False, True)
            hidden.append(lab)
log(f"겹치는 1판 앞마당 것 숨김 {len(hidden)}: {sorted(set(hidden))}")
# 광장 위 지형 풀 · 자갈(지형 풀 타입)을 끈다 — 돌 포장 사이로 풀이 솟지 않게
ge = actor_subsystem.spawn_actor_from_class(unreal.load_class(None, "/Script/Grimoire.GrimGrassExclusionVolume"), unreal.Vector(cx, cy, ground0 + 300), unreal.Rotator(0, 0, 0))
ge.get_component_by_class(unreal.BoxComponent).set_box_extent(unreal.Vector(780 * plaza_scale, 780 * plaza_scale, 600))
ge2 = actor_subsystem.spawn_actor_from_class(unreal.load_class(None, "/Script/Grimoire.GrimGrassExclusionVolume"), unreal.Vector(cx, cy, ground0 + 300), unreal.Rotator(0, 0, 45))
ge2.get_component_by_class(unreal.BoxComponent).set_box_extent(unreal.Vector(780 * plaza_scale, 780 * plaza_scale, 600))
for k, g in enumerate((ge, ge2)):            # 두 상자를 45° 돌려 겹쳐 팔각(원에 가깝게)
    g.set_actor_label(f"TowerSurround_NoGrass_Plaza{k}")
    g.set_folder_path("Tower2/Surround")
    g.set_editor_property("tags", [unreal.Name(TAG)])
    g.set_editor_property("is_spatially_loaded", False)
R_PLAZA = 1100 * plaza_scale

# 벤치 둘: 광장 가장자리, 제단을 본다(길 쪽 · 탑 쪽은 피한다)
benches = 0
for a_deg in range(0, 360, 15):
    a = math.radians(a_deg)
    bx, by = cx + math.cos(a) * (R_PLAZA + 120), cy + math.sin(a) * (R_PLAZA + 120)
    if benches < 2 and not free(bx, by, 120, near_fixed=60):
        log(f"벤치 {a_deg}° 안 됨: {why(bx, by, 120, near_fixed=60)}")
    if benches < 2 and free(bx, by, 120, near_fixed=60):
        spawn("SM_Tower2_Bench", bx, by, a_deg + 90)
        claimed.append((bx, by, 150))
        benches += 1


claimed.append((cx, cy, 11.2 * 100 * plaza_scale))     # 벤치는 광장 가장자리에 붙인다 — 광장 자리는 그 뒤에 잡는다


def first_free(cands, rad, tall=False, h=330.0):
    for x, y in cands:
        if free(x, y, rad, tall, h=h):
            return x, y
    return None


def ring(cx_, cy_, r0, r1, n=40, seed_off=0.0):
    out = []
    for i in range(n):
        a = seed_off + 2 * math.pi * i / n
        r = r0 + (r1 - r0) * ((i * 7) % n) / n
        out.append((cx_ + math.cos(a) * r, cy_ + math.sin(a) * r))
    return out


# 우물: 광장 바깥, 탑 쪽에서 남 · 북으로
well_c = [(cx + math.cos(math.radians(a)) * (R_PLAZA + d), cy + math.sin(math.radians(a)) * (R_PLAZA + d)) for d in (400, 700, 1000) for a in range(90, 280, 15)]
spot = first_free(well_c, 200, tall=True)  # 높이 3.3 m
if not spot:
    log("우물 자리 없음: " + "; ".join(why(x, y, 200, True) for x, y in well_c[:6]))
if spot:
    spawn("SM_Tower2_Well", spot[0], spot[1], math.degrees(math.atan2(cy - spot[1], cx - spot[0])), tall=True, height_cm=320)
    claimed.append((spot[0], spot[1], 220))
# 이야기 돌 무더기 · 장작(탑 벽 곁)
spot = first_free([(cx + math.cos(math.radians(a)) * (R_PLAZA + 250), cy + math.sin(math.radians(a)) * (R_PLAZA + 250)) for a in (300, 60, 330, 30)], 120)
if spot:
    spawn("SM_Tower2_Cairn", spot[0], spot[1], rng.uniform(0, 360))
    claimed.append((spot[0], spot[1], 120))
for a_deg in (35, 325, 55, 305):
    a = math.radians(a_deg)
    wx, wy = math.cos(a) * (R_OUT + 160), math.sin(a) * (R_OUT + 160)
    if free(wx, wy, 130):
        spawn("SM_Tower2_Woodpile", wx, wy, a_deg)
        claimed.append((wx, wy, 150))
        break
# 화단 다섯: 현관 양옆 · 탑 밑동 둘레(뜰 보라 · 마나초)
beds = 0
bed_spots = []
for a_deg in (18, -18, 55, -55, 90, -90, 130, -130):
    a = math.radians(a_deg)
    fx, fy = math.cos(a) * (R_OUT + 330), math.sin(a) * (R_OUT + 330)
    if beds >= 5 or not free(fx, fy, 200):
        continue
    yaw = a_deg + 90
    spawn("SM_Tower2_FlowerBed", fx, fy, yaw)
    claimed.append((fx, fy, 200))
    kind = "Mana" if beds in (1, 3) else None
    bed_spots.append((fx, fy, yaw))
    for k in range(42):                     # 빽빽하게(첫 판 14 는 앞마당 바닥 겹 데이지 · 덤불에 묻혔다)
        u, v = rng.uniform(-1.65, 1.65), rng.uniform(-0.55, 0.55)
        ux = fx + (u * math.cos(math.radians(yaw)) - v * math.sin(math.radians(yaw))) * 100
        uy = fy + (u * math.sin(math.radians(yaw)) + v * math.cos(math.radians(yaw))) * 100
        add_inst(kind or rng.choice(("Flower1", "Flower3")), ux, uy, rng.uniform(1.1, 1.5), z_off=22, sink=0)
    beds += 1
# 떠 있는 작은 룬 돌 셋 — 탑 둘레 하늘(4~8 m)
for a_deg, h in ((100, 520), (215, 680), (310, 820)):
    a = math.radians(a_deg)
    add_inst("FloatRune", math.cos(a) * (R_OUT + 420), math.sin(a) * (R_OUT + 420), rng.uniform(0.9, 1.2), z_off=h, pitch=rng.uniform(-12, 12), roll=rng.uniform(-12, 12), sink=0)
# 뜰 꽃: 탑 밑동 · 광장 가장자리 · 길 가장자리(빽빽하게)
n = 0
while n < 420:
    a = rng.uniform(0, 2 * math.pi)
    r = rng.uniform(R_OUT + 150, 5000)
    x, y = math.cos(a) * r, math.sin(a) * r
    if math.hypot(x - cx, y - cy) < R_PLAZA + 60:
        continue
    if free(x, y, 30, near_fixed=80):
        add_inst(rng.choice(("Flower1", "Flower3")), x, y, rng.uniform(0.9, 1.4))
    n += 1
# 황금 잎 큰 나무 둘(액자 — 시야 원뿔 밖)
TREE_H = unreal.load_asset(f"{SHF}/Meshes/Trees/SM_Tree_Broadleaf_2").get_bounding_box().max.z   # 팩 활엽수 키(cm) — 가림 검사는 실제 키로
gold = 0
gold_side = None
for a_deg, r in [(s_ * a_, r_) for a_ in (50, 60, 70, 80, 95, 110) for r_ in (3800, 4400, 5000) for s_ in (1, -1)]:
    a = math.radians(a_deg)
    x, y = math.cos(a) * r, math.sin(a) * r
    if gold < 2 and not free(x, y, 450, tall=True, near_fixed=200, h=TREE_H * 1.45):
        log(f"황금 나무 {a_deg}° {r / 100:.0f} m 안 됨: {why(x, y, 450, True, 200, TREE_H * 1.45)}")
    if gold < 2 and free(x, y, 450, tall=True, near_fixed=200, h=TREE_H * 1.45) and (gold == 0 or (a_deg > 0) != gold_side):
        gold_side = a_deg > 0
        add_inst("TreeGold", x, y, rng.uniform(1.25, 1.45))
        claimed.append((x, y, 500))
        report["placed"].append({"mesh": "TreeGold", "x": round(x), "y": round(y), "tall": True, "h": round(TREE_H * 1.45)})
        gold += 1

# ═════ 50~150 m — 정원과 길 ═════
# 마나 길: 판석 줄 셋이 탑 쪽으로 모인다(낮엔 옅게, 밤엔 푸르게 — 판석의 RuneBlue)
for a_deg in (38, -42, 160):
    a = math.radians(a_deg)
    r = 14500.0
    while r > 5500:
        jx, jy = math.cos(a) * r + rng.uniform(-40, 40), math.sin(a) * r + rng.uniform(-40, 40)
        if free(jx, jy, 60, near_fixed=60):
            add_inst("Ley", jx, jy, rng.uniform(0.9, 1.1), yaw=a_deg + rng.uniform(-6, 6), sink=5)
        r -= 520
        a += math.radians(rng.uniform(-0.6, 0.6))
# 떠 있는 돌 무리(탑 쪽으로 기운다) — 초원의 부유석을 미리 보여 준다
fa = math.radians(-35)
fx0, fy0 = math.cos(fa) * 10500, math.sin(fa) * 10500
if not free(fx0, fy0, 600, tall=True):
    fa = math.radians(-20)
    fx0, fy0 = math.cos(fa) * 11500, math.sin(fa) * 11500
for k in range(7):
    x, y = fx0 + rng.uniform(-500, 500), fy0 + rng.uniform(-500, 500)
    add_inst("FloatRune", x, y, rng.uniform(1.2, 2.2), z_off=rng.uniform(250, 700), yaw=math.degrees(math.atan2(-y, -x)), pitch=rng.uniform(-18, 18), roll=rng.uniform(-10, 10), sink=0)
claimed.append((fx0, fy0, 700))
report["placed"].append({"mesh": "FloatCluster", "x": round(fx0), "y": round(fy0), "tall": True, "h": 900})
# 빛나는 꽃 군락 넷 · 꽃 띠(길 곁)
for k in range(4):
    for _ in range(30):
        a = rng.uniform(-math.pi, math.pi)
        r = rng.uniform(6000, 14000)
        x, y = math.cos(a) * r, math.sin(a) * r
        if free(x, y, 300, near_fixed=150):
            for _ in range(26):
                add_inst("Mana", x + rng.gauss(0, 220), y + rng.gauss(0, 220), rng.uniform(0.9, 1.3))
            claimed.append((x, y, 300))
            break
for side in (-1, 1):
    x = porch_x + 1200
    while x < min(ROAD_END + 4000, 15000):
        cyr, hw = road(min(x, ROAD_END))
        for _ in range(4):
            fx = x + rng.uniform(-150, 150)
            fy = cyr + side * (hw + rng.uniform(150, 420))
            if free(fx, fy, 20, near_fixed=60):
                add_inst(rng.choice(("Flower1", "Flower3")), fx, fy, rng.uniform(1.0, 1.4))
        x += 120
# 가르침 띠(불 · 물 · 바람): 가장 가까운 초원 소품 셋을 튜토리얼 거점 길 곁으로 옮긴다(새 복제 액터 없음)
base = markers.get("Tut_BaseSite")
moved = {}
if base:
    ux, uy = base.x / math.hypot(base.x, base.y), base.y / math.hypot(base.x, base.y)
    for kind, dist in (("D02_DryGrass", 7000), ("D03_ThirstyFlower", 8500), ("D01_WindCotton", 10000)):
        props = [a for a in actors if a.get_class().get_name() == "GrimReactiveProp" and str(a.get_editor_property("prop_id")) == kind]
        if not props:
            continue
        near = min(props, key=lambda a: math.hypot(a.get_actor_location().x, a.get_actor_location().y))
        side = -1 if kind == "D03_ThirstyFlower" else 1
        tx, ty = ux * dist - uy * side * 600, uy * dist + ux * side * 600
        for _ in range(12):
            if free(tx, ty, 150, near_fixed=100):
                break
            tx, ty = tx + rng.uniform(-300, 300), ty + rng.uniform(-300, 300)
        z = ground_at(tx, ty)
        if z is None:
            continue
        old = near.get_actor_location()
        moved[near.get_actor_label()] = [old.x, old.y, old.z]
        near.set_actor_location(unreal.Vector(tx, ty, z + (old.z - (ground_at(old.x, old.y) or old.z))), False, False)
        claimed.append((tx, ty, 200))
        log(f"가르침 띠: {kind} {near.get_actor_label()} → ({tx:.0f}, {ty:.0f}) 탑에서 {math.hypot(tx, ty) / 100:.0f} m")
json.dump(dict(moved, _hidden=hidden), open(MOVED_JSON, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

# ═════ 150~300 m — 가장자리 ═════
# 선돌 원: 탑을 바라보는 높은 자리(탑 반대쪽 — 길과 다른 방향)
best = None
for a_deg in range(140, 260, 10):
    for r in (18000, 21000, 24000):
        a = math.radians(a_deg)
        x, y = math.cos(a) * r, math.sin(a) * r
        z = ground_at(x, y)
        if z is None or slope_at(x, y, 400) > 10 or not free(x, y, 900, tall=True, h=400):
            continue
        if best is None or z > best[2]:
            best = (x, y, z)
if best:
    sx, sy, _ = best
    face = math.degrees(math.atan2(-sy, -sx))
    for k in range(7):
        a = math.radians(face + 180 + (k - 3) * 40)                # 탑 쪽은 열어 둔다(말굽)
        px, py = sx + math.cos(a) * 700, sy + math.sin(a) * 700
        spawn("SM_Tower2_StandingStone_" + ("A" if k % 2 else "B"), px, py, math.degrees(a) + 180 + rng.uniform(-12, 12), rng.uniform(0.95, 1.25), sink=30, tall=True, height_cm=330)
    claimed.append((sx, sy, 900))
    log(f"선돌 원: ({sx:.0f}, {sy:.0f}) 탑에서 {math.hypot(sx, sy) / 100:.0f} m")
# 큰 고목(랜드마크 크기, 탑과 한 화면) — 황금 잎
for a_deg in (120, 135, 105, 150):
    a = math.radians(a_deg)
    x, y = math.cos(a) * 17500, math.sin(a) * 17500
    if free(x, y, 900, tall=True, h=TREE_H * 2.3):
        add_inst("TreeGold", x, y, 2.3)
        report["placed"].append({"mesh": "TreeGoldBig", "x": round(x), "y": round(y), "tall": True, "h": round(TREE_H * 2.3)})
        claimed.append((x, y, 900))
        break
# 꽃 무리(구역 색) — 300 m 쪽으로 갈수록 성기게
for _ in range(60):
    a = rng.uniform(-math.pi, math.pi)
    r = math.sqrt(rng.uniform(15000 ** 2, 30000 ** 2))
    x, y = math.cos(a) * r, math.sin(a) * r
    if free(x, y, 400, near_fixed=150):
        for _ in range(int(18 * (1.4 - r / 30000))):
            add_inst(rng.choice(("Flower1", "Flower3")), x + rng.gauss(0, 300), y + rng.gauss(0, 300), rng.uniform(0.9, 1.3))

# ───── 앞마당 바닥 겹(tower_yard_ground.py) 가운데 광장 · 화단 위에 난 것을 걷는다 ─────
# 그 스크립트가 먼저 돈다(파이프라인 순서) — 폴리지 타입마다 인스턴스를 모아 광장 · 화단 안 것만 빼고 다시 넣는다(같은 메시 · 재질 컴포넌트 = 그 타입)
def prune_yard_foliage():
    first = []      # 1판 마당판(원) · 화단(상자) — 그 위로 바닥 겹 돌 · 풀이 솟지 않게
    for fa in KEEP_FIRST:
        o, e = fa.get_actor_bounds(False)
        first.append((fa.get_actor_label().startswith("TA_Tower_Court"), o.x, o.y, e.x, e.y))

    def inside(x, y):
        if math.hypot(x - cx, y - cy) < R_PLAZA + 40:
            return True
        for disc, ox, oy, ex, ey in first:
            if disc and math.hypot(x - ox, y - oy) < ex + 40:
                return True
            if not disc and abs(x - ox) < ex + 20 and abs(y - oy) < ey + 20:
                return True
        for bx, by, byaw in bed_spots:
            a = math.radians(-byaw)
            lx = (x - bx) * math.cos(a) - (y - by) * math.sin(a)
            ly = (x - bx) * math.sin(a) + (y - by) * math.cos(a)
            if abs(lx) < 200 and abs(ly) < 95:
                return True
        return False
    removed = 0
    for path in eal.list_assets(FT_DIR, recursive=False, include_folder=False):
        if "FT_TowerYard_" not in path or "_Tree_" in path:
            continue
        ft = eal.load_asset(path)
        if ft is None or not ft.get_class().get_name().startswith("FoliageType"):
            continue
        mesh_path = ft.get_editor_property("mesh").get_path_name()
        mats = [m.get_path_name() for m in (ft.get_editor_property("override_materials") or []) if m]
        keep, drop = [], 0
        for a in actor_subsystem.get_all_level_actors():
            if a.get_class().get_name() != "InstancedFoliageActor":
                continue
            for c in a.get_components_by_class(unreal.InstancedStaticMeshComponent):
                m = c.get_editor_property("static_mesh")
                if m is None or m.get_path_name() != mesh_path or [x.get_path_name() for x in (c.get_editor_property("override_materials") or []) if x] != mats:
                    continue
                for i in range(c.get_instance_count()):
                    t = c.get_instance_transform(i, True)
                    if inside(t.translation.x, t.translation.y):
                        drop += 1
                    else:
                        keep.append(t)
        if drop:
            unreal.InstancedFoliageActor.remove_all_instances(world, ft)
            if keep:
                unreal.InstancedFoliageActor.add_instances(world, ft, keep)
            removed += drop
    log(f"광장 · 화단 위 앞마당 바닥 겹 걷음 {removed}")


prune_yard_foliage()

# ───── 폴리지 넣기 · 저장 · 보고 ─────
total = 0
for kind, transforms in inst.items():
    if transforms and FT[kind]:
        unreal.InstancedFoliageActor.add_instances(world, FT[kind], transforms)
        total += len(transforms)
report["foliage"] = {k: len(v) for k, v in inst.items()}
report["moved"] = moved
os.makedirs(os.path.dirname(REPORT), exist_ok=True)
json.dump(report, open(REPORT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
log("폴리지 " + ", ".join(f"{k}={len(v)}" for k, v in inst.items()) + f", 액터 {len([p for p in report['placed'] if 'label' in p])}, 모두 {total}")
if not unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True):
    raise RuntimeError("저장 실패")
remove_old_files()
log("끝")
