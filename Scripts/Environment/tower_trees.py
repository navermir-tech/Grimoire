# 탑 600 m 안 나무 바꾸기(아트 톤 2차 2단계, 2026-12-01 — 사용자 「나무는 표본을 다듬어보자」, docs/art/art-tone-pass2.md 「2」).
#   (먼저) python art/tools/make_tree_textures.py ; blender -b --factory-startup -P art/tools/blender_oak.py -- Big1 Big2 Big3 Mid1 Mid2 Mid3 Small1 Small2 Bush1 Bush2 Bush3
#   UnrealEditor-Cmd.exe Grimoire.uproject -run=pythonscript -script="<경로>\Scripts\Environment\tower_trees.py" -unattended -nop4 -nosplash -nullrhi
#   GRIM_TREES_REVERT=1 이면 우리 참나무 폴리지를 걷고 뺀 StyleHex · 옛 앞마당 나무를 json 에서 되살린다.
#
# 하는 일
# 1) 참나무 11 종(큰 셋 · 중간 셋 · 작은 둘 · 덤불 셋)을 가져와 LOD 셋 · 줄기 캡슐 충돌, 폴리지 타입 FT_GrimOak_<종>(컬 360~480 m, 그림자 — StyleHex 나무와 같은 규칙).
# 2) 탑 600 m 안 StyleHex 나무(FT_Dress_Broadleaf1/2 · Birch1/2)와 3판 앞마당 나무(FT_TowerYard_Tree_*)를 뺀다(tower_trees_removed.json — 원본 스크립트는 그대로).
# 3) 뺀 자리마다 키가 비슷한 종을 놓는다(이웃 넷과 같은 변형은 피함 · 돌림 · 크기 0.85~1.15). 탑 몸을 가리면(blocks_view — 탑 둘레 꾸밈의 시야 규칙) 한 단계 작은 종, 그래도 가리면 덤불.
# 4) 배치에 이유를 둔다: 나무 무리 가장자리에 덤불(나무 셋 중 하나에 1~3), 바위 · 물가 · 길섶 덤불 무리, 탑 앞 50~300 m 빈 잔디에 작은 숲 덩이 여섯(시야 원뿔 밖, 길 · 튜토리얼 자리 피함).
import json
import math
import os
import random
import sys

import unreal

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from oak_assets import DIR, ROOT, eal, finish_tree, import_tex, import_tree, log, make_bark, make_leaf, tree_info  # noqa: E402

REVERT = os.environ.get("GRIM_TREES_REVERT") == "1"
JSON = os.path.join(HERE, "tower_trees_removed.json")
RADIUS = 60000.0
NAMES = ["Big1", "Big2", "Big3", "Mid1", "Mid2", "Mid3", "Small1", "Small2", "Bush1", "Bush2", "Bush3"]
FAMILY = {"Big": ["Big1", "Big2", "Big3"], "Mid": ["Mid1", "Mid2", "Mid3"], "Small": ["Small1", "Small2"], "Bush": ["Bush1", "Bush2", "Bush3"]}
SMALLER = {"Big": "Mid", "Mid": "Small", "Small": "Bush", "Bush": None}
OLD_FT = ["/Game/Grimoire/Terrain/Dress/FT_Dress_Broadleaf1", "/Game/Grimoire/Terrain/Dress/FT_Dress_Broadleaf2",
          "/Game/Grimoire/Terrain/Dress/FT_Dress_Birch1", "/Game/Grimoire/Terrain/Dress/FT_Dress_Birch2"]
VIEWS = {"yard": (9000, 600), "road": (21000, 3000), "300": (29000, -7500), "600": (42000, 42000), "sea": (-30000, -6000), "overlook": (11000, -8000)}
CONE, EYE, TOWER_KEEP_Z = 12.0, 180.0, 1500.0
KEEP = {"Tut_Yard": 1200, "Tut_CreatureSpot": 1000, "Tut_Campfire": 1300, "Tut_CampSite": 600, "Tut_BaseSite": 900, "Hunter_Camp": 900}
rng = random.Random(20261201)

unreal.EditorLoadingAndSavingUtils.load_map("/Game/Grimoire/Maps/L_OpenBeta")
world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
subsys = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
wpbl = unreal.WorldPartitionBlueprintLibrary
d = wpbl.get_actor_descs()
wpbl.load_actors([x.guid for x in (d[1] if isinstance(d, tuple) else d)])
actors = subsys.get_all_level_actors()


