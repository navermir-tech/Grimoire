# 마법탑 리디자인 — 걸어서 통과 검사(QA-LVL, docs/qa/level.md). 맵을 바꾸지 않는다.
#   UnrealEditor-Cmd.exe Grimoire.uproject -run=pythonscript -script="<경로>\Scripts\QA\check_tower3_walk.py" -unattended -nop4 -nosplash -nullrhi
# 결과: Saved/QA/tower3_walk.md(표) · 로그 줄 「T3WALK」.
#
# 길(탑 기준 — tower3_plan.py): 정문 계단 → 정문 → 대홀 둘레 → 0 m 갈림 → 대홀 계단(0 → 7 → 14) → 7 m 다리 → 중이층 회랑 길 · 방 문 →
#   14 m 거실 → 우물 계단참 → 우물 안 나선 계단(14 → 70) · 층마다 방 문 → 등실 · 회랑 / 0 m 갈림 → 지하 1층 → 방 문 넷.
# 길 위 20 cm 마다 아래로 쏴 바닥(충돌 메시)을 찾고:
#   디딤(옆 점과 높이 차) ≤ 45 cm · 경사(높이 차 ÷ 거리) ≤ tan 44.8° · 바닥이 기대 높이 ±0.6 m 안,
#   캡슐(반지름 42 · 반높이 96 cm — GrimPlayerCharacter)을 바닥 + 45 cm 에 띄워 옆 점까지 쓸어 막히면 「막힘」(벽 · 머리 높이 · 좁은 구멍).
# 난간: 낭떠러지 가장자리(우물 둘레 · 계단참 우물 쪽 · 대홀 계단 · 지하 1층 계단 구멍 · 중이층 회랑 · 창가 발코니 · 테라스 · 회랑 · 서재 발코니)를
#   5° 마다 허리 높이(0.7 m)에서 가로질러 쏴 막히는지 — 터 둔 곳(계단참 · 다리 · 원판 빛 다리 자리)은 빼고 센다.
import math
import os
import sys

import unreal

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "Scripts", "Tutorial"))
import tower3_plan as P  # noqa: E402

RADIUS, HALF = 42.0, 96.0
STEP_MAX, SLOPE_MAX = 45.0, math.tan(math.radians(44.8))
LIFT = 45.0

# 커맨드렛에서는 새로 가져온 충돌 메시가 물리 장면에 안 들어와(복잡 충돌 쿠킹이 틱을 기다림) 쏘기가 땅만 맞았다(2026-12-02) —
# 에디터 창(tower3_shots.py)이 몇십 초 틱한 뒤 GRIM_WALK_INPLACE=1 로 이 파일을 실행한다(맵을 다시 열지 않는다)
if os.environ.get("GRIM_WALK_INPLACE") != "1":
    unreal.EditorLoadingAndSavingUtils.load_map("/Game/Grimoire/Maps/L_OpenBeta")
world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
wpbl = unreal.WorldPartitionBlueprintLibrary
d = wpbl.get_actor_descs()
wpbl.load_actors([x.guid for x in (d[1] if isinstance(d, tuple) else d)])
subsys = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
actors = [a for a in subsys.get_all_level_actors() if a]
yard = next(a for a in actors if a.get_actor_label() == "Tut_Yard")
Z0 = yard.get_actor_location().z - P.GROUND_Z * 100
# 보이지 않는 충돌 메시는 숨김이라 쏘기에 걸리나? — 충돌은 숨김과 상관없다. 폰 · 볼륨은 빼고 Visibility 대신 Camera 채널(맵 충돌 프로필 BlockAll 이 막는다)
CH = unreal.TraceTypeQuery.TRACE_TYPE_QUERY1
ignore = [a for a in actors if a.get_class().get_name() in ("GrimNoCombatVolume", "GrimGrassExclusionVolume", "PlayerStart") or "Volume" in a.get_class().get_name()]


for a in actors:
    if a.get_actor_label() in ("T3_Tower3_Collision_Hall", "T3_Tower3_Collision_Level_S19"):
        c = a.static_mesh_component
        bs = c.static_mesh.get_editor_property("body_setup") if c.static_mesh else None
        unreal.log(f"T3WALK 진단 {a.get_actor_label()} 충돌 {c.get_collision_enabled()} 프로필 {c.get_collision_profile_name()} "
                   f"흐름 {bs.get_editor_property('collision_trace_flag') if bs else None} 메시 {c.static_mesh.get_path_name() if c.static_mesh else None} "
                   f"자리 {a.get_actor_location()}")


def V(x_m, y_m, z_m):
    return unreal.Vector(x_m * 100, y_m * 100, Z0 + z_m * 100)


def pol(r, b, z):
    a = math.radians(b)
    return (r * math.cos(a), r * math.sin(a), z)


def floor_at(x, y, z_expect):
    # 조각 이음(계단 끝 ↔ 바닥 구멍 가장자리가 같은 방위)에 정확히 떨어진 점은 선 쏘기가 세모 모서리로 빠진다 — 3 cm 옆에서 다시 쏜다(폭 0 이음이라 캡슐은 빠지지 않는다)
    t = None
    for dx, dy in ((0, 0), (0.03, 0), (-0.03, 0), (0, 0.03), (0, -0.03)):
        hit = unreal.SystemLibrary.line_trace_single(world, V(x + dx, y + dy, z_expect + 1.6), V(x + dx, y + dy, z_expect - 1.6), CH, True, ignore, unreal.DrawDebugTrace.NONE, True)
        t = hit.to_tuple() if hit else None
        if t and t[0]:
            break
    if not t or not t[0]:
        return None
    HIT_LABELS[t[9].get_actor_label() if t[9] else "?"] = HIT_LABELS.get(t[9].get_actor_label() if t[9] else "?", 0) + 1
    return (t[4].z - Z0) / 100.0


