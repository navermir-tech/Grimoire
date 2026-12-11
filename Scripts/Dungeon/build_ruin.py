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
    """벽 선 열쇠 (축, 자리, 바닥 높이) — 높이가 다른 방(섬 위 건물 · 굴)의 벽은 서로 섞지 않는다"""
    x0, x1, y0, y1 = room["box"]
    z = room.get("z", 0)
    if side == "W":
        return ("x", x0 - T / 2, z)
    if side == "E":
        return ("x", x1 + T / 2, z)
    if side == "S":
        return ("y", y0 - T / 2, z)
    return ("y", y1 + T / 2, z)


for room in PLAN["rooms"]:
    x0, x1, y0, y1 = room["box"]
    h = room["height"]
    rz = room.get("z", 0)
    open_sides = room.get("open_sides", [])
    folder = f"{room['id']}_{room['name']}"
    if not room.get("no_floor"):
        for fa, fb in chunks(x0, x1):
            for ga, gb in chunks(y0, y1):
                block("DgnFloor", folder, ((fa + fb) / 2, (ga + gb) / 2, rz - T / 2), (fb - fa, gb - ga, T), MATS[room.get("floor_mat", "floor")])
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
            block("DgnCeiling", folder, ((bx0 + bx1) / 2, (by0 + by1) / 2, rz + h + T / 2), (bx1 - bx0, by1 - by0, T), MATS["ceiling"])
        shaft = 400
        for sx, sy, sw, sd in [(hx0 - 30, hy, 60, hs + 120), (hx1 + 30, hy, 60, hs + 120), (hx, hy0 - 30, hs, 60), (hx, hy1 + 30, hs, 60)]:
            block("DgnCeilingShaft", folder, (sx, sy, rz + h + T + shaft / 2 - T / 2), (sw, sd, shaft + T), MATS["rubble"], collide=False)
        block("DgnCeilingShaft", folder, (hx, hy, rz + h + T + shaft), (hs + 120, hs + 120, 60), MATS["rubble"], collide=False)
    elif not room.get("no_ceiling"):
        block("DgnCeiling", folder, ((cx0 + cx1) / 2, (cy0 + cy1) / 2, rz + h + T / 2), (cx1 - cx0, cy1 - cy0, T), MATS["ceiling"])
    # 천장 들보 — 짧은 쪽으로 걸친 돌 들보(민판 천장이 덜 비게, 12-09 메인 검토). 충돌 없음 · 그림자 없음
    spacing = room.get("beams", PLAN.get("beam_spacing", 450))
    if spacing and not room.get("no_ceiling"):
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
                block("DgnBeam", folder, (at, (y0 + y1) / 2, rz + h - bh / 2), (bw, y1 - y0 + T, bh), MATS["beam"], collide=False, shadow=False)
            else:
                block("DgnBeam", folder, ((x0 + x1) / 2, at, rz + h - bh / 2), (x1 - x0 + T, bw, bh), MATS["beam"], collide=False, shadow=False)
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
        if not room.get("no_floor"):  # 섬 위 방은 섬 판이 문턱까지 덮는다(겹친 면 깜빡임)
            thresholds.append((key, opening["at"], opening["width"]))


def wall_piece(key, lo, hi, z0, z1, folder):
    if hi - lo < 1 or z1 - z0 < 1:
        return
    axis, value, base = key
    z0, z1 = z0 + base, z1 + base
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
    axis, value, base = key
    center = (value, at, base - T / 2) if axis == "x" else (at, value, base - T / 2)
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
OPEN_SKY = arena.get("open_sky", False)
wall_h = arena.get("wall_height", aheight) if OPEN_SKY else aheight  # 지붕 없는 둥근 열주: 낮은 담만(떨어지지 않게)
if not OPEN_SKY:
    block("DgnArenaCeiling", afolder, (acx, acy, aheight + T / 2), ((radius + T) * 2, (radius + T) * 2, T), MATS["ceiling"], mesh=CYLINDER)
segments = arena["segments"]
seg_len = 2 * math.pi * (radius + T) / segments * 1.04
for index in range(segments):
    angle = math.pi + index * 2 * math.pi / segments  # 0 번이 서쪽(들어오는 쪽) 가운데
    cx = acx + math.cos(angle) * (radius + T / 2)
    cy = acy + math.sin(angle) * (radius + T / 2)
    yaw = math.degrees(angle) + 90
    if index == 0:  # 어귀 — 위에 상인방만(지붕 없으면 비운다)
        if not OPEN_SKY:
            z0 = arena["entrance_height"]
            block("DgnArenaWall", afolder, (cx, cy, (z0 + aheight + T) / 2), (seg_len, T, aheight + T - z0), MATS["wall"], rot=(0, yaw, 0))
        continue
    # 지붕 없으면 담 높이를 조각마다 조금씩 달리해 무너진 담으로
    seg_h = wall_h * (1.0 - 0.35 * ((index * 7) % 5) / 4.0) if OPEN_SKY else aheight + T
    block("DgnArenaWall", afolder, (cx, cy, (seg_h - T) / 2), (seg_len, T, seg_h + T), MATS[ALOOK.get("wall", "wall")], rot=(0, yaw, 0))
