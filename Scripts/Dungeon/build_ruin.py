# 옛 마법사 유적 L_Dungeon_OldRuin 을 방 목록(ruin_rooms.json)대로 다시 만든다 — 다시 돌려도 같은 결과(맵의 액터를 모두 지우고 새로 놓는다).
# 설계는 docs/dev/ruin-rooms.md, 계획은 docs/systems/m6-plan 「갈래 R」. D 갈래의 빈 방(Scripts/World/make_dungeon_map.py)을 대신한다.
#
#   powershell -File Scripts\Dungeon\build_ruin.ps1      # 언리얼 문지기를 거쳐 커맨드릿으로
#
# 규칙
#   - 레벨 원점 바닥 = 들어온 사람이 서는 자리(+X 를 본다). 던전은 입구 아래 2 km 에 회전 없이 놓인다(docs/systems/dungeon).
#   - 벽은 선(가로 · 세로)마다 모아 겹치는 곳을 한 번만 짓는다 — 두 방이 함께 쓰는 벽이 겹쳐 깜빡이지 않게. 문 자리는 비우고 위에 상인방.
#   - 바닥은 방 안쪽만, 문 자리에는 문턱 판. 천장은 방 바깥 벽까지.
#   - 수호자의 방 노출은 Bosses.csv RuinGuardian 줄의 ArenaMinExposure · ArenaMaxExposure 를 읽는다(-50 아래 = 덮어쓰지 않음).
#   - 이름이 Dgn 으로 시작한다(세이브 점검이 던전 것을 이름으로 찾는다). GrimCandle_0 만 예외 — check_dungeon_save.ps1 이 일부러 같은 이름을 쓴다.
import csv
import json
import math
import os

import unreal

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
with open(os.path.join(HERE, "ruin_rooms.json"), encoding="utf-8") as f:
    PLAN = json.load(f)

MAP_PATH = PLAN["map"]
T = float(PLAN["wall_thickness"])
ENV = "/Game/Grimoire/Environment/"
LOG = []


def log(text):
    LOG.append(text)
    unreal.log(f"[build_ruin] {text}")


level_subsystem = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
actor_subsystem = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)

if unreal.EditorAssetLibrary.does_asset_exist(MAP_PATH):
    if not level_subsystem.load_level(MAP_PATH):
        raise RuntimeError(f"load_level 실패: {MAP_PATH}")
    for index, old in enumerate(actor_subsystem.get_all_level_actors()):
        if not isinstance(old, unreal.WorldSettings):
            old.rename(f"Old_{index}")  # 없앤 액터도 이름을 쥐고 있어 새 액터가 그 이름을 못 쓴다
            actor_subsystem.destroy_actor(old)
elif not level_subsystem.new_level(MAP_PATH):
    raise RuntimeError(f"new_level 실패: {MAP_PATH}")

CUBE = unreal.load_asset("/Engine/BasicShapes/Cube")
CYLINDER = unreal.load_asset("/Engine/BasicShapes/Cylinder")
PLANE = unreal.load_asset("/Engine/BasicShapes/Plane")
MATS = {key: unreal.load_asset(path) for key, path in PLAN["materials"].items()}
for key, mat in MATS.items():
    if mat is None:
        raise RuntimeError(f"재질 없음: {key} {PLAN['materials'][key]}")


def tag(name):
    result = unreal.GrimSpellDefinition.request_tag_by_name(name)
    if name not in result.export_text():
        raise RuntimeError("GameplayTag 없음: " + name)
    return result


def name_actor(actor, name, folder):
    actor.set_actor_label(name)
    actor.rename(name)
    actor.set_folder_path(f"Ruin/{folder}")
    return actor


def place(actor_class, name, folder, location, yaw=0.0, scale=(1, 1, 1), pitch=0.0, roll=0.0):
    actor = actor_subsystem.spawn_actor_from_class(actor_class, unreal.Vector(*location), unreal.Rotator(roll, pitch, yaw))
    actor.set_actor_scale3d(unreal.Vector(*scale))
    return name_actor(actor, name, folder)


COUNTS = {}


def uniq(base):
    COUNTS[base] = COUNTS.get(base, 0) + 1
    return f"{base}_{COUNTS[base]}"


def no_collision(comp):
    # set_collision_enabled 만 하면 저장 뒤 다시 열 때 기본 프로필(BlockAll)이 다시 입혀져 충돌이 돌아온다(12-09 걷기 점검) — 프로필째 바꾼다
    comp.set_collision_profile_name(unreal.Name("NoCollision"))
    comp.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)