HIT_LABELS = {}


_hits = unreal.SystemLibrary.line_trace_multi(world, V(14.5, 0, 1.6), V(14.5, 0, -8.0), CH, True, [], unreal.DrawDebugTrace.NONE, True)
unreal.log("T3WALK 진단 대홀 바닥(14.5, 0) 맞은 것: " + "; ".join(f"{h.to_tuple()[9].get_actor_label() if h.to_tuple()[9] else '?'} z={(h.to_tuple()[4].z - Z0) / 100:.2f}" for h in (_hits or [])))
_hits = unreal.SystemLibrary.line_trace_multi_by_profile(world, V(14.5, 0, 1.6), V(14.5, 0, -8.0), "BlockAll", True, [], unreal.DrawDebugTrace.NONE, True) if hasattr(unreal.SystemLibrary, "line_trace_multi_by_profile") else []
unreal.log("T3WALK 진단(프로필 BlockAll): " + "; ".join(f"{h.to_tuple()[9].get_actor_label() if h.to_tuple()[9] else '?'} z={(h.to_tuple()[4].z - Z0) / 100:.2f}" for h in (_hits or [])))


def sweep(a, b, za, zb):
    s = unreal.Vector(a[0] * 100, a[1] * 100, Z0 + za * 100 + LIFT + HALF)
    e = unreal.Vector(b[0] * 100, b[1] * 100, Z0 + zb * 100 + LIFT + HALF)
    hit = unreal.SystemLibrary.capsule_trace_single(world, s, e, RADIUS, HALF, CH, True, ignore, unreal.DrawDebugTrace.NONE, True)
    t = hit.to_tuple() if hit else None
    if t and t[0]:
        act = t[9]
        return f"{act.get_actor_label() if act else '?'} @({t[4].x / 100:.1f},{t[4].y / 100:.1f},{(t[4].z - Z0) / 100:.1f})"
    return None


# ───── 길 만들기: [(이름, [(x, y, 기대 z)])] ─────
def arc_path(r, b0, b1, z0, z1, step=0.2):
    L = abs(math.radians(b1 - b0)) * r
    n = max(1, int(L / step))
    return [pol(r, b0 + (b1 - b0) * k / n, z0 + (z1 - z0) * k / n) for k in range(n + 1)]


def line_path(p0, p1, step=0.2):
    L = math.dist(p0[:2], p1[:2])
    n = max(1, int(L / step))
    return [tuple(p0[i] + (p1[i] - p0[i]) * k / n for i in range(3)) for k in range(n + 1)]


paths = []
g = P.GROUND_Z
st = P.FRONT_STEPS
sill = P.DOOR.get("sill", 0.0)
n_st = int(round((sill - g) / st["rise"]))
x_far = P.BASE_R + st["run"] * n_st + 1.5
x_foot = P.BASE_R + st["run"] * n_st
en = P.ENTRY
x_low = en["r0"] - int(round(en["z"] / 0.25)) * en["step_run"]
# 다 안(둘째 홀 배치): 땅 → 정문 계단 18 단 → 문턱 단(+1.5, 기둥 고리 사이로 r 15.5 까지) → 대홀로 내려가는 계단 → 빈 홀 바닥
paths.append(("정문 계단 → 문턱 단 → 대홀", line_path((x_far, 0, g), (x_foot + 0.1, 0, g)) + line_path((x_foot, 0, g + st["rise"] / 2), (P.BASE_R + 0.2, 0, sill))
              + line_path((P.BASE_R + 0.2, 0, sill), (en["r0"] + 0.1, 0, sill)) + line_path((en["r0"], 0, sill - 0.125), (x_low, 0, 0.125))
              + line_path((x_low - 0.1, 0, 0.0), (6.0, 0, 0.0))))
rm = P.hall_stair_rmid()
(b1n, b1_bot, b1_top, _bz0, _bz1, b1_r), (gn, g_bot, g_top, _gz0, _gz1, g_r), (un, u_bot, u_top, _uz0, _uz1, u_r) = P.hall_flights()
hub = b1_top - 3.0
mz, bt = P.MEZZ_Z, P.BASE_TOP
mb = sum(P.MEZZ_BRIDGE) / 2
wk = sum(P.MEZZ_WALK_R) / 2
gm = sum(g_r) / 2
um = sum(u_r) / 2
eb = P.ENTRY_BRIDGE
ebm = sum(eb["r"]) / 2
eh = eb["half"] + 2.5
paths.append(("대홀 둘레(r 13) → 지하 1층 계단 위", arc_path(13.0, 25, hub, 0, 0) + line_path(pol(13.0, hub, 0), pol(rm, hub, 0))))
paths.append(("대홀 한 바퀴(r 13 — 문턱 단 계단 옆까지)", arc_path(13.0, 25, 335, 0, 0)))
# 셋째 홀 배치: 홀로 선 기둥 없음 — 큰 창 칸은 벽 기둥 앞(r 18.6)을 돌고, 회랑 밑은 한 칸 한 아치로 들어간다
paths.append(("대홀 큰 창 칸 벽 기둥 앞(r 18.6)", line_path(pol(13.0, 175, 0), pol(18.6, 175, 0)) + arc_path(18.6, 175, 262, 0, 0)))
paths.append(("대홀 → 동쪽 회랑 밑 아치(110 ~ 155°)", line_path(pol(13.0, 117.0, 0), pol(22.95, 117.0, 0)) + arc_path(22.95, 117.0, 114, 0, 0) + arc_path(22.95, 114, 151, 0, 0)))
paths.append(("대홀 → 서쪽 회랑 밑 아치(275 ~ 340°)", line_path(pol(13.0, 307.5, 0), pol(21.3, 307.5, 0)) + arc_path(21.3, 307.5, 280, 0, 0) + arc_path(21.3, 280, 335, 0, 0)))
paths.append(("큰 계단 0 → 9 m", arc_path(gm, g_bot + 3, g_bot, 0, 0) + arc_path(gm, g_bot, g_top, 0, mz) + arc_path(gm, g_top, mb, mz, mz)))
pier_hw = math.degrees((P.PILLARS["size"] / 2 + RADIUS / 100 + 0.1) / P.PILLAR_R0)      # 벽 기둥 옆면 + 캡슐 + 여유(방위)
paths.append(("9 m 다리 → 동쪽 회랑(벽 기둥 65 · 110° 통로)", line_path(pol(gm, mb, mz), pol(wk, mb, mz)) + arc_path(wk, mb, P.WINDOW_BAY[0] - pier_hw, mz, mz)))
e_in = 20.0 + pier_hw                     # 벽 기둥 20° 동쪽 옆
paths.append(("9 m 회랑 → 벽 기둥 20 · 340° 통로 → 정문 위 다리 → 위층 계단 밑", arc_path(wk, mb, e_in, mz, mz) + line_path(pol(wk, e_in, mz), pol(ebm, e_in, mz))
              + arc_path(ebm, e_in, u_bot + 2 - 360, mz, mz)))
