# 마법탑 리디자인 1 단계 — 회색 뼈대(docs/art/tower-redesign.md 「구현」)를 L_OpenBeta 에 짓는다. 평면 자료 tower3_plan.py.
#
#   순서: blender_tower_kit.py … tower3 → tower_art_import.py(GRIM_TOWER3=1 GRIM_TOWER_KEEP_MAT=1) → 이것
#   UnrealEditor-Cmd.exe Grimoire.uproject -run=pythonscript -script="<경로>\Scripts\Tutorial\tower3_apply.py" -unattended -nop4 -nosplash -AllowCommandletRendering
#   (-nullrhi 아님 — 땅 내리기가 랜드스케이프 레이어를 다시 합친다)
#
#   GRIM_TOWER3_INVENTORY=1 : 맵을 바꾸지 않고 탑 둘레(반지름 26 m) 액터 목록만 로그로(저장 없음)
#   GRIM_TOWER3_REVERT=1    : 새 액터(태그 Tower3)를 지우고 옮긴 게임 액터를 tower3_moved.json 자리로 — 그 뒤 tower2_apply.py 를 돌리면 옛 탑이 다시 선다
#
# - 옛 탑(태그 Tower2 — tower2_apply.py 가 놓은 키트 · 꾸밈 · 빛 · 시설 · 스폰)은 지운다. 무엇을 지웠는지 tower3_removed.json(라벨 · 클래스 · 폴더 · 자리 · 메시).
#   되살리기 = tower2_apply.py 다시 돌리기(같은 자료로 같은 것을 짓는다).
# - 게임 액터(퀘스트 표가 라벨 · 태그로 찾는 것)는 지우지 않고 옮긴다. 옮기기 전 자리는 tower3_moved.json.
# - 보이는 메시는 충돌 없음, 걷는 면은 숨긴 충돌 전용 메시(SM_Tower3_Collision_*). 실내 꾸밈은 넣지 않는다(1 단계) — 침대만 침대 메시.
# - 지하 1층(땅 아래 3 ~ 6 m): 랜드스케이프를 반지름 19.6 m 안에서 지하 1층 바닥 밑으로 내린다(GrimTerrainEditorLibrary.lower_landscape_in_circle).
import json
import math
import os
import sys

import unreal

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, HERE)
import tower3_plan as P  # noqa: E402

MAP_PATH = "/Game/Grimoire/Maps/L_OpenBeta"
TAG, OLD_TAG = "Tower3", "Tower2"
K3 = "/Game/Grimoire/Environment/Tower3/{0}/StaticMeshes/{0}"
K2 = "/Game/Grimoire/Environment/Tower2/{0}/StaticMeshes/{0}"
PEDESTAL = "/Game/Grimoire/Environment/Tower/SM_TowerIn_Pedestal/StaticMeshes/SM_TowerIn_Pedestal"
MOVED_JSON = os.path.join(HERE, "tower3_moved.json")
REMOVED_JSON = os.path.join(HERE, "tower3_removed.json")
INVENTORY = os.environ.get("GRIM_TOWER3_INVENTORY") == "1"
REVERT = os.environ.get("GRIM_TOWER3_REVERT") == "1"
# 다 안(Q368 — 기단 Ø38 → Ø50): 탑 둘레 꾸밈(화단 · 장작 · 1판 헛간 · 통 · 등 · 광장 · 앞뜰 · 튜토리얼 표지)을 반지름으로 6 m 물린다.
#   옮기기 전 자리는 tower3_surround_moved.json(액터 경로 → x, y, z, 라벨) — 다시 돌리면 그 자리에서 다시 옮기고, REVERT 는 그 자리로 되돌린다.
SURROUND_JSON = os.path.join(HERE, "tower3_surround_moved.json")
SURROUND_FOLDERS = ("Tower2/Surround", "TowerArt/", "TowerSite/Meadow", "TowerSite/Markers")
SURROUND_DR = P.BASE_R - 19.0            # 옛 기단 반지름 19 m 에서 늘어난 만큼
SURROUND_R = (18.0, 44.0)                # 이 반지름(m) 안의 둘레 액터만(탑 안 · 먼 들판은 그대로)

actor_subsystem = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
eal = unreal.EditorAssetLibrary
counts = {}


def log(msg):
    unreal.log(f"tower3_apply: {msg}")


def count(kind, n=1):
    counts[kind] = counts.get(kind, 0) + n


# ───── 1. 맵 · 액터 ─────
if not unreal.EditorLoadingAndSavingUtils.load_map(MAP_PATH):
    raise RuntimeError("맵을 열지 못했다")
