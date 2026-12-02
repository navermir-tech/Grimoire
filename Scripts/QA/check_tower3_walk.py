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
# 다 안: 땅 → 정문 계단 18 단 → 문턱 단(+1.5) → 대홀로 내려가는 계단 → 대홀 바닥
paths.append(("정문 계단 → 문턱 단 → 대홀", line_path((x_far, 0, g), (x_foot + 0.1, 0, g)) + line_path((x_foot, 0, g + st["rise"] / 2), (P.BASE_R + 0.2, 0, sill))
              + line_path((P.BASE_R + 0.2, 0, sill), (en["r0"] + 0.1, 0, sill)) + line_path((en["r0"], 0, sill - 0.125), (x_low, 0, 0.125))
              + line_path((x_low - 0.1, 0, 0.0), (14.0, 0, 0.0))))
rm = P.hall_stair_rmid()
(b1n, b1_bot, b1_top, *_), (f1n, f1_bot, f1_top, *_), (m1n, m1_bot, m1_top, *_) = P.hall_flights()
hub = (f1_bot + b1_top) / 2
mz, bt = P.MEZZ_Z, P.BASE_TOP
mb = sum(P.MEZZ_BRIDGE) / 2
wk = sum(P.MEZZ_WALK_R) / 2
paths.append(("대홀 둘레(r 15) → 0 m 갈림", arc_path(15.0, 20, hub, 0, 0) + line_path(pol(15.0, hub, 0), pol(rm, hub, 0))))
paths.append(("대홀 둘레 한 바퀴(r 15 — 큰 창 앞까지)", arc_path(15.0, 20, 340, 0, 0)))
paths.append(("대홀 계단 0 → 9 m", arc_path(rm, f1_bot - 1, f1_top, 0, mz) + arc_path(rm, f1_top, mb, mz, mz)))
paths.append(("9 m 공중 다리 → 바깥벽 회랑", line_path(pol(rm, mb, mz), pol(wk, mb, mz)) + arc_path(wk, mb, P.WINDOW_BAY[0] - 2, mz, mz)))
paths.append(("9 m 회랑 서쪽(정문 위 → 서고 회랑)", arc_path(wk, mb, P.WINDOW_BAY[1] + 2 - 360, mz, mz)))
for r in P.MEZZ_ROOMS:
    paths.append((f"중이층 문 · {r['ko']}", line_path(pol(wk, r["door"], mz), pol(sum(P.MEZZ_ROOM_R) / 2, r["door"], mz))))
paths.append(("대홀 계단 9 → 18 m", arc_path(rm, mb, m1_bot, mz, mz) + arc_path(rm, m1_bot, m1_top, mz, bt) + arc_path(rm, m1_top, m1_top - 8, bt, bt)))
paths.append(("18 m 거실(둥근 구멍 둘레) → 우물 계단참", arc_path(rm, m1_top - 8, -360.0, bt, bt) + line_path(pol(rm, 0, bt), pol(3.85, 0, bt))))
for b in P.TERRACE_DOORS:
    paths.append((f"18 m 테라스 문 {b:.0f}°", line_path(pol(10.0, b, bt), pol(16.0, b, bt))))
