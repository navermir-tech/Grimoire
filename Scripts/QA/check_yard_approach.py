# 탑 앞마당 「밖에서 올라서기」 — 원판 · 광장 둘레 8 방위 + 큰길 축에서 걸어 들어와 안쪽 점에 닿는가(12-11 16차가 놓친 꼴: 원판 북쪽 테 90 cm 턱).
#   UnrealEditor-Cmd.exe Grimoire.uproject -run=pythonscript -script="<경로>\Scripts\QA\check_yard_approach.py" -unattended -nop4 -nosplash -nullrhi
# 밟는 높이 = 충돌이 켜진 정적 메시 삼각형(복잡 충돌 · 엔진 기본 도형은 면 그대로, 단순 볼록은 윗면 최고점)을 10 cm 칸에 깐 가장 높은 면과
#   랜드스케이프(선 쏘기) 중 높은 쪽 — 명령줄 도구에서는 정적 메시 물리 선 쏘기가 맞지 않아(check_yard_floor.py 와 같은 까닭, 17차 첫 판이
#   랜드스케이프만 재 다 PASS 로 나왔다) 삼각형으로 잰다. 폴리지 인스턴스(나무 · 바위)는 넣지 않는다 — 둘러보기 막힘으로 본다.
# 줄마다 바깥 점 → 안쪽 점을 10 cm 씩: 오르는 턱 > 45 cm(캐릭터 걸음 한도 MaxStepHeight)면 「턱」, 줄에 수직으로 ±1 m 를 10 cm 씩 재어
# 발 높이 ±45 cm 안으로 이어진 폭 < 80 cm(캡슐 지름 + 여유)면 「끼임」. 문(GRIM_APPROACH_TAG)별 표 Saved/QA/yard_approach_<태그>.md · .json. 맵 저장 없음.
# 판정: 「열린 줄」(큰길 축 · 계단 · 화단 사이 틈 · 정문 쪽)은 턱 · 끼임 0 이어야 PASS. 나머지 방위는 막힌 것이 설계(화단 · 축대 = 돌아가는 턱)면 기록만.
import json
import math
import os

import unreal

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
OUT = os.path.join(ROOT, "Saved", "QA")
TAG = os.environ.get("GRIM_APPROACH_TAG", "")
STEP_MAX, PINCH_MIN = 45.0, 80.0
COURT = (4160.0, 0.0)
PLAZA = (3595.0, 479.0)


def log(msg):
    unreal.log(f"yard_approach: {msg}")


unreal.EditorLoadingAndSavingUtils.load_map("/Game/Grimoire/Maps/L_OpenBeta")
wpbl = unreal.WorldPartitionBlueprintLibrary
descs = wpbl.get_actor_descs()
descs = descs[1] if isinstance(descs, tuple) else descs
wpbl.load_actors([d.guid for d in descs])
world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()


CELL = 10.0
X0, X1, Y0, Y1 = 1800.0, 7800.0, -1800.0, 2200.0
Z_CAP = 5200.0                                  # 지붕 · 위층 빼고(check_yard_floor 와 같음)
NX, NY = int((X1 - X0) / CELL), int((Y1 - Y0) / CELL)
walk = {}


def put(i, j, z, lab):
    k = (i, j)
    if k not in walk or z > walk[k][0]:
        walk[k] = (z, lab)


def raster(a, mesh, sink):
    tf = a.get_actor_transform()
    lab = a.get_actor_label()
    n = 0
    for sec_i in range(mesh.get_num_sections(0)):
        sec = unreal.ProceduralMeshLibrary.get_section_from_static_mesh(mesh, 0, sec_i)
        verts, tris = sec[0], sec[1]
        wv = [tf.transform_location(v) for v in verts]
        for t in range(0, len(tris), 3):
            p0, p1, p2 = wv[tris[t]], wv[tris[t + 1]], wv[tris[t + 2]]
            ux, uy, uz = p1.x - p0.x, p1.y - p0.y, p1.z - p0.z
            vx, vy, vz = p2.x - p0.x, p2.y - p0.y, p2.z - p0.z
            d = ux * vy - uy * vx
            nl = math.sqrt((uy * vz - uz * vy) ** 2 + (uz * vx - ux * vz) ** 2 + d * d) or 1.0
            if abs(d) / nl < 0.4 or abs(d) < 1e-6 or min(p0.z, p1.z, p2.z) > Z_CAP:
                continue
            i0, i1 = int((min(p0.x, p1.x, p2.x) - X0) / CELL), int((max(p0.x, p1.x, p2.x) - X0) / CELL)
            j0, j1 = int((min(p0.y, p1.y, p2.y) - Y0) / CELL), int((max(p0.y, p1.y, p2.y) - Y0) / CELL)
            if i1 < 0 or j1 < 0 or i0 >= NX or j0 >= NY:
                continue
            n += 1
            for i in range(max(0, i0), min(NX - 1, i1) + 1):
                cx = X0 + (i + 0.5) * CELL
                for j in range(max(0, j0), min(NY - 1, j1) + 1):
                    cy = Y0 + (j + 0.5) * CELL
                    wx, wy = cx - p0.x, cy - p0.y
                    b1 = (wx * vy - wy * vx) / d
                    b2 = (ux * wy - uy * wx) / d
                    if b1 < -1e-4 or b2 < -1e-4 or b1 + b2 > 1.0001:
                        continue
                    z = p0.z + b1 * uz + b2 * vz
                    if z <= Z_CAP:
                        sink(i, j, z, lab)
    return n


