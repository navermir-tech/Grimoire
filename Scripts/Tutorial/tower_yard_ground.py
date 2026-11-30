# 마법탑 둘레 · 앞마당 바닥 겹겹이(3판 아트 톤, 2026-11-30 — 「둘레가 빈 잔디와 단순한 동그란 나무뿐」).
#
#   tower2_apply.py 다음에: UnrealEditor-Cmd.exe Grimoire.uproject -run=pythonscript -script="<경로>\Scripts\Tutorial\tower_yard_ground.py" -unattended -nop4 -nosplash -nullrhi
#   되돌리기: GRIM_TOWER_YARD_REVERT=1 — 이 스크립트의 폴리지 타입 인스턴스 · 나무 액터를 지운다.
#
# 탑 둘레 · 앞마당 반경 안만(지형 전체는 하지 않는다): 풀 덤불 · 꽃 무리 · 작은 풀 · 길 가장자리 돌 · 자갈 · 낙엽 · 이끼 · 케나풍 큰 둥근 수관 나무.
# 폴리지 타입은 이 스크립트 몫만(FT_TowerYard_*) — 다른 스크립트의 공유 타입은 건드리지 않는다(remove_all 이 다른 타입 인스턴스를 불리는 함정).
# 메시: StyleHex 무료 팩(Fab Standard, 이미 레벨에서 씀) + 우리 키트(나무 · 낙엽 · 이끼 — kit_tower2.py).
import math
import os
import random
import sys

import unreal

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import tower2_plan as P  # noqa: E402

MAP_PATH = "/Game/Grimoire/Maps/L_OpenBeta"
TAG = "TowerYard3"
FT_DIR = "/Game/Grimoire/Environment/Tower2/Foliage"
K2 = "/Game/Grimoire/Environment/Tower2/{0}/StaticMeshes/{0}"
SHF = "/Game/StyleHex_Studio/Free_Packs/FREE_Stylized_Forest_Sample/Meshes/Foliage/{0}"
SHG = "/Game/StyleHex_Studio/Free_Packs/FREE_Stylized_Grass_Flowers_Foliage/Meshes/{0}"
SHR = "/Game/StyleHex_Studio/Free_Packs/FREE_Stylized_Rocks_and_Stones/Meshes/{0}"
REVERT = os.environ.get("GRIM_TOWER_YARD_REVERT") == "1"
rng = random.Random(2026113)


def log(msg):
    unreal.log(f"tower_yard_ground: {msg}")


if not unreal.EditorLoadingAndSavingUtils.load_map(MAP_PATH):
    raise RuntimeError("맵을 열지 못했다")
world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
actor_subsystem = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
eal = unreal.EditorAssetLibrary
wpbl = unreal.WorldPartitionBlueprintLibrary
descs = wpbl.get_actor_descs()
if isinstance(descs, tuple):
    descs = descs[1]
wpbl.load_actors([d.guid for d in descs])
actors = actor_subsystem.get_all_level_actors()
ground0 = next(a for a in actors if a.get_actor_label() == "Tut_Yard").get_actor_location().z

# (폴리지 타입, 메시들, 컬 거리 cm, 그림자) — 메시마다 타입 하나
LAYERS = {
    # 드로 콜 예산(2,000): 첫 판(종류 25)에서 앞마당 2,136 — 폴리지 타입(메시) 가짓수를 줄인다(타입마다 패스 · 그림자마다 드로 콜)
    "Grass": ([SHF.format(f"SM_Fol_Grass_Clump_{k}") for k in (2, 4)], (5000, 7000), False),
    "Flower": ([SHG.format(f"SM_Fol_Flower_Clump_{k}") for k in (1, 3)], (5000, 7000), False),
    "Plant": ([SHG.format(f"SM_Fol_Plant_{k}") for k in (6, 19)] + [SHG.format(f"SM_Fol_Bush_{k}") for k in (2,)], (4500, 6500), False),
    "EdgeStone": ([SHR.format(f"SM_Stone_Small_{k}") for k in (1, 3)], (9000, 12000), False),
    "Pebble": ([SHR.format(f"SM_Stone_Pebble_{k}") for k in (1,)], (3500, 5000), False),
    "Litter": ([K2.format("SM_Tower2_LeafLitter")], (4000, 6000), False),
    "Moss": ([K2.format("SM_Tower2_MossPatch")], (4000, 6000), False),
}
lib = unreal.GrimTerrainEditorLibrary
for path in eal.list_assets(FT_DIR, recursive=False, include_folder=False) if eal.does_directory_exist(FT_DIR) else []:
    old = eal.load_asset(path)
    if old is not None and old.get_class().get_name().startswith("FoliageType"):
        unreal.InstancedFoliageActor.remove_all_instances(world, old)     # 이번 판에 안 쓰는 타입도 비운다(가짓수 줄임)
