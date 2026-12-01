# 사과나무 겉(Q282, 2026-12-01 — docs/art/art-tone-pass2.md 「사과나무」): 마탑 근처 2~3 그루 — 튜토리얼 동선에서 보여, 플레이어가 일찍
# 「나무를 치면 열매가 떨어진다」(D33 공격 채집)를 겪게 한다. 지금은 겉과 자리만: 게임 동작(반응 소품 D33_AppleTree)은 메인이 이 자리에 붙인다.
#   blender -b --factory-startup -P art/tools/blender_oak.py -- Apple1 Apple2 Apple3      (먼저 — 몸 SM_GrimApple<n> + 열매 SM_GrimApple<n>_Fruit, 같은 원점)
#   UnrealEditor-Cmd.exe Grimoire.uproject -run=pythonscript -script="<경로>\Scripts\Environment\apple_trees.py" -unattended -nop4 -nosplash -nullrhi
#   GRIM_APPLE_REVERT=1 이면 세운 사과나무만 걷는다(에셋은 둔다).
#
# - 에셋: /Game/Grimoire/Environment/Trees — 몸(줄기 · 잎, M_GrimBark · M_GrimLeafCard · 줄기 캡슐 충돌) · 열매(M_GrimApple, 충돌 없음).
#   D33 표의 Mesh = 몸, AccentMesh = 열매(열매가 빠지면 숨는다)로 바로 쓸 수 있게 원점 · 크기를 맞췄다.
# - 배치: 정적 액터 둘(몸 · 열매) × 그루, 태그 GrimAppleTree · D33Pos(메인이 반응 소품으로 바꿀 자리). 자리 표 SPOTS(아래) — 탑 시야 · 튜토리얼 자리 · 길을 검사해 로그에 남긴다.
#   자리마다 반지름 4 m 안의 참나무 · 덤불 폴리지는 걷는다(겹침).
import json
import math
import os
import sys

import unreal

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, HERE)
from oak_assets import DIR, finish_tree, import_tree, make_apple, tree_info  # noqa: E402

eal = unreal.EditorAssetLibrary
REVERT = os.environ.get("GRIM_APPLE_REVERT") == "1"
TAG = "GrimAppleTree"
OUT_JSON = os.path.join(HERE, "apple_trees.json")
# (이름, x, y, 돌림, 크기, 변형) — 탑 원점 기준 cm. 고른 까닭은 docs/art/art-tone-pass2.md 「사과나무」
SPOTS = json.load(open(OUT_JSON, encoding="utf-8"))["spots"] if os.path.exists(OUT_JSON) else []
VIEWS = {"yard": (9000, 600), "road": (21000, 3000), "300": (29000, -7500), "600": (42000, 42000), "sea": (-30000, -6000), "overlook": (11000, -8000)}
KEEP = {"Tut_Yard": 1200, "Tut_CreatureSpot": 1000, "Tut_Campfire": 1300, "Tut_CampSite": 600, "Tut_BaseSite": 900, "Hunter_Camp": 900}
EYE, TOWER_KEEP_Z, CONE = 180.0, 1500.0, 12.0
CLEAR_R = 400.0


def log(msg):
    unreal.log(f"apple_trees: {msg}")


unreal.EditorLoadingAndSavingUtils.load_map("/Game/Grimoire/Maps/L_OpenBeta")
world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
subsys = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
wpbl = unreal.WorldPartitionBlueprintLibrary
d = wpbl.get_actor_descs()
wpbl.load_actors([x.guid for x in (d[1] if isinstance(d, tuple) else d)])
actors = subsys.get_all_level_actors()

# 지난 배치 걷기(다시 돌려도 같은 결과) — 외부 액터 파일도 지운다
old = [a for a in actors if any(str(t) == TAG for t in a.tags)]
files = []
for a in old:
    try:
        pkg = a.get_package().get_path_name()
        files.append(unreal.Paths.convert_relative_path_to_full(unreal.SystemLibrary.get_project_content_directory()) + pkg.replace("/Game/", "", 1) + ".uasset")
    except Exception:  # noqa: BLE001
        pass
    subsys.destroy_actor(a)