def ground(x, y):
    hit = unreal.SystemLibrary.line_trace_single(world, unreal.Vector(x, y, 60000), unreal.Vector(x, y, -60000), unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, False, [], unreal.DrawDebugTrace.NONE, True)
    t = hit.to_tuple()
    if not t[0]:
        return None
    cls = t[9].get_class().get_name() if t[9] else ""
    return t[4].z if "Landscape" in cls else None          # 땅(랜드스케이프)만 — 지붕 · 바위 위에 서지 않게


G0 = ground(0, 0) or 4500.0
_vz = {}


def blocks_view(x, y, h):
    tz = G0 + TOWER_KEEP_Z
    for name, (vx, vy) in VIEWS.items():
        if name not in _vz:
            _vz[name] = (ground(vx, vy) or (0.0 if name == "sea" else G0)) + EYE
        dx, dy, px, py = -vx, -vy, x - vx, y - vy
        d_t, d_p = math.hypot(dx, dy), math.hypot(px, py)
        if d_p < 1 or d_p > d_t or (dx * px + dy * py) / (d_t * d_p) <= math.cos(math.radians(CONE)):
            continue
        top = (ground(x, y) or G0) + h
        if (top - _vz[name]) / d_p > (tz - _vz[name]) / d_t:
            return name
    return None


def ft_key(ft):
    return ft.get_editor_property("mesh").get_path_name(), [m.get_path_name() for m in (ft.get_editor_property("override_materials") or []) if m]


def instances(ft):
    mp, mats = ft_key(ft)
    out = []
    for a in actors:
        if a.get_class().get_name() != "InstancedFoliageActor":
            continue
        for c in a.get_components_by_class(unreal.InstancedStaticMeshComponent):
            m = c.get_editor_property("static_mesh")
            if m is None or m.get_path_name() != mp or [x.get_path_name() for x in (c.get_editor_property("override_materials") or []) if x] != mats:
                continue
            out += [c.get_instance_transform(i, True) for i in range(c.get_instance_count())]
    return out


def tf_json(t):
    r = t.rotation.rotator()
    return [t.translation.x, t.translation.y, t.translation.z, r.roll, r.pitch, r.yaw, t.scale3d.x, t.scale3d.y, t.scale3d.z]


def tf_from(v):
    return unreal.Transform(unreal.Vector(v[0], v[1], v[2]), unreal.Rotator(v[3], v[4], v[5]), unreal.Vector(v[6], v[7], v[8]))


old_fts = [eal.load_asset(p) for p in OLD_FT if eal.does_asset_exist(p)]
for p in eal.list_assets("/Game/Grimoire/Environment/Tower2/Foliage", recursive=False, include_folder=False):   # 3판 앞마당 나무 · 둘레 꾸밈 황금 나무(StyleHex 메시)
    n = p.split("/")[-1].split(".")[0]
    a_ = eal.load_asset(p) if n.startswith("FT_") else None
    if a_ and a_.get_class().get_name().startswith("FoliageType") and "SM_Tree_" in a_.get_editor_property("mesh").get_path_name() and not n.startswith("FT_TowerYard_Tree_"):
        old_fts.append(a_)
for p in eal.list_assets("/Game/Grimoire/Environment/Tower2/Foliage", recursive=False, include_folder=False):
    n = p.split("/")[-1].split(".")[0]
    if n.startswith("FT_TowerYard_Tree_"):
        old_fts.append(eal.load_asset(p))

# 우리 폴리지 타입
oak_fts = {}
for n in NAMES:
    path = f"{DIR}/FT_GrimOak_{n}"
    if eal.does_asset_exist(path):
        oak_fts[n] = eal.load_asset(path)

if REVERT:
    for ft in oak_fts.values():
        unreal.InstancedFoliageActor.remove_all_instances(world, ft)
    if os.path.exists(JSON):
        prev = json.load(open(JSON, encoding="utf-8"))
        for path, tfs in prev["removed"].items():
            unreal.InstancedFoliageActor.add_instances(world, eal.load_asset(path), [tf_from(v) for v in tfs])
        os.remove(JSON)
    unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
    log("나무 되돌림")
    raise SystemExit(0)