fts = {}
for layer, (meshes, cull, shadow) in LAYERS.items():
    for mp in meshes:
        mesh = unreal.load_asset(mp)
        if mesh is None:
            log(f"경고: 메시 없음 {mp}")
            continue
        name = f"FT_TowerYard_{layer}_{mesh.get_name()}"
        path = f"{FT_DIR}/{name}"
        ft = eal.load_asset(path) if eal.does_asset_exist(path) else lib.create_foliage_type_asset(path, mesh, None, cull[0], cull[1], shadow, False)
        ft.set_editor_property("mesh", mesh)
        ft.set_editor_property("cull_distance", unreal.Int32Interval(cull[0], cull[1]))
        ft.set_editor_property("cast_shadow", shadow)
        eal.save_loaded_asset(ft)
        fts.setdefault(layer, []).append(ft)
        unreal.InstancedFoliageActor.remove_all_instances(world, ft)
for a in [a for a in actors if a.actor_has_tag(TAG)]:
    actor_subsystem.destroy_actor(a)
if REVERT:
    unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
    log("되돌림 끝")
    raise SystemExit(0)


def ground_at(x, y):
    hits = unreal.SystemLibrary.line_trace_multi(world, unreal.Vector(x, y, ground0 + 8000), unreal.Vector(x, y, ground0 - 8000),
                                                 unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, True, [], unreal.DrawDebugTrace.NONE, True)
    for hit in hits or []:
        t = hit.to_tuple()
        actor = t[9] if len(t) > 9 else None
        if actor and "Landscape" in actor.get_class().get_name():
            return t[4].z
    return None


# 피할 것: 길(석등 짝 가운데 줄), 현관, 앞마당 소품 · 게임 액터
posts = sorted([a.get_actor_location() for a in actors if a.get_actor_label().startswith("Lantern_") and a.get_actor_label().endswith("_Post")], key=lambda v: v.x)
pairs = []
for i in range(0, len(posts) - 1):
    a, b = posts[i], posts[i + 1]
    if abs(a.x - b.x) < 400 and abs(a.y - b.y) > 300:
        pairs.append(((a.x + b.x) / 2, (a.y + b.y) / 2, abs(a.y - b.y) / 2))
pairs = sorted(set(pairs))
porch_x = (P.r_out(0) + 6.5) * 100


def road(x):
    """길 가운데 y · 반폭(cm) — 현관 앞은 y 0, 그 뒤는 석등 짝 사이를 잇는다"""
    pts = [(porch_x, 0.0, 260.0)] + [(px, py, max(220.0, hw - 120)) for px, py, hw in pairs]
    if x <= pts[0][0]:
        return pts[0][1], pts[0][2]
    for (x0, y0, w0), (x1, y1, w1) in zip(pts, pts[1:]):
        if x0 <= x <= x1:
            t = (x - x0) / max(x1 - x0, 1.0)
            return y0 + (y1 - y0) * t, w0 + (w1 - w0) * t
    return pts[-1][1], pts[-1][2]


ROAD_END = (pairs[-1][0] + 600) if pairs else 9500
props = [a.get_actor_location() for a in actors if (str(a.get_folder_path()).startswith(("TowerSite", "Tower2/Yard", "Yard")) or a.actor_has_tag("Tower2"))
         and math.hypot(a.get_actor_location().x, a.get_actor_location().y) > (P.R_BASE + 1) * 100]


def on_road(x, y, pad=0.0):
    if x < porch_x - 200 or x > ROAD_END:
        return False
    cy, hw = road(x)
    return abs(y - cy) < hw + pad


def free(x, y, near=150.0):
    r = math.hypot(x, y)
    if r < (P.R_BASE + 0.4) * 100:
        return False
    if abs(y) < 600 and 0 < x < porch_x + 100 and r < (P.R_BASE + 7.5) * 100:      # 현관
        return False
    if on_road(x, y, 60):
        return False
    return all(math.hypot(x - p.x, y - p.y) > near for p in props)


placed = {k: [] for k in LAYERS}


def add(layer, x, y, scale, yaw=None, sink=2.0, tilt=5.0):
    z = ground_at(x, y)
    if z is None:
        return False
    placed[layer].append(unreal.Transform(unreal.Vector(x, y, z - sink), unreal.Rotator(rng.uniform(-tilt, tilt), rng.uniform(-tilt, tilt), yaw if yaw is not None else rng.uniform(0, 360)),
                                          unreal.Vector(scale, scale, scale)))
    return True


def scatter(layer, count, r0, r1, scale, cluster=0, yard_bias=0.5, tries=12):
    n = 0
    while n < count and tries * count > 0:
        tries -= 1 / max(count, 1)
        if rng.random() < yard_bias:          # 앞마당(동쪽 길 둘레) 쪽
            x, y = rng.uniform(porch_x, ROAD_END), rng.uniform(-2800, 2800)
        else:
            a, r = rng.uniform(0, 2 * math.pi), math.sqrt(rng.uniform(r0 ** 2, r1 ** 2))
            x, y = r * math.cos(a), r * math.sin(a)
        group = [(x, y)] + [(x + rng.gauss(0, 140), y + rng.gauss(0, 140)) for _ in range(cluster)]
        for gx, gy in group:
            if free(gx, gy) and add(layer, gx, gy, rng.uniform(*scale)):
                n += 1


