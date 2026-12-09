# 옛 마법사 유적 걷기 점검(QA-DGN-010) — 에디터에서 맵을 열고, 방 목록의 길을 따라 사람 크기 몸이 지나가는지 본다.
#   - 막힘: 걷는 높이(발이 계단 높이 45 cm 위 ~ 머리 230 cm)에서 반지름 45 cm 몸이 폰을 막는 것에 닿으면. 조건 문(DungeonDoor)은 열린다고 보고 뺀다
#   - 바닥: 20 cm 마다 발밑에 윗면이 -60 ~ +45 cm 인 것이 있는가(물웅덩이 -40 포함)
#   - 머리: 길의 점마다 머리 위 20 ~ 250 cm 에 아랫면이 있는가
#   - 큰 몸: 따라오는 생물 크기(반지름 90 cm)로 한 번 더 — 막혀도 실패로 치지 않고 적기만(켈피 · 그리뮤가 옆에 오는지)
#
# 물리 트레이스를 쓰지 않는다: 커맨드릿 에디터 월드에서는 스태틱 메시(벽 · 바닥 상자)가 트레이스에 잡히지 않는다
# (박스 컴포넌트만 잡힘, 12-09 확인 — 모빌리티 · 메시를 다시 넣어도 같음). 대신 폰을 막는 컴포넌트마다
# 방향 있는 상자(메시 경계 × 크기, 박스 컴포넌트는 그 크기)를 모아 파이썬으로 겹침을 본다. 원통(기둥 · 둥근 바닥)도 상자로 본다 — 조금 넉넉하게 막힘.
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
    "main": [(0, 0), (950, 0), (2000, 0), (2500, 0), (2850, 0), (3650, 0), (4300, 0), (4950, 0), (5550, 0), (6150, 0), (6450, 0), (7300, 0),
             (8200, 0), (8450, 0), (9400, 0), (10350, 0), (10500, 0), (10750, 0), (11600, 300), (12900, 700), (13300, 0), (13650, 0)],
    "detour": [(4300, 0), (4250, 900), (4250, 1150), (4250, 1350), (5550, 1350), (5550, 1150), (5550, 600), (5550, 0)],
    "pool": [(6450, -850), (7950, -850), (7950, -500), (7300, -300), (7300, 330)],  # 젖은 등잔 받침 앞까지(받침은 막는다)
    "library": [(8600, 0), (9000, 300), (9900, -500), (10200, 0)],
}
STEP = 20
RADIUS = 45
BIG_RADIUS = 90
BODY_Z = (50, 100, 150, 200, 228)  # 발(계단 45 위) ~ 머리

level_subsystem = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
actor_subsystem = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
if not level_subsystem.load_level(PLAN["map"]):
    raise RuntimeError("load_level 실패")

PAWN = unreal.CollisionChannel.ECC_PAWN
BLOCK = unreal.CollisionResponseType.ECR_BLOCK
NOCOLL = unreal.CollisionEnabled.NO_COLLISION


def v3(v):
    return (v.x, v.y, v.z)


def dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


# 폰을 막는 상자: (이름, 원점, 축 셋, 최소, 최대) — 최소 · 최대는 축 방향 cm(크기 반영)
boxes = []
skipped = {}
for actor in actor_subsystem.get_all_level_actors():
    if isinstance(actor, unreal.GrimDungeonDoor):
        continue
    for comp in actor.get_components_by_class(unreal.PrimitiveComponent):
        if comp.get_collision_enabled() == NOCOLL or comp.get_collision_response_to_channel(PAWN) != BLOCK:
            continue
        if isinstance(comp, unreal.StaticMeshComponent):
            mesh = comp.static_mesh
            if mesh is None:
                continue
            bb = mesh.get_bounding_box()
            s = v3(comp.get_world_scale())
            lo = [bb.min.x * s[0], bb.min.y * s[1], bb.min.z * s[2]]
            hi = [bb.max.x * s[0], bb.max.y * s[1], bb.max.z * s[2]]
            lo, hi = [min(a, b) for a, b in zip(lo, hi)], [max(a, b) for a, b in zip(lo, hi)]
        elif isinstance(comp, unreal.BoxComponent):
            e = v3(comp.get_scaled_box_extent())
            lo, hi = [-e[0], -e[1], -e[2]], list(e)
        else:
            skipped[comp.get_class().get_name()] = skipped.get(comp.get_class().get_name(), 0) + 1
            continue
        axes = (v3(comp.get_forward_vector()), v3(comp.get_right_vector()), v3(comp.get_up_vector()))
        boxes.append((actor.get_actor_label(), v3(comp.get_world_location()), axes, lo, hi))