def block(base, folder, center, size, material, rot=(0, 0, 0), mesh=None, collide=True, shadow=True):
    """size = 크기(cm). 엔진 상자 · 원통은 100 cm 짜리"""
    actor = place(unreal.StaticMeshActor, uniq(base), folder, center, yaw=rot[1], pitch=rot[0], roll=rot[2],
                  scale=(size[0] / 100.0, size[1] / 100.0, size[2] / 100.0))
    comp = actor.static_mesh_component
    comp.set_static_mesh(mesh or CUBE)
    comp.set_material(0, material)
    comp.set_editor_property("cast_shadow", shadow)
    if not collide:
        no_collision(comp)
    return actor


def mesh_asset(short):
    folder, name = short.split("/")
    path = f"{ENV}{folder}/{name}/StaticMeshes/{name}"
    mesh = unreal.load_asset(path)
    if mesh is None:
        raise RuntimeError(f"메시 없음: {path}")
    return mesh


def mesh_height(mesh):
    box = mesh.get_bounding_box()
    return box.max.z - box.min.z, box.min.z


def light_off_shadow(actor, keep=False):
    for light in actor.get_components_by_class(unreal.PointLightComponent):
        light.set_editor_property("cast_shadows", keep)


# ── 방: 바닥 · 천장 · 벽(선마다 모아서) ─────────────────────────────────────────
rooms = {room["id"]: room for room in PLAN["rooms"]}
lines = {}  # ("x", 950) → [(lo, hi, height)] — x 선은 동서 벽(세로로 뻗음), y 선은 남북 벽
holes = {}  # 같은 키 → [(lo, hi, height)]
thresholds = []


TILE = float(PLAN.get("tile", 400))


def chunks(lo, hi, size=None):
    size = size or TILE
    n = max(1, math.ceil((hi - lo) / size - 1e-6))
    step = (hi - lo) / n
    return [(lo + i * step, lo + (i + 1) * step) for i in range(n)]


def side_line(room, side):
    x0, x1, y0, y1 = room["box"]
    if side == "W":
        return ("x", x0 - T / 2)
    if side == "E":
        return ("x", x1 + T / 2)
    if side == "S":
        return ("y", y0 - T / 2)
    return ("y", y1 + T / 2)


for room in PLAN["rooms"]:
    x0, x1, y0, y1 = room["box"]
    h = room["height"]
    open_sides = room.get("open_sides", [])
    folder = f"{room['id']}_{room['name']}"
    if not room.get("no_floor"):
        for fa, fb in chunks(x0, x1):
            for ga, gb in chunks(y0, y1):
                block("DgnFloor", folder, ((fa + fb) / 2, (ga + gb) / 2, -T / 2), (fb - fa, gb - ga, T), MATS["floor"])
    ex0 = x0 - (0 if "W" in open_sides else T)
    ex1 = x1 + (0 if "E" in open_sides else T)
    ey0 = y0 - (0 if "S" in open_sides else T)
    ey1 = y1 + (0 if "N" in open_sides else T)
    # 천장은 벽 두께의 반까지만 — 끝까지 내면 천장 판 끝면이 옆 방 벽 안쪽 면과 같은 자리에 와서(낮은 방 천장) 그 방 벽에 띠로 비친다(12-09 들머리 그림)
    cx0 = x0 - (0 if "W" in open_sides else T / 2)
    cx1 = x1 + (0 if "E" in open_sides else T / 2)
    cy0 = y0 - (0 if "S" in open_sides else T / 2)
    cy1 = y1 + (0 if "N" in open_sides else T / 2)
    hole_at = room.get("ceiling_hole")
    if hole_at:
        # 무너진 천장 구멍: 천장을 구멍 둘레 네 판으로, 위에는 짧은 굴뚝 · 뚜껑, 그 안에서 따뜻한 틈빛이 내려온다(12-09 메인 검토 「초록 빛이 덮어 돌판이 안 읽힘」)
        hx, hy, hs = hole_at
        hx0, hx1, hy0, hy1 = hx - hs / 2, hx + hs / 2, hy - hs / 2, hy + hs / 2
        for bx0, bx1, by0, by1 in [(cx0, hx0, cy0, cy1), (hx1, cx1, cy0, cy1), (hx0, hx1, cy0, hy0), (hx0, hx1, hy1, cy1)]:
            block("DgnCeiling", folder, ((bx0 + bx1) / 2, (by0 + by1) / 2, h + T / 2), (bx1 - bx0, by1 - by0, T), MATS["ceiling"])
        shaft = 400
        for sx, sy, sw, sd in [(hx0 - 30, hy, 60, hs + 120), (hx1 + 30, hy, 60, hs + 120), (hx, hy0 - 30, hs, 60), (hx, hy1 + 30, hs, 60)]:
            block("DgnCeilingShaft", folder, (sx, sy, h + T + shaft / 2 - T / 2), (sw, sd, shaft + T), MATS["rubble"], collide=False)
        block("DgnCeilingShaft", folder, (hx, hy, h + T + shaft), (hs + 120, hs + 120, 60), MATS["rubble"], collide=False)
    else:
        block("DgnCeiling", folder, ((cx0 + cx1) / 2, (cy0 + cy1) / 2, h + T / 2), (cx1 - cx0, cy1 - cy0, T), MATS["ceiling"])
    # 천장 들보 — 짧은 쪽으로 걸친 돌 들보(민판 천장이 덜 비게, 12-09 메인 검토). 충돌 없음 · 그림자 없음
    spacing = room.get("beams", PLAN.get("beam_spacing", 450))
    if spacing:
        bw, bh = PLAN.get("beam_size", [45, 60])
        along_x = (x1 - x0) >= (y1 - y0)
        a0, a1 = (x0, x1) if along_x else (y0, y1)
        cuts = [b for _, b in chunks(a0, a1, spacing)][:-1]
        for bi, at in enumerate(cuts):
            if bi in room.get("beams_skip", []):
                continue
            if hole_at and abs(at - (hole_at[0] if along_x else hole_at[1])) < hole_at[2] / 2 + bw:
                continue
            if along_x:
                block("DgnBeam", folder, (at, (y0 + y1) / 2, h - bh / 2), (bw, y1 - y0 + T, bh), MATS["beam"], collide=False, shadow=False)
            else:
                block("DgnBeam", folder, ((x0 + x1) / 2, at, h - bh / 2), (x1 - x0 + T, bw, bh), MATS["beam"], collide=False, shadow=False)
    for side in "WESN":
        if side in open_sides:
            continue
        key = side_line(room, side)
        span = (ex0, ex1) if side in "SN" else (ey0, ey1)
        lines.setdefault(key, []).append((span[0], span[1], h))
    for opening in room.get("openings", []):
        key = side_line(room, opening["side"])
        half = opening["width"] / 2.0
        holes.setdefault(key, []).append((opening["at"] - half, opening["at"] + half, opening["height"]))
        thresholds.append((key, opening["at"], opening["width"]))