n_act = 0
for a in unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors():
    if not isinstance(a, unreal.StaticMeshActor):
        continue
    c = a.static_mesh_component
    mesh = c.get_editor_property("static_mesh")
    if mesh is None or "NO_COLLISION" in str(c.get_collision_enabled()):
        continue
    l = a.get_actor_location()
    if not (X0 - 3000 < l.x < X1 + 3000 and Y0 - 3000 < l.y < Y1 + 3000) or l.z > Z_CAP + 2000:
        continue
    name = mesh.get_name()
    if name.startswith(("SM_Grass", "SM_Flower")):
        continue
    body = mesh.get_editor_property("body_setup")
    flag = str(body.get_editor_property("collision_trace_flag")) if body else ""
    if "COMPLEX_AS_SIMPLE" in flag or name in ("Cube", "Cylinder"):
        raster(a, mesh, put)
    else:                                       # 단순 볼록 하나 — 덮는 칸 모두 윗면 최고점
        tmp = {}
        raster(a, mesh, lambda i, j, z, lab: tmp.__setitem__((i, j), max(z, tmp.get((i, j), -1e9))))
        if tmp:
            zt = max(tmp.values())
            for (i, j) in tmp:
                put(i, j, zt, a.get_actor_label() + "(볼록)")
    n_act += 1
# 돌 사이 줄눈 메우기: 원판 · 판석 걷기 충돌은 보이는 메시 사본이라 돌 사이 줄눈(몇 cm)에 칸 가운데가 떨어지면 70 cm 밑 땅을 잰다
# (17차 둘째 판 — 큰길 축이 원판 r 5.6 m 에서 「턱 68 cm · 폭 10 cm」). 캡슐(지름 68 cm)은 줄눈을 건너므로, 빈 칸 양쪽 2 칸(20 cm) 안에
# 높이 차 20 cm 아래 면이 마주 있으면 그 높이로 메운다 — 30 cm 넘는 틈은 그대로 남는다.
fill = {}
for i in range(NX):
    for j in range(NY):
        if (i, j) in walk:
            continue
        for dx, dy in ((1, 0), (0, 1), (1, 1), (1, -1)):
            a = next((walk[(i + dx * k, j + dy * k)] for k in (1, 2) if (i + dx * k, j + dy * k) in walk), None)
            b = next((walk[(i - dx * k, j - dy * k)] for k in (1, 2) if (i - dx * k, j - dy * k) in walk), None)
            if a and b and abs(a[0] - b[0]) < 20.0:
                fill[(i, j)] = max(a, b)
                break
walk.update(fill)
log(f"충돌 메시 {n_act} · 칸 {len(walk)}(줄눈 메움 {len(fill)})")


def top(x, y):
    h = unreal.SystemLibrary.line_trace_single_by_profile(world, unreal.Vector(x, y, 12000), unreal.Vector(x, y, 2000), "Pawn", False, [], unreal.DrawDebugTrace.NONE, True)
    t = h.to_tuple() if h else None
    z, who = (t[4].z, "땅") if (t and t[0]) else (None, "")
    m = walk.get((int((x - X0) / CELL), int((y - Y0) / CELL)))
    if m and (z is None or m[0] > z):
        return m[0], m[1]
    return z, who