for r in P.MEZZ_ROOMS:
    paths.append((f"중이층 칸 · {r['ko']}", line_path(pol(wk, r["door"], mz), pol(sum(P.MEZZ_ROOM_R) / 2, r["door"], mz))))
u_dir = 1.0 if u_top > u_bot else -1.0    # 셋째 배치: 위층 계단은 방위가 줄어드는 쪽(남쪽)으로 오른다
paths.append(("위층 계단 9 → 18 m(테라스)", line_path(pol(ebm, u_bot + 2.0 * u_dir * -1, mz), pol(um, u_bot + 2.0 * u_dir * -1, mz)) + arc_path(um, u_bot - 2.0 * u_dir, u_bot, mz, mz)
              + arc_path(um, u_bot, u_top, mz, bt) + arc_path(um, u_top, u_top + 5 * u_dir, bt, bt)))
td = min(P.TERRACE_DOORS, key=lambda b: abs((b - (u_top + 5 * u_dir) + 180) % 360 - 180))     # 위층 계단 나오는 곳에서 가까운 테라스 문
paths.append((f"테라스 → {td:.0f}° 문 → 거실 → 우물 계단참", line_path(pol(um, u_top + 5 * u_dir, bt), pol(16.0, u_top + 5 * u_dir, bt)) + arc_path(16.0, u_top + 5 * u_dir, td, bt, bt)
              + line_path(pol(16.0, td, bt), pol(rm, td, bt)) + arc_path(rm, td, 360, bt, bt) + line_path(pol(rm, 0, bt), pol(3.85, 0, bt))))
for b in P.TERRACE_DOORS:
    paths.append((f"18 m 테라스 문 {b:.0f}°", line_path(pol(10.0, b, bt), pol(16.0, b, bt))))
paths.append(("18 m 거실 → 망루", line_path(pol(10.0, P.BARTIZAN["bearing"], bt), pol(P.BARTIZAN["c"], P.BARTIZAN["bearing"], bt))))
paths.append(("18 m 테라스 한 바퀴(r 19.5)", arc_path(19.5, 0, 359, bt, bt)))
wr = sum(P.WELL_STAIR_R) / 2
for lo, hi, a0, a1 in P.well_flights():
    lb, lh = P.well_landing(lo)
    a0n = a0 % 360.0                      # well_flights 의 방위는 층마다 360 을 넘어 쌓인다
    a1n = a0n + (a1 - a0)
    paths.append((f"우물 계단 {lo:.0f} → {hi:.0f} m", arc_path(wr, a0n - 12, a0n, lo, lo) + arc_path(wr, a0n, a1n, lo, hi) + arc_path(wr, a1n, a1n + 8, hi, hi)))
for lid, z, ko, rooms in P.LEVELS:
    if lid == "S14":
        continue
    lb, lh = P.well_landing(z)
    doors = [r[4] for r in rooms if r[4] is not None] or [45.0, 135.0, 225.0, 315.0]
    pts = line_path(pol(wr, lb, z), pol(5.25, lb, z))
    pts += arc_path(5.25, lb, lb + 360, z, z)
    pth = [(f"{z:.0f} m {ko} — 회랑 고리", pts)]
    for b in doors:
        pth.append((f"{z:.0f} m 방 문 {b:.0f}°", line_path(pol(5.25, b, z), pol(8.0, b, z))))
    paths += pth
lb, lh = P.lantern_landing()
paths.append(("등실 계단참 → 우물 둘레", line_path(pol(wr, lb, P.GALLERY_FLOOR), pol(5.3, lb, P.GALLERY_FLOOR))))
paths.append(("등실 → 바깥 회랑(동 문)", line_path(pol(5.3, 90, P.GALLERY_FLOOR), pol(11.5, 90, P.GALLERY_FLOOR))))
paths.append(("등실 → 바깥 회랑(서 문)", line_path(pol(5.3, 270, P.GALLERY_FLOOR), pol(11.5, 270, P.GALLERY_FLOOR))))
paths.append(("0 m 갈림 → 지하 1층", arc_path(rm, hub, b1_top, 0, 0) + arc_path(rm, b1_top, b1_bot, 0, P.B1_Z) + arc_path(rm, b1_bot, b1_bot + 6, P.B1_Z, P.B1_Z)))
for r in P.B1_ROOMS:
    paths.append((f"지하 1층 문 · {r['ko']}", line_path(pol(7.6, r["door"], P.B1_Z), pol(13.5, r["door"], P.B1_Z))))
