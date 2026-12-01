# 탑 밑동 화단 다섯 다시 심기(2026-12-01 — docs/art/art-tone-pass2.md 「화단」): tower_surround_place.py 가 화단(SM_Tower2_FlowerBed)에
# 꽃송이 메시(포레스트 팩 SM_Fol_Flower_Clump — 납작한 꽃 카드 묶음, 잎 · 줄기 없음)만 42 개씩 흙 위에 눕혀 심어서, 멀리서는
# 「하늘색 · 파랑 · 연보라 납작한 잎 무더기」로 읽혔다(대홀 전망 60 · 90 · 270 · 300°). 재질(M_GrimFlower)은 설계대로 — 심는 법을 바꾼다:
#   잎 바탕: 풀꽃 팩 낮은 잎 풀(SM_Fol_Plant_19 · Plant_9, 팩 재질) 으로 흙을 덮고
#   꽃: 같은 꽃송이를 수를 줄이고(24) 작게 잎 위로 올려 조금씩 기울여 — 잎 사이에 핀 꽃
# tower_surround_place.py 를 다시 돌리면 그 뒤에 이것을 다시 돌린다(되풀이해도 같은 결과 — 잎 바탕 폴리지 타입을 비우고, 화단 안 꽃만 바꾼다).
#   UnrealEditor-Cmd.exe Grimoire.uproject -run=pythonscript -script="<경로>\Scripts\Tutorial\tower_flower_beds.py" -unattended -nop4 -nosplash -nullrhi
import math
import random

import unreal

MAP_PATH = "/Game/Grimoire/Maps/L_OpenBeta"
FT_DIR = "/Game/Grimoire/Environment/Tower2/Foliage"
SHG = "/Game/StyleHex_Studio/Free_Packs/FREE_Stylized_Grass_Flowers_Foliage/Meshes"
FLOWER_FT = {"Flower1": f"{FT_DIR}/FT_TowerSurround_Flower1", "Flower3": f"{FT_DIR}/FT_TowerSurround_Flower3", "Mana": f"{FT_DIR}/FT_TowerSurround_Mana"}
LEAF_MESHES = {"BedLeaf19": f"{SHG}/SM_Fol_Plant_19", "BedLeaf9": f"{SHG}/SM_Fol_Plant_9"}
HALF_U, HALF_V = 1.65, 0.55        # 심는 칸(m) — tower_surround_place 와 같다
SOIL_Z = 22.0                      # 흙 윗면(cm, 땅 위)
LEAVES, FLOWERS = 28, 24            # 첫 판 14 · 18 은 흙이 많이 보였다
SEED = 20261201

eal = unreal.EditorAssetLibrary
lib = unreal.GrimTerrainEditorLibrary


def log(msg):
    unreal.log(f"tower_flower_beds: {msg}")


unreal.EditorLoadingAndSavingUtils.load_map(MAP_PATH)
world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
subsys = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
wpbl = unreal.WorldPartitionBlueprintLibrary
d = wpbl.get_actor_descs()
wpbl.load_actors([x.guid for x in (d[1] if isinstance(d, tuple) else d)])
actors = [a for a in subsys.get_all_level_actors() if a]
beds = sorted([a for a in actors if a.get_actor_label().startswith("TowerSurround_FlowerBed")], key=lambda a: a.get_actor_label())
if not beds:
    raise RuntimeError("화단 없음 — tower_surround_place.py 먼저")
bed_xf = [(b.get_actor_location(), b.get_actor_rotation().yaw) for b in beds]


def local(x, y, i):
    loc, yaw = bed_xf[i]
    a = math.radians(-yaw)
    return (x - loc.x) * math.cos(a) - (y - loc.y) * math.sin(a), (x - loc.x) * math.sin(a) + (y - loc.y) * math.cos(a)


def bed_of(x, y):
    for i in range(len(bed_xf)):
        lx, ly = local(x, y, i)
        if abs(lx) < 200 and abs(ly) < 95:
            return i
    return None


def ground_at(x, y, z0):
    hits = unreal.SystemLibrary.line_trace_multi(world, unreal.Vector(x, y, z0 + 5000), unreal.Vector(x, y, z0 - 5000),
                                                 unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, True, [], unreal.DrawDebugTrace.NONE, True)
    for hit in hits or []:
        t = hit.to_tuple()
        if t[9] and "Landscape" in t[9].get_class().get_name():
            return t[4].z
    return z0


