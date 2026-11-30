# 마법탑 2판(들어가 사는 큰 탑, docs/art/tower-interior.md)을 L_OpenBeta 에 짓는다 — 평면 자료 tower2_plan.py.
#
#   순서: tower_art_import.py(GRIM_TOWER2=1, 2판 키트) → tower_art_dress.py(그레이박스 숨김 · 앞마당) → 이것
#   UnrealEditor-Cmd.exe Grimoire.uproject -run=pythonscript -script="<경로>\Scripts\Tutorial\tower2_apply.py" -unattended -nop4 -nosplash -nullrhi
#   되돌리기: GRIM_TOWER2_REVERT=1 — 새 액터를 지우고, 옮긴 게임 액터를 제자리로, 끈 그레이박스 충돌을 켠다.
#
# - 보이는 메시는 모두 충돌 없음(프로필 NoCollision). 걷는 면 · 벽 · 계단 비탈은 숨긴 충돌 전용 메시(SM_Tower2_Collision_*, 복잡 충돌을 단순으로),
#   큰 가구는 숨긴 상자 — BUG-013(볼록 껍질이 속을 채워 시작 자리를 덮음)을 되풀이하지 않는다.
# - 1판 그레이박스(TowerSite/Tower)는 tower_art_dress.py 가 숨기고, 여기서 충돌도 끈다(태그 Tower2Off — 되돌리기용).
# - 게임 액터(퀘스트 표가 태그로 찾는 것)는 지우지 않고 **옮긴다**. 처음 자리는 tower2_moved.json 에(되돌리기).
import json
import math
import os
import sys

import unreal

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, HERE)
import tower2_plan as P  # noqa: E402
import tower2_embed as EMB  # noqa: E402

RAISE = P.F1_RAISE * 100           # 1층 바닥 윗면(cm) — 1층에 놓는 것은 모두 이만큼 올린다
P.FLOOR_Z["F1"] = P.F1_RAISE

MAP_PATH = "/Game/Grimoire/Maps/L_OpenBeta"
TAG, OFF_TAG = "Tower2", "Tower2Off"
K1 = "/Game/Grimoire/Environment/Tower/{0}/StaticMeshes/{0}"
K2 = "/Game/Grimoire/Environment/Tower2/{0}/StaticMeshes/{0}"
EPR = "/Game/EnchantedPotionRoom/Meshes/{0}"
MOVED_JSON = os.path.join(HERE, "tower2_moved.json")
REVERT = os.environ.get("GRIM_TOWER2_REVERT") == "1"

actor_subsystem = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
eal = unreal.EditorAssetLibrary
counts = {}


def log(msg):
    unreal.log(f"tower2_apply: {msg}")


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
actors = actor_subsystem.get_all_level_actors()


def tower_actor(label):
    """탑 자리(TowerSite/…) 액터를 라벨로 — 맵에 같은 라벨이 다른 곳에도 있을 수 있다"""
    hits = [a for a in actors if a.get_actor_label() == label]
    site = [a for a in hits if str(a.get_folder_path()).startswith("TowerSite")]
    return (site or hits or [None])[0]


# ───── 2. 지난번 것 걷기 ─────
old_files = []
for a in [a for a in actors if a.actor_has_tag(TAG)]:
    package = a.get_package().get_name()
    if package.startswith("/Game/__ExternalActors__/"):
        old_files.append(os.path.join(ROOT, "Content", *package[len("/Game/"):].split("/")) + ".uasset")
    actor_subsystem.destroy_actor(a)
log(f"지난 Tower2 액터 {len(old_files)} 지움")
actors = actor_subsystem.get_all_level_actors()
for a in [a for a in actors if a.actor_has_tag(OFF_TAG)]:
    a.set_actor_enable_collision(True)
    a.set_editor_property("tags", [t for t in a.tags if str(t) != OFF_TAG])

moved = {}
if os.path.exists(MOVED_JSON):
    with open(MOVED_JSON, encoding="utf-8") as f:
        moved = json.load(f)
    for label, v in moved.get("actors", {}).items():
        a = tower_actor(label)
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
        ps = tower_actor("PlayerStart")
        if ps:
            ps.modify()
            ps.set_editor_property("player_start_tag", unreal.Name(moved["player_start_tag"]))
    for label, vis in moved.get("visibility", {}).items():
        a = tower_actor(label)
        if a:
            for comp in a.get_components_by_class(unreal.PrimitiveComponent):
                comp.set_visibility(vis, False)

if REVERT:
    unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
    for path in old_files:
        if os.path.exists(path):
            os.remove(path)
    if os.path.exists(MOVED_JSON):
        os.remove(MOVED_JSON)
    log("되돌림 끝")
    raise SystemExit(0)

ground = tower_actor("Tut_Yard").get_actor_location().z
log(f"탑 바닥 높이 {ground:.0f}")

# ───── 3. 1판 그레이박스 충돌 끄기(보이지 않는 옛 벽이 새 방을 막지 않게) ─────
off = 0
for a in actors:
    if not isinstance(a, unreal.StaticMeshActor):
        continue
    folder = str(a.get_folder_path())
    if folder == "TowerSite/Tower" or folder.startswith("TowerSite/Tower/"):
        a.modify()
        a.set_actor_enable_collision(False)
        a.set_editor_property("tags", list(a.tags) + [unreal.Name(OFF_TAG)])
        off += 1
log(f"그레이박스 충돌 끔 {off}")


# ───── 4. 도우미 ─────
def W(x_cm, y_cm, z_cm=0.0):
    """탑 기준(cm) → 월드. L_OpenBeta 탑은 원점 · 돌리지 않음(build_openbeta.TOWER_YAW = 0)"""
    return unreal.Vector(x_cm, y_cm, ground + z_cm)


def polar(r_m, a_deg, z_m=0.0):
    a = math.radians(a_deg)
    return r_m * math.cos(a) * 100, r_m * math.sin(a) * 100, z_m * 100


def mesh(path):
    m = unreal.load_asset(path)
    if m is None:
        raise RuntimeError(f"메시 없음 {path}")
    return m


def place(path, x, y, z, yaw=0.0, folder="Tower2", scale=1.0, label=None, shadow=True, collision_only=False, pitch=0.0):
    actor = actor_subsystem.spawn_actor_from_class(unreal.StaticMeshActor, W(x, y, z), unreal.Rotator(0, pitch, yaw))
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
    actor.set_actor_label(label or f"T2_{name[3:]}_{counts.get(name, 0):02d}")
    actor.set_folder_path(f"Tower2/{folder}")
    actor.set_editor_property("tags", [unreal.Name(TAG)])
    actor.set_editor_property("is_spatially_loaded", False)    # 탑은 시작 자리 · 먼 데서 보이는 랜드마크 — 늘 로드
    count(name)
    return actor


def tower_points(actor):
    """장식 메시 바운드의 꼭짓점 여덟 · 면 가운데 여섯 · 가운데(탑 기준 m)"""
    comp = actor.static_mesh_component
    sm = comp.static_mesh
    box = sm.get_bounding_box()
    lo, hi = box.min, box.max
    xf = comp.get_world_transform()
    xs, ys, zs = (lo.x, hi.x), (lo.y, hi.y), (lo.z, hi.z)
    mx, my, mz = (lo.x + hi.x) / 2, (lo.y + hi.y) / 2, (lo.z + hi.z) / 2
    # 격자 5 × 5 × 4(꼭짓점 · 모서리 · 면 · 속) — 꼭짓점만 보면 가운데를 지나는 얇은 칸막이를 놓친다. 마지막이 가운데
    lerp = lambda a_, b_, n: [a_ + (b_ - a_) * i / (n - 1) for i in range(n)]  # noqa: E731
    local = [(x, y, z) for x in lerp(*xs, 5) for y in lerp(*ys, 5) for z in lerp(*zs, 4)] + [(mx, my, mz)]
    out = []
    for x, y, z in local:
        w = unreal.MathLibrary.transform_location(xf, unreal.Vector(x, y, z))
        out.append((w.x / 100.0, w.y / 100.0, (w.z - ground) / 100.0))
    return out