world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
wpbl = unreal.WorldPartitionBlueprintLibrary
descs = wpbl.get_actor_descs()
if isinstance(descs, tuple):
    descs = descs[1]
wpbl.load_actors([d.guid for d in descs])
actors = [a for a in actor_subsystem.get_all_level_actors() if a]


def find(label):
    """라벨로 — 탑 자리(TowerSite/…)를 먼저"""
    hits = [a for a in actors if a.get_actor_label() == label]
    site = [a for a in hits if str(a.get_folder_path()).startswith("TowerSite")]
    return (site or hits or [None])[0]


ground = find("Tut_Yard").get_actor_location().z
Z0 = ground - P.GROUND_Z * 100          # 대홀 바닥(탑 기준 0) = 평지 + 3 m
log(f"평지 {ground:.0f} · 대홀 바닥(탑 기준 0) {Z0:.0f}")


def W(x_cm, y_cm, z_cm=0.0):
    return unreal.Vector(x_cm, y_cm, Z0 + z_cm)


def ext_file(a):
    package = a.get_package().get_name()
    if package.startswith("/Game/__ExternalActors__/"):
        return os.path.join(ROOT, "Content", *package[len("/Game/"):].split("/")) + ".uasset"
    return None


# ───── 둘레 목록(맵을 바꾸지 않음) ─────
if INVENTORY:
    rows = []
    for a in actors:
        loc = a.get_actor_location()
        r = math.hypot(loc.x, loc.y)
        if r > float(os.environ.get("GRIM_TOWER3_INV_R", "26")) * 100 or loc.z < ground - 1000 or loc.z > ground + 12000:
            continue
        tags = [str(t) for t in a.tags]
        rows.append((round(r / 100, 1), a.get_class().get_name(), a.get_actor_label(), str(a.get_folder_path()), round((loc.z - ground) / 100, 2), ",".join(tags),
                     round(math.degrees(math.atan2(loc.y, loc.x)) % 360), round(a.get_actor_bounds(False)[1].x / 100, 1), round(a.get_actor_bounds(False)[1].y / 100, 1)))
    rows.sort(key=lambda t: (("Tower2" in t[5]), t[3], t[0]))
    for row in rows:
        unreal.log(f"T3INV r={row[0]} m | {row[1]} | {row[2]} | {row[3]} | z={row[4]} m | {row[5]} | 방위 {row[6]} | 반크기 {row[7]} x {row[8]} m")
    unreal.log(f"T3INV 합계 {len(rows)} (Tower2 태그 {sum(1 for r in rows if 'Tower2' in r[5])})")
    # 맵 전체에서 키트 메시 폴더별 쓰임(어느 블렌더 키트가 맵에 있나 — 옛 1판 Tower/ · 2판 Tower2/)
    use = {}
    for a in actors:
        if isinstance(a, unreal.StaticMeshActor) and a.static_mesh_component.static_mesh:
            p = a.static_mesh_component.static_mesh.get_path_name()
            if p.startswith("/Game/Grimoire/Environment/Tower"):
                key = p.split("/")[5] if len(p.split("/")) > 5 else p
                use[key] = use.get(key, 0) + 1
    unreal.log(f"T3INV 키트 메시 쓰임 {use}")
    # 폴리지 인스턴스(반지름 22 m 안)
    for a in actors:
        if a.get_class().get_name() != "InstancedFoliageActor":
            continue
        for c in a.get_components_by_class(unreal.InstancedStaticMeshComponent):
            n = 0
            for i in range(c.get_instance_count()):
                t = c.get_instance_transform(i, True)
                if math.hypot(t.translation.x, t.translation.y) < 2200:
                    n += 1
            if n:
                m = c.get_editor_property("static_mesh")
                unreal.log(f"T3INV 폴리지 {m.get_name() if m else '?'} 반지름 22 m 안 {n}")
    raise SystemExit(0)

# ───── 2. 지난번 Tower3 걷기 · 옮긴 게임 액터 되돌리기 ─────
old_files = []
for a in [a for a in actors if a.actor_has_tag(TAG)]:
    f = ext_file(a)
    if f:
        old_files.append(f)
    actor_subsystem.destroy_actor(a)