if REVERT:
    unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
    for f in files:
        if os.path.exists(f):
            os.remove(f)
    log(f"사과나무 걷음 {len(old)}")
    raise SystemExit(0)
actors = [a for a in subsys.get_all_level_actors() if a]          # 지운 액터를 빼고 다시(둘째 판 — 지운 액터가 None 으로 남아 멈췄다)


def ground(x, y):
    hit = unreal.SystemLibrary.line_trace_single(world, unreal.Vector(x, y, 60000), unreal.Vector(x, y, -60000), unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, False, [], unreal.DrawDebugTrace.NONE, True)
    t = hit.to_tuple()
    if not t[0]:
        return None
    cls = t[9].get_class().get_name() if t[9] else ""
    return t[4].z if "Landscape" in cls else None


G0 = ground(0, 0) or 4500.0


def blocks_view(x, y, h):
    tz = G0 + TOWER_KEEP_Z
    for name, (vx, vy) in VIEWS.items():
        vz = (ground(vx, vy) or (0.0 if name == "sea" else G0)) + EYE
        dx, dy, px, py = -vx, -vy, x - vx, y - vy
        d_t, d_p = math.hypot(dx, dy), math.hypot(px, py)
        if d_p < 1 or d_p > d_t or (dx * px + dy * py) / (d_t * d_p) <= math.cos(math.radians(CONE)):
            continue
        if ((ground(x, y) or G0) + h - vz) / d_p > (tz - vz) / d_t:
            return name
    return None


markers = {a.get_actor_label(): a.get_actor_location() for a in actors if a.get_actor_label() in KEEP}
# 겹침 검사용 액터 상자(땅 · 폴리지 · 볼륨 · 표지 · 아주 큰 것 빼고) — 첫 판 N1 이 정자(지붕 있는 쉼터)를 뚫고 자랐다: 액터 가운데만 보면 3 m 밖이었다
SKIP_CLS = ("InstancedFoliageActor", "WorldPartitionHLOD", "Landscape", "LandscapeStreamingProxy", "GrimDevLabel", "TargetPoint", "GrimTerrainMarker", "PlayerStart")
boxes = []
for a in actors:
    cn = a.get_class().get_name()
    if cn in SKIP_CLS or cn.endswith("Volume") or "Light" in cn or "Sky" in cn or "Fog" in cn or "PostProcess" in cn or any(str(t) == TAG for t in a.tags):
        continue
    try:
        o, e = a.get_actor_bounds(False)
    except Exception:  # noqa: BLE001
        continue
    if e.x <= 1 or e.y <= 1 or max(e.x, e.y) > 5000 or all(math.hypot(o.x - s_[1], o.y - s_[2]) > 6000 for s_ in SPOTS):   # 자리마다 60 m 안(농가 터처럼 탑에서 먼 자리도)
        continue
    boxes.append((a.get_actor_label(), o, e))


def overlaps(x, y, r):
    """반지름 r 원(갓)이 액터 상자(XY)와 겹치면 그 이름들"""
    out = []
    for lab, o, e in boxes:
        dx = max(abs(x - o.x) - e.x, 0.0)
        dy = max(abs(y - o.y) - e.y, 0.0)
        if math.hypot(dx, dy) < r:
            out.append(lab)
    return out