def wall_piece(key, lo, hi, z0, z1, folder):
    if hi - lo < 1 or z1 - z0 < 1:
        return
    axis, value = key
    # 큐브 한 면 = 텍스처 한 장이라 긴 벽을 한 덩이로 지으면 돌결이 늘어진다 → TILE cm 아래 조각으로(12-09 그림)
    for a, b in chunks(lo, hi):
        for za, zb in chunks(z0, z1):
            mid = (a + b) / 2.0
            center = (value, mid, (za + zb) / 2.0) if axis == "x" else (mid, value, (za + zb) / 2.0)
            size = (T, b - a, zb - za) if axis == "x" else (b - a, T, zb - za)
            block("DgnWall", folder, center, size, MATS["wall"])


for key, spans in lines.items():
    cuts = sorted({p for lo, hi, _ in spans for p in (lo, hi)} | {p for lo, hi, _ in holes.get(key, []) for p in (lo, hi)})
    segs = []
    for a, b in zip(cuts, cuts[1:]):
        mid = (a + b) / 2.0
        tall = max([h for lo, hi, h in spans if lo <= mid <= hi] or [0])
        if tall <= 0:
            continue
        hole = max([h for lo, hi, h in holes.get(key, []) if lo <= mid <= hi] or [0])
        # 높이 · 문 자리가 같은 이웃 조각은 하나로 — 옆 방 벽 끝마다 끊으면 100 cm 짜리 조각에 돌결 한 장이 눌려 들어가 어긋나 보인다(12-09 서고 문 둘레)
        if segs and segs[-1][1] == a and segs[-1][2:] == (tall, hole):
            segs[-1] = (segs[-1][0], b, tall, hole)
        else:
            segs.append((a, b, tall, hole))
    for i, (a, b, tall, hole) in enumerate(segs):
        # 이어진 벽의 맨 끝은 2 cm 안으로 — 끝면이 맞닿은 다른 벽의 안쪽 면과 같은 자리면 깜빡인다(통로 옆벽 끝 · 서고 문 둘레)
        if i == 0 or segs[i - 1][1] != a:
            a += 2
        if i == len(segs) - 1 or segs[i + 1][0] != b:
            b -= 2
        # 벽은 바닥 판 밑(-T)부터 천장 판 위까지
        wall_piece(key, a, b, hole if hole > 0 else -T, tall + T, "Walls")

for key, at, width in thresholds:
    axis, value = key
    center = (value, at, -T / 2) if axis == "x" else (at, value, -T / 2)
    size = (T, width, T) if axis == "x" else (width, T, T)
    block("DgnThreshold", "Walls", center, size, MATS["floor"])
log(f"벽 선 {len(lines)} · 문 자리 {len(thresholds)}")