leaf = make_leaf(import_tex("T_GrimOak_Leaves"))
bark = make_bark(import_tex("T_GrimOak_Bark"), import_tex("T_GrimOak_Bark_N", normal=True))
info = {}
for n in NAMES:
    mesh = import_tree(f"SM_GrimOak_{n}", bark, leaf)
    finish_tree(mesh, f"SM_GrimOak_{n}")
    info[n] = tree_info(f"SM_GrimOak_{n}")
    bush = n.startswith("Bush")
    ft = unreal.GrimTerrainEditorLibrary.create_foliage_type_asset(f"{DIR}/FT_GrimOak_{n}", mesh, None, 12000 if bush else 36000, 16000 if bush else 48000, not bush, not bush)
    ft.set_editor_property("mesh", mesh)
    ft.set_editor_property("cull_distance", unreal.Int32Interval(12000 if bush else 36000, 16000 if bush else 48000))
    ft.set_editor_property("cast_shadow", not bush)
    eal.save_loaded_asset(ft)
    oak_fts[n] = ft
    log(f"{n}: 높이 {info[n]['height']:.1f} m · 수관 반지름 {info[n]['crown_r']:.1f} m")

# 지난 우리 배치 걷기(다시 돌려도 같은 결과)
for ft in oak_fts.values():
    unreal.InstancedFoliageActor.remove_all_instances(world, ft)

# 2) 600 m 안 옛 나무 빼기(첫 판만 — json 이 있으면 json 이 원본)
prev = json.load(open(JSON, encoding="utf-8")) if os.path.exists(JSON) else None
removed = prev["removed"] if prev else {}
if True:                                                   # 매번 600 m 안 남은 옛 나무를 더 찾아 json 에 보탠다(새로 잡힌 타입 — 황금 나무 등)
    for ft in old_fts:
        tfs = instances(ft)
        inside = [t for t in tfs if math.hypot(t.translation.x, t.translation.y) < RADIUS]
        keep = [t for t in tfs if math.hypot(t.translation.x, t.translation.y) >= RADIUS]
        if not inside:
            continue
        removed.setdefault(ft.get_path_name().split(".")[0], []).extend(tf_json(t) for t in inside)
        unreal.InstancedFoliageActor.remove_all_instances(world, ft)
        if keep:
            unreal.InstancedFoliageActor.add_instances(world, ft, keep)
    json.dump({"radius_cm": RADIUS, "removed": removed}, open(JSON, "w", encoding="utf-8"), indent=0)
log(f"뺀 옛 나무 {sum(len(v) for v in removed.values())}")

# 3) 자리마다 비슷한 키의 참나무
markers = {}
for a in actors:
    lab = a.get_actor_label()
    if lab in KEEP or any(str(t) == lab for t in a.tags):
        markers[lab] = a.get_actor_location()
paths = [a.get_actor_location() for a in actors if any(str(t) == "Terrain.Path" for t in a.tags)]
placed = []        # (x, y, 종)
out = {n: [] for n in NAMES}


def near_kinds(x, y, k=4):
    return [p[2] for p in sorted(placed, key=lambda p: (p[0] - x) ** 2 + (p[1] - y) ** 2)[:k]]


def keep_ok(x, y, r):
    if math.hypot(x, y) < 2600 + r:                         # 탑 몸 · 버팀벽
        return False
    for lab, rad in KEEP.items():
        m = markers.get(lab)
        if m and math.hypot(x - m.x, y - m.y) < rad + r:
            return False
    for p in paths:
        if math.hypot(x - p.x, y - p.y) < 700 + r * 0.5:      # 길 표지에서 7 m
            return False
    return True


def put(x, y, fam, scale=None, force=False):
    while fam:
        choices = [n for n in FAMILY[fam] if n not in near_kinds(x, y)] or FAMILY[fam]
        n = rng.choice(choices)
        s = scale or rng.uniform(0.85, 1.15)
        h = info[n]["height"] * 100 * s
        if blocks_view(x, y, h) is None and (force or keep_ok(x, y, info[n]["crown_r"] * 100 * s * 0.5)):
            z = ground(x, y)
            if z is None:
                return None
            out[n].append(unreal.Transform(unreal.Vector(x, y, z - 15), unreal.Rotator(0, 0, rng.uniform(0, 360)), unreal.Vector(s, s, s)))
            placed.append((x, y, n))
            return n
        fam = SMALLER[fam]
    return None