embed_log = {"mounted": 0, "pushed": 0, "items": []}


def settle(actor, surface=None):
    """벽 장식(surface)은 벽면에 붙이고, 나머지 장식은 벽 · 칸막이 속에서 뺀다(3판 — 「배너가 돌벽 속에 파묻힘」)"""
    pts = tower_points(actor)
    c = pts[-1]
    if surface:
        dx, dy = EMB.mount(pts, c, surface)
        kind = "mounted"
    else:
        dx, dy = EMB.push_out(pts, c)
        kind = "pushed"
    if abs(dx) + abs(dy) < 0.002:
        return actor
    loc = actor.get_actor_location()
    actor.set_actor_location(unreal.Vector(loc.x + dx * 100, loc.y + dy * 100, loc.z), False, False)
    if surface:                                     # 붙인 뒤에도 다른 벽(칸막이)에 묻혔으면 뺀다
        pts = tower_points(actor)
        ex, ey = EMB.push_out(pts, pts[-1])
        if abs(ex) + abs(ey) > 0.002:
            loc = actor.get_actor_location()
            actor.set_actor_location(unreal.Vector(loc.x + ex * 100, loc.y + ey * 100, loc.z), False, False)
    embed_log[kind] += 1
    embed_log["items"].append((actor.get_actor_label(), kind, round(math.hypot(dx, dy), 3)))
    return actor


CUBE = unreal.load_asset("/Engine/BasicShapes/Cube")


def blocker(label, x, y, z, sx, sy, sz, yaw=0.0):
    actor = actor_subsystem.spawn_actor_from_class(unreal.StaticMeshActor, W(x, y, z + sz / 2), unreal.Rotator(0, 0, yaw))
    comp = actor.static_mesh_component
    comp.set_static_mesh(CUBE)
    comp.set_visibility(False, True)
    comp.set_editor_property("cast_shadow", False)
    actor.set_actor_hidden_in_game(True)
    actor.set_actor_scale3d(unreal.Vector(sx / 100.0, sy / 100.0, sz / 100.0))
    actor.set_actor_label(f"T2_Block_{label}")
    actor.set_folder_path("Tower2/Collision")
    actor.set_editor_property("tags", [unreal.Name(TAG)])
    actor.set_editor_property("is_spatially_loaded", False)
    count("Blocker")


def light(label, x, y, z, intensity, radius, shadow=False, color=(1.0, 0.74, 0.48), folder="Lights", source_radius=0.0, volumetric=1.0):
    actor = actor_subsystem.spawn_actor_from_class(unreal.PointLight, W(x, y, z), unreal.Rotator(0, 0, 0))
    comp = actor.get_component_by_class(unreal.PointLightComponent)
    comp.set_mobility(unreal.ComponentMobility.MOVABLE)
    comp.set_intensity(intensity)
    comp.set_attenuation_radius(radius)
    comp.set_cast_shadows(shadow)
    comp.set_light_color(unreal.LinearColor(color[0], color[1], color[2], 1.0))
    comp.set_editor_property("source_radius", source_radius)
    comp.set_editor_property("volumetric_scattering_intensity", volumetric)
    actor.set_actor_label(f"T2_Light_{label}")
    actor.set_folder_path(f"Tower2/{folder}")
    actor.set_editor_property("tags", [unreal.Name(TAG)])
    actor.set_editor_property("is_spatially_loaded", False)
    count("Light")


def spawn_station(cls_path, x, y, z, yaw, label, folder):
    cls = unreal.load_class(None, cls_path)
    actor = actor_subsystem.spawn_actor_from_class(cls, W(x, y, z), unreal.Rotator(0, 0, yaw))
    actor.set_actor_label(label)
    actor.set_folder_path(f"Tower2/{folder}")
    actor.set_editor_property("tags", [unreal.Name(TAG)])
    actor.set_editor_property("is_spatially_loaded", False)
    count("Station")
    return actor


def hide_visuals(actor):
    """시설 액터의 회색 상자 몸(그레이박스)은 숨기고 충돌 · 상호작용은 남긴다 — 겉은 옆에 놓는 소품이"""
    actor.modify()
    for comp in actor.get_components_by_class(unreal.StaticMeshComponent):
        comp.modify()
        comp.set_visibility(False, False)


# ───── 5. 탑 몸(키트) ─────
FLOORS = [f[0] for f in P.FLOORS]


def place_kit(name, folder):
    """키트 조각 + 같은 이름의 가는 조각(<이름>_Thin — 나나이트 없음, 난간 동자 · 창살 · 유리 · 잎)"""
    place(K2.format(name), 0, 0, 0, folder=folder)
    if eal.does_asset_exist(K2.format(name + "_Thin")):
        place(K2.format(name + "_Thin"), 0, 0, 0, folder=folder, shadow=False)


for fid in FLOORS:
    if fid != "OBS":
        place_kit(f"SM_Tower2_Shell_{fid}", "Shell")
        place_kit(f"SM_Tower2_Walls_{fid}", f"Floors/{fid}")
    place_kit(f"SM_Tower2_Floor_{fid}", f"Floors/{fid}")
    place(K2.format(f"SM_Tower2_Collision_{fid}"), 0, 0, 0, folder="Collision", collision_only=True)
for name in ("SM_Tower2_Stair", "SM_Tower2_Obs", "SM_Tower2_Turret", "SM_Tower2_Armillary", "SM_Tower2_HallOrb", "SM_Tower2_Porch"):
    place_kit(name, "Shell")
place(K2.format("SM_Tower2_Ivy_Thin"), 0, 0, 0, folder="Shell", shadow=False)
place(K2.format("SM_Tower2_Vines_Thin"), 0, 0, 0, folder="Shell", shadow=False)
place(K2.format("SM_Tower2_Collision_Porch"), 0, 0, 0, folder="Collision", collision_only=True)

place(K2.format("SM_Tower2_LightShafts_Thin"), 0, 0, RAISE, folder="Shell", shadow=False)

# 깃발(바깥벽 — 창 · 발코니를 피해). 놓은 뒤 벽면에 붙인다(3판: 곡면 벽 · 단 띠에 묻히지 않게)
taken = [(r["floor"], a) for r in P.ROOMS for a in r.get("windows", [])] + [(r["floor"], r["balcony"]) for r in P.ROOMS if r.get("balcony") is not None]
for a_deg, fid in ((22, "F2"), (-22, "F2"), (160, "F3"), (250, "F4"), (100, "F5"), (300, "F6"), (60, "F3"), (220, "F5"), (330, "F4"), (125, "F6")):
    if any(f == fid and abs(((a_deg - a) + 180) % 360 - 180) < 5 for f, a in taken):
        log(f"경고: 깃발 {a_deg}° {fid} 가 창과 겹친다")
    z = P.FLOOR_Z[fid] + P.FLOOR_H[fid] - 0.5
    r = P.r_out(z - 1.5) + 0.3
    x, y, _ = polar(r, a_deg)
    settle(place(K1.format("SM_Tower_Banner"), x, y, z * 100, yaw=a_deg - 90, folder="Shell/Banners"), "outer_out")

# ───── 6. 게임 액터 옮기기(태그 · 라벨 그대로) ─────
record = {"actors": {}, "visibility": {}}


def remember(a, extent=None, amp=None):
    label = a.get_actor_label()
    if label in moved.get("actors", {}):
        record["actors"][label] = moved["actors"][label]
        return
    loc, rot = a.get_actor_location(), a.get_actor_rotation()
    record["actors"][label] = [loc.x, loc.y, loc.z, rot.yaw, extent, amp]


for label, (x, y, z, yaw) in P.GAMEPLAY.items():
    a = tower_actor(label)
    if a is None:
        log(f"경고: 게임 액터 없음 {label}")
        continue
    amp = None
    if label == "Trial3_Target":
        v = a.get_editor_property("move_amplitude")
        amp = [v.x, v.y, v.z]
    remember(a, amp=amp)
    a.modify()        # 커맨드렛에서 옮기기만 하면 패키지가 더러워지지 않아 저장되지 않았다(2026-11-30)
    fid = P.GAMEPLAY_FLOOR.get(label, "F1")
    base = RAISE if fid == "F1" else P.FLOOR_Z[fid] * 100
    a.set_actor_location_and_rotation(W(x, y, z + base), unreal.Rotator(0, 0, yaw), False, True)
    count("Moved")
    if label == "PlayerStart":
        record["player_start_tag"] = moved.get("player_start_tag", str(a.get_editor_property("player_start_tag")))
        a.set_editor_property("player_start_tag", unreal.Name(P.SPAWNS[0][0]))