# ── 물에 잠긴 방: 웅덩이 · 둑길 · 섬 · 물낯 ───────────────────────────────────
for room in PLAN["rooms"]:
    pool = room.get("pool")
    if not pool:
        continue
    folder = f"{room['id']}_{room['name']}"
    # 방 바닥을 지우고 웅덩이를 뺀 네 판 + 웅덩이 밑판으로 다시
    for actor in actor_subsystem.get_all_level_actors():
        if actor.get_actor_label().startswith("DgnFloor") and str(actor.get_folder_path()) == f"Ruin/{folder}":
            actor_subsystem.destroy_actor(actor)
    x0, x1, y0, y1 = room["box"]
    px0, px1, py0, py1 = pool["box"]
    depth = pool["depth"]
    for rx0, rx1, ry0, ry1 in [(x0, px0, y0, y1), (px1, x1, y0, y1), (px0, px1, y0, py0), (px0, px1, py1, y1)]:
        block("DgnFloor", folder, ((rx0 + rx1) / 2, (ry0 + ry1) / 2, -T / 2), (rx1 - rx0, ry1 - ry0, T), MATS["floor"])
    block("DgnPoolBed", folder, ((px0 + px1) / 2, (py0 + py1) / 2, -depth - T / 2), (px1 - px0, py1 - py0, T), MATS["pool"])
    cy0, cy1 = pool["causeway"]
    block("DgnCauseway", folder, ((px0 + px1) / 2, (cy0 + cy1) / 2, -depth / 2), (px1 - px0, cy1 - cy0, depth), MATS["floor"])
    ix, iy, ihalf = pool["island"]
    block("DgnIsland", folder, (ix, iy, -depth / 2), (ihalf * 2, ihalf * 2, depth), MATS["floor"])
    water_z = -depth + pool["water"]
    block("DgnWater", folder, ((px0 + px1) / 2, (py0 + py1) / 2, water_z), (px1 - px0, py1 - py0, 100), MATS["water"],
          mesh=PLANE, collide=False, shadow=False)
    log(f"웅덩이 {room['id']} 깊이 {depth} cm, 물낯 {water_z} cm")

# ── 수호자의 방(둥근 방) ─────────────────────────────────────────────────────
arena = PLAN["arena"]
acx, acy = arena["center"]
radius = arena["radius"]
aheight = arena["height"]
ALOOK = arena.get("look", {})
afolder = f"{arena['id']}_{arena['name']}"
block("DgnArenaFloor", afolder, (acx, acy, -T / 2), ((radius + T) * 2, (radius + T) * 2, T), MATS["floor"], mesh=CYLINDER)
block("DgnArenaCeiling", afolder, (acx, acy, aheight + T / 2), ((radius + T) * 2, (radius + T) * 2, T), MATS["ceiling"], mesh=CYLINDER)
segments = arena["segments"]
seg_len = 2 * math.pi * (radius + T) / segments * 1.04
for index in range(segments):
    angle = math.pi + index * 2 * math.pi / segments  # 0 번이 서쪽(들어오는 쪽) 가운데
    cx = acx + math.cos(angle) * (radius + T / 2)
    cy = acy + math.sin(angle) * (radius + T / 2)
    yaw = math.degrees(angle) + 90
    if index == 0:  # 어귀 — 위에 상인방만
        z0 = arena["entrance_height"]
        block("DgnArenaWall", afolder, (cx, cy, (z0 + aheight + T) / 2), (seg_len, T, aheight + T - z0), MATS["wall"], rot=(0, yaw, 0))
        continue
    block("DgnArenaWall", afolder, (cx, cy, (aheight + T - T) / 2), (seg_len, T, aheight + T + T), MATS[ALOOK.get("wall", "wall")], rot=(0, yaw, 0))
# 벽 아래 돌 띠 · 위 처마 띠 — 맨 원통이 아니라 쌓은 방으로 읽히게(12-09 메인 검토 「그레이박스로 읽힘」)
for band, z_of in (("plinth", lambda h: h / 2), ("cornice", lambda h: aheight - h / 2 - 40)):
    if band not in ALOOK:
        continue
    bh, depth = ALOOK[band]
    for index in range(segments):
        if index == 0 and band == "plinth":
            continue  # 어귀 바닥에는 띠를 두지 않는다
        angle = math.pi + index * 2 * math.pi / segments
        r = radius - depth / 2
        block(f"DgnArena{band.title()}", afolder, (acx + math.cos(angle) * r, acy + math.sin(angle) * r, z_of(bh)),
              (2 * math.pi * r / segments * 1.04, depth, bh), MATS[ALOOK.get("trim", "wall")], rot=(0, math.degrees(angle) + 90, 0))