# 폴리지 나무 · 큰 바위(농가 터 — StyleHex 나무 · 바위 폴리지가 그대로인 곳). 자리마다 40 m 안, 반지름 50 cm 넘는 것만(꽃 · 풀 · 자갈 빼고)
fol = []
for a in actors:
    if a.get_class().get_name() != "InstancedFoliageActor":
        continue
    for c in a.get_components_by_class(unreal.InstancedStaticMeshComponent):
        m = c.get_editor_property("static_mesh")
        if m is None or "SM_GrimOak_" in m.get_name() or not any(k in m.get_name() for k in ("Tree", "Rock", "Boulder", "Stump", "Bush", "Stone_Large", "Cliff")):
            continue
        b = m.get_bounding_box()
        r0 = max(b.max.x - b.min.x, b.max.y - b.min.y) * 0.5
        for i in range(c.get_instance_count()):
            t = c.get_instance_transform(i, True)
            p_ = t.translation
            if any(math.hypot(p_.x - s_[1], p_.y - s_[2]) < 4000 for s_ in SPOTS):
                r = r0 * t.scale3d.x
                if r > 50:
                    fol.append((m.get_name(), p_.x, p_.y, r))


def fol_hits(x, y, crown):
    """갓(반지름의 60 %)과 폴리지 나무 · 바위(반지름의 60 %)가 겹치면 그 이름들 — 갓 끝끼리 조금 닿는 것은 숲처럼 괜찮다"""
    return [n for n, fx, fy, r in fol if math.hypot(x - fx, y - fy) < crown * 0.6 + r * 0.6]


def path_dist(x, y):
    return min((math.hypot(x - p.x, y - p.y) for p in paths), default=99999)
paths = [a.get_actor_location() for a in actors if any(str(t) == "Terrain.Path" for t in a.tags)]

# 에셋
bark = eal.load_asset(f"{DIR}/M_GrimBark")
leaf = eal.load_asset(f"{DIR}/M_GrimLeafCard")
apple = make_apple()
meshes = {}
for n in sorted({s[5] for s in SPOTS} or {"Apple1", "Apple2", "Apple3"}):
    body = import_tree(f"SM_Grim{n}", bark, leaf, apple)
    finish_tree(body, f"SM_Grim{n}")
    fruit = import_tree(f"SM_Grim{n}_Fruit", bark, leaf, apple)
    finish_tree(fruit, f"SM_Grim{n}_Fruit")
    meshes[n] = (body, fruit, tree_info(f"SM_Grim{n}"))

# 겹치는 참나무 · 덤불 폴리지 걷기(폴리지 타입마다 — 걷고 나머지를 다시 넣는다, tower_trees.py 와 같은 방식)
cleared = 0
for p in eal.list_assets(DIR, recursive=False, include_folder=False):
    nm = p.split("/")[-1].split(".")[0]
    if not nm.startswith("FT_GrimOak_"):
        continue
    ft = eal.load_asset(p)
    mp = ft.get_editor_property("mesh").get_path_name()
    tfs = []
    for a in actors:
        if a.get_class().get_name() != "InstancedFoliageActor":
            continue
        for c in a.get_components_by_class(unreal.InstancedStaticMeshComponent):
            m = c.get_editor_property("static_mesh")
            if m is not None and m.get_path_name() == mp:
                tfs += [c.get_instance_transform(i, True) for i in range(c.get_instance_count())]
    keep = [t for t in tfs if all(math.hypot(t.translation.x - s_[1], t.translation.y - s_[2]) >= CLEAR_R for s_ in SPOTS)]
    if len(keep) < len(tfs):
        unreal.InstancedFoliageActor.remove_all_instances(world, ft)
        if keep:
            unreal.InstancedFoliageActor.add_instances(world, ft, keep)
        cleared += len(tfs) - len(keep)