# 첫 스폰(Q230): 4층 방 2 ~ 8 에 PlayerStart(태그 TowerRoom<번호>) — 1 은 위에서 옮긴 원래 PlayerStart
for tag, x, y, z, yaw in P.SPAWNS[1:]:
    ps = actor_subsystem.spawn_actor_from_class(unreal.PlayerStart, W(x, y, P.FLOOR_Z["F4"] * 100 + z), unreal.Rotator(0, 0, yaw))
    ps.set_editor_property("player_start_tag", unreal.Name(tag))
    ps.set_actor_label(f"T2_PlayerStart_{tag}")
    ps.set_folder_path("Tower2/Spawns")
    ps.set_editor_property("tags", [unreal.Name(TAG)])
    ps.set_editor_property("is_spatially_loaded", False)
    count("PlayerStart")
t = P.tangent(P.TRIAL3_ANGLE)
tower_actor("Trial3_Target").modify()
tower_actor("Trial3_Target").set_editor_property("move_amplitude", unreal.Vector(t[0] * P.TRIAL3_MOVE, t[1] * P.TRIAL3_MOVE, 0))

# 전투 금지: 대홀(가운데) · 1층 북쪽 방들 · 동(현관 · 주방 아래) · 서(서고) · 위층 전부. 수련실(남)은 뺀다.
ZONES = [  # 라벨, 가운데(탑 cm), 반 크기(cm) — 3판(지름 38 m, 1층 9 m): 대홀 · 북쪽 방 · 현관 · 대홀 창가(서) · 서고(남서) · 위층 전부, 수련실(남)만 뺀다
    ("NoCombat_North", (0, 1100, 450), (1900, 900, 500)),
    ("NoCombat_Middle", (0, 0, 450), (720, 720, 500)),
    ("T2_NoCombat_East", (1350, 0, 450), (550, 250, 500)),
    ("T2_NoCombat_West", (-1300, 100, 450), (650, 700, 500)),
    ("T2_NoCombat_Library", (-1000, -1050, 450), (650, 700, 500)),
    ("T2_NoCombat_Upper", (0, 0, 3700), (1950, 1950, 2800)),
]
for label, c, e in ZONES:
    a = tower_actor(label)
    if a is None:
        a = spawn_station("/Script/Grimoire.GrimNoCombatVolume", 0, 0, 0, 0, label, "Zones")
    else:
        box = a.get_component_by_class(unreal.BoxComponent)
        ex = box.get_editor_property("box_extent") if box else None
        remember(a, extent=[ex.x, ex.y, ex.z] if ex else None)
    a.modify()
    a.get_component_by_class(unreal.BoxComponent).modify()
    a.set_actor_location(W(*c), False, True)
    a.get_component_by_class(unreal.BoxComponent).set_box_extent(unreal.Vector(*e))

# 마나 빛줄기(랜드마크, landmark_greybox.py — 땅 위 38 m 부터)는 관측층(38.5 ~ 43.5 m)을 뚫는다 → 혼천의 꼭대기에서 솟게 올린다
BEAM_FROM = (P.ROOF_Z + 4.2 + 1.0 + 5.2) * 100       # 처마 + 돔(4.2) + 받침 + 혼천의 가운데(kit_tower2 ARMILLARY_R 5.0)
for a in actors:
    lab = a.get_actor_label()
    if not (lab.endswith("_ManaBeam") or lab.endswith("_ManaBeamTop")):
        continue
    loc = a.get_actor_location()
    if math.hypot(loc.x, loc.y) > 500:
        continue                                   # 부유석 빛줄기는 그대로
    v = moved.get("actors", {}).get(lab)
    base_z = v[2] if v else loc.z
    remember(a)
    a.modify()
    a.set_actor_location(unreal.Vector(loc.x, loc.y, base_z + (BEAM_FROM - 3800)), False, True)
    count("Moved")

# 옛 그레이박스 방 빛(TowerSite/Tower/Lights) → 새 방 가운데로
OLD_LIGHTS = {"Light_StartRoom": ("StartRoom", 3.0), "Light_Dormitory": ("Dorm", 3.0), "Light_Library": ("Library", 3.5), "Light_Kitchen": ("Kitchen", 3.5),
              "Light_Hall": (None, 5.5), "Light_TrialRoom": ("TrialRoom", 4.0)}
for label, (rid, zz) in OLD_LIGHTS.items():
    a = tower_actor(label)
    if a is None:
        continue
    remember(a)
    if rid:
        r = P.room(rid)
        x, y, _ = polar((P.GALLERY_R + P.r_in(1)) / 2, (r["a0"] + r["a1"]) / 2)
    else:
        x, y = 0, 0
    a.modify()
    a.set_actor_location(W(x, y, zz * 100), False, True)
    comp = a.get_component_by_class(unreal.PointLightComponent)
    comp.modify()
    # 무드 조명(3판): 옛 방 빛은 낮은 채움 빛으로만 — 방의 빛 웅덩이는 아래 9절(샹들리에 · 촛대 · 화로)
    comp.set_cast_shadows(False)
    comp.set_attenuation_radius(1100.0)
    comp.set_intensity(5.0 if label != "Light_Hall" else 8.0)
    count("Moved")

# ───── 7. 생활 · 활동 시설 ─────
PLANTER_PATH = K1.format("SM_TowerIn_Planter")
SKIN = {
    "/Script/Grimoire.GrimStorageChest": (EPR.format("Props/SM_TreasureChest"), 1.0),
    "/Script/Grimoire.GrimWorkbench": (EPR.format("Furniture/SM_Workbench"), 1.0),
}
for cls_path, rid, r_m, a_deg, yaw_add, label in P.STATIONS:
    room = P.room(rid)
    z = P.FLOOR_Z[room["floor"]] * 100
    x, y, _ = polar(P.rr(room["floor"], r_m), a_deg)
    yaw = a_deg + yaw_add
    st = spawn_station(cls_path, x, y, z, yaw, label, f"Stations/{room['floor']}")
    if cls_path in SKIN:
        hide_visuals(st)
        path, s = SKIN[cls_path]
        place(path, x, y, z, yaw=yaw + 90, folder=f"Stations/{room['floor']}", scale=s)
    if cls_path.endswith("GrimFarmPlot"):
        st.modify()
        for comp in st.get_components_by_class(unreal.StaticMeshComponent):
            if comp.get_name() == "Body":
                comp.modify()
                comp.set_visibility(False, False)
        place(PLANTER_PATH, x, y, z, yaw=yaw, folder=f"Stations/{room['floor']}", scale=(0.42, 1.75, 1.3))
    if cls_path.endswith("GrimBed"):
        hide_visuals(st)
        col = ["Red", "Blue", "Green", "Gold"][int(rid[-1]) % 4] if rid.startswith("Room") else "Blue"
        place(K2.format(f"SM_Tower2_Bed_{col}"), x, y, z, yaw=yaw, folder=f"Stations/{room['floor']}")
for label in ("Tut_Bed_0", "Tut_Bed_1"):
    a = tower_actor(label)
    if a:
        loc, rot = a.get_actor_location(), a.get_actor_rotation()
        record["visibility"][label] = True
        hide_visuals(a)
        place(K2.format("SM_Tower2_Bed_Blue"), loc.x, loc.y, loc.z - ground, yaw=rot.yaw, folder="Rooms/F1")