for r in P.B1_ROOMS:                      # 룬 기관 둘레 벽의 방 문 쪽 틈 → 원판 가장자리(Q387)
    paths.append((f"지하 1층 룬 기관 틈 {r['door']:.0f}°", line_path(pol(7.6, r["door"], P.B1_Z), pol(3.2, r["door"], P.B1_Z))))
paths.append(("지하 1층 계단 홀 한 바퀴(r 7.6)", arc_path(7.6, 0, 360, P.B1_Z, P.B1_Z)))

# ───── 게임 자리(3 단계 게임 연결): 스폰 · NPC · 상호작용 · 시설 — 맵의 실제 액터 자리에서 ─────
# 자리마다: 맵에 있나 · 설 자리(액터 곁 1.1 m — 안 · 밖 · 양옆 중 먼저 되는 곳, 방 표식 · 스폰은 제자리)에 바닥(층 높이 ±0.3 m) ·
# 캡슐이 들어가나 · 설 자리에서 그 방 문(또는 대홀 r 13 길 · 회랑 길)까지 걸어서 가나(아래 「걷기」 표에 「자리 →」 로 들어간다)
FLOORS = sorted({P.B1_Z, 0.0, P.MEZZ_Z, P.GALLERY_FLOOR, *P.LEVEL_Z.values()})
by_label = {a.get_actor_label(): a for a in actors}
starts = {str(a.get_editor_property("player_start_tag")): a for a in actors if a.get_class().get_name() == "PlayerStart"}
spot_list = [(f"스폰 {s[0]}", starts.get(s[0]), True) for s in P.SPAWNS]
spot_list += [(lab, by_label.get(lab), lab in ("Tut_Kitchen", "Trial_Room")) for lab in P.GAMEPLAY]
_tut_bed_for = {f"T3_Bed_Dorm{k + 1}" for k in P.TUT_BEDS.values()}          # 기숙사 1 의 침대 1 · 2 는 맵에서 Tut_Bed_0 · 1 이 대신한다(아래 TUT_BEDS 로 잰다)
spot_list += [(s[1], by_label.get(s[1]), False) for s in P.STATIONS if not (s[1] in _tut_bed_for and by_label.get(s[1]) is None)]
spot_list += [(lab, by_label.get(lab), False) for lab in P.TUT_BEDS]
PIER_GAPS = sorted(((a + b + (360.0 if b < a else 0.0)) / 2) % 360.0 for a, b in zip(sorted(P.PILLARS["bearings"]), sorted(P.PILLARS["bearings"])[1:] + sorted(P.PILLARS["bearings"])[:1]))


def level_floor(zm):
    return max([f for f in FLOORS if f <= zm + 0.05] or [FLOORS[0]])


def bearing_of(x, y):
    return math.degrees(math.atan2(y, x)) % 360.0


def nearest(b, cands):
    return min(cands, key=lambda c: abs((c - b + 180.0) % 360.0 - 180.0))


def unwrap(b0, b1):
    """b0 에서 b1 로 짧은 쪽으로 가는 끝 방위(b0 기준 ±180 안)"""
    return b0 + ((b1 - b0 + 180.0) % 360.0 - 180.0)


def room_door(rooms, b):
    for r in rooms:
        a0, a1, door = (r["a0"], r["a1"], r["door"]) if isinstance(r, dict) else (r[0], r[1], r[4])
        if door is not None and (a0 <= b < a1 or a0 <= b + 360.0 < a1):
            return door
    return None


def reach_path(x, y, f):
    """설 자리 → 그 층의 길(방 문을 지나)"""
    r, b = math.hypot(x, y), bearing_of(x, y)
    if f == P.B1_Z:
        door = room_door(P.B1_ROOMS, b)
        if door is None or r < 12.0:
            return None
        rr = P.B1_MID
        return line_path((x, y, f), pol(rr, b, f)) + arc_path(rr, b, unwrap(b, door), f, f) + line_path(pol(rr, door, f), pol(7.6, door, f))
    if f == 0.0:
        if r <= 13.0:                     # 대홀 한 바퀴 길(r 13, 25 ~ 335° — 문턱 단 계단 옆은 비킴)로
            tb = b if 25.0 <= b <= 335.0 else (25.0 if b < 180.0 else 335.0)
            return line_path((x, y, f), pol(13.0, tb, f)) if r > 0.5 else None
        if r < P.PILLAR_R0:
            return line_path((x, y, f), pol(13.0, b, f))
        g = nearest(b, PIER_GAPS)
        return arc_path(r, b, unwrap(b, g), f, f) + line_path(pol(r, g, f), pol(13.0, g, f))
    if f == P.MEZZ_Z:
        if room_door(P.MEZZ_ROOMS, b) is None:
            return None
        return line_path((x, y, f), pol(wk, b, f)) if abs(r - wk) > 0.3 else None      # 셋째 배치: 칸은 벽 쪽이 열려 있다 — 회랑 길까지 곧장
    if f == P.BASE_TOP:
        return line_path((x, y, f), pol(10.0, b, f)) if r > 10.4 else None      # 거실: 둥근 구멍(r 8) 둘레 — 테라스 문 길이 r 10 에서 시작
    lvl = next((L for L in P.LEVELS if abs(L[1] - f) < 0.05), None)
    if lvl is None:
        return None
    door = room_door(lvl[3], b)
    if door is None:                      # 한 방 층(온실 등): 방 벽에 문 넷(45 · 135 · 225 · 315°) — 가까운 문으로
        if r <= 5.6:
            return None
        door = nearest(b, [45.0, 135.0, 225.0, 315.0])
    rr = P.ROOM_R0 + 1.2                  # 방 안 길: 방 안쪽 벽(r 6 ~ 6.3) · 벽 쪽 침대 · 상자(r 9.3 ~ 9.5)를 비켜
    return line_path((x, y, f), pol(rr, b, f)) + arc_path(rr, b, unwrap(b, door), f, f) + line_path(pol(rr, door, f), pol(5.25, door, f))