log(f"지난 Tower3 액터 {len(old_files)} 지움")
actors = [a for a in actor_subsystem.get_all_level_actors() if a]
moved = {}
if os.path.exists(MOVED_JSON):
    with open(MOVED_JSON, encoding="utf-8") as f:
        moved = json.load(f)
    for label, v in moved.get("actors", {}).items():
        a = find(label)
        if a:
            a.modify()
            a.set_actor_location_and_rotation(unreal.Vector(v[0], v[1], v[2]), unreal.Rotator(0, 0, v[3]), False, True)
            if len(v) > 4 and v[4]:
                box = a.get_component_by_class(unreal.BoxComponent)
                if box:
                    box.set_box_extent(unreal.Vector(*v[4]))
            if len(v) > 5 and v[5] is not None:
                a.set_editor_property("move_amplitude", unreal.Vector(*v[5]))
    if moved.get("player_start_tag") is not None:
        ps = find("PlayerStart")
        if ps:
            ps.modify()
            ps.set_editor_property("player_start_tag", unreal.Name(moved["player_start_tag"]))
    for label, vis in moved.get("visibility", {}).items():
        a = find(label)
        if a:
            for comp in a.get_components_by_class(unreal.PrimitiveComponent):
                comp.set_visibility(vis, False)

surround_orig = {}
if os.path.exists(SURROUND_JSON):                  # 지난번 옮긴 둘레 꾸밈을 옮기기 전 자리로(다시 옮길 때 같은 자리에서 — 두 번 밀리지 않게)
    with open(SURROUND_JSON, encoding="utf-8") as f:
        surround_orig = json.load(f).get("actors", {})
    for a in actors:
        v = surround_orig.get(a.get_path_name())
        if v:
            a.modify()
            a.set_actor_location(unreal.Vector(v[0], v[1], v[2]), False, True)

if REVERT:
    if os.path.exists(SURROUND_JSON):
        os.remove(SURROUND_JSON)
    unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
    for path in old_files:
        if os.path.exists(path):
            os.remove(path)
    if os.path.exists(MOVED_JSON):
        os.remove(MOVED_JSON)
    log("되돌림 끝 — 옛 탑은 tower2_apply.py 를 다시 돌려 세운다")
    raise SystemExit(0)

# ───── 3. 옛 탑(Tower2) 지우기 — 목록으로 남긴다 ─────
removed = []
KEEP_FOLDERS = ("Tower2/Surround",)       # 탑 둘레 꾸밈(화단 · 장작 — tower_surround_place.py)은 탑 밖이라 남긴다
for a in [a for a in actors if a.actor_has_tag(OLD_TAG) and not str(a.get_folder_path()).startswith(KEEP_FOLDERS)]:
    loc, rot, sc = a.get_actor_location(), a.get_actor_rotation(), a.get_actor_scale3d()
    mesh = None
    if isinstance(a, unreal.StaticMeshActor) and a.static_mesh_component.static_mesh:
        mesh = a.static_mesh_component.static_mesh.get_path_name().split(".")[0]
    removed.append(dict(label=a.get_actor_label(), cls=a.get_class().get_name(), folder=str(a.get_folder_path()), loc=[round(loc.x, 1), round(loc.y, 1), round(loc.z, 1)],
                        yaw=round(rot.yaw, 2), scale=[round(sc.x, 3), round(sc.y, 3), round(sc.z, 3)], mesh=mesh))
    f = ext_file(a)
    if f:
        old_files.append(f)
    actor_subsystem.destroy_actor(a)
log(f"옛 탑(Tower2) 액터 {len(removed)} 지움")
actors = [a for a in actor_subsystem.get_all_level_actors() if a]

# ───── 3b. 탑 둘레 꾸밈 물리기(다 안 — 비탈 Ø54 · 정문 계단 18 단) ─────
surround_moved = {}
if SURROUND_DR > 0.01:
    for a in actors:
        folder = str(a.get_folder_path())
        if not folder.startswith(SURROUND_FOLDERS) or a.actor_has_tag(TAG) or a.get_actor_label() in P.GAMEPLAY or a.get_attach_parent_actor():
            continue
        loc = a.get_actor_location()
        r = math.hypot(loc.x, loc.y) / 100
        if not (SURROUND_R[0] <= r <= SURROUND_R[1]):
            continue
        k = (r + SURROUND_DR) / r
        surround_moved[a.get_path_name()] = [round(loc.x, 1), round(loc.y, 1), round(loc.z, 1), a.get_actor_label(), folder]
        a.modify()
        a.set_actor_location(unreal.Vector(loc.x * k, loc.y * k, loc.z), False, True)
    log(f"탑 둘레 꾸밈 {len(surround_moved)} 개를 {SURROUND_DR:.1f} m 물림")
    count("둘레 물림", len(surround_moved))