# ───── 8. 방 꾸밈 ─────
def room_place(rid, path, r_m, da, z_m=0.0, face="in", yaw_add=0.0, scale=1.0, block=None, folder=None, pitch=0.0):
    """방 rid 안 — r_m(반지름 m), da(방 가운데 각에서 더할 도). face: in(가운데 봄) · out(벽 봄) · tan(둘레 방향)"""
    room = P.room(rid)
    a = (room["a0"] + room["a1"]) / 2 + da
    r_now = P.rr(room["floor"], r_m)                # 2판 반지름이면 지금 크기로(P.Abs 는 그대로)
    x, y, _ = polar(r_now, a)
    base = {"in": a + 180, "out": a, "tan": a + 90}[face]
    z = (P.FLOOR_Z[room["floor"]] + z_m) * 100
    act = place(path, x, y, z, yaw=base + yaw_add, folder=folder or f"Rooms/{room['floor']}/{rid}", scale=scale, pitch=pitch)
    settle(act, "outer_in" if isinstance(r_m, P.Abs) and r_now > P.GALLERY_R + 2 else None)
    if block:
        loc = act.get_actor_location()
        blocker(f"{rid}_{counts.get('Blocker', 0)}", loc.x, loc.y, z, block[0], block[1], block[2], yaw=base + yaw_add)
    return act


def wall_r(rid, inset=0.6):
    """바깥벽 안면에서 inset 만큼 — 이 반지름으로 놓은 것은 벽에 붙인다(settle outer_in)"""
    room = P.room(rid)
    return P.Abs(P.r_in(P.FLOOR_Z[room["floor"]] + 1) - inset)


BOOKCASE, DESK, COUNTER, HEARTH, RUG, PLANTER, PEDESTAL, RUNE = (K1.format(n) for n in ("SM_TowerIn_Bookcase", "SM_TowerIn_Desk", "SM_TowerIn_Counter", "SM_TowerIn_Hearth", "SM_TowerIn_Rug", "SM_TowerIn_Planter", "SM_TowerIn_Pedestal", "SM_TowerIn_RuneCircle"))
BANNER_IN, BARREL = K1.format("SM_TowerIn_Banner"), K1.format("SM_Tower_Barrel")
E = lambda n: EPR.format(n)  # noqa: E731

# 1층 대홀 · 현관 통로
def hall(r_old, a):
    """대홀 자리(2판 반지름 → 지금)"""
    return polar(P.rr("F1", r_old), a)[:2]


place(K2.format("SM_Tower2_MagicCircle"), 0, 0, 0, folder="Rooms/F1/Hall", shadow=False)
place(PLANTER, *hall(3.6, 80), RAISE, yaw=170, folder="Rooms/F1/Hall", scale=(1.5, 1.0, 1.0))
blocker("Planter", *hall(3.6, 80), 0, 330, 90, 40, yaw=170)
for k, a in enumerate((30, 150, 330)):
    place(K1.format("SM_Tower_OrbLamp"), *hall(7.6, a), RAISE, folder="Rooms/F1/Hall")
    blocker(f"HallLamp_{k}", *hall(7.6, a), 0, 50, 50, 170)
room_place("Vestibule", RUG, 12.3, 0, face="tan", scale=(1.6, 1.2, 1.0))
for s in (-1, 1):
    room_place("Vestibule", BANNER_IN, 12.0, s * 12, z_m=5.6, face="tan")
    room_place("Vestibule", E("Props/SM_Houseplant"), 14.6, s * 9, face="in")

# 대홀 창가(3판 — 큰 아치 창 셋): 창 사이 깃발 · 창 아래 긴 의자 · 화분 · 깔개
for da in (-7, 7):
    room_place("HallBay", BANNER_IN, wall_r("HallBay", 0.1), da, z_m=6.2, face="in", yaw_add=-90, scale=1.5)
for da in (-14, 0, 14):
    room_place("HallBay", E("Furniture/SM_Bench"), P.Abs(P.r_in(1) - 1.3), da, face="tan", block=(170, 90, 60))
for da in (-21, 21):
    room_place("HallBay", E("Props/SM_Houseplant"), wall_r("HallBay", 0.6), da, face="in", scale=1.4)
room_place("HallBay", RUG, P.Abs(13.8), 0, face="tan", scale=(1.4, 2.2, 1.0))

# 주방 · 식당: 아궁이(Tut_Stove 자리) · 조리대 · 긴 식탁 · 통 · 선반
room_place("Kitchen", HEARTH, 14.6, -5, face="in", yaw_add=-90, block=(280, 200, 250))
room_place("Kitchen", COUNTER, 14.9, 14, face="in", yaw_add=90, block=(265, 75, 95))
room_place("Kitchen", K2.format("SM_Tower2_LongTable"), 11.6, 6, face="tan", block=(410, 200, 85))
for da in (-20, -16):
    room_place("Kitchen", BARREL, 14.6, da - 6, face="in")
room_place("Kitchen", E("Props/SM_Cauldron_Soup"), 13.2, -18, face="in")
room_place("Kitchen", E("Furniture/SM_WallShelf"), wall_r("Kitchen", 0.2), 24, z_m=1.6, face="tan", yaw_add=180)
room_place("Kitchen", E("Props/SM_HangingStand"), 12.2, -22, face="tan", block=(350, 90, 200))

# 촛불 공부방(3판 — 첫 스폰은 4층 내 방): 책장 · 책상(양초) · 깔개 · 책 더미
room_place("StartRoom", BOOKCASE, wall_r("StartRoom", 0.45), 8, face="in", block=(60, 180, 270))
room_place("StartRoom", DESK, 13.6, 8, face="in", yaw_add=90)
room_place("StartRoom", RUG, 12.0, 0, face="tan")
room_place("StartRoom", E("Props/SM_BookSet_02"), 14.8, -12, face="in")
room_place("StartRoom", E("Furniture/SM_SmallStool"), 12.6, 12, face="in")

# 견습생 침실: Tut_Bed 둘(위에서) · 옷장 · 깔개
room_place("Dorm", K2.format("SM_Tower2_Wardrobe"), wall_r("Dorm", 0.35), 0, face="in", block=(70, 130, 220))
room_place("Dorm", RUG, 11.8, 0, face="tan", scale=1.2)
room_place("Dorm", E("Furniture/SM_Bench"), 11.2, 10, face="tan", block=(170, 90, 60))

# 서고(3판 — 50°): 바깥벽 따라 책장 고리(창 218 · 242° 를 피해) · 읽기 탁자 · 책 받침
for da in (-22, -6, 6, 22):
    room_place("Library", BOOKCASE, wall_r("Library", 0.45), da, face="in", block=(60, 180, 270))
for da in (-10, 10):
    room_place("Library", DESK, 11.2, da, face="tan")
room_place("Library", E("Props/SM_BookStand"), 12.4, 0, face="in")
room_place("Library", E("Furniture/SM_HighChair"), 10.6, 10, face="in")

# 수련실 · 시험의 방: 받침대(양초) · 그을린 바닥 룬
for label in P.GAMEPLAY_PEDESTALS:
    if label == "Tut_Candle":
        continue
    x, y, _, _ = P.GAMEPLAY[label]
    place(PEDESTAL, x, y, RAISE, folder="Rooms/F1/TrialRoom")
settle(place(RUNE, *hall(12.0, 300), RAISE + 1, folder="Rooms/F1/TrialRoom", scale=1.2))
room_place("TrialRoom", E("Props/SM_WoodenCrate"), 15.0, -40, face="in")
room_place("TrialRoom", E("Props/SM_Broom"), 15.2, 40, face="in")

# 2층
room_place("Lounge", K2.format("SM_Tower2_Sofa"), 13.6, 0, face="in", block=(100, 230, 80))
room_place("Lounge", E("Props/SM_Houseplant"), 14.6, -9, face="in")
room_place("Lounge", E("Props/SM_Houseplant"), 14.6, 9, face="in")
for da in (-12, 0, 12):
    room_place("Storage", E("Furniture/SM_Cabinet"), wall_r("Storage", 0.4), da + 2, face="tan", block=(205, 70, 225))
room_place("Storage", E("Props/SM_Bag_01"), 10.2, -12, face="in")
room_place("Storage", E("Props/SM_Bag_02"), 10.4, 10, face="in")
room_place("Storage", BARREL, 11.0, -16, face="in")
room_place("Study", K2.format("SM_Tower2_Chalkboard"), wall_r("Study", 0.35), -20, face="in")
for da in (-10, 0, 10, 20):
    room_place("Study", DESK, 11.5, da, face="in", yaw_add=90)