spot_rows = []
for name, a, at_self in spot_list:
    if a is None:
        spot_rows.append((name, "-", "-", "맵에 없음", False))
        continue
    loc = a.get_actor_location()
    x, y, zm = loc.x / 100.0, loc.y / 100.0, (loc.z - Z0) / 100.0
    f0 = level_floor(zm - (0.0 if not name.startswith("스폰") else 0.9))
    r, b = math.hypot(x, y), bearing_of(x, y)
    cands = [("제자리", x, y)] if at_self else []
    if not at_self and r > 1.5:
        order = (("안", -1.1, 0.0), ("밖", 1.1, 0.0), ("시계", 0.0, -1.1), ("반시계", 0.0, 1.1))
        if f0 == 0.0 and r <= 13.0:      # 대홀 안쪽 자리는 길이 바깥(r 13)으로 나가므로 바깥에 선다 — 안쪽에 서면 길이 그 액터를 지난다
            order = (order[1], order[0]) + order[2:]
        for tag, dr, db in order:
            rr, bb = r + dr, b + math.degrees(db / max(r, 0.5))
            cands.append((tag, *pol(rr, bb, 0)[:2]))
    chosen, why = None, []
    for tag, sx, sy in cands:
        fz = floor_at(sx, sy, f0)
        if fz is None or abs(fz - f0) > 0.3:
            why.append(f"{tag}: 바닥 {None if fz is None else round(fz, 2)}")
            continue
        blk = sweep((sx, sy), (sx, sy), fz, fz + 0.05)
        if blk:
            why.append(f"{tag}: 캡슐 막힘 {blk}")
            continue
        chosen = (tag, sx, sy, fz)
        break
    if chosen is None:
        spot_rows.append((name, f"{f0:.0f}", f"r {r:.1f} · {b:.0f}°", "; ".join(why[:3]), False))
        continue
    tag, sx, sy, fz = chosen
    rp = reach_path(sx, sy, f0)
    if rp:
        paths.append((f"자리 → {name}", rp))
    spot_rows.append((name, f"{f0:.0f}", f"r {r:.1f} · {b:.0f}°", f"설 자리 {tag}" + ("" if rp else " (길 검사 없음 — 열린 바닥)"), True))
for row in spot_rows:
    unreal.log(f"T3SPOT {'PASS' if row[4] else 'FAIL'} {row[0]} 층 {row[1]} {row[2]} {row[3]}")

# ───── 걷기 ─────
rows = []
fails = 0
for name, pts in paths:
    HIT_LABELS.clear()
    zs, miss, worst_step, worst_slope, blocks, miss_at = [], 0, 0.0, 0.0, [], []
    for x, y, ze in pts:
        f = floor_at(x, y, ze)
        if f is None or abs(f - ze) > 0.6:
            miss += 1
            if len(miss_at) < 3:
                miss_at.append(f"({x:.1f},{y:.1f}) 기대 {ze:.2f} 맞음 {f if f is None else round(f, 2)}")
        zs.append(f if f is not None else ze)
    for i in range(1, len(pts)):
        dz = abs(zs[i] - zs[i - 1]) * 100
        ds = math.dist(pts[i][:2], pts[i - 1][:2]) * 100
        worst_step = max(worst_step, dz)
        b = sweep(pts[i - 1], pts[i], zs[i - 1], zs[i])
        if b and len(blocks) < 3:
            blocks.append(b)
        elif b:
            blocks.append(None)
    # 경사는 1 m 걸음으로(20 cm 사이로 재면 비탈 충돌 시작의 반 단(12.5 cm) 턱이 경사로 잡힌다 — 턱은 디딤으로 본다)
    for i in range(len(pts)):
        acc = 0.0
        for j in range(i + 1, len(pts)):
            acc += math.dist(pts[j][:2], pts[j - 1][:2])
            if acc >= 1.0:
                worst_slope = max(worst_slope, abs(zs[j] - zs[i]) / acc)
                break
    ok = miss == 0 and worst_step <= STEP_MAX and worst_slope <= SLOPE_MAX and not blocks
    fails += 0 if ok else 1
    hits = ", ".join(f"{k.replace('T3_Tower3_', '')} {v}" for k, v in sorted(HIT_LABELS.items(), key=lambda kv: -kv[1])[:3])
    rows.append((name, len(pts), miss, worst_step, math.degrees(math.atan(worst_slope)), len(blocks), "; ".join([b for b in blocks if b] + miss_at), ok, hits))


# ───── 난간 ─────
def edge_check(name, r_from, r_to, z, b0, b1, gaps=(), step=5.0, h=0.7, zf=None):
    n_hit, n_all, holes = 0, 0, []
    b = b0
    while b <= b1 + 1e-6:
        if not any(((b - g0) % 360) <= ((g1 - g0) % 360) for g0, g1 in gaps):
            n_all += 1
            bb = b + 0.37                      # 꼭짓점 방위(2° 마다)를 비켜 — 선 쏘기가 세모 모서리를 지나 빠지는 일
            zz = (zf(bb) if zf else z) + h
            s, e = V(*pol(r_from, bb, zz)), V(*pol(r_to, bb, zz))
            hit = unreal.SystemLibrary.sphere_trace_single(world, s, e, 5.0, CH, True, ignore, unreal.DrawDebugTrace.NONE, True)
            if hit and hit.to_tuple()[0]:
                n_hit += 1
            else:
                holes.append(round(b % 360))
        b += step
    return (name, n_all, n_hit, holes[:12])