pillars = arena["pillars"]
broken = {int(k): v for k, v in ALOOK.get("broken_pillars", {}).items()}
for index in range(pillars["count"]):
    angle = math.radians(30 + index * 360.0 / pillars["count"])
    px = acx + math.cos(angle) * pillars["ring"]
    py = acy + math.sin(angle) * pillars["ring"]
    ph = broken.get(index, aheight)
    pr = pillars["radius"]
    pmat = MATS[ALOOK.get("pillar", "wall")]
    block("DgnArenaPillar", afolder, (px, py, ph / 2), (pr * 2, pr * 2, ph), pmat, mesh=CYLINDER)
    block("DgnArenaPillarBase", afolder, (px, py, 30), (pr * 2.5, pr * 2.5, 60), MATS[ALOOK.get("trim", "wall")], mesh=CYLINDER)
    if index in broken:
        # 부러진 기둥: 기운 윗돌 하나 · 바깥쪽(벽 쪽)에 쓰러진 토막 · 돌 부스러기
        # 깨진 머리: 칼로 자른 평면이 아니게 기운 돌덩이 셋을 윗면에 박아 들쭉날쭉하게(12-09 메인 검토)
        for k, (ox, oy, sx, sy, sz, pitch, roll) in enumerate(((0.3, 0.0, 1.5, 1.2, 90, 24, 14), (-0.4, 0.35, 1.1, 0.9, 80, -28, 20), (0.05, -0.45, 0.6, 0.5, 130, 16, -12))):
            block("DgnArenaPillarBreak", afolder, (px + ox * pr, py + oy * pr, ph - 10 + k * 15), (pr * sx, pr * sy, sz), pmat,
                  rot=(pitch, 30 * index + 55 * k, roll))
        out = (math.cos(angle), math.sin(angle))
        side = (-out[1], out[0])
        # 쓰러진 기둥은 한 통이 아니라 북(드럼) 셋으로 갈라져 흩어진다 — 긴 원통 하나는 통나무로 읽혔다
        for k, (dist, off, yaw_add, upright) in enumerate(((250, 70, 75, False), (390, -40, 20, False), (470, 120, 0, True))):
            fx, fy = px + out[0] * dist + side[0] * off, py + out[1] * dist + side[1] * off
            if upright:
                block("DgnArenaPillarFallen", afolder, (fx, fy, 55), (pr * 2, pr * 2, 120), pmat, rot=(9, 40 * index, 6), mesh=CYLINDER)
            else:
                block("DgnArenaPillarFallen", afolder, (fx, fy, pr * 0.95), (pr * 2, pr * 2, 120), pmat,
                      rot=(90, math.degrees(angle) + yaw_add, 0), mesh=CYLINDER)
        for k, (dx, dy, sz) in enumerate(((150, -110, 70), (210, 90, 55), (90, 150, 45))):
            rx = px + out[0] * dx + side[0] * dy
            ry = py + out[1] * dx + side[1] * dy
            block("DgnArenaRubble", afolder, (rx, ry, sz / 2 - 8), (sz * 1.4, sz, sz), MATS["rubble"], rot=(7 * k, 40 * k + index * 17, -6 * k))
    else:
        block("DgnArenaPillarCap", afolder, (px, py, aheight - 40), (pr * 2.5, pr * 2.5, 80), MATS[ALOOK.get("trim", "wall")], mesh=CYLINDER)
        # 서 있는 기둥 머리에서 가운데로 걸친 들보 · 벽 쪽으로도 하나
        ring = pillars["ring"]
        block("DgnBeam", afolder, (acx + math.cos(angle) * ring / 2, acy + math.sin(angle) * ring / 2, aheight - 40),
              (ring, 70, 80), MATS["beam"], rot=(0, math.degrees(angle), 0), collide=False, shadow=False)
        block("DgnBeam", afolder, (acx + math.cos(angle) * (ring + radius) / 2, acy + math.sin(angle) * (ring + radius) / 2, aheight - 40),
              (radius - ring, 70, 80), MATS["beam"], rot=(0, math.degrees(angle), 0), collide=False, shadow=False)
gx, gy, gyaw = arena["exit_gate"]
place(unreal.GrimDungeonGate, "DgnExitGuardian", afolder, (gx, gy, 0), yaw=gyaw)
log(f"둥근 방 가운데 ({acx}, {acy}) 지름 {radius * 2 / 100:.0f} m · 천장 {aheight / 100:.0f} m · 기둥 {pillars['count']}")

# ── 문 · 등잔 · 불 · 풀 ─────────────────────────────────────────────────────
elementals = {}
PEDESTAL = mesh_asset("Tower/SM_TowerIn_Pedestal")
CRATE = mesh_asset("Tower2/SM_Camp_Crate_0")