room_place("Study", E("Props/SM_BookSet_04"), 14.3, 28, face="in")
for da in (-48, -36, -24, 24, 36, 48):
    room_place("LibraryUpper", BOOKCASE, wall_r("LibraryUpper", 0.45), da, face="in", block=(60, 180, 270))
for da in (-6, 6):                       # 숨은 구석 — 책장 두 줄 사이 좁은 틈 끝에 보물 상자
    room_place("LibraryUpper", BOOKCASE, 12.0, da, face="tan", block=(60, 180, 270))
room_place("LibraryUpper", E("Props/SM_TreasureChest"), 14.4, 0, face="in", scale=0.8)
room_place("LibraryUpper", E("Props/SM_Paper_Roll"), 10.0, -20, face="in")
room_place("CreatureRoom", E("Props/SM_Cage"), 14.2, -25, face="in", scale=1.6, block=(130, 130, 150))
room_place("CreatureRoom", E("Props/SM_Cage"), 14.2, 25, face="in", scale=1.6, block=(130, 130, 150))
room_place("CreatureRoom", E("Props/SM_Bag_02"), 11.0, -12, face="in")
room_place("CreatureRoom", E("Props/SM_Pot"), 11.2, 14, face="in")

# 3층
room_place("Workshop", E("Props/SM_WoodenCrate"), 14.4, -45, face="in")
room_place("Workshop", E("Props/SM_MagicStaff"), 14.8, -30, z_m=0.0, face="in")
room_place("Workshop", E("Furniture/SM_WallShelf"), wall_r("Workshop", 0.2), 40, z_m=1.5, face="in", yaw_add=90)
room_place("Workshop", BARREL, 13.8, 50, face="in")
# 연금 솥(Q231 — AGrimCauldron, 약초 + 물 마법 + 아래 불 세기 → 물약): 불(모닥불 액터, 꺼진 채 — 불 마법으로 켠다)을 솥 원점 55 cm 아래에.
# 솥 몸이 마법을 막으니 불은 옆에서 낮게 맞힌다(docs/systems/building.md 「연금 솥」)
_al = P.room("Alchemy")
_a = (_al["a0"] + _al["a1"]) / 2 - 5
_x, _y, _ = polar(P.rr("F3", 11.8), _a)
_z = P.FLOOR_Z["F3"] * 100
spawn_station("/Script/Grimoire.GrimCampfire", _x, _y, _z, _a + 180, "T2_Cauldron_Fire", "Stations/F3")
spawn_station("/Script/Grimoire.GrimCauldron", _x, _y, _z + 55, _a + 180, "T2_Cauldron", "Stations/F3")
blocker("Cauldron", _x, _y, _z, 110, 110, 100, yaw=_a)
room_place("Alchemy", E("Furniture/SM_Cabinet"), wall_r("Alchemy", 0.4), -30, face="tan", block=(205, 70, 225))
room_place("Alchemy", E("Furniture/SM_Cabinet"), wall_r("Alchemy", 0.4), 30, face="tan", block=(205, 70, 225))
for k, da in enumerate((-18, -14, -10, 10, 14, 18)):
    room_place("Alchemy", E(f"Props/SM_Potion_{k + 1:02d}"), 13.0, da, z_m=0.9, face="in")
room_place("Alchemy", E("Furniture/SM_Workbench"), 13.4, 14, face="tan", block=(275, 95, 90))
room_place("Alchemy", E("Props/SM_HangingStand"), 10.4, -20, face="tan", block=(350, 90, 200))
for da in (-58, -48, 48, 58, -22, 22):
    room_place("Greenhouse", E("Props/SM_Houseplant"), 13.6 if abs(da) > 30 else 10.4, da, face="in", scale=1.1)
for da in (-62, 62):
    room_place("Greenhouse", E("Props/SM_HangingStand"), 11.0, da * 0.6, face="tan", block=(350, 90, 200))

# 4층 — 내 방 여덟: 침대 · 상자(위 시설) + 책상 · 깔개 · 벽걸이(방마다 조금씩)
for k in range(8):
    rid = f"Room{k + 1}"
    room_place(rid, DESK, 13.2, -12, face="in", yaw_add=90)
    room_place(rid, RUG, 11.6, 2, face="tan", scale=0.9)
    room_place(rid, E(["Props/SM_Houseplant", "Props/SM_BookSet_01", "Props/SM_Bouquet", "Props/SM_WitchHat"][k % 4]), 13.6, -16, z_m=0.78, face="in")
    room_place(rid, E("Props/SM_Painting"), wall_r(rid, 0.2), 12, z_m=1.4, face="in", pitch=90)

# 5층
room_place("Archive", K2.format("SM_Tower2_LongTable"), 11.0, 0, face="tan", block=(420, 110, 85))
for da in (-40, -25, 25, 40):
    room_place("Archive", BOOKCASE, wall_r("Archive", 0.45), da, face="in", block=(60, 180, 270))
room_place("Archive", E("Props/SM_Paper_Roll"), 11.0, 4, z_m=0.82, face="in")
room_place("Common", HEARTH, wall_r("Common", 0.9), 0, face="in", yaw_add=-90, block=(280, 200, 250))
room_place("Common", K2.format("SM_Tower2_Sofa"), 10.4, 0, face="out", block=(100, 230, 80))
room_place("Common", RUG, 11.6, 0, face="tan", scale=1.4)
room_place("Common", E("Furniture/SM_HighChair"), 11.2, -18, face="in", yaw_add=30)
room_place("Common", E("Furniture/SM_HighChair"), 11.2, 18, face="in", yaw_add=-30)
for da in (-45, -30, -15, 0, 15, 30, 45):
    room_place("Gallery", E("Props/SM_Painting"), wall_r("Gallery", 0.2), da, z_m=1.3, face="in", scale=1.5, pitch=90)
room_place("Gallery", PEDESTAL, 11.0, -10, face="in")
room_place("Gallery", E("Props/SM_MagicStaff"), 11.0, -10, z_m=0.9, face="in", yaw_add=70)
room_place("Gallery", PEDESTAL, 11.0, 10, face="in")
room_place("Gallery", E("Props/SM_Paper_02"), 11.0, 10, z_m=0.9, face="in")

# 6층
room_place("MasterStudy", DESK, 10.8, -5, face="out", scale=1.4, block=(120, 220, 90))
room_place("MasterStudy", E("Furniture/SM_HighChair"), 9.8, -5, face="out")
for da in (-70, -55, 55, 70):
    room_place("MasterStudy", BOOKCASE, wall_r("MasterStudy", 0.45), da, face="in", block=(60, 180, 270))
room_place("MasterStudy", E("Furniture/SM_Cabinet"), wall_r("MasterStudy", 0.4), -25, face="tan", block=(205, 70, 225))
room_place("MasterStudy", E("Props/SM_MagicalBottle_01"), 10.8, -2, z_m=0.85, face="in")
room_place("MasterBed", K2.format("SM_Tower2_Bed_Red"), wall_r("MasterBed", 1.2), 10, face="out", block=(220, 110, 60))
room_place("MasterBed", K2.format("SM_Tower2_Wardrobe"), wall_r("MasterBed", 0.4), -25, face="in", block=(70, 130, 220))
room_place("MasterBed", RUG, 10.8, 5, face="tan")
room_place("Relic", K2.format("SM_Tower2_SealChains"), P.Abs(P.GALLERY_R + P.INNER_T / 2 + 0.1), 0, face="in", folder="Rooms/F6/Relic")
room_place("Relic", PEDESTAL, 11.0, 0, face="in")
room_place("Relic", E("Props/SM_Pot_Ore"), 11.0, 0, z_m=0.9, face="in")
# 봉인실 문은 잠겼다(Q233) — 문 구멍을 숨긴 상자로 막는다
x, y, _ = polar(P.GALLERY_R, P.room("Relic")["door"]["at"])
blocker("RelicDoor", x, y, P.FLOOR_Z["F6"] * 100, 80, 200, 260, yaw=P.room("Relic")["door"]["at"])