# 벽 아래 돌 띠 · 위 처마 띠 — 맨 원통이 아니라 쌓은 방으로 읽히게(12-09 메인 검토 「그레이박스로 읽힘」)
for band, z_of in (("plinth", lambda h: h / 2), ("cornice", lambda h: aheight - h / 2 - 40)):
    if band not in ALOOK or (OPEN_SKY and band == "cornice"):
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
        # 서 있는 기둥 머리에서 가운데로 걸친 들보 · 벽 쪽으로도 하나(지붕 없으면 없음)
        ring = pillars["ring"]
        if OPEN_SKY:
            continue
        block("DgnBeam", afolder, (acx + math.cos(angle) * ring / 2, acy + math.sin(angle) * ring / 2, aheight - 40),
              (ring, 70, 80), MATS["beam"], rot=(0, math.degrees(angle), 0), collide=False, shadow=False)
        block("DgnBeam", afolder, (acx + math.cos(angle) * (ring + radius) / 2, acy + math.sin(angle) * (ring + radius) / 2, aheight - 40),
              (radius - ring, 70, 80), MATS["beam"], rot=(0, math.degrees(angle), 0), collide=False, shadow=False)
gx, gy, gyaw = arena["exit_gate"]
place(unreal.GrimDungeonGate, "DgnExitGuardian", afolder, (gx, gy, 0), yaw=gyaw)
log(f"둥근 방 가운데 ({acx}, {acy}) 지름 {radius * 2 / 100:.0f} m · 천장 {aheight / 100:.0f} m · 기둥 {pillars['count']}")


# ── 별빛 신전: 섬 · 비탈 · 다리 · 절벽 · 하늘(docs/dev/ruin-temple) ─────────────────


