# 탑 앞마당 · 기단 둘레 「보이는 바닥」과 「밟히는 바닥」 높이 차(사용자 12-11 「앞마당 돌바닥 뚫고 걷던데」 — 15차 영상 · yard_feet 그림에서 엉덩이까지 묻힘).
#   UnrealEditor-Cmd.exe Grimoire.uproject -run=pythonscript -script="<경로>\Scripts\QA\check_yard_floor.py" -unattended -nop4 -nosplash -nullrhi
#   (문지기를 거쳐 띄운다 — Scripts/QA/unreal_gate.ps1). 맵은 저장하지 않는다(재기만).
# 명령줄 도구에서는 정적 메시 물리 선 쏘기가 맞지 않아(랜드스케이프만 맞는다 — 12-11 yard_collision_probe) 메시 삼각형으로 잰다:
#   보임 = 게임에서 보이는 메시(숨김 아님)의 위를 향한 삼각형 중 가장 높은 면 · 랜드스케이프 중 높은 쪽
#   밟힘 = 충돌이 켜진 메시(숨긴 충돌 전용 메시 포함 — 복잡 충돌은 삼각형 그대로, 단순 볼록 하나는 메시 윗면 최고점)
#          · 랜드스케이프 중 높은 쪽
# 차 = 보임 − 밟힘(+ 면 발이 돌 속에 묻힘, − 면 떠 보임). 높이 +4 m(월드 5200) 아래 면만 본다(지붕 · 위층 빼고).
# 결과: Saved/QA/yard_floor[_태그].md(표) · .json(칸마다). GRIM_YARD_FLOOR_TAG 로 전후 이름.
import json
import math
import os
from collections import defaultdict

import unreal

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
OUT = os.path.join(ROOT, "Saved", "QA")
MAP = "/Game/Grimoire/Maps/L_OpenBeta"
TAG = os.environ.get("GRIM_YARD_FLOOR_TAG", "")
CELL = 50.0
X0, X1, Y0, Y1 = -3600.0, 6600.0, -3600.0, 3600.0
Z_CAP = 5200.0
NX, NY = int((X1 - X0) / CELL), int((Y1 - Y0) / CELL)


def log(msg):
    unreal.log(f"check_yard_floor: {msg}")


if not unreal.EditorLoadingAndSavingUtils.load_map(MAP):
    raise RuntimeError("맵을 못 열었다")
world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
wpbl = unreal.WorldPartitionBlueprintLibrary
descs = wpbl.get_actor_descs()
descs = descs[1] if isinstance(descs, tuple) else descs
wpbl.load_actors([d.guid for d in descs])
actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors()

vis = {}       # (i, j) → (z, 라벨)
walk = {}


def put(grid, i, j, z, lab):
    k = (i, j)
    if k not in grid or z > grid[k][0]:
        grid[k] = (z, lab)


def raster(a, mesh, grids):
    tf = a.get_actor_transform()
    lab = a.get_actor_label()
    ntri = 0
    for s in range(mesh.get_num_sections(0)):
        sec = unreal.ProceduralMeshLibrary.get_section_from_static_mesh(mesh, 0, s)
        verts, tris = sec[0], sec[1]
        wv = [tf.transform_location(v) for v in verts]
        for t in range(0, len(tris), 3):
            p0, p1, p2 = wv[tris[t]], wv[tris[t + 1]], wv[tris[t + 2]]
            ux, uy, uz = p1.x - p0.x, p1.y - p0.y, p1.z - p0.z
            vx, vy, vz = p2.x - p0.x, p2.y - p0.y, p2.z - p0.z
            nz = ux * vy - uy * vx
            nl = math.sqrt((uy * vz - uz * vy) ** 2 + (uz * vx - ux * vz) ** 2 + nz * nz) or 1.0
            if abs(nz) / nl < 0.4 or min(p0.z, p1.z, p2.z) > Z_CAP:      # 위(또는 아래)를 향한 면만 — 감김 방향은 메시마다 달라 절댓값
                continue
            ntri += 1
            i0, i1 = int((min(p0.x, p1.x, p2.x) - X0) / CELL), int((max(p0.x, p1.x, p2.x) - X0) / CELL)
            j0, j1 = int((min(p0.y, p1.y, p2.y) - Y0) / CELL), int((max(p0.y, p1.y, p2.y) - Y0) / CELL)
            if i1 < 0 or j1 < 0 or i0 >= NX or j0 >= NY:
                continue
            d = ux * vy - uy * vx
            if abs(d) < 1e-6:
                continue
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
                    if z > Z_CAP:
                        continue
                    for g in grids:
                        put(g, i, j, z, lab)
    return ntri