# 관측층
OZ = P.FLOOR_Z["OBS"] * 100
OK_ = P.OBS_GLASS_R / 8.0                      # 2판 관측실(유리벽 8 m) 자리를 지금 크기로
place(K2.format("SM_Tower2_Telescope"), *polar(5.8 * OK_, 120)[:2], OZ, yaw=120, folder="Rooms/OBS")
place(K2.format("SM_Tower2_LongTable"), *polar(6.2 * OK_, 250)[:2], OZ, yaw=160, folder="Rooms/OBS", scale=(0.6, 1.0, 1.0))
place(E("Props/SM_Paper_Roll"), *polar(6.2 * OK_, 250)[:2], OZ + 82, folder="Rooms/OBS")
place(E("Props/SM_Paper_01"), *polar(6.0 * OK_, 255)[:2], OZ + 82, yaw=30, folder="Rooms/OBS")
place(E("Props/SM_Candlestick_01"), *polar(6.4 * OK_, 245)[:2], OZ + 82, folder="Rooms/OBS")
place(K1.format("SM_Tower_Armillary"), *polar(6.2 * OK_, 190)[:2], OZ - 50, folder="Rooms/OBS", scale=0.22)
place(E("Furniture/SM_HighChair"), *polar(6.6 * OK_, 230)[:2], OZ, yaw=60, folder="Rooms/OBS")
place(E("Props/SM_Carpet"), *polar(5.4 * OK_, 300)[:2], OZ + 1, yaw=30, folder="Rooms/OBS", scale=1.3)

# ───── 8b. 꾸밈 2(2026-11-30 검수 — 「텅 빈 방」): 샹들리에 · 카펫 · 벽 촛대 · 벽 화분 · 생활 소품 ─────
CHANDELIER = K2.format("SM_Tower2_Chandelier_Thin")


def chandelier(rid, r_m, da=0.0, scale=None):
    room = P.room(rid)
    fz = P.FLOOR_Z[room["floor"]]
    ceil = (P.FLOOR_H[room["floor"]] - P.SLAB_T)
    s_ = scale or (1.0 if room["floor"] == "F1" else 0.45)
    z = ceil - 3.7 * s_
    a = (room["a0"] + room["a1"]) / 2 + da
    x, y, _ = polar(P.rr(room["floor"], r_m), a)
    place(CHANDELIER, x, y, (fz + z) * 100, folder=f"Rooms/{room['floor']}/{rid}", scale=s_, shadow=False)
    CHANDELIERS.append((x, y, (fz + z + 0.2) * 100, rid))


CHANDELIERS = []


CANDLES = []          # (x, y, z cm, 방 id) — 9절에서 작은 빛을 단다


def wall_candle(rid, da, z_m=2.0):
    act = room_place(rid, E("Props/SM_WallCandle"), wall_r(rid, 0.05), da, z_m=z_m, face="in", yaw_add=-90)
    loc = act.get_actor_location()
    r = math.hypot(loc.x, loc.y)
    k = (r - 35.0) / r                              # 벽에서 35 cm 안쪽(불꽃 앞)
    CANDLES.append((loc.x * k, loc.y * k, loc.z - ground + 25.0, rid))


def carpet(rid, r_m, da=0.0, s_=1.2):
    room_place(rid, E("Props/SM_Carpet"), r_m, da, z_m=0.01, face="tan", scale=s_)


def on_table(rid, path, r_m, da, h=0.82, yaw_add=0.0, s_=1.0):
    room_place(rid, path, r_m, da, z_m=h, face="in", yaw_add=yaw_add, scale=s_)


# 대홀: 정문 → 가운데 카펫 길, 벽(회랑 고리벽) 따라 큰 깃발 · 책장 · 화분, 회랑 밑 샹들리에 둘
for r_c, sc in ((12.0, (3.4, 1.5, 1.0)), (7.2, (1.2, 1.5, 1.0))):
    place(RUG, *hall(r_c, 0), RAISE + 1, yaw=0, folder="Rooms/F1/Hall", scale=sc)
# 회랑 고리벽(대홀 쪽 곡면)에 건 큰 깃발 — 곧은 판이라 양 끝이 곡면에 묻힌다 → 벽면에 붙여(양 끝 기준) 놓는다(3판 검사)
for a in (70, 120, 250, 320):
    x, y, _ = polar(P.GALLERY_R - 0.4, a)
    settle(place(BANNER_IN, x, y, RAISE + 650, yaw=a + 90, folder="Rooms/F1/Hall", scale=1.4), "ring_hall")
for a in (115, 255, 325):
    x, y, _ = polar(P.GALLERY_R - 0.6, a + 8)
    act = settle(place(BOOKCASE, x, y, RAISE, yaw=a + 8 + 180, folder="Rooms/F1/Hall"), "ring_hall")
    loc = act.get_actor_location()
    blocker(f"HallShelf_{a}", loc.x, loc.y, RAISE, 60, 180, 270, yaw=a + 8 + 180)
for a in (60, 150, 210, 345):
    settle(place(E("Props/SM_Houseplant"), *polar(P.GALLERY_R - 0.7, a)[:2], RAISE, folder="Rooms/F1/Hall"))
for a in (55, 125):      # 아트리움 안쪽(r 5.2 + 샹들리에 반지름 1.4 < 회랑 7.5) · 1층 계단(180 ~ 334°)을 피해 — 2판 자리는 회랑 고리벽에 묻혔다(검사)
    x, y, _ = polar(5.2, a)
    place(CHANDELIER, x, y, RAISE + (P.FLOOR_H["F1"] - P.SLAB_T - 4.4) * 100, folder="Rooms/F1/Hall", shadow=False, scale=1.2)
    CHANDELIERS.append((x, y, RAISE + (P.FLOOR_H["F1"] - P.SLAB_T - 4.2) * 100, "Hall"))

# 1층 방
chandelier("Kitchen", 11.8)
carpet("Kitchen", 11.6, 6, 1.4)
for k, da in enumerate((-4, 0, 4, 9, 14)):
    on_table("Kitchen", E(["Props/SM_Pumpkin", "Props/SM_Carrot", "Props/SM_Bottle_01", "Props/SM_Candlestick_01", "Props/SM_Pot"][k]), 11.6, da, s_=0.8 if k != 4 else 0.5)
room_place("Kitchen", E("Props/SM_WoodenCrate"), 14.4, 24, face="in")
room_place("Kitchen", E("Props/SM_Bag_01"), 14.6, 20, face="in")
wall_candle("Kitchen", -26)
wall_candle("StartRoom", -14)
carpet("StartRoom", 12.0, 0, 1.0)
on_table("StartRoom", E("Props/SM_Book_01"), 13.6, 5)
room_place("StartRoom", E("Props/SM_WallPlant"), wall_r("StartRoom", 0.2), 14, z_m=2.0, face="in")
for da in (-18, 18):
    wall_candle("Dorm", da)
room_place("Dorm", E("Props/SM_TreasureChest"), 14.2, 8, face="in", scale=0.7)
carpet("Dorm", 11.6, -8, 1.0)
chandelier("Library", 11.6)
for da in (-28, 0, 28):
    wall_candle("Library", da, 2.6)
for da in (-12, 12):
    on_table("Library", E("Props/SM_BookSet_03"), 11.2, da)
    on_table("Library", E("Props/SM_Candlestick_02"), 11.2, da + 3)
carpet("Library", 11.4, 0, 1.6)
for da in (-36, -20, 20, 36):
    room_place("TrialRoom", BANNER_IN, wall_r("TrialRoom", 0.1), da, z_m=6.2, face="in", yaw_add=-90, scale=1.3)
for da in (-30, 30):
    wall_candle("TrialRoom", da)

# 2층
room_place("Lounge", E("Furniture/SM_HighChair"), 12.4, -9, face="in", yaw_add=20)
room_place("Lounge", E("Furniture/SM_HighChair"), 12.4, 9, face="in", yaw_add=-20)
carpet("Lounge", 12.6, 0, 1.0)
chandelier("Study", 11.8)
for da in (-10, 10, 20):
    on_table("Study", E("Props/SM_Book_05"), 11.5, da, h=0.86, yaw_add=30)