R0 = (P.R_BASE + 0.6) * 100
# 탑 밑동 둘레 띠: 풀 · 작은 풀 · 이끼(벽에 붙어 자란다)
for k in range(220):
    a = rng.uniform(0, 2 * math.pi)
    r = R0 + abs(rng.gauss(0, 140))
    x, y = r * math.cos(a), r * math.sin(a)
    if free(x, y, 100):
        add(rng.choice(["Grass", "Grass", "Plant", "Moss"]), x, y, rng.uniform(0.8, 1.4))
scatter("Grass", 900, R0 + 200, 5200, (0.8, 1.5), cluster=3)
scatter("Flower", 260, R0 + 300, 5000, (0.8, 1.3), cluster=4, yard_bias=0.6)
scatter("Plant", 120, R0 + 100, 4800, (0.8, 1.3), cluster=1)
scatter("Pebble", 220, R0 + 100, 4500, (0.6, 1.2), cluster=2)
scatter("Moss", 50, R0, 4000, (0.7, 1.3))
# 길 가장자리 돌 · 자갈(현관 → 석등 줄 끝, 양쪽)
x = porch_x + 50
while x < ROAD_END:
    cy, hw = road(x)
    for side in (-1, 1):
        y = cy + side * (hw + rng.uniform(5, 45))
        if rng.random() < 0.8 and all(math.hypot(x - p.x, y - p.y) > 120 for p in props):
            add("EdgeStone", x + rng.uniform(-40, 40), y, rng.uniform(0.5, 0.9), sink=6.0, tilt=10)
        if rng.random() < 0.6:
            add("Pebble", x + rng.uniform(-60, 60), y + side * rng.uniform(20, 80), rng.uniform(0.5, 0.9))
    x += rng.uniform(130, 190)

# 나무(케나풍 큰 둥근 수관) — 앞마당 둘레 · 탑 뒤. 줄기 충돌은 숨긴 상자
TREES = [(40, 36, "A", 1.15), (78, 41, "B", 1.0), (122, 38, "C", 1.25), (165, 44, "A", 1.3), (205, 40, "B", 1.1), (245, 37, "C", 1.2),
         (290, 43, "A", 1.05), (322, 39, "B", 1.3), (18, 62, "C", 1.1), (-22, 66, "A", 1.2)]
CUBE = unreal.load_asset("/Engine/BasicShapes/Cube")
trees = 0
for a_deg, r_m, kind, sc in TREES:
    x, y = r_m * 100 * math.cos(math.radians(a_deg)), r_m * 100 * math.sin(math.radians(a_deg))
    if on_road(x, y, 500):
        continue
    z = ground_at(x, y)
    if z is None:
        continue
    yaw = rng.uniform(0, 360)
    for suffix in ("", "_Thin"):
        path = K2.format(f"SM_Tower2_YardTree_{kind}{suffix}")
        if not eal.does_asset_exist(path):
            continue
        t = actor_subsystem.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(x, y, z - 10), unreal.Rotator(0, 0, yaw))
        c = t.static_mesh_component
        c.set_static_mesh(unreal.load_asset(path))
        c.set_collision_profile_name("NoCollision")
        c.set_mobility(unreal.ComponentMobility.STATIC)
        c.set_editor_property("cast_shadow", True)
        t.set_actor_scale3d(unreal.Vector(sc, sc, sc))
        t.set_actor_label(f"TowerYard_Tree_{trees:02d}{suffix}")
        t.set_folder_path("Tower2/YardGround")
        t.set_editor_property("tags", [unreal.Name(TAG)])
    b = actor_subsystem.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(x, y, z + 200 * sc), unreal.Rotator(0, 0, 0))
    b.static_mesh_component.set_static_mesh(CUBE)
    b.static_mesh_component.set_visibility(False, True)
    b.set_actor_hidden_in_game(True)
    b.set_actor_scale3d(unreal.Vector(1.1 * sc, 1.1 * sc, 4.0 * sc))
    b.set_actor_label(f"TowerYard_TreeBlock_{trees:02d}")
    b.set_folder_path("Tower2/YardGround")
    b.set_editor_property("tags", [unreal.Name(TAG)])
    trees += 1
    # 나무 밑 낙엽
    for _ in range(5):
        lx, ly = x + rng.gauss(0, 220), y + rng.gauss(0, 220)
        if free(lx, ly, 80):
            add("Litter", lx, ly, rng.uniform(0.8, 1.4), sink=1.0, tilt=3)

total = 0
for layer, transforms in placed.items():
    if not transforms:
        continue
    types = fts.get(layer, [])
    for i, ft in enumerate(types):
        part = transforms[i::len(types)]
        if part:
            unreal.InstancedFoliageActor.add_instances(world, ft, part)
            total += len(part)
log("겹 " + ", ".join(f"{k}={len(v)}" for k, v in placed.items()) + f", 나무 {trees}, 모두 {total}")
if not unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True):
    raise RuntimeError("저장 실패")
log("끝")