for path, tfs in removed.items():
    for v in tfs:
        sc = v[8]
        fam = "Big" if sc >= 1.0 else ("Mid" if sc >= 0.8 else "Small")       # StyleHex 배율은 0.7~1.3 쯤 — 큰 참나무가 약 30 %
        if "TowerYard" in path:
            fam = "Mid"
        n = put(v[0], v[1], fam)
        if n and not n.startswith("Bush") and rng.random() < 0.34:        # 숲 가장자리 덤불
            for _ in range(rng.randint(1, 3)):
                a = rng.uniform(0, 2 * math.pi)
                r = info[n]["crown_r"] * 100 * rng.uniform(0.7, 1.1)
                put(v[0] + math.cos(a) * r, v[1] + math.sin(a) * r, "Bush")

# 4) 탑 앞 50~300 m 빈 잔디에 작은 숲 덩이 — 시야 원뿔 밖, 길 · 튜토리얼 자리 피함
groves = 0
tries = 0
while groves < 12 and tries < 900:
    tries += 1
    a = rng.uniform(-80, 80)                                   # 탑 동쪽(앞마당 · 큰길 쪽) 반원
    r = rng.uniform(6000, 30000)
    cx, cy = r * math.cos(math.radians(a)), r * math.sin(math.radians(a))
    if any(math.hypot(cx - p[0], cy - p[1]) < 3500 for p in placed if p[2].startswith(("Big", "Mid"))):
        continue
    if not keep_ok(cx, cy, 1500) or blocks_view(cx, cy, 1300):
        continue
    n0 = put(cx, cy, "Big" if r > 15000 else "Mid")
    if not n0:
        continue
    groves += 1
    for _ in range(rng.randint(1, 3)):
        aa = rng.uniform(0, 2 * math.pi)
        rr = rng.uniform(700, 1300)
        put(cx + math.cos(aa) * rr, cy + math.sin(aa) * rr, rng.choice(["Mid", "Small"]))
    for _ in range(rng.randint(2, 4)):
        aa = rng.uniform(0, 2 * math.pi)
        rr = rng.uniform(900, 1700)
        put(cx + math.cos(aa) * rr, cy + math.sin(aa) * rr, "Bush")

# 바위 곁 덤불: 600 m 안 큰 바위 폴리지 곁(드물게)
rock_paths = [p for p in eal.list_assets("/Game/Grimoire/Terrain", recursive=True, include_folder=False) if p.split("/")[-1].startswith(("FT_Dress_Rock", "FT_Dress_Boulder"))]
rock_bush = 0
for p in rock_paths:
    for t in instances(eal.load_asset(p))[:4000]:
        x, y = t.translation.x, t.translation.y
        if math.hypot(x, y) < RADIUS and t.scale3d.x > 1.2 and rng.random() < 0.12:
            a = rng.uniform(0, 2 * math.pi)
            if put(x + math.cos(a) * 250, y + math.sin(a) * 250, "Bush"):
                rock_bush += 1

for n, tfs in out.items():
    if tfs:
        unreal.InstancedFoliageActor.add_instances(world, oak_fts[n], tfs)
counts = {n: len(v) for n, v in out.items()}
log(f"놓음 {sum(counts.values())}: {counts} · 숲 덩이 {groves} · 바위 곁 덤불 {rock_bush}")
# 표본 액터(OakSample)는 걷는다 — 이제 폴리지가 맡는다
old_files = []
for a in [a for a in actors if a.actor_has_tag("OakSample")]:
    pkg = a.get_package().get_name()
    if pkg.startswith("/Game/__ExternalActors__/"):
        old_files.append(os.path.join(ROOT, "Content", *pkg[len("/Game/"):].split("/")) + ".uasset")
    subsys.destroy_actor(a)
if not unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True):
    raise RuntimeError("저장 실패")
gone = sum(1 for f in old_files if os.path.exists(f) and (os.remove(f) or True))
log(f"표본 액터 파일 {gone} 지움")
json.dump({"placed": [[round(p[0]), round(p[1]), p[2]] for p in placed]}, open(os.path.join(ROOT, "Saved", "tower_trees_placed.json"), "w"), indent=0)
log("끝")