on_table("Study", E("Props/SM_Candlestick_02"), 11.5, 0, h=0.86)
room_place("Study", E("Props/SM_WallPlant"), wall_r("Study", 0.2), -30, z_m=2.0, face="in")
for da in (-15, 15):
    room_place("Storage", E("Props/SM_WoodenCrate"), 11.0, da, face="in")
room_place("Storage", E("Props/SM_Barrel"), 10.6, 0, face="in")
chandelier("LibraryUpper", 11.4, -20)
for da in (-24, 24):
    wall_candle("LibraryUpper", da, 2.4)
carpet("LibraryUpper", 10.6, -20, 1.2)
room_place("LibraryUpper", E("Furniture/SM_HighChair"), 10.2, 20, face="in")
room_place("CreatureRoom", E("Props/SM_Carrot"), 11.0, -8, face="in")
room_place("CreatureRoom", E("Props/SM_WoodenCrate"), 14.4, 0, face="in")
room_place("CreatureRoom", E("Props/SM_WallPlant"), wall_r("CreatureRoom", 0.2), 12, z_m=2.0, face="in")

# 3층
chandelier("Workshop", 11.8, -20)
chandelier("Workshop", 11.8, 25)
room_place("Workshop", E("Props/SM_Bag_02"), 10.8, 0, face="in")
room_place("Workshop", E("Props/SM_Broom"), 14.6, 52, face="in")
carpet("Workshop", 11.4, 0, 1.5)
chandelier("Alchemy", 11.4)
for k, da in enumerate((-22, -18, 18, 22)):
    room_place("Alchemy", E(f"Props/SM_MagicalBottle_0{k + 1}"), wall_r("Alchemy", 0.5), da, z_m=0.0, face="in")
room_place("Alchemy", E("Props/SM_WallPlant"), wall_r("Alchemy", 0.2), 8, z_m=2.0, face="in")
for da in (-56, -40, -26, 26, 40, 56):
    room_place("Greenhouse", E("Props/SM_WallPlant"), wall_r("Greenhouse", 0.2), da, z_m=2.4, face="in")
for da in (-8, 8):
    room_place("Greenhouse", E("Props/SM_Houseplant"), 13.8, da * 4, face="in", scale=0.9)
for da in (-14, -6, 6, 14):
    room_place("Greenhouse", E("Props/SM_PottedPlant"), 10.0, da, z_m=0.0, face="in", scale=3.0)
room_place("Greenhouse", E("Props/SM_Pot"), 10.4, 0, face="in")
room_place("Greenhouse", E("Props/SM_Flower_LilyOfTheValley"), 10.2, 3, face="in", scale=1.6)

# 4층 — 내 방마다 카펫 · 벽 촛대
for k in range(8):
    rid = f"Room{k + 1}"
    carpet(rid, 11.4, 2, 0.8)
    wall_candle(rid, -18 if k % 2 else 18, 2.0)

# 5층
chandelier("Archive", 11.0)
for da in (-6, 6):
    on_table("Archive", E("Props/SM_Candlestick_01"), 11.0, da)
on_table("Archive", E("Props/SM_Paper_01"), 11.0, -2, yaw_add=20)
carpet("Archive", 11.0, 0, 1.5)
chandelier("Common", 11.2)
room_place("Common", E("Props/SM_Bouquet"), 12.6, -30, z_m=0.33, face="in")
room_place("Common", E("Props/SM_Houseplant"), wall_r("Common", 0.6), -40, face="in")
room_place("Common", E("Props/SM_Houseplant"), wall_r("Common", 0.6), 40, face="in")
for da in (-50, 50):
    wall_candle("Common", da)
chandelier("Gallery", 11.0)
for da in (-38, 38):
    wall_candle("Gallery", da, 2.4)
carpet("Gallery", 11.0, 0, 1.6)

# 6층
chandelier("MasterStudy", 10.8, -5)
for da in (-8, -2, 4):
    on_table("MasterStudy", E(["Props/SM_Book_01", "Props/SM_MagicalBottle_02", "Props/SM_Candlestick_02"][int((da + 8) / 6)]), 10.8, da, h=1.2)
carpet("MasterStudy", 10.6, -5, 1.6)
for da in (-40, 40, 70):
    wall_candle("MasterStudy", da, 2.2)
carpet("MasterBed", 10.8, 0, 1.2)
wall_candle("MasterBed", 20)
for da in (-12, 12):
    room_place("Relic", E("Props/SM_Candlestick_01"), 11.0, da, face="in")

# ───── 9. 빛 — 무드 조명(3판, docs/art/tower-interior.md 「무드 조명」) ─────
# 낮은 바탕(옛 방 빛은 채움 3 cd) + 샹들리에 · 촛대 · 화로의 따뜻한 빛 웅덩이 + 창 · 천창의 차가운 빛(하늘빛 · 빛줄기 판) + 방 쓰임별 색온도.
# 그림자는 대홀 빛 구 · 대홀 샹들리에만(성능 — 실내 빛 대부분 그림자 없음). 노출은 실내 후처리 볼륨(아래 9b)이 낮게 묶는다.
WARM = {   # 방 쓰임 → 빛 색(선형). 2200 K 화로 · 2700 K 촛불 · 4000 K 수련실 · 푸른 봉인실 · 관측실 달빛
    "Kitchen": (1.0, 0.56, 0.26), "Common": (1.0, 0.52, 0.22), "StartRoom": (1.0, 0.66, 0.36), "Dorm": (1.0, 0.62, 0.34),
    "Library": (1.0, 0.66, 0.38), "LibraryUpper": (1.0, 0.66, 0.38), "Archive": (1.0, 0.68, 0.40), "Gallery": (1.0, 0.70, 0.45),
    "Study": (1.0, 0.72, 0.48), "MasterStudy": (1.0, 0.68, 0.42), "MasterBed": (1.0, 0.60, 0.36),
    "TrialRoom": (0.78, 0.86, 1.0), "Alchemy": (0.62, 1.0, 0.55), "Greenhouse": (0.92, 1.0, 0.82), "Workshop": (1.0, 0.74, 0.46),
    "CreatureRoom": (1.0, 0.76, 0.50), "Storage": (1.0, 0.66, 0.38), "Lounge": (1.0, 0.70, 0.46), "Relic": (0.55, 0.48, 1.0),
    "Hall": (1.0, 0.70, 0.42),
}
light("HallOrb", 0, 0, (21.0 - 0.6) * 100, 30.0, 3400, shadow=True, color=(0.92, 0.90, 1.0), source_radius=130.0)
for i, (x, y, z, rid) in enumerate(CHANDELIERS):
    hall_ = rid == "Hall"
    light(f"Chandelier_{rid}_{i}", x, y, z, 40.0 if hall_ else 16.0, 1800 if hall_ else 1000, shadow=hall_, color=WARM.get(rid, WARM["Hall"]), source_radius=60.0)
for i, (x, y, z, rid) in enumerate(CANDLES):
    light(f"Candle_{rid}_{i}", x, y, z, 4.0, 500, color=WARM.get(rid, (1.0, 0.62, 0.32)), source_radius=5.0)
lit = {c[3] for c in CHANDELIERS} | {c[3] for c in CANDLES}
for r in P.ROOMS:                                 # 샹들리에 · 촛대가 없는 방: 낮은 방 빛 하나(쓰임 색)
    if r["id"] in lit or r.get("hall"):
        continue
    fid = r["floor"]
    x, y, _ = polar((P.GALLERY_R + P.r_in(P.FLOOR_Z[fid] + 1)) / 2, (r["a0"] + r["a1"]) / 2)
    light(f"{fid}_{r['id']}", x, y, (P.FLOOR_Z[fid] + 2.6) * 100, 8.0, 1000, color=WARM.get(r["id"], (1.0, 0.66, 0.38)))