def stand_under(name, at, kind, folder):
    """촛불 받침을 놓고 그 윗면 높이를 돌려준다"""
    mesh = CRATE if kind == "crate" else PEDESTAL
    height, bottom = mesh_height(mesh)
    scale = 0.6 if kind == "low" else 1.0
    stand = place(unreal.StaticMeshActor, f"{name}_Stand", folder, (at[0], at[1], -bottom * scale), scale=(scale, scale, scale))
    stand.static_mesh_component.set_static_mesh(mesh)
    return height * scale


def elemental(entry, folder):
    kind = entry["kind"]
    x, y, z = entry["at"]
    stand = entry.get("stand")
    if stand:
        z = stand_under(entry["name"], entry["at"], "pedestal" if stand is True else stand, folder)
    if kind == "stonelamp":
        actor = place(unreal.GrimReactiveProp, entry["name"], folder, (x, y, z))
        actor.set_editor_property("prop_id", unreal.Name("D04_StoneLamp"))
        # 액터마다 처음 상태(dungeon-props 30d5a5796, docs/systems/meadow-dressing#initial-override) — 켜진 채 · 젖은 채 시작
        for key, state in (("lit", "State.Burning"), ("wet", "State.Wet")):
            if entry.get(key):
                actor.set_editor_property("override_initial_state", True)
                actor.set_editor_property("initial_state_override", tag(state))
                actor.set_editor_property("initial_intensity_override", float(entry[key]))
    else:
        cls = unreal.GrimCampfire if kind == "campfire" else unreal.GrimCandle
        scale = (1.6, 1.6, 1.6) if kind == "candle" and stand else (1, 1, 1)
        actor = place(cls, entry["name"], folder, (x, y, z), scale=scale)
        states = {}
        if entry.get("lit"):
            states[tag("State.Burning")] = float(entry["lit"])
        if entry.get("wet"):
            states[tag("State.Wet")] = float(entry["wet"])
        if states:
            actor.get_component_by_class(unreal.GrimElementalStateComponent).set_editor_property("initial_states", states)
    light_off_shadow(actor, keep=bool(entry.get("shadow")))
    elementals[entry["name"]] = actor
    return actor


for entry in PLAN["lamps"]:
    elemental(entry, "Puzzle")
for entry in PLAN["fires"]:
    elemental(entry, "Fires")
for entry in PLAN["grass"]:
    grass = place(unreal.GrimReactiveProp, entry["name"], "Puzzle", tuple(entry["at"]))
    grass.set_editor_property("prop_id", unreal.Name("D02_DryGrass"))
    light_off_shadow(grass)
    elementals[entry["name"]] = grass

for entry in PLAN["doors"]:
    x, y = entry["at"]
    width, height = entry["width"], entry["height"]
    door = place(unreal.GrimDungeonDoor, entry["name"], "Puzzle", (x, y, height / 2), scale=(0.5, width / 100.0, height / 100.0))
    door.set_editor_property("lamps", [elementals[name] for name in entry["lamps"]])
    door.set_editor_property("open_offset", unreal.Vector(0, 0, -(height + 30)))  # 바닥 밑으로 내려간다
    body = door.get_component_by_class(unreal.StaticMeshComponent)
    body.set_material(0, MATS["vine"] if entry["look"] == "vine" else MATS["wall"])
    log(f"문 {entry['name']} — 등잔 {', '.join(entry['lamps'])}")

# ── 나가는 문 · 상자 · 쪽지 ────────────────────────────────────────────────
for entry in PLAN["gates"]:
    place(unreal.GrimDungeonGate, entry["name"], "R1_들머리", tuple(entry["at"]), yaw=entry["yaw"])
for entry in PLAN["chests"]:
    chest = place(unreal.GrimChest, entry["name"], "R5_옛 서고", tuple(entry["at"]), yaw=entry["yaw"])
    chest.set_editor_property("chest_id", unreal.Name(entry["id"]))
# 표에 줄이 있나 — Journal.csv 는 Scripts/Dressing/make_meadow_tables.py --overwrite 로 다시 만들면 손으로 더한 줄이 지워진다(docs/dev/ruin-rooms.md)
DATA = os.path.join(ROOT, "Content", "Grimoire", "Data")
with open(os.path.join(DATA, "Chests.csv"), encoding="utf-8-sig") as f:
    chest_ids = {row["Name"] for row in csv.DictReader(f)}
with open(os.path.join(DATA, "Journal.csv"), encoding="utf-8-sig") as f:
    journal_ids = {row["Name"] for row in csv.DictReader(f)}
for entry in PLAN["chests"]:
    if entry["id"] not in chest_ids:
        raise RuntimeError(f"Chests.csv 에 줄 없음: {entry['id']}")