# ───── 4. 땅 — 지하 1층 자리 ─────
lib = unreal.GrimTerrainEditorLibrary
n_low = lib.lower_landscape_in_circle(world, unreal.Vector2D(0.0, 0.0), (P.BASE_R + 0.6) * 100, Z0 + (P.B1_Z - P.SLAB_T - 0.1) * 100)
log(f"땅 내림 정점 {n_low}")
# 둘레 폴리지(밑동 비탈 반지름 21 m 안 — 비탈 · 지하에 묻힌다)
foliage_removed = {}
for a in actors:
    if a.get_class().get_name() != "InstancedFoliageActor":
        continue
    for c in a.get_components_by_class(unreal.InstancedStaticMeshComponent):
        inside = 0
        for i in range(c.get_instance_count()):
            tr = c.get_instance_transform(i, True).translation
            if math.hypot(tr.x, tr.y) < (P.TALUS_R0 + 0.3) * 100:
                inside += 1
        if inside:
            m = c.get_editor_property("static_mesh")
            foliage_removed[m.get_name() if m else "?"] = foliage_removed.get(m.get_name() if m else "?", 0) + inside
log(f"밑동 비탈 안 폴리지(그대로 — 목록만) {foliage_removed}")


# ───── 5. 도우미 ─────
def mesh(path):
    m = unreal.load_asset(path)
    if m is None:
        raise RuntimeError(f"메시 없음 {path}")
    return m


def place(path, x=0.0, y=0.0, z=0.0, yaw=0.0, folder="Tower3", label=None, shadow=True, collision_only=False, scale=1.0):
    actor = actor_subsystem.spawn_actor_from_class(unreal.StaticMeshActor, W(x, y, z), unreal.Rotator(0, 0, yaw))
    comp = actor.static_mesh_component
    comp.set_static_mesh(mesh(path))
    if collision_only:
        comp.set_collision_profile_name("BlockAll")
        comp.set_visibility(False, True)
        comp.set_editor_property("cast_shadow", False)
        actor.set_actor_hidden_in_game(True)
    else:
        comp.set_collision_profile_name("NoCollision")
        comp.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
        comp.set_editor_property("cast_shadow", shadow)
    comp.set_mobility(unreal.ComponentMobility.STATIC)
    s = scale if isinstance(scale, (tuple, list)) else (scale, scale, scale)
    actor.set_actor_scale3d(unreal.Vector(*s))
    name = path.split("/")[-1].split(".")[0]
    actor.set_actor_label(label or f"T3_{name[3:]}")
    actor.set_folder_path(f"Tower3/{folder}")
    actor.set_editor_property("tags", [unreal.Name(TAG)])
    actor.set_editor_property("is_spatially_loaded", False)       # 탑은 시작 자리 · 먼 데서 보이는 랜드마크 — 늘 로드
    count("Mesh")
    return actor


def spawn(cls_path, x, y, z, yaw, label, folder):
    cls = unreal.load_class(None, cls_path)
    actor = actor_subsystem.spawn_actor_from_class(cls, W(x, y, z), unreal.Rotator(0, 0, yaw))
    actor.set_actor_label(label)
    actor.set_folder_path(f"Tower3/{folder}")
    actor.set_editor_property("tags", [unreal.Name(TAG)])
    actor.set_editor_property("is_spatially_loaded", False)
    count("Actor")
    return actor


def hide_visuals(actor):
    actor.modify()
    for comp in actor.get_components_by_class(unreal.StaticMeshComponent):
        comp.modify()
        comp.set_visibility(False, False)


def light(label, x, y, z, intensity, radius, color=(1.0, 0.8, 0.6), shadows=False):
    actor = actor_subsystem.spawn_actor_from_class(unreal.PointLight, W(x, y, z), unreal.Rotator(0, 0, 0))
    comp = actor.get_component_by_class(unreal.PointLightComponent)
    comp.set_mobility(unreal.ComponentMobility.MOVABLE)
    comp.set_intensity(intensity)
    comp.set_attenuation_radius(radius)
    comp.set_cast_shadows(shadows)
    comp.set_light_color(unreal.LinearColor(color[0], color[1], color[2], 1.0))
    actor.set_actor_label(f"T3_Light_{label}")
    actor.set_folder_path("Tower3/Lights")
    actor.set_editor_property("tags", [unreal.Name(TAG)])
    actor.set_editor_property("is_spatially_loaded", False)
    count("Light")