# 온실은 햇빛 방(유리창 여섯) — 밝은 햇빛 채움 둘(첫 그림에서 낮에도 캄캄했다)
_gh = P.room("Greenhouse")
for k, da in enumerate((-30, 30)):
    x, y, _ = polar((P.GALLERY_R + P.r_in(P.FLOOR_Z["F3"] + 1)) / 2, (_gh["a0"] + _gh["a1"]) / 2 + da)
    light(f"Greenhouse_Sun_{k}", x, y, (P.FLOOR_Z["F3"] + 3.6) * 100, 22.0, 1500, color=(1.0, 0.97, 0.86), source_radius=120.0)
# 화로 · 아궁이 · 연금 솥 불 — 낮게 깜빡이지 않는 주황 웅덩이
for label, rid, r_old, da, z in (("Hearth_Kitchen", "Kitchen", 14.0, -5, 0.8), ("Hearth_Common", "Common", P.Abs(P.r_in(25) - 1.6), 0, 0.8), ("Cauldron_Fire", "Alchemy", 11.8, -5, 0.4)):
    room = P.room(rid)
    x, y, _ = polar(P.rr(room["floor"], r_old), (room["a0"] + room["a1"]) / 2 + da)
    light(label, x, y, (P.FLOOR_Z[room["floor"]] + z) * 100 + (RAISE if room["floor"] == "F1" else 0), 10.0 if rid != "Alchemy" else 6.0, 700,
          color=(1.0, 0.45, 0.16) if rid != "Alchemy" else (0.5, 1.0, 0.35), source_radius=30.0)
# 대홀 창가 · 회랑 · 윗탑 · 관측실: 차가운 창빛 채움(낮)과 밤 달빛 색
for k, a in enumerate((166, 180, 194)):
    x, y, _ = polar(P.r_in(3) - 1.5, a)
    light(f"BayWindow_{k}", x, y, 450 + RAISE, 5.0, 900, color=(0.82, 0.88, 1.0), source_radius=80.0)
for fid in ("UP1", "UP2", "UP3", "UP4"):
    light(fid, *polar(P.ATRIUM_R + 1.0, 30)[:2], (P.FLOOR_Z[fid] + 3.4) * 100, 5.0, 900, color=(1.0, 0.68, 0.40))
light("OBS", 0, 0, (P.FLOOR_Z["OBS"] + 3.8) * 100, 6.0, 1500, color=(0.55, 0.65, 1.0))
light("Porch", (P.r_out(0) + 3.0) * 100, 0, 470, 8.0, 1000)

# ───── 9b. 실내 후처리(노출 낮게 · 비네트 · 따뜻한 화이트 밸런스) · 아트리움 옅은 안개 ─────
# 실내에 들어서면 자동 노출이 밝게 끌어올리지 않게 하한 · 상한을 묶고 조금 어둡게(-0.6 EV). 볼륨은 탑 안에 들어가는 정사각 둘(45° 돌림 — 원을 덮음),
# 1층 ~ 6층(아래 몸) + 윗탑. 밤 화면(BUG-008 — 하늘 컨트롤러 무한 볼륨)은 실내를 빼므로 겹치지 않는다.
def interior_ppv(label, half, z0, z1, yaw):
    v = actor_subsystem.spawn_actor_from_class(unreal.PostProcessVolume, W(0, 0, (z0 + z1) / 2 * 100), unreal.Rotator(0, 0, yaw))
    v.set_actor_scale3d(unreal.Vector(half * 2 / 2.0, half * 2 / 2.0, (z1 - z0) / 2.0))    # 기본 브러시 200 cm 상자
    v.set_editor_property("priority", 5.0)
    v.set_editor_property("blend_radius", 150.0)
    v.set_editor_property("unbound", False)
    st = v.get_editor_property("settings")
    for prop, value in (("auto_exposure_bias", -0.2), ("auto_exposure_min_brightness", -1.2), ("auto_exposure_max_brightness", 2.5),
                        ("vignette_intensity", 0.55), ("white_temp", 5600.0), ("bloom_intensity", 0.9), ("color_saturation", unreal.Vector4(1.04, 1.02, 0.98, 1.0))):
        st.set_editor_property("override_" + prop, True)
        st.set_editor_property(prop, value)
    v.set_editor_property("settings", st)
    v.set_actor_label(f"T2_InteriorLook_{label}")
    v.set_folder_path("Tower2/Lights")
    v.set_editor_property("tags", [unreal.Name(TAG)])
    v.set_editor_property("is_spatially_loaded", False)
    count("PostProcess")


for k, yaw in enumerate((0.0, 45.0)):
    interior_ppv(f"Body_{k}", P.r_in(1) * 0.93, -0.5, P.FLOOR_Z["UP1"], yaw)
    interior_ppv(f"Upper_{k}", (P.R_UPPER - P.WALL_UPPER) * 0.93, P.FLOOR_Z["UP1"], P.ROOF_Z, yaw)
try:
    # 로컬 안개 볼륨은 배율 1 = 반지름 5 m 구 — 아트리움(반지름 7.5 m)에 맞춰 1.4, 높이 1 ~ 6층(약 30 m)으로 3.
    # (첫 시도 배율 7.5 · 20 은 반지름 37 m 로 탑과 앞마당을 통째로 하얗게 덮었다)
    fog = actor_subsystem.spawn_actor_from_class(unreal.LocalFogVolume, W(0, 0, 1500), unreal.Rotator(0, 0, 0))
    fog.set_actor_scale3d(unreal.Vector(P.ATRIUM_R / 5.0 * 0.95, P.ATRIUM_R / 5.0 * 0.95, 3.0))
    fc = fog.get_component_by_class(unreal.LocalFogVolumeComponent)
    fc.set_editor_property("radial_fog_extinction", 0.06)
    fc.set_editor_property("height_fog_extinction", 0.03)
    fc.set_editor_property("fog_albedo", unreal.LinearColor(0.85, 0.82, 0.76, 1.0))
    fog.set_actor_label("T2_AtriumHaze")
    fog.set_folder_path("Tower2/Lights")
    fog.set_editor_property("tags", [unreal.Name(TAG)])
    fog.set_editor_property("is_spatially_loaded", False)
    count("Fog")
except Exception as e:  # noqa: BLE001
    log(f"경고: 아트리움 안개 못 놓음 {e}")

# ───── 10. 풀 막기(탑 발자국 + 현관) ─────
cls = unreal.load_class(None, "/Script/Grimoire.GrimGrassExclusionVolume")
for label, c, e in (("Tower", (0, 0, 300), (2000, 2000, 600)), ("Porch", ((P.r_out(0) + 3.0) * 100, 0, 300), (550, 500, 600))):
    a = actor_subsystem.spawn_actor_from_class(cls, W(*c), unreal.Rotator(0, 0, 0))
    a.get_component_by_class(unreal.BoxComponent).set_box_extent(unreal.Vector(*e))
    a.set_actor_label(f"T2_NoGrass_{label}")
    a.set_folder_path("Tower2/Grass")
    a.set_editor_property("tags", [unreal.Name(TAG)])
    a.set_editor_property("is_spatially_loaded", False)

# ───── 11. 저장 ─────
with open(MOVED_JSON, "w", encoding="utf-8") as f:
    json.dump({"_comment": "tower2_apply.py 가 옮긴 게임 액터의 처음 자리(x, y, z, yaw, 볼륨 반크기, 표적 진폭) — 되돌리기 GRIM_TOWER2_REVERT=1", **record}, f, ensure_ascii=False, indent=1)
if not unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True):
    raise RuntimeError("저장 실패")
gone = 0
for path in old_files:
    if os.path.exists(path):
        os.remove(path)
        gone += 1
log(f"지난 외부 액터 파일 {gone} 지움")
log(f"벽 장식 붙임 {embed_log['mounted']} · 벽 속에서 뺌 {embed_log['pushed']}")
with open(os.path.join(ROOT, "Saved", "tower2_embed_apply.json"), "w", encoding="utf-8") as f:
    json.dump(embed_log, f, ensure_ascii=False, indent=1)
log("개수 " + ", ".join(f"{k}={v}" for k, v in sorted(counts.items())))
log("끝")