placed = []
for name, x0, y0, yaw, scale, n in SPOTS:
    body, fruit, info = meshes[n]
    h = info["height"] * 100 * scale
    crown = info["crown_r"] * 100 * scale
    # 표의 자리에서 시작해 나선으로 밀며(최대 약 22 m) 빈 자리를 찾는다 — 갓 반지름 + 0.5 m 안에 액터 상자가 없을 것(70 % 로 했더니 N1 갓이 쉼터 지붕을 뚫었다)(땅 · 액터 상자 · 튜토리얼 자리 · 길 7 m · 탑 시야)
    x = y = z = None
    for k in range(0, 120):
        ang = k * 2.4
        rr = 200.0 * math.sqrt(k)
        cx, cy = x0 + math.cos(ang) * rr, y0 + math.sin(ang) * rr
        cz = ground(cx, cy)
        if cz is None or overlaps(cx, cy, crown + 50) or fol_hits(cx, cy, crown) or path_dist(cx, cy) < 700 + crown * 0.5 or blocks_view(cx, cy, h):
            continue
        if any(lab in markers and math.hypot(cx - markers[lab].x, cy - markers[lab].y) < rad for lab, rad in KEEP.items()):
            continue
        x, y, z = cx, cy, cz
        break
    if x is None:
        log(f"경고: {name} 빈 자리 없음 ({x0}, {y0}) — 표를 고친다. 표 자리 땅 {ground(x0, y0)} · 겹친 상자 {overlaps(x0, y0, crown + 50)[:6]} · 폴리지 {sorted(set(fol_hits(x0, y0, crown)))[:4]} · 길 {path_dist(x0, y0) / 100:.0f} m · 시야 {blocks_view(x0, y0, h)}")
        continue
    view = blocks_view(x, y, h)
    near = [lab for lab, rad in KEEP.items() if lab in markers and math.hypot(x - markers[lab].x, y - markers[lab].y) < rad]
    path_d = path_dist(x, y)
    crowd = [a.get_actor_label() for a in actors if a.get_class().get_name() not in ("InstancedFoliageActor", "WorldPartitionHLOD", "Landscape", "LandscapeStreamingProxy")
             and not a.get_class().get_name().endswith("Volume") and math.hypot(a.get_actor_location().x - x, a.get_actor_location().y - y) < 300]
    loc = unreal.Vector(x, y, z - 10)
    rot = unreal.Rotator(0, 0, yaw)
    for part, mesh in (("Body", body), ("Fruit", fruit)):
        act = subsys.spawn_actor_from_class(unreal.StaticMeshActor, loc, rot)
        act.set_actor_label(f"AppleTree_{name}_{part}")
        act.set_actor_scale3d(unreal.Vector(scale, scale, scale))
        smc = act.get_component_by_class(unreal.StaticMeshComponent)
        smc.set_static_mesh(mesh)
        if part == "Fruit":
            smc.set_collision_profile_name("NoCollision")
        act.tags = [unreal.Name(TAG), unreal.Name("D33Pos")]
        act.set_folder_path("Grimoire/AppleTrees")
    placed.append(dict(name=name, variant=n, x=round(x), y=round(y), z=round(z - 10, 1), yaw=yaw, scale=scale, height_m=round(h / 100, 2), blocks_view=view, tut_marker_overlap=near, path_cm=round(path_d), actors_within_3m=crowd))
    log(f"{name}: {n} ({x:.0f}, {y:.0f}, {z:.0f}) — 표 자리에서 {math.hypot(x - x0, y - y0) / 100:.1f} m · 갓 반지름 {crown / 100:.1f} m · 겹친 상자 {overlaps(x, y, crown + 50) or '없음'} · 가까운 상자 {overlaps(x, y, crown + 300)[:4] or '없음'} 키 {h / 100:.1f} m · 탑 시야 {view or '안 가림'} · 튜토리얼 자리 겹침 {near or '없음'} · 길 표지 {path_d / 100:.0f} m · 3 m 안 액터 {crowd or '없음'}")

if not unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True):
    raise RuntimeError("저장 실패")
for f in files:                                   # 지운 옛 외부 액터 파일
    if os.path.exists(f):
        os.remove(f)
json.dump(dict(spots=SPOTS, placed=placed), open(OUT_JSON, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
log(f"사과나무 {len(placed)} 그루 · 참나무 걷음 {cleared}")