# ───── 6. 탑 뼈대(키트) ─────
PARTS = ["Base", "B1", "Hall"] + [f"Level_{lid}" for lid, *_ in P.LEVELS] + ["Top"]
for part in PARTS:
    place(K3.format(f"SM_Tower3_{part}"), folder="Shell")
    if eal.does_asset_exist(K3.format(f"SM_Tower3_{part}_Thin")):
        place(K3.format(f"SM_Tower3_{part}_Thin"), folder="Shell", shadow=False)
    place(K3.format(f"SM_Tower3_Collision_{part}"), folder="Collision", collision_only=True)
if eal.does_asset_exist(K3.format("SM_Tower3_BaseStone")):      # 2b 기단 바깥 돌(보이는 것만 — 충돌은 Collision_Base)
    stone = place(K3.format("SM_Tower3_BaseStone"), folder="Shell")
    # 얇은 겉껍데기가 루멘 장면에 들면 바로 뒤 홀 안벽을 삼켜 안이 새까매진다(12-03) — 루멘은 뒤의 벽 몸이 대신한다
    for prop in ("affect_distance_field_lighting", "affect_dynamic_indirect_lighting"):
        stone.static_mesh_component.set_editor_property(prop, False)
    place(K3.format("SM_Tower3_BaseStone_Thin"), folder="Shell", shadow=False)      # 놋쇠 창살 · 깃대
place(K3.format("SM_Tower3_Rings"), folder="Shell")
place(K3.format("SM_Tower3_MagicCircle"), folder="Shell", shadow=False)
place(K3.format("SM_Tower3_LightPillar_Thin"), folder="Shell", shadow=False)

# 떠오르는 원판(Q347)
disc = spawn("/Script/Grimoire.GrimTowerDisc", 0, 0, 0, 0, "T3_Disc", "Disc")
for comp in disc.get_components_by_class(unreal.StaticMeshComponent):
    comp.set_static_mesh(mesh(K3.format({"DiscMesh": "SM_Tower3_Disc", "BridgeMesh": "SM_Tower3_DiscBridge", "CoverMesh": "SM_Tower3_DiscCover",
                                         "UpButtonMesh": "SM_Tower3_DiscButtonUp", "DownButtonMesh": "SM_Tower3_DiscButtonDown"}[comp.get_name()])))
stops = []
for z, b, r in P.disc_stops():
    s = unreal.GrimTowerDiscStop()
    s.set_editor_property("height", z * 100)
    s.set_editor_property("bridge_yaw", b if b is not None else 0.0)
    s.set_editor_property("bridge", b is not None)       # C++ bBridge — 파이썬은 b 를 뗀다
    s.set_editor_property("landing_radius", r * 100)
    stops.append(s)
disc.set_editor_property("start_stop", 1)        # 대홀
disc.set_editor_property("cover_stop", 1)
disc.set_editor_property("stops", stops)
disc.set_editor_property("disc_radius", P.DISC["radius"] * 100)
disc.set_editor_property("landing_radius", P.WELL_STAIR_R[0] * 100)
disc.set_editor_property("speed", P.DISC["speed"] * 100)
try:                                                                          # 계단참 문 겉모습(main 12-02) — C++ 가 GateMesh 를 모르면(옛 빌드) 건너뛴다
    disc.set_editor_property("gate_mesh", mesh(K3.format("SM_Tower3_LandingGate")))
except Exception as ex:  # noqa: BLE001
    log(f"계단참 문 메시 못 넣음: {ex}")

# ───── 7. 게임 액터 옮기기(태그 · 라벨 그대로) ─────
record = {"actors": {}, "visibility": {}}


def remember(a, extent=None, amp=None):
    label = a.get_actor_label()
    if label in moved.get("actors", {}):
        record["actors"][label] = moved["actors"][label]
        return
    loc, rot = a.get_actor_location(), a.get_actor_rotation()
    record["actors"][label] = [loc.x, loc.y, loc.z, rot.yaw, extent, amp]


for label, (x, y, z, yaw) in P.GAMEPLAY.items():
    a = find(label)
    if a is None:
        log(f"경고: 게임 액터 없음 {label}")
        continue
    amp = None
    if label == "Trial3_Target":
        v = a.get_editor_property("move_amplitude")
        amp = [v.x, v.y, v.z]
    remember(a, amp=amp)
    a.modify()
    a.set_actor_location_and_rotation(W(x, y, z), unreal.Rotator(0, 0, yaw), False, True)
    count("Moved")
for label in P.GAMEPLAY_PEDESTALS:               # 양초 받침돌(윗면 80 cm = 양초 밑)
    x, y, z, _ = P.GAMEPLAY[label]
    place(PEDESTAL, x, y, z - 80, folder="Props", label=f"T3_Pedestal_{label}").static_mesh_component.set_collision_profile_name("BlockAll")