# 잎 바탕 폴리지 타입(그림자 없음 · 90 ~ 120 m 에서 끔 — 꽃과 같다)
leaf_ft = {}
for name, mesh_path in LEAF_MESHES.items():
    mesh = unreal.load_asset(mesh_path)
    path = f"{FT_DIR}/FT_TowerSurround_{name}"
    ft = eal.load_asset(path) if eal.does_asset_exist(path) else lib.create_foliage_type_asset(path, mesh, None, 9000, 12000, False, False)
    ft.set_editor_property("mesh", mesh)
    ft.set_editor_property("cull_distance", unreal.Int32Interval(9000, 12000))
    ft.set_editor_property("cast_shadow", False)
    eal.save_loaded_asset(ft)
    unreal.InstancedFoliageActor.remove_all_instances(world, ft)
    leaf_ft[name] = ft

# 화단 안 꽃 걷기(밖의 꽃은 그대로) — 화단마다 마나초였는지 센다
mana_votes = [0] * len(beds)
flower_ft = {k: eal.load_asset(p) for k, p in FLOWER_FT.items()}
removed = 0
for kind, ft in flower_ft.items():
    mesh_path = ft.get_editor_property("mesh").get_path_name()
    mats = [m.get_path_name() for m in (ft.get_editor_property("override_materials") or []) if m]
    keep, drop = [], 0
    for a in actors:
        if a.get_class().get_name() != "InstancedFoliageActor":
            continue
        for c in a.get_components_by_class(unreal.InstancedStaticMeshComponent):
            m = c.get_editor_property("static_mesh")
            if m is None or m.get_path_name() != mesh_path or [x.get_path_name() for x in (c.get_editor_property("override_materials") or []) if x] != mats:
                continue
            for i in range(c.get_instance_count()):
                t = c.get_instance_transform(i, True)
                b = bed_of(t.translation.x, t.translation.y)
                if b is None:
                    keep.append(t)
                else:
                    drop += 1
                    mana_votes[b] += 1 if kind == "Mana" else -1
    if drop:
        unreal.InstancedFoliageActor.remove_all_instances(world, ft)
        if keep:
            unreal.InstancedFoliageActor.add_instances(world, ft, keep)
    removed += drop
log(f"화단 안 꽃 걷음 {removed}")

# 다시 심기
rng = random.Random(SEED)
add = {k: [] for k in list(leaf_ft) + list(flower_ft)}
for i, (loc, yaw) in enumerate(bed_xf):
    mana = mana_votes[i] > 0
    ca, sa = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))

    def world_xy(u, v):
        return loc.x + (u * ca - v * sa) * 100, loc.y + (u * sa + v * ca) * 100

    gz = ground_at(loc.x, loc.y, loc.z)
    # 잎: 칸을 고르게 덮게 격자 + 흔들림, 흙 속에 조금 묻는다
    for k in range(LEAVES):
        u = -HALF_U + (k % 7 + 0.5) * (2 * HALF_U / 7) + rng.uniform(-0.12, 0.12)
        v = -HALF_V + (k // 7 + 0.5) * (2 * HALF_V / 4) + rng.uniform(-0.06, 0.06)
        x, y = world_xy(u, v)
        s = rng.uniform(0.62, 0.85)
        add["BedLeaf19" if k % 3 else "BedLeaf9"].append(unreal.Transform(unreal.Vector(x, y, gz + SOIL_Z - 6), unreal.Rotator(0, 0, rng.uniform(0, 360)), unreal.Vector(s * 1.15, s * 1.15, s)))
    # 꽃: 잎 위(흙에서 14 ~ 26 cm), 작게, 조금 기울여
    for k in range(FLOWERS):
        u, v = rng.uniform(-HALF_U + 0.1, HALF_U - 0.1), rng.uniform(-HALF_V + 0.05, HALF_V - 0.05)
        x, y = world_xy(u, v)
        s = rng.uniform(0.7, 0.95)
        kind = "Mana" if mana else rng.choice(("Flower1", "Flower3"))
        add[kind].append(unreal.Transform(unreal.Vector(x, y, gz + SOIL_Z + rng.uniform(14, 26)), unreal.Rotator(rng.uniform(-14, 14), rng.uniform(-14, 14), rng.uniform(0, 360)), unreal.Vector(s, s, s)))
for kind, transforms in add.items():
    ft = leaf_ft.get(kind) or flower_ft.get(kind)
    if transforms:
        unreal.InstancedFoliageActor.add_instances(world, ft, transforms)
log(f"화단 {len(beds)}(마나초 {sum(1 for v in mana_votes if v > 0)}): " + ", ".join(f"{k}={len(v)}" for k, v in add.items()))
if not unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True):
    raise RuntimeError("저장 실패")
log("끝")