if PLAN["note_prop"].get("journal") and PLAN["note_prop"]["journal"] not in journal_ids:
    raise RuntimeError(f"Journal.csv 에 줄 없음: {PLAN['note_prop']['journal']} — 문서 「표 두 줄」대로 다시 더한다")
note = PLAN["note_prop"]
note_actor = place(unreal.GrimReactiveProp, f"Dgn{note['name']}", "R5_옛 서고", tuple(note["at"]))
note_actor.set_editor_property("prop_id", unreal.Name("D21_Page"))
if note.get("journal"):
    note_actor.set_editor_property("journal_override", unreal.Name(note["journal"]))

# ── 빛 ─────────────────────────────────────────────────────────────────────
shadow_lights = 0
for entry in PLAN["lights"]:
    if entry.get("kind") == "spot":
        light = place(unreal.SpotLight, f"Dgn{entry['name']}", "Lights", tuple(entry["at"]), pitch=-90.0)
        comp = light.spot_light_component
        comp.set_editor_property("outer_cone_angle", float(entry.get("cone", 35)))
        comp.set_editor_property("inner_cone_angle", float(entry.get("cone", 35)) * 0.5)
    else:
        light = place(unreal.PointLight, f"Dgn{entry['name']}", "Lights", tuple(entry["at"]))
        comp = light.point_light_component
    comp.set_editor_property("intensity_units", unreal.LightUnits.CANDELAS)
    comp.set_editor_property("intensity", float(entry["candela"]))
    comp.set_editor_property("attenuation_radius", float(entry["radius"]))
    comp.set_editor_property("light_color", unreal.Color(*[int(c * 255) for c in entry["color"]], 255))
    comp.set_editor_property("cast_shadows", bool(entry["shadow"]))
    comp.set_editor_property("max_draw_distance", 6000.0)
    comp.set_mobility(unreal.ComponentMobility.MOVABLE)
    shadow_lights += 1 if entry["shadow"] else 0
log(f"고정 빛 {len(PLAN['lights'])}(그림자 {shadow_lights})")

# ── 사냥꾼 자리 표지(스폰은 코드가 — 아직 없음) · 생물 서식 구역 ─────────────────
for entry in PLAN["hunters"]:
    marker = place(unreal.TargetPoint, f"Dgn{entry['name']}", "R1_들머리", tuple(entry["at"]), yaw=entry["yaw"])
    marker.set_editor_property("tags", [unreal.Name("HunterSpawn"), unreal.Name(entry["kind"])])
for entry in PLAN["habitats"]:
    volume = place(unreal.GrimHabitatVolume, f"Dgn{entry['name']}", "R3B_무너진 방 — 뒤", tuple(entry["center"]))
    species = unreal.load_asset(f"/Game/Grimoire/Creatures/Species/{entry['species']}")
    if species is None:
        raise RuntimeError(f"종 없음: {entry['species']}")
    row = unreal.GrimHabitatSpeciesEntry()
    row.set_editor_property("species", species)
    row.set_editor_property("max_count", entry["count"])
    row.set_editor_property("override_activity", True)
    row.set_editor_property("activity", unreal.GrimCreatureActivity.ALWAYS)
    volume.set_editor_property("species", [row])
    volume.set_editor_property("random_seed", entry["seed"])
    volume.get_component_by_class(unreal.BoxComponent).set_box_extent(unreal.Vector(*entry["extent"]))

# ── 방 표지(Grim.Go Ruin_R3 처럼 옮겨 다닌다 · 걷기 점검의 길) ───────────────────
for room in PLAN["rooms"] + [arena]:
    mx, my = room["marker"]
    marker = place(unreal.TargetPoint, f"DgnMark_{room['id']}", "Markers", (mx, my, 0))
    marker.set_editor_property("tags", [unreal.Name(f"Ruin_{room['id']}")])