t = P.tangent(P.TRIAL3_ANGLE)
find("Trial3_Target").modify()
find("Trial3_Target").set_editor_property("move_amplitude", unreal.Vector(t[0] * P.TRIAL3_MOVE, t[1] * P.TRIAL3_MOVE, 0))

# 첫 스폰(Q346 1-나): 원래 PlayerStart → TowerDorm1, 2 ~ 8 은 새로
ps = find("PlayerStart")
tag1, x1, y1, z1, yaw1 = P.SPAWNS[0]
if ps:
    remember(ps)
    record["player_start_tag"] = moved.get("player_start_tag", str(ps.get_editor_property("player_start_tag")))
    ps.modify()
    ps.set_actor_location_and_rotation(W(x1, y1, z1), unreal.Rotator(0, 0, yaw1), False, True)
    ps.set_editor_property("player_start_tag", unreal.Name(tag1))
for tag, x, y, z, yaw in P.SPAWNS[1:]:
    a = actor_subsystem.spawn_actor_from_class(unreal.PlayerStart, W(x, y, z), unreal.Rotator(0, 0, yaw))
    a.set_editor_property("player_start_tag", unreal.Name(tag))
    a.set_actor_label(f"T3_PlayerStart_{tag}")
    a.set_folder_path("Tower3/Spawns")
    a.set_editor_property("tags", [unreal.Name(TAG)])
    a.set_editor_property("is_spatially_loaded", False)
    count("PlayerStart")

# 튜토리얼 침대(잠 배우기) = 기숙사 1 침대 1 · 2
bed_xy = {k: P.STATIONS[[s[1] for s in P.STATIONS].index(f"T3_Bed_Dorm{k + 1}")] for k in range(8)}
BED_COLORS = ["Blue", "Red", "Green", "Gold"]
for label, k in P.TUT_BEDS.items():
    a = find(label)
    if a is None:
        log(f"경고: 튜토리얼 침대 없음 {label}")
        continue
    _, _, x, y, z, yaw = bed_xy[k]
    remember(a)
    record["visibility"][label] = True
    a.modify()
    a.set_actor_location_and_rotation(W(x, y, z), unreal.Rotator(0, 0, yaw), False, True)
    hide_visuals(a)
    place(K2.format(f"SM_Tower2_Bed_{BED_COLORS[k % 4]}"), x, y, z, yaw=yaw, folder="Dorm", label=f"T3_BedMesh_{k + 1}")
    count("Moved")

# 시설(저장 상자 · 생물 상자 · 작업대 · 벽난로 · 밭 · 침대 3 ~ 8 · 개인 상자)
for cls_path, label, x, y, z, yaw in P.STATIONS:
    if label in ("T3_Bed_Dorm1", "T3_Bed_Dorm2") and all(find(l) for l in P.TUT_BEDS):
        continue
    st = spawn(cls_path, x, y, z, yaw, label, "Stations")
    if cls_path.endswith("GrimBed"):
        hide_visuals(st)
        k = int(label[-1]) - 1
        place(K2.format(f"SM_Tower2_Bed_{BED_COLORS[k % 4]}"), x, y, z, yaw=yaw, folder="Dorm", label=f"T3_BedMesh_{k + 1}")

# 전투 금지 — 탑 전체, 지하 1층 수련실만 뺀다(옛 NoCombat_North · Middle 은 자리만 옮겨 쓴다)
reuse = {"T3_NoCombat_Above": "NoCombat_North", "T3_NoCombat_B1Core": "NoCombat_Middle"}
for label, c, e in P.NO_COMBAT:
    a = find(reuse[label]) if label in reuse else None
    if a is None:
        a = spawn("/Script/Grimoire.GrimNoCombatVolume", 0, 0, 0, 0, label, "Zones")
    else:
        box = a.get_component_by_class(unreal.BoxComponent)
        ex = box.get_editor_property("box_extent") if box else None
        remember(a, extent=[ex.x, ex.y, ex.z] if ex else None)
    a.modify()
    a.get_component_by_class(unreal.BoxComponent).modify()
    a.set_actor_location(W(*c), False, True)
    a.get_component_by_class(unreal.BoxComponent).set_box_extent(unreal.Vector(*e))

