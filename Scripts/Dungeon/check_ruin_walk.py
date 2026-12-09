# 옛 마법사 유적 걷기 점검(QA-DGN-010) — 에디터에서 맵을 열고, 방 목록의 길을 따라 사람 크기 캡슐을 쓸어 본다.
#   - 막힘: 걷는 높이(발이 계단 높이 45 cm 위)의 캡슐이 벽 · 소품에 닿으면. 조건 문(DungeonDoor)은 열린다고 보고 뺀다
#   - 바닥: 50 cm 마다 아래로 쏘아 바닥이 -60 ~ +45 cm 안에 있는가(물웅덩이 -40 포함)
#   - 머리: 길의 점마다 위로 2.3 m 가 비었나
#   - 큰 몸: 따라오는 생물 크기(반지름 90 cm)로 한 번 더 — 막혀도 실패로 치지 않고 적기만(켈피 · 그리뮤가 옆에 오는지)
#
#   powershell -File Scripts\Dungeon\check_ruin_walk.ps1      # 끝에 WALK_RESULT blocked=… floor_gaps=…
import json
import math
import os

import unreal

HERE = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(HERE, "ruin_rooms.json"), encoding="utf-8") as f:
    PLAN = json.load(f)

# 길 — 들머리에서 수호자의 방 나가는 문까지(가운데 길), 그리고 덩굴을 안 태우고 옆굴로 돌아가는 길
PATHS = {
    "main": [(0, 0), (950, 0), (2000, 0), (3650, 0), (4300, 0), (4950, 0), (5550, 0), (6150, 0), (6450, 0), (7300, 0),
             (8200, 0), (8450, 0), (9400, 0), (10350, 0), (10500, 0), (10750, 0), (11600, 300), (12900, 700), (13300, 0), (13650, 0)],
    "detour": [(4300, 0), (4250, 900), (4250, 1150), (4250, 1350), (5550, 1350), (5550, 1150), (5550, 600), (5550, 0)],
    "pool": [(6450, -850), (8200, -850), (8150, -500), (7300, -300), (7300, 550)],
    "library": [(8600, 0), (9000, 300), (9900, -500), (10200, 0)],
}

world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
level_subsystem = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
actor_subsystem = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
if not level_subsystem.load_level(PLAN["map"]):
    raise RuntimeError("load_level 실패")
world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()

ignore = [a for a in actor_subsystem.get_all_level_actors() if isinstance(a, unreal.GrimDungeonDoor)]
VIS = unreal.TraceTypeQuery.TRACE_TYPE_QUERY1  # Visibility
CAM = unreal.TraceTypeQuery.TRACE_TYPE_QUERY2  # Camera — 폰은 대개 이 둘을 막는 것에 막힌다
NONE = unreal.DrawDebugTrace.NONE


def hit_of(result):
    if result is None:
        return None
    if isinstance(result, tuple):
        result = result[0] if result else None
    if result is None:
        return None
    try:
        if not result.to_tuple()[0]:  # blocking_hit
            return None
    except Exception:
        pass
    return result


def hit_actor(hit):
    try:
        actor = hit.to_tuple()[9]
        return actor.get_actor_label() if actor else "?"
    except Exception:
        return "?"


def hit_z(hit):
    try:
        return hit.to_tuple()[4].z  # impact_point
    except Exception:
        return None


def capsule(a, b, radius, half):
    z = 45 + half + 2
    start = unreal.Vector(a[0], a[1], z)
    end = unreal.Vector(b[0], b[1], z)
    return hit_of(unreal.SystemLibrary.capsule_trace_single(world, start, end, radius, half, VIS, False, ignore, NONE, True))


def line(a, b):
    return hit_of(unreal.SystemLibrary.line_trace_single(world, unreal.Vector(*a), unreal.Vector(*b), VIS, False, [], NONE, True))


blocked = 0
gaps = 0
low = 0
big_blocked = 0
for name, points in PATHS.items():
    for a, b in zip(points, points[1:]):
        hit = capsule(a, b, 45, 90)
        if hit:
            blocked += 1
            unreal.log(f"[walk] {name} 막힘 {a} → {b}: {hit_actor(hit)}")
        if capsule(a, b, 90, 90):
            big_blocked += 1
            unreal.log(f"[walk] {name} 큰 몸(반지름 90) 막힘 {a} → {b}")
        length = math.dist(a, b)
        steps = max(1, int(length // 50))
        for i in range(steps + 1):
            t = i / steps
            x, y = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
            floor = line((x, y, 120), (x, y, -400))
            z = hit_z(floor) if floor else None
            if z is None or z < -60 or z > 45:
                gaps += 1
                unreal.log(f"[walk] {name} 바닥 없음 ({x:.0f}, {y:.0f}) z={z}")
        for x, y in (a, b):
            head = line((x, y, 20), (x, y, 250))
            if head:
                low += 1
                unreal.log(f"[walk] {name} 머리 닿음 ({x}, {y}): {hit_actor(head)}")
    unreal.log(f"[walk] 길 {name}: 점 {len(points)}")

# 문 폭 — 방 목록의 문 자리가 사람(90 cm) · 큰 몸(180 cm)보다 넓은가
narrow = [f"{room['id']}:{o['side']}{o['at']}={o['width']}" for room in PLAN["rooms"] for o in room.get("openings", []) if o["width"] < 180]
unreal.log(f"[walk] 좁은 문(180 cm 아래): {narrow or '없음'}")
unreal.log(f"WALK_RESULT blocked={blocked} floor_gaps={gaps} low_ceiling={low} big_body_blocked={big_blocked}")