# ── 꾸밈 ───────────────────────────────────────────────────────────────────
NO_COLLIDE_DRESS = ("MossPatch", "LeafLitter", "Ivy", "Vines", "RuneCircle", "MagicCircle")
for entry in PLAN["dress"]:
    mesh = mesh_asset(entry["mesh"])
    scale = entry.get("scale", 1.0)
    actor = place(unreal.StaticMeshActor, uniq("DgnDress"), "Dress", tuple(entry["at"]), yaw=entry.get("yaw", 0),
                  pitch=entry.get("pitch", 0), roll=entry.get("roll", 0), scale=(scale, scale, scale))
    comp = actor.static_mesh_component
    comp.set_static_mesh(mesh)
    comp.set_editor_property("ld_max_draw_distance", 8000.0)  # 성능 규칙 27 — 실내 소품 80 m
    # 바닥 · 벽에 붙는 얇은 꾸밈(이끼 · 낙엽 · 덩굴 · 바닥 문양)은 발에 걸리지 않게 충돌을 끈다
    if not entry.get("collide", not any(k in entry["mesh"] for k in NO_COLLIDE_DRESS)):
        no_collision(comp)
    # 재질 덮기: {"슬롯 이름 일부" 또는 "*": 재질 키}. 표 dress_materials(메시 이름 일부 → 같은 꼴)가 먼저, 줄의 materials 가 나중
    slot_names = [str(n) for n in comp.get_material_slot_names()]
    overrides = {}
    for part, table in PLAN.get("dress_materials", {}).items():
        if part in entry["mesh"]:
            overrides.update(table)
    overrides.update(entry.get("materials", {}))
    for i, slot in enumerate(slot_names):
        for part, key in overrides.items():
            if part == "*" or part.lower() in slot.lower():
                comp.set_material(i, MATS[key])
    if overrides:
        unreal.log(f"[build_ruin] 재질 덮기 {entry['mesh']} 슬롯 {slot_names} ← {overrides}")
    bb = mesh.get_bounding_box()
    size = [round((hi - lo) * scale) for lo, hi in ((bb.min.x, bb.max.x), (bb.min.y, bb.max.y), (bb.min.z, bb.max.z))]
    unreal.log(f"[build_ruin] 꾸밈 {actor.get_actor_label()} {entry['mesh']} 크기 {size} 피벗→가운데 "
               f"({round((bb.min.x + bb.max.x) / 2 * scale)}, {round((bb.min.y + bb.max.y) / 2 * scale)}) 충돌 {comp.get_collision_enabled() != unreal.CollisionEnabled.NO_COLLISION}")
for entry in PLAN["rubble"]:
    block("DgnRubble", "Dress", tuple(entry["at"]), tuple(entry["size"]), MATS["rubble"], rot=tuple(entry["rot"]))

# ── 기후 · 후처리(노출) ─────────────────────────────────────────────────────
all_x0 = min(room["box"][0] for room in PLAN["rooms"]) - T
all_x1 = acx + radius + T
all_y0 = min(min(room["box"][2] for room in PLAN["rooms"]), acy - radius) - T
all_y1 = max(max(room["box"][3] for room in PLAN["rooms"]), acy + radius) + T
region = place(unreal.GrimClimateRegionVolume, "DgnClimate", "Look", ((all_x0 + all_x1) / 2, (all_y0 + all_y1) / 2, 600))
region.set_editor_property("region_id", "Ruin")
region.set_editor_property("blend_distance", 1.0)
region.get_component_by_class(unreal.BoxComponent).set_box_extent(unreal.Vector((all_x1 - all_x0) / 2, (all_y1 - all_y0) / 2, 900))


def look_volume(name, center, half, min_ev, max_ev, priority):
    """후처리 상자. 상자 메시 크기 200 cm — 배율 = 반폭 / 100"""
    volume = place(unreal.PostProcessVolume, name, "Look", center, scale=(half[0] / 100.0, half[1] / 100.0, half[2] / 100.0))
    settings = volume.get_editor_property("settings")
    if min_ev is not None and min_ev > -50:
        settings.set_editor_property("override_auto_exposure_min_brightness", True)
        settings.set_editor_property("auto_exposure_min_brightness", float(min_ev))
    if max_ev is not None and max_ev > -50:
        settings.set_editor_property("override_auto_exposure_max_brightness", True)
        settings.set_editor_property("auto_exposure_max_brightness", float(max_ev))
    volume.set_editor_property("settings", settings)
    volume.set_editor_property("priority", priority)
    return volume


rooms_x1 = max(room["box"][1] for room in PLAN["rooms"]) + T
look_volume("DgnLook", ((all_x0 + rooms_x1) / 2, (all_y0 + all_y1) / 2, 400), ((rooms_x1 - all_x0) / 2, (all_y1 - all_y0) / 2, 600),
            PLAN["look"]["ruin_min_ev"], None, 10.0)
with open(os.path.join(ROOT, "Content", "Grimoire", "Data", "Bosses.csv"), encoding="utf-8-sig") as f:
    boss = next(row for row in csv.DictReader(f) if row["Name"] == "RuinGuardian")
arena_min, arena_max = float(boss["ArenaMinExposure"]), float(boss["ArenaMaxExposure"])
look_volume("DgnLookGuardian", (acx, acy, aheight / 2), (radius + T, radius + T, aheight / 2 + T), arena_min, arena_max, 20.0)
log(f"수호자의 방 노출 — 표 {arena_min} / {arena_max}(-50 아래 = 엔진 자동)")

if not level_subsystem.save_current_level():
    raise RuntimeError("save_current_level 실패")
actors = actor_subsystem.get_all_level_actors()
log(f"저장 {MAP_PATH} — 액터 {len(actors)}")