paths.append(("18 m 거실 → 망루", line_path(pol(10.0, P.BARTIZAN["bearing"], bt), pol(P.SHAFT_R + P.BARTIZAN["r"] - 0.6, P.BARTIZAN["bearing"], bt))))
paths.append(("18 m 테라스 한 바퀴(r 20)", arc_path(20.0, 0, 359, bt, bt)))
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
paths.append(("지하 1층 계단 홀 한 바퀴(r 7.6)", arc_path(7.6, 0, 360, P.B1_Z, P.B1_Z)))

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
edges.append(edge_check(f"{P.BASE_TOP:.0f} m 거실 둥근 구멍 둘레", rm, P.OCULUS_R - 1.0, P.BASE_TOP, 0, 355, gaps=[(-9.0, 9.0), (m1_top - 2, m1_top + 22)]))
edges.append(edge_check(f"{P.MEZZ_Z:.0f} m 바깥벽 회랑 홀 쪽 난간", wk, P.MEZZ_WALK_R[0] - 1.0, P.MEZZ_Z, P.WINDOW_BAY[1] + 2, P.WINDOW_BAY[0] + 358, gaps=[(P.MEZZ_BRIDGE[0] - 1, P.MEZZ_BRIDGE[1] + 1)]))
edges.append(edge_check("대홀 계단 안쪽(0 → 9)", rm, P.HALL_STAIR_R[0] - 0.4, 0.0, f1_top + 2, f1_bot - 2, step=4.0, zf=lambda b: P.MEZZ_Z * (f1_bot - b) / (f1_bot - f1_top)))
edges.append(edge_check("대홀 계단 바깥쪽(0 → 9, 기둥 고리 쪽)", rm, 11.4, 0.0, f1_top + 2, f1_bot - 2, step=4.0, zf=lambda b: P.MEZZ_Z * (f1_bot - b) / (f1_bot - f1_top)))
edges.append(edge_check("대홀 계단 안쪽(9 → 18)", rm, P.HALL_STAIR_R[0] - 0.4, 0.0, m1_top + 2, m1_bot - 2, step=4.0, zf=lambda b: P.MEZZ_Z + (P.BASE_TOP - P.MEZZ_Z) * (m1_bot - b) / (m1_bot - m1_top)))
_fl = P.well_flights()[2]
edges.append(edge_check(f"우물 계단 우물 쪽({_fl[0]:.0f} → {_fl[1]:.0f})", wr, 2.6, 0.0, _fl[2] + 4, _fl[3] - 4, step=6.0, zf=lambda b: _fl[0] + (_fl[1] - _fl[0]) * (b - _fl[2]) / (_fl[3] - _fl[2])))
edges.append(edge_check("지하 1층 구멍 둘레(대홀 바닥)", P.HALL_STAIR_R[0] - 0.4, rm, 0.0, b1_top + 2, b1_bot - 2, step=4.0))
sb = P.STUDY_BALCONY
_zs = P.LEVEL_Z[sb["level"]]
edges.append(edge_check(f"{_zs:.0f} m 서재 발코니", P.r_out(_zs) + 0.6, P.r_out(_zs) + sb["depth"] + 0.6, _zs, sb["bearing"] - 3, sb["bearing"] + 3, step=3.0))

os.makedirs(os.path.join(ROOT, "Saved", "QA"), exist_ok=True)
out = os.path.join(ROOT, "Saved", "QA", "tower3_walk.md")
with open(out, "w", encoding="utf-8") as f:
    f.write("| 길 | 점 | 바닥 못 찾음 | 가장 큰 디딤(cm) | 가장 큰 경사(°) | 캡슐 막힘 | 막힌 곳 | 바닥으로 맞은 충돌(점 수) | 판정 |\n|---|---|---|---|---|---|---|---|---|\n")
    for r in rows:
        f.write(f"| {r[0]} | {r[1]} | {r[2]} | {r[3]:.0f} | {r[4]:.1f} | {r[5]} | {r[6]} | {r[8]} | {'PASS' if r[7] else 'FAIL'} |\n")
    f.write("\n| 가장자리 | 잰 곳 | 막힘 | 뚫린 방위 | 판정 |\n|---|---|---|---|---|\n")
    for name, n_all, n_hit, holes in edges:
        f.write(f"| {name} | {n_all} | {n_hit} | {holes} | {'PASS' if n_hit == n_all else 'FAIL'} |\n")
for r in rows:
    unreal.log(f"T3WALK {'PASS' if r[7] else 'FAIL'} {r[0]} 점 {r[1]} 못찾음 {r[2]} 디딤 {r[3]:.0f} 경사 {r[4]:.1f} 막힘 {r[5]} {r[6]} | 맞음 {r[8]}")
edge_fail = sum(1 for e in edges if e[1] != e[2])
for name, n_all, n_hit, holes in edges:
    unreal.log(f"T3WALK 난간 {'PASS' if n_hit == n_all else 'FAIL'} {name} {n_hit}/{n_all} 뚫림 {holes}")
unreal.log(f"T3WALK 합계 길 {len(rows)} 중 실패 {fails} · 난간 {len(edges)} 중 실패 {edge_fail} → {out}")