edges = []
for lid, z, *_ in P.LEVELS:
    lb, lh = P.well_landing(z)
    if not (lid == "S14" and getattr(P, "OCULUS_R", P.WELL_R) > P.WELL_R + 0.1):      # 다 안 거실은 둥근 구멍(Ø16) 둘레 — 아래 「둥근 구멍 둘레」로 잰다
        edges.append(edge_check(f"{z:.0f} m 우물 둘레", 5.4, 3.9, z, 0, 355, gaps=[(lb - lh, lb + lh)]))
    gap = math.degrees(0.6 / P.WELL_STAIR_R[0])
    edges.append(edge_check(f"{z:.0f} m 계단참 우물 쪽", 3.9, 2.6, z, lb - lh + 1, lb + lh - 1, gaps=[(lb - gap - 1, lb + gap + 1)], step=2.0))
lb, lh = P.lantern_landing()
edges.append(edge_check(f"{P.GALLERY_FLOOR:.0f} m 등실 우물 둘레", 5.4, 3.9, P.GALLERY_FLOOR, 0, 355, gaps=[(lb - lh, lb + lh)]))
edges.append(edge_check(f"{P.GALLERY_FLOOR:.0f} m 바깥 회랑 흉벽", 11.8, 13.6, P.GALLERY_FLOOR, 0, 355))
edges.append(edge_check(f"{P.BASE_TOP:.0f} m 테라스 흉벽", P.BASE_R - 1.2, P.BASE_R + 0.6, P.BASE_TOP, 0, 355))
edges.append(edge_check(f"{P.BASE_TOP:.0f} m 거실 둥근 구멍 둘레", rm, P.OCULUS_R - 1.0, P.BASE_TOP, 0, 355, gaps=[(-9.0, 9.0)]))
edges.append(edge_check(f"{P.MEZZ_Z:.0f} m 동쪽 회랑 홀 쪽 난간", wk, P.MEZZ_WALK_R[0] - 1.0, P.MEZZ_Z, 22, P.WINDOW_BAY[0] - 2, gaps=[(P.MEZZ_BRIDGE[0] - 1, P.MEZZ_BRIDGE[1] + 1)]))
edges.append(edge_check(f"{P.MEZZ_Z:.0f} m 서쪽 칸(위층 계단 밑) 홀 쪽 난간", wk, P.MEZZ_WALK_R[0] - 1.0, P.MEZZ_Z, P.STAIR_BAY[0] + 3, P.STAIR_BAY[1] - 3, step=4.0))
edges.append(edge_check(f"{P.MEZZ_Z:.0f} m 정문 위 얇은 다리 홀 쪽", ebm, eb["r"][0] - 1.2, P.MEZZ_Z, -eb["half"] + 3, eb["half"] - 3, step=3.0))
edges.append(edge_check("큰 계단 홀 쪽(0 → 9)", gm, g_r[0] - 0.6, 0.0, g_top + 2, g_bot - 2, step=4.0, zf=lambda b: P.MEZZ_Z * (g_bot - b) / (g_bot - g_top)))
_dg = math.degrees(0.85 / P.GRAND_STAIR["r"][0])
edges.append(edge_check("큰 계단 9 m 계단참 홀 쪽", gm, g_r[0] - 0.6, P.MEZZ_Z, P.MEZZ_LANDING[0] + 1, P.MEZZ_LANDING[1] - 1, step=3.0,
                        gaps=[(P.DISC_GALLERY_B - _dg, P.DISC_GALLERY_B + _dg)]))      # 원판 빛 다리 자리 — 원판이 없으면 문이 막는다(게임에서 확인: gallery_door.txt)
edges.append(edge_check("위층 계단 안쪽(9 → 18)", um, u_r[0] - 0.6, 0.0, min(u_bot, u_top) + 2, max(u_bot, u_top) - 2, step=4.0, zf=lambda b: P.MEZZ_Z + (P.BASE_TOP - P.MEZZ_Z) * (b - u_bot) / (u_top - u_bot)))
_fl = P.well_flights()[2]
edges.append(edge_check(f"우물 계단 우물 쪽({_fl[0]:.0f} → {_fl[1]:.0f})", wr, 2.6, 0.0, _fl[2] + 4, _fl[3] - 4, step=6.0, zf=lambda b: _fl[0] + (_fl[1] - _fl[0]) * (b - _fl[2]) / (_fl[3] - _fl[2])))
edges.append(edge_check("지하 1층 구멍 둘레(대홀 바닥)", P.HALL_STAIR_R[0] - 0.4, rm, 0.0, b1_top + 2, b1_bot - 2, step=4.0))
sb = P.STUDY_BALCONY
_zs = P.LEVEL_Z[sb["level"]]
edges.append(edge_check(f"{_zs:.0f} m 서재 발코니", P.r_out(_zs) + 0.6, P.r_out(_zs) + sb["depth"] + 0.6, _zs, sb["bearing"] - 3, sb["bearing"] + 3, step=3.0))

# ───── 정문 첫 장면(main 12-02 둘째 검토): 문턱 단 계단 꼭대기 눈높이에서 — 선 쏘기(충돌 메시) ─────
EYE = pol(P.ENTRY["r0"] + 0.3, 0.0, P.ENTRY["z"] + 1.7)
DISC = [a for a in actors if a.get_class().get_name() == "GrimTowerDisc"]      # 원판 둘레 보이지 않는 울타리는 눈을 가리지 않는다
RAIL_H_CHECK = 1.05 + 0.4                                                         # 계단 난간 높이 + 여유(홀로 선 기둥 검사에서 큰 계단을 빼는 폭)
LOW_Z = 14.0                                                                     # 머리 위: 14 m 아래(9 m 회랑 · 다리 등)가 걸리면 안 된다 — 아치 꼭대기 · 천장(17 ~ 18 m)은 된다