# 마나 빛줄기(랜드마크, 땅 위 38 m 부터) → 혼천의에서 솟게
for a in actors:
    lab = a.get_actor_label()
    if not (lab.endswith("_ManaBeam") or lab.endswith("_ManaBeamTop")):
        continue
    loc = a.get_actor_location()
    if math.hypot(loc.x, loc.y) > 500:
        continue
    remember(a)
    base = record["actors"][lab][2]
    t2 = os.path.join(HERE, "tower2_moved.json")
    if os.path.exists(t2):
        with open(t2, encoding="utf-8") as f:
            v = json.load(f).get("actors", {}).get(lab)
        if v:
            base = v[2]                       # 탑 2판 전(처음) 자리
    a.modify()
    a.set_actor_location(unreal.Vector(loc.x, loc.y, base + (Z0 - ground) + P.ARMIL_Z * 100 - 3800), False, True)
    count("Moved")

# 옛 그레이박스 방 빛(TowerSite/Tower/Lights) → 새 층 채움 빛(낮게). 꾸밈 조명은 다음 단계
lamp_r, lamp_b, lamp_z = P.HALL_LAMPS["center_at"]
OLD_LIGHTS = {"Light_Hall": (*P.pxy(lamp_r, lamp_b[0]), lamp_z), "Light_Kitchen": (*P.pxy(P.B1_MID, 5), -350), "Light_TrialRoom": (*P.pxy(P.B1_MID, 260), -350),
              "Light_StartRoom": (*P.pxy(P.MEZZ_MID, 41), 950), "Light_Library": (*P.pxy(P.MEZZ_MID, 80), 950), "Light_Dormitory": (*P.pxy(8.0, 90), 2200)}
for label, (x, y, z) in OLD_LIGHTS.items():
    a = find(label)
    if a is None:
        continue
    remember(a)
    a.modify()
    a.set_actor_location(W(x, y, z), False, True)
    comp = a.get_component_by_class(unreal.PointLightComponent)
    comp.modify()
    comp.set_cast_shadows(label == "Light_Hall")
    comp.set_attenuation_radius(1600.0)
    comp.set_intensity(P.HALL_LAMPS["center"] if label == "Light_Hall" else 8.0)
    count("Moved")
for lid, z, *_ in P.LEVELS:
    for k, b in enumerate((62.0, 118.0, 242.0, 298.0, 0.0, 180.0) if lid == "S19" else (90.0, 270.0)):      # 기숙사는 방이 넷 — 긴 방 둘은 양 끝이 어두워 둘씩
        dorm = lid == "S19"
        x, y = P.pxy(9.6 if dorm else 8.2, b)          # 기숙사는 방 한가운데(8.2 는 안쪽 벽 2 m 앞이라 벽이 하얗게 탔다)
        light(f"{lid}_{k}", x, y, z * 100 + 330, P.LOUNGE_LAMP if lid == "S14" else P.DORM_LAMP if dorm else 6.0, 1100.0, shadows=lid in ("S14", "S19"))
for b in (45.0, 135.0, 225.0, 315.0):             # 지하 1층 계단 홀 — 가운데 한 등은 원판 위 사람 머리맡이라 하얗게 탔다(Q387), 둘레 넷으로 나눔
    light(f"B1_Core_{b:.0f}", *P.pxy(7.6, b), -230, 2.5, 1200.0, color=(0.8, 0.85, 1.0))
hall_color = find("Light_Hall").get_component_by_class(unreal.PointLightComponent).light_color if find("Light_Hall") else unreal.Color(b=153, g=204, r=255)
for b in lamp_b[1:]:                              # 대홀 가운데 나머지 둘
    light(f"HallCenter_{b:.0f}", *P.pxy(lamp_r, b), lamp_z, P.HALL_LAMPS["center"], 1600.0, color=(hall_color.r / 255, hall_color.g / 255, hall_color.b / 255), shadows=True)
for b in P.GRAND_WINDOWS:                         # 큰 창 안쪽 따뜻한 빛(밖에서 창이 크게 읽히게 — main 12-02)
    x, y = P.pxy(P.HALL_R - 3.0, b)
    light(f"HallWindow_{b:.0f}", x, y, 800, P.HALL_LAMPS["window"], 1800.0, color=(1.0, 0.78, 0.5), shadows=True)
for b, power in P.HALL_LAMPS["fills"].items():                   # 회랑 밑 칸 채움(창 빛이 안 닿아 까맣다)
    x, y = P.pxy(P.HALL_LAMPS["fill_r"], b)
    light(f"HallFill_{b:.0f}", x, y, 500, power, P.HALL_LAMPS["fill_radius"])
light("Lantern", 0, 0, P.LANTERN_Z0 * 100 + 400, 6.0, 1200.0, color=(0.85, 0.9, 1.0))