def tilt(p0, p1):
    """p0 → p1 으로 기운 판의 (가운데, 길이, yaw, pitch, 윗면 방향)"""
    dx, dy, dz = p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2]
    flat = math.hypot(dx, dy)
    yaw = math.atan2(dy, dx)
    pitch = math.atan2(dz, flat)
    up = (-math.sin(pitch) * math.cos(yaw), -math.sin(pitch) * math.sin(yaw), math.cos(pitch))
    mid = ((p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2, (p0[2] + p1[2]) / 2)
    return mid, math.hypot(flat, dz), math.degrees(yaw), math.degrees(pitch), up


def ramp(name, folder, p0, p1, width, material, thick=T, extend=60, curb=0):
    """윗면이 p0 → p1 을 지나는 비탈(평평하면 다리). curb > 0 이면 양옆에 낮은 턱"""
    mid, length, yaw, pitch, up = tilt(p0, p1)
    center = tuple(m - u * thick / 2 for m, u in zip(mid, up))
    block(name, folder, center, (length + extend, width, thick), material, rot=(pitch, yaw, 0))
    if curb:
        side = (-math.sin(math.radians(yaw)), math.cos(math.radians(yaw)), 0)
        for sgn in (-1, 1):
            c = tuple(m + u * curb / 2 + sd * sgn * (width / 2 - 15) for m, u, sd in zip(mid, up, side))
            block(name + "Curb", folder, c, (length, 30, curb), MATS["trim"], rot=(pitch, yaw, 0))


def under_body(folder, box, top, layers, circle=None, start=None):
    """떠 있는 섬의 밑덩이 — 아래로 갈수록 좁아지는 돌덩이 층(충돌 · 그림자 없음). start = 첫 층 윗면(웅덩이가 있으면 그 밑)"""
    z = top - T if start is None else start
    for inset, depth in layers:
        if circle:
            cx, cy, r = circle
            rr = r * (1 - inset)
            block("DgnIslandUnder", folder, (cx, cy, z - depth / 2), (rr * 2, rr * 2, depth), MATS["rock_under"], mesh=CYLINDER, collide=False, shadow=False)
        else:
            x0, x1, y0, y1 = box
            ix, iy = (x1 - x0) * inset / 2, (y1 - y0) * inset / 2
            block("DgnIslandUnder", folder, ((x0 + x1) / 2, (y0 + y1) / 2, z - depth / 2), (x1 - x0 - 2 * ix, y1 - y0 - 2 * iy, depth),
                  MATS["rock_under"], collide=False, shadow=False)
        z -= depth


def pool_walls(folder, pool, top):
    """섬 바닥에 판 웅덩이의 네 벽 · 밑판 · 둘레 난간.
    gaps = [[변, 자리, 폭, 아래, 위]] — 바닥에서 아래~위(cm)를 비운다(굴 입구 · 계단 자리). 위가 깊이 이상이면 난간도 비운다"""
    px0, px1, py0, py1 = pool["box"]
    depth = pool["depth"]
    bed = top - depth
    rail = pool.get("rail", 0)
    jitter = pool.get("rail_jitter", False)
    block("DgnPoolBed", folder, ((px0 + px1) / 2, (py0 + py1) / 2, bed - T / 2), (px1 - px0, py1 - py0, T), MATS["pool"])
    sides = {"W": ("x", px0 - T / 2, py0 - T, py1 + T), "E": ("x", px1 + T / 2, py0 - T, py1 + T),
             "S": ("y", py0 - T / 2, px0, px1), "N": ("y", py1 + T / 2, px0, px1)}

    def piece(axis, value, a, b, z0, z1, base="DgnPoolWall", mat="wall"):
        if b - a < 1 or z1 - z0 < 1:
            return
        if jitter and base == "DgnPoolRail" and b - a > 260:
            # 무너진 난간: 2.5 m 조각 · 높이 115 ~ 160(뛰어넘지 못하게 115 아래로는 안 낮춘다) · 재질 번갈아
            n = round((b - a) / 250)
            for i in range(n):
                ca, cb = a + (b - a) * i / n, a + (b - a) * (i + 1) / n
                hh = (z1 - z0) - 5 + (int(ca) // 250 * 37 % 4) * 15
                piece(axis, value, ca, cb - 4, z0, z0 + hh - 16, "DgnPoolRailPart", "trim" if i % 3 else "stone_in")
                # 갓돌 — 담보다 조금 넓고 얇게(민 큐브 반복으로 읽혔다 12-10). 넷에 하나는 미끄러져 비스듬히
                mid = (ca + cb - 4) / 2
                slip = (i * 7) % 4 == 1
                shift = 25 if slip else 0
                at = (value + shift, mid, z0 + hh - 8 + (6 if slip else 0)) if axis == "x" else (mid, value + shift, z0 + hh - 8 + (6 if slip else 0))
                size = (T + 16, cb - ca - 4 + 8, 16) if axis == "x" else (cb - ca - 4 + 8, T + 16, 16)
                block("DgnPoolRailCap", folder, at, size, MATS["arena_pillar"], rot=(0, 7 if slip else 0, 4 if slip else 0))
            return
        mid = (a + b) / 2
        center = (value, mid, (z0 + z1) / 2) if axis == "x" else (mid, value, (z0 + z1) / 2)
        size = (T, b - a, z1 - z0) if axis == "x" else (b - a, T, z1 - z0)
        block(base, folder, center, size, MATS[mat])

    def rail_run(side, axis, value, a, b):
        """난간 한 줄 — low_rail = [[변, 자리, 폭, 높이]] 구간은 낮은 난간(내려다보는 자리, 들쭉날쭉 없음)"""
        lows = sorted((l[1] - l[2] / 2, l[1] + l[2] / 2, l[3]) for l in pool.get("low_rail", []) if l[0] == side)
        at = a
        for la, lb, h in lows:
            la, lb = max(la, a), min(lb, b)
            if lb <= la:
                continue
            piece(axis, value, at, la, top, top + rail, "DgnPoolRail", "trim")
            piece(axis, value, la, lb, top, top + h, "DgnPoolRailLow", "trim")
            at = lb
        piece(axis, value, at, b, top, top + rail, "DgnPoolRail", "trim")

    for side, (axis, value, lo, hi) in sides.items():
        gaps = sorted((g[1] - g[2] / 2, g[1] + g[2] / 2, g[3], g[4]) for g in pool.get("gaps", []) if g[0] == side)
        at = lo
        for a, b, g0, g1 in gaps:
            piece(axis, value, at, a, bed - T, top)
            if rail:
                rail_run(side, axis, value, at, a)
            piece(axis, value, a, b, bed - T, bed + g0)          # 구멍 밑(굴 바닥)
            piece(axis, value, a, b, bed + g1, top)             # 구멍 위
            if rail and g1 < depth:
                # 바닥까지 안 트인 구멍(굴 어귀) 위는 난간을 잇는다 — 12-11 영상 판 2: 물 섬 서쪽 굴 어귀(260 cm) 위에 난간이 없어
                # 첫 촛불 자리에서 동쪽으로 가다 5 m 아래 웅덩이로 떨어져 갇혔다(수문이 닫혀 못 나옴)
                rail_run(side, axis, value, a, b)
            at = b
        piece(axis, value, at, hi, bed - T, top)
        if rail:
            rail_run(side, axis, value, at, hi)


for isl in PLAN.get("islands", []):
    folder = f"{isl['id']}_{isl['name']}"
    top = isl["z"]
    fmat = MATS[isl.get("floor_mat", "floor")]
    # 섞어 까는 바닥: floor_mats = [재질 키 …] — 조각마다 자리로 골라 넓은 민타일을 깬다
    mixes = [MATS[k] for k in isl.get("floor_mats", [])]

    def pave(cx, cy):
        if not mixes:
            return fmat
        return mixes[int(abs(cx * 7.13 + cy * 3.71)) // 97 % len(mixes)]
    if "circle" in isl:
        cx, cy, r = isl["circle"]
        block("DgnIsland", folder, (cx, cy, top - T / 2), (r * 2, r * 2, T), fmat, mesh=CYLINDER)
        under_body(folder, None, top, isl.get("under", []), circle=isl["circle"])
    else:
        x0, x1, y0, y1 = isl["box"]
        pool = isl.get("pool")
        parts = [(x0, x1, y0, y1)]
        if pool:
            px0, px1, py0, py1 = pool["box"]
            parts = [(x0, px0 - T, y0, y1), (px1 + T, x1, y0, y1), (px0 - T, px1 + T, y0, py0 - T), (px0 - T, px1 + T, py1 + T, y1)]
            pool_walls(folder, pool, top)
        for bx0, bx1, by0, by1 in parts:
            if bx1 - bx0 < 1 or by1 - by0 < 1:
                continue
            for fa, fb in chunks(bx0, bx1):
                for ga, gb in chunks(by0, by1):
                    block("DgnIsland", folder, ((fa + fb) / 2, (ga + gb) / 2, top - T / 2), (fb - fa, gb - ga, T), pave((fa + fb) / 2, (ga + gb) / 2))
        under_body(folder, isl["box"], top, isl.get("under", []), start=(top - pool["depth"] - T) if pool else None)
        # 섬 가장자리 낮은 난간: edge_rail = [[변 N|S|E|W, 시작, 끝, 높이]] — 싸움이 붙는 자리에서 물러서다 구름 바다로 떨어지지 않게(전망은 남김).
        # 변 안쪽 테에 얹는다(바닥 밖으로 나가지 않게). 다리 어귀는 시작 · 끝으로 비운다
        for side, a, b, h in isl.get("edge_rail", []):
            lo, hi = min(a, b), max(a, b)
            if side in ("N", "S"):
                y = y1 - T / 2 if side == "N" else y0 + T / 2
                block("DgnEdgeRail", folder, ((lo + hi) / 2, y, top + h / 2), (hi - lo, T, h), MATS["trim"])
            else:
                x = x0 + T / 2 if side == "W" else x1 - T / 2
                block("DgnEdgeRail", folder, (x, (lo + hi) / 2, top + h / 2), (T, hi - lo, h), MATS["trim"])
    log(f"섬 {isl['id']} 높이 {top / 100:+.0f} m")

if arena.get("under"):
    under_body(afolder, None, 0, arena["under"], circle=(acx, acy, radius + T))

for entry in PLAN.get("ramps", []):
    ramp("DgnRamp", "Ramps", entry["from"], entry["to"], entry["width"], MATS[entry.get("mat", "floor")],
         thick=entry.get("thick", T), curb=entry.get("curb", 0))
SPHERE = unreal.load_asset("/Engine/BasicShapes/Sphere")
SHAPES = {"cylinder": CYLINDER, "sphere": SPHERE, "plane": PLANE, "cone": unreal.load_asset("/Engine/BasicShapes/Cone")}
for entry in PLAN.get("blocks", []):
    shape = SHAPES.get(entry.get("shape")) or (CYLINDER if entry.get("cylinder") else None)
    actor = block(entry.get("base", "DgnBlock"), entry.get("folder", "Dress"), tuple(entry["at"]), tuple(entry["size"]), MATS[entry.get("mat", "rubble")],
                  rot=tuple(entry.get("rot", (0, 0, 0))), mesh=shape, collide=entry.get("collide", True), shadow=entry.get("shadow", True))
    if entry.get("far"):  # 먼 실루엣 — 그리는 거리 제한 없이(꾸밈 80 m 컬을 받지 않는다)
        actor.static_mesh_component.set_editor_property("ld_max_draw_distance", 0.0)

DEV = PLAN.get("devices", {})
HAS_DUNGEON_SKY = hasattr(unreal, "GrimDungeonSky")
SKY = PLAN.get("sky")
if SKY and HAS_DUNGEON_SKY:
    # 던전 하늘 액터(dungeon-props)가 돔 · 해 · 스카이라이트 · 안개를 갖는다 — 들어간 사람 화면에서만 켜짐. 바다 판만 맵에
    entry = DEV["sky"]
    dsky = place(unreal.GrimDungeonSky, "DgnDungeonSky", "Sky", tuple(entry["at"]))
    for key, value in entry.get("props", {}).items():
        if isinstance(value, list):  # 색 [r, g, b]
            value = unreal.LinearColor(value[0], value[1], value[2], 1.0)
        dsky.set_editor_property(key, value)
    sea = SKY.get("sea")
    if sea:
        block("DgnSkySea", "Sky", tuple(sea["center"]), (sea["size"], sea["size"], 100), unreal.load_asset(sea["material"]),
              mesh=PLANE, collide=False, shadow=False)
    log("던전 하늘 액터 GrimDungeonSky — 맵 돔 · 해 대신 빛은 뺀다")
elif SKY:
    # 하늘은 따로 떼어 둔다 — 던전 하늘 따로 쓰기(C++)가 막히면 이 덩이만 바꾼다(거대 지하 동굴 안 Q-T3 ②)
    dome = SKY["dome"]
    r = dome["radius"]
    sky_mat = unreal.load_asset(dome["material"])
    if sky_mat is None:
        raise RuntimeError("하늘 재질 없음: " + dome["material"])
    # 바깥 밤하늘과 같은 안쪽 면 구(SM_SkySphere — Config NightSkyMesh)
    sphere = unreal.load_asset("/Engine/EngineSky/SM_SkySphere")
    ext = sphere.get_bounds().box_extent
    k = r / max(ext.x, ext.y, ext.z)
    sky = place(unreal.StaticMeshActor, "DgnSkyDome", "Sky", tuple(dome["center"]), scale=(k, k, k))
    comp = sky.static_mesh_component
    comp.set_static_mesh(sphere)
    comp.set_material(0, sky_mat)
    comp.set_editor_property("cast_shadow", False)
    no_collision(comp)
    sea = SKY.get("sea")
    if sea:
        sea_mat = unreal.load_asset(sea["material"])
        block("DgnSkySea", "Sky", tuple(sea["center"]), (sea["size"], sea["size"], 100), sea_mat, mesh=PLANE, collide=False, shadow=False)
    log(f"하늘 돔 반지름 {r / 100:.0f} m · 바다 {sea['center'][2] / 100 if sea else '-'} m")
SKY_LAYERS = (SKY or {}).get("layers", [])
for layer in SKY_LAYERS:
    # 구름 바다 판 · 지평선 띠(하늘 구 안쪽) · 밑바닥 안개 — 언릿 반투명(make_temple_materials.py)
    mat = unreal.load_asset(layer["material"])
    if mat is None:
        raise RuntimeError("하늘 층 재질 없음 — make_temple_materials.ps1 먼저: " + layer["material"])
    if layer["kind"] == "sphere":
        sphere = unreal.load_asset("/Engine/EngineSky/SM_SkySphere")
        ext = sphere.get_bounds().box_extent
        k = layer["radius"] / max(ext.x, ext.y, ext.z)
        actor = place(unreal.StaticMeshActor, uniq("DgnSkyHorizon"), "Sky", tuple(layer["center"]), scale=(k, k, k))
        actor.static_mesh_component.set_static_mesh(sphere)
    else:
        actor = place(unreal.StaticMeshActor, uniq("DgnSkyCloud"), "Sky", tuple(layer["center"]), yaw=layer.get("yaw", 0),
                      scale=(layer["size"] / 100.0, layer["size"] / 100.0, 1.0))
        actor.static_mesh_component.set_static_mesh(PLANE)
    comp = actor.static_mesh_component
    comp.set_material(0, mat)
    comp.set_editor_property("cast_shadow", False)
    comp.set_editor_property("translucency_sort_priority", int(layer.get("sort", 0)))
    no_collision(comp)
log(f"하늘 층 {len(SKY_LAYERS)}")

# ── 문 · 등잔 · 불 · 풀 ─────────────────────────────────────────────────────
elementals = {}
PEDESTAL = mesh_asset("Tower/SM_TowerIn_Pedestal")
CRATE = mesh_asset("Tower2/SM_Camp_Crate_0")


def stand_under(name, at, kind, folder, floor=0.0):
    """촛불 받침을 놓고 그 윗면 높이를 돌려준다(floor = 받침이 서는 바닥 높이)"""
    mesh = CRATE if kind == "crate" else PEDESTAL
    height, bottom = mesh_height(mesh)
    scale = 0.6 if kind == "low" else 1.0
    stand = place(unreal.StaticMeshActor, f"{name}_Stand", folder, (at[0], at[1], floor - bottom * scale), scale=(scale, scale, scale))
    stand.static_mesh_component.set_static_mesh(mesh)
    return floor + height * scale


def elemental(entry, folder):
    kind = entry["kind"]
    x, y, z = entry["at"]
    stand = entry.get("stand")
    if stand:
        z = stand_under(entry["name"], entry["at"], "pedestal" if stand is True else stand, folder, entry.get("floor", 0))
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

# 퍼즐 표적 — 마법을 쏴서 푸는 것(등잔 · 젖은 양초 · 인장 화로 · 마른 풀 · 덩굴)에 액터 태그를 단다.
# 락온이 조준점 가까이(9°)의 이 태그 표적을 적보다 먼저 잡는다(흥미지점 갈래, ini GrimTargetingSettings.AimPriorityActorTag).
# 그 C++ 가 없는 빌드는 태그를 무시하므로 지금 달아도 해가 없다. 꾸밈 불(fires) · 반응 소품(props)은 퍼즐이 아니라 안 단다
PUZZLE_TAG = PLAN.get("puzzle_target_tag", "Grim.Target.Puzzle")
puzzle_targets = [e["name"] for e in PLAN["lamps"] + PLAN["grass"]]
for name in puzzle_targets:
    target = elementals[name]
    target.set_editor_property("tags", list(target.tags) + [unreal.Name(PUZZLE_TAG)])
log(f"퍼즐 표적 태그 {PUZZLE_TAG} — {len(puzzle_targets)} 개: {' · '.join(puzzle_targets)}")

# 반응 소품(떠 있는 돌멩이 D29 등) — 표 ReactiveProps.csv 의 PropId
for entry in PLAN.get("props", []):
    prop = place(unreal.GrimReactiveProp, uniq(f"Dgn{entry['prop']}"), "Dress", tuple(entry["at"]), yaw=entry.get("yaw", 0),
                 scale=(entry.get("scale", 1.0),) * 3)
    prop.set_editor_property("prop_id", unreal.Name(entry["prop"]))
    light_off_shadow(prop)

# 문 열림 알림(docs/systems/dungeon.md#door-cue) — 종류별 기본은 PLAN["door_cues"], 문마다 entry["cue"] 로 덮는다.
# 칸이 없는 옛 바이너리면 조용히 건너뛴다(맵은 알림 없이 그대로)
CUES = PLAN.get("door_cues", {})
HAS_CUE = True


def door_cue(door, kind, entry, offset=(0, 0, 0)):
    """offset: 효과 자리(액터 자리 = 닫힌 자리 기준, 문 방향 cm — 회전은 코드가 한다). 솟는 다리는 open_offset 그대로를 넘겨 다 솟은 몸에서 낸다"""
    global HAS_CUE
    cue = {"offset": offset}
    cue.update(CUES.get(kind, {}))
    cue.update(entry.get("cue", {}))
    if not cue or not HAS_CUE:
        return
    try:
        if cue.get("fx"):
            door.set_editor_property("open_fx", unreal.load_asset(cue["fx"]))
        scale = cue.get("scale", 1.0)
        door.set_editor_property("open_fx_scale", unreal.Vector(scale, scale, scale))
        door.set_editor_property("open_cue_offset", unreal.Vector(*cue.get("offset", (0, 0, 0))))
        door.set_editor_property("open_light_intensity", float(cue.get("light", 0.0)))
        if cue.get("light_color"):
            c = cue["light_color"]
            door.set_editor_property("open_light_color", unreal.LinearColor(c[0], c[1], c[2], 1.0))
        door.set_editor_property("open_light_radius", float(cue.get("radius", 800.0)))
        door.set_editor_property("open_cue_when", unreal.GrimDoorCueMoment.ON_FULLY_OPEN if cue.get("when") == "full" else unreal.GrimDoorCueMoment.ON_START)
    except Exception as error:  # noqa: BLE001 — 칸이 아직 없는 바이너리
        HAS_CUE = False
        log(f"문 열림 알림 칸 없음 — 건너뜀({error})")


door_actors = {}  # 이름 → 문(웅덩이 떨어짐 상자가 수문을 잇는다)
for entry in PLAN["doors"]:
    x, y = entry["at"][:2]
    dz = entry["at"][2] if len(entry["at"]) > 2 else 0
    width, height = entry["width"], entry["height"]
    door = place(unreal.GrimDungeonDoor, entry["name"], "Puzzle", (x, y, dz + height / 2), yaw=entry.get("yaw", 0),
                 scale=(0.5, width / 100.0, height / 100.0))
    door.set_editor_property("lamps", [elementals[name] for name in entry["lamps"]])
    door.set_editor_property("open_offset", unreal.Vector(0, 0, -(height + 30)))  # 바닥 밑으로 내려간다
    body = door.get_component_by_class(unreal.StaticMeshComponent)
    body.set_material(0, MATS["vine"] if entry["look"] == "vine" else MATS["wall"])
    door_cue(door, "vine" if entry["look"] == "vine" else "door", entry)
    door_actors[entry["name"]] = door
    log(f"문 {entry['name']} — 등잔 {', '.join(entry['lamps'])}")


# ── 솟는 다리 · 물 빠짐(조건 문을 다리 · 물낯으로) ─────────────────────────────
for entry in PLAN.get("rising", []):
    lamps = [elementals[name] for name in entry["lamps"]]
    if entry["kind"] == "water":
        x0, x1, y0, y1 = entry["box"]
        door = place(unreal.GrimDungeonDoor, entry["name"], "Puzzle", ((x0 + x1) / 2, (y0 + y1) / 2, entry["z"]),
                     scale=((x1 - x0) / 100.0, (y1 - y0) / 100.0, 1.0))
        body = door.get_component_by_class(unreal.StaticMeshComponent)
        body.set_static_mesh(PLANE)
        body.set_material(0, MATS["water"])
        body.set_editor_property("cast_shadow", False)
        no_collision(body)
        door.set_editor_property("open_offset", unreal.Vector(0, 0, -entry["drop"]))
    else:
        # 다리: 열리면(등잔이 모두 켜지면) 아래에서 drop 만큼 솟아 from → to 를 잇는다. OpenOffset 은 액터 축 기준이라 기운 다리는 (sin, 0, cos)
        thick = entry.get("thick", 80)
        mid, length, yaw, pitch, up = tilt(entry["from"], entry["to"])
        center = (mid[0] - up[0] * thick / 2, mid[1] - up[1] * thick / 2, mid[2] - up[2] * thick / 2 - entry["drop"])
        door = place(unreal.GrimDungeonDoor, entry["name"], "Puzzle", center, yaw=yaw, pitch=pitch,
                     scale=((length + 60) / 100.0, entry["width"] / 100.0, thick / 100.0))
        body = door.get_component_by_class(unreal.StaticMeshComponent)
        body.set_material(0, MATS[entry.get("mat", "bridge")])
        p = math.radians(pitch)
        door.set_editor_property("open_offset", unreal.Vector(entry["drop"] * math.sin(p), 0, entry["drop"] * math.cos(p)))
        door.set_editor_property("tags", [unreal.Name("DgnBridge")])
        cue_offset = (entry["drop"] * math.sin(p), 0, entry["drop"] * math.cos(p))
    door.set_editor_property("open_seconds", float(entry.get("seconds", 4.0)))
    door.set_editor_property("lamps", lamps)
    door_cue(door, entry["kind"], entry, cue_offset if entry["kind"] != "water" else (0, 0, 0))
    log(f"솟는 것 {entry['name']}({entry['kind']}) — 등잔 {', '.join(entry['lamps'])}")

# ── 나가는 문 · 상자 · 쪽지 ────────────────────────────────────────────────
for entry in PLAN["gates"]:
    place(unreal.GrimDungeonGate, entry["name"], "R1_들머리", tuple(entry["at"]), yaw=entry["yaw"])
for entry in PLAN["chests"]:
    chest = place(unreal.GrimChest, entry["name"], entry.get("folder", "Chests"), tuple(entry["at"]), yaw=entry["yaw"])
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
note_actor = place(unreal.GrimReactiveProp, f"Dgn{note['name']}", "Chests", tuple(note["at"]))
note_actor.set_editor_property("prop_id", unreal.Name("D21_Page"))
if note.get("journal"):
    note_actor.set_editor_property("journal_override", unreal.Name(note["journal"]))

# ── 빛 ─────────────────────────────────────────────────────────────────────
shadow_lights = 0
for entry in PLAN["lights"]:
    if HAS_DUNGEON_SKY and entry.get("sun_standin"):
        continue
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
    # unreal.Color 는 자리 인자를 (b, g, r, a) 로 받는다(FColor 메모리 순서) — 이름으로 준다. 12-10 audit_e1: 자리 인자로 줘 빨강 · 파랑이 바뀌어
    # 따뜻한 E1 빛(1.0, 0.75, 0.5)이 파랗게, 푸른 하늘 채움 빛이 붉게 지어졌다
    r, g, b = [int(round(c * 255)) for c in entry["color"]]
    comp.set_editor_property("light_color", unreal.Color(r=r, g=g, b=b, a=255))
    comp.set_editor_property("cast_shadows", bool(entry["shadow"]))
    comp.set_editor_property("max_draw_distance", 6000.0)
    comp.set_mobility(unreal.ComponentMobility.MOVABLE)
    shadow_lights += 1 if entry["shadow"] else 0
log(f"고정 빛 {len(PLAN['lights'])}(그림자 {shadow_lights})")

# ── 사냥꾼 자리 표지(스폰은 코드가 — 아직 없음) · 생물 서식 구역 ─────────────────
for entry in PLAN["hunters"]:
    marker = place(unreal.TargetPoint, f"Dgn{entry['name']}", "Hunters", tuple(entry["at"]), yaw=entry["yaw"])
    # 태그 [0] HunterSpawn [1] 종류 [2] Party(2인 이상만 — 선택) — 순서를 코드가 읽는다(docs/systems/dungeon#temple)
    marker.set_editor_property("tags", [unreal.Name(t) for t in ["HunterSpawn", entry["kind"]] + (["Party"] if entry.get("party") else []) + entry.get("tags", [])])
# 잠기는 싸움 방 · 숨은 상자 같은 자리 표지 — C++ 가 생기면 그 이름 · 태그를 읽는다(지금은 표지만)
for entry in PLAN.get("markers", []):
    marker = place(unreal.TargetPoint, f"Dgn{entry['name']}", "Markers", tuple(entry["at"]), yaw=entry.get("yaw", 0))
    marker.set_editor_property("tags", [unreal.Name(t) for t in entry["tags"]])
for entry in PLAN["habitats"]:
    volume = place(unreal.GrimHabitatVolume, f"Dgn{entry['name']}", "Habitats", tuple(entry["center"]))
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

# ── 던전 소품 C++ 장치 — 클래스가 합쳐진 뒤에만(그 전 빌드는 건너뛰고 적는다) ───────────────────
def device(cls_name, *args, **kwargs):
    if not hasattr(unreal, cls_name):
        log(f"장치 {cls_name} 없음(아직 합쳐지지 않음) — 건너뜀")
        return None
    return place(getattr(unreal, cls_name), *args, **kwargs)


# 섬 입구 표지는 상자 가운데에 선다 — AGrimDungeonRespawnPoint::GetReturnTransform 이 「자리 − 상자 반높이(150) + 100」으로 되돌린다.
# json 의 z 는 바닥이라 반높이만큼 올린다(12-11 영상 판: 바닥에 놓아 떨어진 사람이 바닥 50 cm 속에 끼었다)
RESPAWN_BOX_HALF = 150
for entry in DEV.get("respawn", []):
    x, y, z = entry["at"]
    device("GrimDungeonRespawnPoint", f"Dgn{entry['name']}", "Devices", (x, y, z + RESPAWN_BOX_HALF), yaw=entry.get("yaw", 0))
if DEV.get("fall"):
    device("GrimDungeonFallVolume", "DgnFallVolume", "Devices", tuple(DEV["fall"]["at"]), scale=tuple(DEV["fall"].get("scale", (1, 1, 1))))
# 물 빠지기 전 웅덩이 — pool.fall_until 문이 닫힌 동안 빠지면 섬 입구로(12-11 영상 판 2: 수문이 닫힌 채 웅덩이에 갇힘).
# 웅덩이 안쪽 바닥 − 50 ~ 바닥 면 − 30: 둑 위를 걷는 사람은 안 닿고, 떨어지거나 뛰어든 사람은 닿는다. 열리면 내려가는 길이라 안 잡는다
for isl in PLAN.get("islands", []):
    pool = isl.get("pool")
    if not pool or not pool.get("fall_until"):
        continue
    px0, px1, py0, py1 = pool["box"]
    top = isl["z"]
    z0, z1 = top - pool["depth"] - 50, top - 30
    pit = device("GrimDungeonFallVolume", f"DgnPoolFall_{isl['id']}", "Devices", ((px0 + px1) / 2, (py0 + py1) / 2, (z0 + z1) / 2))
    if pit is not None:
        pit.get_component_by_class(unreal.BoxComponent).set_box_extent(unreal.Vector((px1 - px0) / 2, (py1 - py0) / 2, (z1 - z0) / 2))
        try:
            pit.set_editor_property("active_while_closed", door_actors[pool["fall_until"]])
        except Exception as e:
            raise RuntimeError(f"웅덩이 떨어짐 상자에 문을 못 이음({pool['fall_until']}): {e}")
        log(f"웅덩이 떨어짐 {isl['id']} — {pool['fall_until']} 닫힌 동안, z {z0} ~ {z1}")
if DEV.get("flash"):
    device("GrimDungeonFlash", "DgnStarGateFlash", "Devices", tuple(DEV["flash"]["at"]), yaw=DEV["flash"].get("yaw", 0))
for entry in DEV.get("arenas", []):
    arena_actor = device("GrimDungeonArena", f"Dgn{entry['name']}", "Devices", (0, 0, 0))
    if arena_actor is None:
        continue
    x0, x1, y0, y1 = entry["box"]
    z0, z1 = entry["z"]
    arena_actor.set_actor_location(unreal.Vector((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), False, False)
    arena_actor.get_component_by_class(unreal.BoxComponent).set_box_extent(unreal.Vector((x1 - x0) / 2, (y1 - y0) / 2, (z1 - z0) / 2))
    lock = []
    for d in entry["lock_doors"]:
        x, y, dz = d["at"]
        door = place(unreal.GrimDungeonDoor, d["name"], "Devices", (x, y, dz + entry["height"] / 2),
                     scale=(0.5, entry["width"] / 100.0, entry["height"] / 100.0))
        door.set_editor_property("start_open", True)  # bStartOpen — 파이썬은 b 를 뗀다
        door.set_editor_property("open_offset", unreal.Vector(0, 0, -(entry["height"] + 30)))
        body = door.get_component_by_class(unreal.StaticMeshComponent)
        # 벽과 다른 재질(12-10 메인: 벽돌 문은 「어디로 나가나」가 안 보였다) — 청동. 문은 처음에 바닥 밑에 숨어 있다가
        # 잠글 때 솟으므로, 몸에 붙인 룬 판은 「잠겼을 때만」 보이는 표시가 된다
        body.set_material(0, MATS[entry.get("door_mat", "wall")])
        rune = entry.get("door_rune")
        if rune:
            # 룬 고리(우리 메시 SM_TowerIn_RuneCircle)를 세워 문 양면에 — 12-10 첫 판의 민 판(RuneBlue 큐브)은 흰 네모로만 보였다
            ring = mesh_asset(rune)
            ext = ring.get_bounds().box_extent
            k = entry["height"] * 0.55 / max(1.0, 2.0 * max(ext.x, ext.y))
            for sgn in (-1, 1):
                plate = place(unreal.StaticMeshActor, uniq("DgnLockRune"), "Devices", (x + sgn * 28, y, dz + entry["height"] * 0.5),
                              pitch=90, yaw=0 if sgn > 0 else 180, scale=(k, k, k))
                pc = plate.static_mesh_component
                pc.set_static_mesh(ring)
                no_collision(pc)
                pc.set_editor_property("cast_shadow", False)
                plate.root_component.set_mobility(unreal.ComponentMobility.MOVABLE)
                plate.root_component.attach_to_component(body, "", unreal.AttachmentRule.KEEP_WORLD, unreal.AttachmentRule.KEEP_WORLD,
                                                         unreal.AttachmentRule.KEEP_WORLD, False)
        door_cue(door, "door", d)
        lock.append(door)
    arena_actor.set_editor_property("lock_doors", lock)
    # 제 태그(LockRoom_E1)를 단 적은 자리와 상관없이 세고, 잠글 때 밖이면 집으로 불러들인다(docs/systems/dungeon#fights).
    # 그 C++ 가 빌드되기 전에는 속성이 없으니 건너뛴다
    tag = entry.get("enemy_tag", "")
    if tag:
        try:
            arena_actor.set_editor_property("enemy_tag", unreal.Name(tag))
        except Exception as error:  # noqa: BLE001 — 옛 빌드
            log(f"싸움 방 {entry['name']} enemy_tag 못 씀(옛 빌드): {error}")
            tag = ""
    log(f"잠기는 싸움 방 {entry['name']} — 문 {len(lock)} · 적 태그 {tag or '없음'}")

# ── 방 표지(Grim.Go Ruin_R3 처럼 옮겨 다닌다 · 걷기 점검의 길) ───────────────────
for room in [r for r in PLAN["rooms"] + PLAN.get("islands", []) + [arena] if "marker" in r]:
    mx, my = room["marker"][:2]
    mz = room["marker"][2] if len(room["marker"]) > 2 else room.get("z", 0)
    marker = place(unreal.TargetPoint, f"DgnMark_{room['id']}", "Markers", (mx, my, mz))
    marker.set_editor_property("tags", [unreal.Name(f"Ruin_{room['id']}")])

# ── 꾸밈 ───────────────────────────────────────────────────────────────────
NO_COLLIDE_DRESS = ("MossPatch", "LeafLitter", "Ivy", "Vines", "RuneCircle", "MagicCircle")
for entry in PLAN["dress"]:
    mesh = mesh_asset(entry["mesh"])
    scale = entry.get("scale", 1.0)
    scale3 = (scale, scale, scale)
    if "fit" in entry:  # 크기(cm)로 맞춘다 — 축마다 메시 경계로 나눈다(먼 떠 있는 바위)
        ext = mesh.get_bounds().box_extent
        scale3 = tuple(entry["fit"][i] / max(1.0, 2.0 * (ext.x, ext.y, ext.z)[i]) for i in range(3))
    actor = place(unreal.StaticMeshActor, uniq(entry.get("base", "DgnDress")), entry.get("folder", "Dress"), tuple(entry["at"]), yaw=entry.get("yaw", 0),
                  pitch=entry.get("pitch", 0), roll=entry.get("roll", 0), scale=scale3)
    comp = actor.static_mesh_component
    comp.set_static_mesh(mesh)
    comp.set_editor_property("ld_max_draw_distance", 0.0 if entry.get("far") else 8000.0)  # 성능 규칙 27 — 실내 소품 80 m(먼 랜드마크는 제한 없음)
    if entry.get("no_shadow"):
        comp.set_editor_property("cast_shadow", False)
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
BOXES = [room["box"] for room in PLAN["rooms"]] + [isl["box"] for isl in PLAN.get("islands", []) if "box" in isl] + \
    [[c[0] - c[2], c[0] + c[2], c[1] - c[2], c[1] + c[2]] for c in (isl["circle"] for isl in PLAN.get("islands", []) if "circle" in isl)]
all_x0 = min(b[0] for b in BOXES) - T
all_x1 = max(max(b[1] for b in BOXES), acx + radius) + T
all_y0 = min(min(b[2] for b in BOXES), acy - radius) - T
all_y1 = max(max(b[3] for b in BOXES), acy + radius) + T
ZLO, ZHI = PLAN.get("z_range", [-200, 1400])
region = place(unreal.GrimClimateRegionVolume, "DgnClimate", "Look", ((all_x0 + all_x1) / 2, (all_y0 + all_y1) / 2, (ZLO + ZHI) / 2))
region.set_editor_property("region_id", "Ruin")
region.set_editor_property("blend_distance", 1.0)
region.get_component_by_class(unreal.BoxComponent).set_box_extent(unreal.Vector((all_x1 - all_x0) / 2, (all_y1 - all_y0) / 2, (ZHI - ZLO) / 2 + 300))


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


rooms_x1 = acx - radius - T
look_volume("DgnLook", ((all_x0 + rooms_x1) / 2, (all_y0 + all_y1) / 2, (ZLO + ZHI) / 2), ((rooms_x1 - all_x0) / 2, (all_y1 - all_y0) / 2, (ZHI - ZLO) / 2 + 300),
            PLAN["look"]["ruin_min_ev"], PLAN["look"].get("ruin_max_ev"), 10.0)
with open(os.path.join(ROOT, "Content", "Grimoire", "Data", "Bosses.csv"), encoding="utf-8-sig") as f:
    boss = next(row for row in csv.DictReader(f) if row["Name"] == "RuinGuardian")
arena_min, arena_max = float(boss["ArenaMinExposure"]), float(boss["ArenaMaxExposure"])
look_volume("DgnLookGuardian", (acx, acy, aheight / 2), (radius + T, radius + T, aheight / 2 + T), arena_min, arena_max, 20.0)
log(f"수호자의 방 노출 — 표 {arena_min} / {arena_max}(-50 아래 = 엔진 자동)")

if not level_subsystem.save_current_level():
    raise RuntimeError("save_current_level 실패")
actors = actor_subsystem.get_all_level_actors()
log(f"저장 {MAP_PATH} — 액터 {len(actors)}")