SKIPPED = {}                                                                     # 구조물이 아니라 건너뛴 것(NPC 자리 · 게임 자리 표시) — 표 밑에 적는다


def is_struct(actor):
    """탑 구조물(키트 메시 · 숨은 충돌 메시)만 가림으로 센다 — 라벨 T3_ 로 시작"""
    return actor is not None and actor.get_actor_label().startswith("T3_")


def seen(target, slack=0.3, eye=None):
    """눈 → 목표 사이에 막는 구조물이 없나(목표 slack m 앞까지). NPC · 게임 자리 같은 구조물 아닌 것은 건너뛰고 다시 쏜다"""
    s, e = V(*(eye or EYE)), V(*target)
    skip = list(ignore + DISC)
    for _ in range(6):
        hit = unreal.SystemLibrary.line_trace_single(world, s, e, CH, True, skip, unreal.DrawDebugTrace.NONE, True)
        t = hit.to_tuple() if hit else None
        if not (t and t[0]):
            return True
        if not is_struct(t[9]):
            lab = t[9].get_actor_label() if t[9] else "?"
            SKIPPED[lab] = SKIPPED.get(lab, 0) + 1
            skip.append(t[9])
            continue
        d_hit = (t[4] - s).length()
        return d_hit >= (e - s).length() - slack * 100
    return True


view = []
pts = [pol(P.MAGIC_CIRCLE_R, b, 0.05) for b in range(0, 360, 45)] + [(0.0, 0.0, z) for z in range(1, 18, 2)]
vis_mc = sum(1 for q in pts if seen(q))
view.append(("마법진 · 빛기둥(점 17)", vis_mc, len(pts), vis_mc == len(pts)))
gw = P.GRAND_WIN
for b in P.GRAND_WINDOWS:
    n_all = n_vis = 0
    for i in range(7):
        s = -gw["width"] / 2 + 0.3 + (gw["width"] - 0.6) * i / 6
        top = gw["spring"] + math.sqrt(max(0.0, (gw["width"] / 2) ** 2 - s * s))
        for j in range(8):
            z = gw["z0"] + 0.3 + (top - 0.3 - gw["z0"] - 0.3) * j / 7
            n_all += 1
            n_vis += 1 if seen(pol(P.HALL_R + 0.2, b + math.degrees(s / P.BASE_R), z), slack=0.4) else 0
    view.append((f"큰 창 {b:.0f}°", n_vis, n_all, n_vis >= 0.8 * n_all))
low = []
for pitch in (60, 65, 70, 75, 80, 85, 90):
    for yaw in range(0, 360, 30):
        a, p_ = math.radians(yaw), math.radians(pitch)
        d = (math.cos(p_) * math.cos(a), math.cos(p_) * math.sin(a), math.sin(p_))
        e = tuple(EYE[i] + d[i] * 40.0 for i in range(3))
        hit = unreal.SystemLibrary.line_trace_single(world, V(*EYE), V(*e), CH, True, ignore, unreal.DrawDebugTrace.NONE, True)
        t = hit.to_tuple() if hit else None
        if t and t[0]:
            zh = (t[4].z - Z0) / 100
            if zh < LOW_Z:
                low.append((pitch, yaw, round(zh, 1), t[9].get_actor_label() if t[9] else "?"))
view.append((f"머리 위(위로 60° 안) — {LOW_Z:.0f} m 보다 낮은 것", len(low), 0, not low))
# 셋째 홀 배치(main 12-03): 회랑 난간 눈에서 내려다봄 — 마법진 · 빛기둥 · 맞은편 큰 창이 가리지 않게
# 눈: 55°(큰 계단 9 m 계단참 28 ~ 45° 바로 뒤는 계단참이 가린다 — 그 너머) · 87.5°(회랑 가운데 — 큰 창 80 % 기준) · 120°(큰 창 칸 곁 — 창은 벽 기둥 155° 너머 비스듬해 참고만)
for mb_ in (55.0, 87.5, 120.0):
    m_eye = pol(P.MEZZ_WALK_R[0] + 0.5, mb_, P.MEZZ_Z + 1.7)
    n_ = sum(1 for q in pts if seen(q, eye=m_eye))
    # 55° 눈은 큰 계단 윗단(r 17 ~ 19.6, 약 7.4 m) 바로 뒤라 계단 안쪽 난간이 마법진 가장자리 몇 점을 가린다 — 기둥이 아니라 계단이라 참고
    mc_strict = mb_ > 60.0
    view.append((f"회랑 난간 눈 {mb_:.1f}° — 마법진 · 빛기둥(점 17)" + ("" if mc_strict else "(참고 — 큰 계단 뒤)"), n_, len(pts), n_ == len(pts) or not mc_strict))
    n_all = n_vis = 0
    for b in P.GRAND_WINDOWS:
        for i in range(5):
            s = -gw["width"] / 2 + 0.5 + (gw["width"] - 1.0) * i / 4
            for z in (gw["z0"] + 1.0, gw["spring"] - 1.0, gw["spring"] + 1.5):
                n_all += 1
                n_vis += 1 if seen(pol(P.HALL_R + 0.2, b + math.degrees(s / P.BASE_R), z), slack=0.4, eye=m_eye) else 0
    strict = abs(mb_ - 87.5) < 0.1
    view.append((f"회랑 난간 눈 {mb_:.1f}° — 큰 창 셋" + ("" if strict else "(참고)"), n_vis, n_all, n_vis >= 0.8 * n_all or not strict))