unreal.log(f"[walk] 폰을 막는 상자 {len(boxes)} · 상자로 못 본 것 {skipped or '없음'}")


def local(box, p):
    _, o, axes, _, _ = box
    d = (p[0] - o[0], p[1] - o[1], p[2] - o[2])
    return [dot(d, a) for a in axes]


def inside(box, p, grow_xy=0.0):
    _, _, axes, lo, hi = box
    q = local(box, p)
    # 옆으로만 키운다 — 위아래 축(up 에 가까운 축)은 그대로
    for i in range(3):
        g = grow_xy if abs(axes[i][2]) < 0.7 else 0.0
        if q[i] < lo[i] - g or q[i] > hi[i] + g:
            return False
    return True


def body_hit(x, y, radius):
    for box in boxes:
        for z in BODY_Z:
            if inside(box, (x, y, z), radius):
                return box[0]
    return None


def top_and_bottom(box, x, y):
    """(x, y) 가 상자의 옆 범위 안이면 그 자리의 윗면 · 아랫면 높이(축이 거의 서 있는 상자만), 아니면 None"""
    _, o, axes, lo, hi = box
    up = max(range(3), key=lambda i: abs(axes[i][2]))
    if abs(axes[up][2]) < 0.9:
        return None
    q = local(box, (x, y, o[2]))
    for i in range(3):
        if i != up and (q[i] < lo[i] or q[i] > hi[i]):
            return None
    a, b = o[2] + lo[up] * axes[up][2], o[2] + hi[up] * axes[up][2]
    return max(a, b), min(a, b)


blocked = 0
gaps = 0
low = 0
big_blocked = 0
for name, points in PATHS.items():
    for a, b in zip(points, points[1:]):
        length = math.dist(a, b)
        steps = max(1, int(length // STEP))
        hit_here = None
        big_here = None
        for i in range(steps + 1):
            t = i / steps
            x, y = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
            if hit_here is None:
                h = body_hit(x, y, RADIUS)
                if h:
                    hit_here = (x, y, h)
            if big_here is None:
                h = body_hit(x, y, BIG_RADIUS)
                if h:
                    big_here = (x, y, h)
            tops = [tb for tb in (top_and_bottom(box, x, y) for box in boxes) if tb]
            if not any(-60 <= top <= 45 for top, _ in tops):
                gaps += 1
                unreal.log(f"[walk] {name} 바닥 없음 ({x:.0f}, {y:.0f}) 윗면들={sorted(round(t) for t, _ in tops)}")
            ceil = [bot for top, bot in tops if 20 < bot < 250]
            if ceil:
                low += 1
                unreal.log(f"[walk] {name} 머리 닿음 ({x:.0f}, {y:.0f}) 아랫면 {min(ceil):.0f}")
        if hit_here:
            blocked += 1
            unreal.log(f"[walk] {name} 막힘 {a} → {b}: ({hit_here[0]:.0f}, {hit_here[1]:.0f}) {hit_here[2]}")
        if big_here:
            big_blocked += 1
            unreal.log(f"[walk] {name} 큰 몸(반지름 {BIG_RADIUS}) 막힘 {a} → {b}: ({big_here[0]:.0f}, {big_here[1]:.0f}) {big_here[2]}")
    unreal.log(f"[walk] 길 {name}: 점 {len(points)}")

# 문 폭 — 방 목록의 문 자리가 사람(90 cm) · 큰 몸(180 cm)보다 넓은가
narrow = [f"{room['id']}:{o['side']}{o['at']}={o['width']}" for room in PLAN["rooms"] for o in room.get("openings", []) if o["width"] < 180]
unreal.log(f"[walk] 좁은 문(180 cm 아래): {narrow or '없음'}")
unreal.log(f"WALK_RESULT blocked={blocked} floor_gaps={gaps} low_ceiling={low} big_body_blocked={big_blocked}")