def ray(name, x0, y0, x1, y1, open_):
    L = math.hypot(x1 - x0, y1 - y0)
    ux, uy = (x1 - x0) / L, (y1 - y0) / L
    px, py = -uy, ux
    n = int(L / 10.0)
    prev, prev_who = None, ""
    worst_up, worst_at, pinch, pinch_at, steps_over, blocked_by = 0.0, None, 1e9, None, 0, ""
    reached = True
    for k in range(n + 1):
        x, y = x0 + ux * 10.0 * k, y0 + uy * 10.0 * k
        z, who = top(x, y)
        if z is None:
            continue
        if prev is not None:
            up = z - prev
            if up > worst_up:
                worst_up, worst_at = up, (round(x), round(y), round(z), who)
            if up > STEP_MAX:
                steps_over += 1
                if reached:
                    reached, blocked_by = False, f"{who or '?'} {up:.0f} cm @ ({x:.0f}, {y:.0f})"
        if k % 5 == 0:                       # 50 cm 마다 옆 폭
            w = 10.0
            for side in (-1, 1):
                for j in range(1, 11):
                    zz, _ = top(x + px * side * 10.0 * j, y + py * side * 10.0 * j)
                    if zz is None or abs(zz - z) > STEP_MAX:
                        break
                    w += 10.0
            if w < pinch:
                pinch, pinch_at = w, (round(x), round(y), round(z), who)
        prev, prev_who = z, who
    ok = (reached and pinch >= PINCH_MIN) if open_ else True
    return {"ray": name, "open": open_, "reached": reached, "blocked_by": blocked_by, "worst_up_cm": round(worst_up), "worst_at": worst_at,
            "min_width_cm": round(pinch), "pinch_at": pinch_at, "over_45": steps_over, "pass": ok}


rows = []
# 원판: 8 방위, 바깥 r 14 m → 안쪽 r 6 m. 열린 방위 = 계단(0 · 15 · 30) · 화단 사이 틈(±90) · 정문 쪽(180 — 탑 정문 계단과 이어짐)
OPEN_COURT = {0, 15, 30, 90, -90, 180}
for b in (0, 15, 30, 45, 90, 135, 180, -135, -90, -45):
    a = math.radians(b)
    cx, cy = COURT
    rows.append(ray(f"원판 {b:+d}°", cx + 1400 * math.cos(a), cy + 1400 * math.sin(a), cx + 600 * math.cos(a), cy + 600 * math.sin(a), b in OPEN_COURT))
# 큰길 축: Path_Main (9000, 400) → 정문 (1800, 0) 을 원판 가운데 앞 2 m 까지
rows.append(ray("큰길 축 → 원판", 7600.0, 322.0, COURT[0] + 200.0, 133.0, True))
# 광장: 8 방위, r 15 m → r 5 m (광장은 둘레가 땅과 붙어 다 열린 것으로 본다 — 꽃밭 · 헛간 쪽은 기록만)
for b in range(0, 360, 45):
    a = math.radians(b)
    cx, cy = PLAZA
    rows.append(ray(f"광장 {b}°", cx + 1500 * math.cos(a), cy + 1500 * math.sin(a), cx + 500 * math.cos(a), cy + 500 * math.sin(a), False))

os.makedirs(OUT, exist_ok=True)
tag = f"_{TAG}" if TAG else ""
json.dump(rows, open(os.path.join(OUT, f"yard_approach{tag}.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
lines = [f"# 앞마당 밖에서 올라서기{(' — ' + TAG) if TAG else ''}", "", "| 줄 | 열린 줄 | 닿음 | 막은 것 | 가장 큰 턱 cm | 가장 좁은 폭 cm | 판정 |", "|---|---|---|---|---|---|---|"]
for r in rows:
    lines.append(f"| {r['ray']} | {'○' if r['open'] else '—'} | {'○' if r['reached'] else '✕'} | {r['blocked_by']} | {r['worst_up_cm']} | {r['min_width_cm']} | {'PASS' if r['pass'] else 'FAIL'} |")
open(os.path.join(OUT, f"yard_approach{tag}.md"), "w", encoding="utf-8").write("\n".join(lines) + "\n")
fails = [r["ray"] for r in rows if not r["pass"]]
for r in rows:
    log(f"| {r['ray']} | 닿음 {r['reached']} | 턱 {r['worst_up_cm']} | 폭 {r['min_width_cm']} | {'PASS' if r['pass'] else 'FAIL'} | {r['blocked_by']}")
log(f"끝 — FAIL {len(fails)} {fails}")