def room_look(name, values, r, z0, z1):
    """방 하나 안에만 걸리는 노출. 둥근 방을 긴 상자 넷(45° 씩)으로 덮는다 — 모서리가 벽 밖으로 나가지 않는다"""
    for k in range(4):
        v = actor_subsystem.spawn_actor_from_class(unreal.PostProcessVolume, W(0, 0, (z0 + z1) * 50), unreal.Rotator(0, 0, 45.0 * k))
        v.set_actor_scale3d(unreal.Vector(r * 0.92, r * 0.38, (z1 - z0) / 2.0))                # 기본 브러시 200 cm 상자
        v.set_editor_property("priority", 5.0)
        v.set_editor_property("blend_radius", 60.0)
        v.set_editor_property("unbound", False)
        st = v.get_editor_property("settings")
        for prop, value in values.items():
            st.set_editor_property("override_" + prop, True)
            st.set_editor_property(prop, value)
        v.set_editor_property("settings", st)
        v.set_actor_label(f"T3_{name}Look_{k}")
        v.set_folder_path("Tower3/Lights")
        v.set_editor_property("tags", [unreal.Name(TAG)])
        v.set_editor_property("is_spatially_loaded", False)
        count("PostProcess")


if P.LOUNGE:
    room_look("Lounge", P.LOUNGE_LOOK, P.r_in(P.BASE_TOP + 1.0), P.BASE_TOP - 0.2, P.BASE_TOP + P.FLOOR_H - P.SLAB_T)
if P.DORM:
    room_look("Dorm", P.LOUNGE_LOOK, P.r_in(23.0 + 1.0), 23.0 - 0.2, 23.0 + P.FLOOR_H - P.SLAB_T)
room_look("Hall", P.HALL_LOOK, P.HALL_R * 1.05, -0.2, P.BASE_TOP - P.SLAB_T)

# 풀 막기(탑 발자국 + 정문 계단)
cls = unreal.load_class(None, "/Script/Grimoire.GrimGrassExclusionVolume")
TR = (P.TALUS_R0 + 0.5) * 100
STEP_X0, STEP_X1 = P.BASE_R, P.BASE_R + P.FRONT_STEPS["run"] * round((P.DOOR.get("sill", 0.0) - P.GROUND_Z) / P.FRONT_STEPS["rise"]) + 0.6
for label, c, e in (("Tower", (0, 0, -300), (TR, TR, 700)),
                    ("Steps", ((STEP_X0 + STEP_X1) / 2 * 100, 0, -200), ((STEP_X1 - STEP_X0) / 2 * 100 + 50, (P.FRONT_STEPS["width"] / 2 + 1.0) * 100, 500))):
    a = spawn("/Script/Grimoire.GrimGrassExclusionVolume", *c, 0, f"T3_NoGrass_{label}", "Grass")
    a.get_component_by_class(unreal.BoxComponent).set_box_extent(unreal.Vector(*e))

# ───── 8. 저장 ─────
with open(MOVED_JSON, "w", encoding="utf-8") as f:
    json.dump({"_comment": "tower3_apply.py 가 옮긴 게임 액터의 옮기기 전 자리(x, y, z, yaw, 볼륨 반크기, 표적 진폭) — 되돌리기 GRIM_TOWER3_REVERT=1", **record}, f, ensure_ascii=False, indent=1)
if surround_moved:
    with open(SURROUND_JSON, "w", encoding="utf-8") as f:
        json.dump({"_comment": "tower3_apply.py 가 다 안(기단 Ø50)에 맞춰 반지름으로 물린 탑 둘레 꾸밈의 옮기기 전 자리(cm) — 액터 경로 → [x, y, z, 라벨, 폴더]",
                   "dr_m": SURROUND_DR, "actors": surround_moved}, f, ensure_ascii=False, indent=1)
if removed or not os.path.exists(REMOVED_JSON):          # 다시 돌리면 걷을 옛 탑이 없다 — 처음 걷은 목록을 지키려고 덮어쓰지 않는다
  with open(REMOVED_JSON, "w", encoding="utf-8") as f:
    json.dump({"_comment": "tower3_apply.py 가 지운 옛 탑(Tower2 태그) 액터 — 되살리기는 tower2_apply.py 다시 돌리기",
               "landscape_vertices_lowered": n_low, "foliage_removed": foliage_removed, "actors": removed}, f, ensure_ascii=False, indent=1)
if not unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True):
    raise RuntimeError("저장 실패")
gone = 0
for path in old_files:
    if os.path.exists(path):
        os.remove(path)
        gone += 1
log(f"지난 외부 액터 파일 {gone} 지움")
log("개수 " + ", ".join(f"{k}={v}" for k, v in sorted(counts.items())))
log("끝")