# 홀로 선 기둥 0(main 12-03 — 사용자 「없어야 되는 기둥」): 홀 가운데 → 벽 기둥 앞면 안(r 19.3) 수평 선, 높이 4 · 6 m, 1° 마다.
# 큰 계단(0 → 9 m)이 그 높이를 지나는 방위만 뺀다. 맞은 구조물이 r 19.3 안이면 홀 안에 선 것
free = []
for zz in (4.0, 6.0):
    for bb in range(0, 360):
        lo_g, hi_g = sorted((g_bot, g_top))
        gz = P.MEZZ_Z * (g_bot - bb) / (g_bot - g_top) if lo_g <= bb <= hi_g else None
        if gz is not None and gz - (P.STAIR_MASS["soffit"] + P.STAIR_MASS["stringer_drop"] + 0.15) <= zz <= gz + RAIL_H_CHECK:   # 계단 덩어리(밑면 · 옆판) 아래까지
            continue
        s_, e_ = V(*pol(2.0, bb, zz)), V(*pol(19.3, bb, zz))
        skip = list(ignore + DISC)
        for _ in range(4):
            hit = unreal.SystemLibrary.line_trace_single(world, s_, e_, CH, True, skip, unreal.DrawDebugTrace.NONE, True)
            t_ = hit.to_tuple() if hit else None
            if not (t_ and t_[0]):
                break
            if not is_struct(t_[9]):
                skip.append(t_[9])
                continue
            free.append((zz, bb, round(math.hypot(t_[4].x, t_[4].y) / 100, 2), t_[9].get_actor_label()))
            break
view.append(("홀로 선 기둥(홀 가운데 → r 19.3, 4 · 6 m 높이 선에 걸린 구조물)", len(free), 0, not free))
unreal.log(f"T3VIEW 눈 {tuple(round(v, 2) for v in EYE)}")
for name, a_, b_, ok in view:
    unreal.log(f"T3VIEW {'PASS' if ok else 'FAIL'} {name} {a_}/{b_}")
for row in free[:12]:
    unreal.log(f"T3VIEW 홀 안 구조물 높이 {row[0]} 방위 {row[1]} r {row[2]} {row[3]}")
for row in low[:12]:
    unreal.log(f"T3VIEW 낮은 것 피치 {row[0]} 방위 {row[1]} 높이 {row[2]} {row[3]}")
for lab, n in SKIPPED.items():
    unreal.log(f"T3VIEW 구조물 아님 건너뜀 {lab} {n}")

os.makedirs(os.path.join(ROOT, "Saved", "QA"), exist_ok=True)
out = os.path.join(ROOT, "Saved", "QA", "tower3_walk.md")
with open(out, "w", encoding="utf-8") as f:
    f.write("| 길 | 점 | 바닥 못 찾음 | 가장 큰 디딤(cm) | 가장 큰 경사(°) | 캡슐 막힘 | 막힌 곳 | 바닥으로 맞은 충돌(점 수) | 판정 |\n|---|---|---|---|---|---|---|---|---|\n")
    for r in rows:
        f.write(f"| {r[0]} | {r[1]} | {r[2]} | {r[3]:.0f} | {r[4]:.1f} | {r[5]} | {r[6]} | {r[8]} | {'PASS' if r[7] else 'FAIL'} |\n")
    f.write("\n| 가장자리 | 잰 곳 | 막힘 | 뚫린 방위 | 판정 |\n|---|---|---|---|---|\n")
    for name, n_all, n_hit, holes in edges:
        f.write(f"| {name} | {n_all} | {n_hit} | {holes} | {'PASS' if n_hit == n_all else 'FAIL'} |\n")
    f.write("\n| 게임 자리 | 층(m) | 자리 | 설 자리 · 까닭 | 판정 |\n|---|---|---|---|---|\n")
    for row in spot_rows:
        f.write(f"| {row[0]} | {row[1]} | {row[2]} | {row[3]} | {'PASS' if row[4] else 'FAIL'} |\n")
    f.write("\n| 정문 첫 장면(계단 꼭대기 눈높이) | 보임 | 전체 | 판정 |\n|---|---|---|---|\n")
    for name, a_, b_, ok in view:
        f.write(f"| {name} | {a_} | {b_} | {'PASS' if ok else 'FAIL'} |\n")
    for row in free[:12]:
        f.write(f"\n- 홀 안 구조물: 높이 {row[0]} m 방위 {row[1]}° r {row[2]} {row[3]}")
    for row in low[:12]:
        f.write(f"\n- 낮은 것: 피치 {row[0]}° 방위 {row[1]}° 높이 {row[2]} m {row[3]}")
    for lab, n in SKIPPED.items():
        f.write(f"\n- 구조물 아님(가림으로 안 셈): {lab} — 선 {n} 개")
for r in rows:
    unreal.log(f"T3WALK {'PASS' if r[7] else 'FAIL'} {r[0]} 점 {r[1]} 못찾음 {r[2]} 디딤 {r[3]:.0f} 경사 {r[4]:.1f} 막힘 {r[5]} {r[6]} | 맞음 {r[8]}")
edge_fail = sum(1 for e in edges if e[1] != e[2])
for name, n_all, n_hit, holes in edges:
    unreal.log(f"T3WALK 난간 {'PASS' if n_hit == n_all else 'FAIL'} {name} {n_hit}/{n_all} 뚫림 {holes}")
unreal.log(f"T3WALK 합계 길 {len(rows)} 중 실패 {fails} · 난간 {len(edges)} 중 실패 {edge_fail} → {out}")