seen = []
for a in actors:
    if not isinstance(a, unreal.StaticMeshActor):
        continue
    c = a.static_mesh_component
    mesh = c.get_editor_property("static_mesh")
    if mesh is None:
        continue
    l = a.get_actor_location()
    if not (X0 - 3000 < l.x < X1 + 3000 and Y0 - 3000 < l.y < Y1 + 3000) or l.z > Z_CAP + 2000:
        continue
    name = mesh.get_name()
    if name.startswith(("SM_Grass", "SM_Flower")):
        continue
    hidden = a.get_editor_property("hidden") or c.get_editor_property("hidden_in_game") or not c.is_visible()
    coll = "NO_COLLISION" not in str(c.get_collision_enabled())
    body = mesh.get_editor_property("body_setup")
    flag = str(body.get_editor_property("collision_trace_flag")) if body else ""
    exact = "COMPLEX_AS_SIMPLE" in flag or name in ("Cube", "Cylinder")        # 엔진 기본 도형은 단순 충돌(상자 · 원기둥)이 메시 그대로 — 기울인 경사판도 면 그대로
    grids = ([] if hidden else [vis]) + ([walk] if coll and exact else [])
    simple_top = coll and not exact           # 단순 볼록 하나 — 윗면 최고점 평면(아래에서 따로)
    if not grids and not simple_top:
        continue
    if simple_top:
        tmp = {}
        n = raster(a, mesh, grids + [tmp])
        if tmp:
            top = max(z for z, _ in tmp.values())
            for k in tmp:
                put(walk, k[0], k[1], top, a.get_actor_label() + "(볼록)")
    else:
        n = raster(a, mesh, grids)
    seen.append(f"{a.get_actor_label()}[{name}] 숨김 {hidden} 충돌 {coll} {flag.split('.')[-1][:24]} 삼각형 {n}")
for s in seen:
    log(s)


def land_z(x, y):
    h = unreal.SystemLibrary.line_trace_single_by_profile(world, unreal.Vector(x, y, 12000), unreal.Vector(x, y, 2000), "Pawn", False, [], unreal.DrawDebugTrace.NONE, True)
    t = h.to_tuple() if h else None
    return t[4].z if t and t[0] else None


def disc(prefix):
    for a in actors:
        if a.get_actor_label().startswith(prefix) and isinstance(a, unreal.StaticMeshActor):
            l = a.get_actor_location()
            e = a.static_mesh_component.get_editor_property("static_mesh").get_bounds().box_extent
            return (l.x, l.y, max(e.x, e.y) * a.get_actor_scale3d().x)
    return None


court, plaza = disc("TA_Tower_Court"), disc("TowerSurround_Plaza")
log(f"옛 마당판 {court} · 광장 {plaza}")


def zone(x, y):
    r = math.hypot(x, y)
    if court and math.hypot(x - court[0], y - court[1]) < court[2]:
        return "옛 마당판(TA_Tower_Court)"
    if plaza and math.hypot(x - plaza[0], y - plaza[1]) < plaza[2]:
        return "광장(SM_Tower2_Plaza)"
    b = math.degrees(math.atan2(y, x))
    if 1700 <= r <= 3400 and abs(b) <= 12:
        return "정문 계단 · 문 앞"
    if 2000 <= r <= 3400:
        return "기단 둘레(r 20~34 m)"
    return None


rows, zones = [], defaultdict(list)
for i in range(NX):
    x = X0 + (i + 0.5) * CELL
    for j in range(NY):
        y = Y0 + (j + 0.5) * CELL
        zn = zone(x, y)
        if not zn:
            continue
        lz = land_z(x, y)
        if lz is None:
            continue
        vz, vl = vis.get((i, j), (-1e9, ""))
        wz, wl = walk.get((i, j), (-1e9, ""))
        v_on = vl if vz > lz + 1 else "랜드스케이프"
        w_on = wl if wz > lz + 1 else "랜드스케이프"
        vz, wz = max(vz, lz), max(wz, lz)
        r = {"zone": zn, "x": round(x), "y": round(y), "land": round(lz, 1), "vis_z": round(vz, 1), "walk_z": round(wz, 1), "diff": round(vz - wz, 1), "vis_on": v_on, "walk_on": w_on}
        rows.append(r)
        zones[zn].append(r)
os.makedirs(OUT, exist_ok=True)
tag = f"_{TAG}" if TAG else ""
json.dump(rows, open(os.path.join(OUT, f"yard_floor{tag}.json"), "w", encoding="utf-8"), ensure_ascii=False)
lines = [f"# 보이는 바닥 − 밟히는 바닥(cm, 50 cm 칸){' — ' + TAG if TAG else ''}", "",
         "| 구역 | 칸 | 평균 차 | 가장 큰 차 | > 10 cm 묻힘 | > 25 cm 묻힘 | < −10 cm 뜸 | 어긋난 칸: 보이는 면 → 밟는 면(많은 순) |", "|---|---|---|---|---|---|---|---|"]
for zn in ("옛 마당판(TA_Tower_Court)", "광장(SM_Tower2_Plaza)", "정문 계단 · 문 앞", "기단 둘레(r 20~34 m)"):
    zs = zones.get(zn, [])
    if not zs:
        continue
    ds = [r["diff"] for r in zs]
    bad = defaultdict(int)
    for r in zs:
        if abs(r["diff"]) > 10:
            bad[f"{r['vis_on']} → {r['walk_on']}"] += 1
    top = ", ".join(f"{k} {v}" for k, v in sorted(bad.items(), key=lambda kv: -kv[1])[:3])
    lines.append(f"| {zn} | {len(zs)} | {sum(ds) / len(ds):.1f} | {max(ds):.1f} | {sum(d > 10 for d in ds)} | {sum(d > 25 for d in ds)} | {sum(d < -10 for d in ds)} | {top} |")
open(os.path.join(OUT, f"yard_floor{tag}.md"), "w", encoding="utf-8").write("\n".join(lines) + "\n")
for line in lines[2:]:
    log(line)
log("끝(맵 저장 안 함)")
