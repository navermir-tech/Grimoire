# 큰길에서 길손의 돌무더기가 보이나 — 큰길 점마다 눈높이에서 돌무더기 · 깃발로 시선을 쏘아 무엇이 가리는지 이름으로 찾는다(맵 저장 없음).
#
#   powershell -File Scripts\LevelDesign\run_probe.ps1 -Script tower_poi_sight.py -Name sight     (결과 Saved/TowerPoi/sight.json · sight.log)
#
# 두 가지로 본다(12-12 메인 「큰길에서 돌무더기가 안 보인다 — 나무 줄기 · 덤불에 가려」):
#   ① 선 트레이스(Visibility, 복합 충돌) — 땅 · 충돌 있는 줄기 · 소품
#   ② 인스턴스 상자 — 폴리지 · 인스턴스 메시는 잎 · 덤불에 충돌이 없어 ①이 지나친다. 높이 80 cm 넘는 인스턴스의 월드 상자(메시 경계 × 변환,
#      잎 덩이는 가장자리가 성기니 가로를 0.7 배로 줄임)를 시선 선분과 맞대 본다.
# 가린 것을 「무엇(메시) · 어디(인스턴스 자리) · 누구 몫(폴리지 타입 폴더)」으로 모아, 가린 시선 수가 많은 차례로 적는다.
import json
import math
import os
import sys

sys.dont_write_bytecode = True
import unreal  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
OUT = os.path.join(ROOT, "Saved", "TowerPoi", "sight.json")
MAP_PATH = "/Game/Grimoire/Maps/L_OpenBeta"

CAIRN = (20500.0, 7500.0)                           # 돌무더기 곳 가운데(월드 cm) — tower_poi.json Poi_Yard_Cairn
ROAD = [(16500.0, 4000.0), (24500.0, 1500.0)]       # 큰길 한 토막(배치 (1040, 545) → (1015, 625))
EYE = (170.0, 260.0)                                 # 서서 본 눈 · 3인칭 카메라 높이
TARGETS = [("돌 80", 0, 0, 80), ("돌 150", 0, 0, 150), ("돌 꼭대기", 0, 0, 210), ("깃발", -45, 0, 560)]
STEP = 400.0
EXTRA = [("고정 카메라 1_road", 19230.0, 3360.0, 3110.0)]
BOX = (15500.0, 25500.0, 500.0, 9000.0)              # 살필 땅(x0, x1, y0, y1)


def log(msg):
    unreal.log(f"tower_poi_sight: {msg}")


if not unreal.EditorLoadingAndSavingUtils.load_map(MAP_PATH):
    raise RuntimeError(f"맵을 열지 못했다: {MAP_PATH}")
world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
wpbl = unreal.WorldPartitionBlueprintLibrary
descs = wpbl.get_actor_descs()
descs = descs[1] if isinstance(descs, tuple) else descs
wpbl.load_actors([d.guid for d in descs])
log(f"액터 설명 {len(descs)} 개 불러옴")


def ground_at(x, y):
    hits = unreal.SystemLibrary.line_trace_multi(world, unreal.Vector(x, y, 40000), unreal.Vector(x, y, -20000),
                                                 unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, True, [], unreal.DrawDebugTrace.NONE, True)
    for hit in hits or []:
        t = hit.to_tuple()
        if t[9] and "Landscape" in t[9].get_class().get_name():
            return t[4].z
    return None


g_cairn = ground_at(*CAIRN)
# 돌무더기 메시는 메시 요(−139°) 기준 깃대가 뒤(−X)쪽 — 월드로 돌린다
yaw = math.radians(-138.8)


def target_world(lx, ly, h):
    return (CAIRN[0] + lx * math.cos(yaw) - ly * math.sin(yaw), CAIRN[1] + lx * math.sin(yaw) + ly * math.cos(yaw), g_cairn + h)


# ── 시선을 쏠 자리: 큰길 위 4 m 마다(돌무더기에서 100 m 안) + 고정 카메라 ──
eyes = []
(ax, ay), (bx, by) = ROAD
L = math.hypot(bx - ax, by - ay)
for k in range(int(L // STEP) + 1):
    x, y = ax + (bx - ax) * k * STEP / L, ay + (by - ay) * k * STEP / L
    if math.hypot(x - CAIRN[0], y - CAIRN[1]) > 10000:
        continue
    g = ground_at(x, y)
    if g is None:
        continue
    for h in EYE:
        eyes.append((f"길 {k * STEP / 100:.0f} m · 눈 {h:.0f}", x, y, g + h))
for name, x, y, z in EXTRA:
    eyes.append((name, x, y, z))
log(f"돌무더기 땅 {g_cairn:.0f} · 시선 자리 {len(eyes)}")

# ── 인스턴스 상자(폴리지 · 인스턴스 메시) ──
boxes = []
for actor in unreal.GameplayStatics.get_all_actors_of_class(world, unreal.Actor):
    for comp in actor.get_components_by_class(unreal.InstancedStaticMeshComponent):
        mesh = comp.get_editor_property("static_mesh")
        if not mesh:
            continue
        bb = mesh.get_bounding_box()
        mn, mx = bb.min, bb.max
        if (mx.z - mn.z) < 40.0:
            continue
        n = comp.get_instance_count()
        for i in range(n):
            tr = comp.get_instance_transform(i, True)
            tr = tr[1] if isinstance(tr, tuple) else tr
            p = tr.translation
            if not (BOX[0] < p.x < BOX[1] and BOX[2] < p.y < BOX[3]):
                continue
            s = tr.scale3d
            h = (mx.z - mn.z) * s.z
            if h < 80.0:
                continue
            cx, cy = (mn.x + mx.x) / 2, (mn.y + mx.y) / 2
            rad = max(mx.x - mn.x, mx.y - mn.y) / 2 * max(s.x, s.y) * 0.7
            wc = tr.transform_location(unreal.Vector(cx, cy, 0))
            boxes.append({"mesh": mesh.get_name(), "actor": actor.get_actor_label(), "component": comp.get_name(),
                          "index": i, "at": [round(p.x), round(p.y), round(p.z)], "height": round(h), "radius": round(rad),
                          "c": (wc.x, wc.y), "z0": p.z + mn.z * s.z, "z1": p.z + mx.z * s.z})
# 따로 선 액터(이 갈래 소품 · 키트 · 나무 액터)도 경계 상자로
for actor in unreal.GameplayStatics.get_all_actors_of_class(world, unreal.StaticMeshActor):
    o, e = actor.get_actor_bounds(False)
    if not (BOX[0] < o.x < BOX[1] and BOX[2] < o.y < BOX[3]) or e.z * 2 < 80.0:
        continue
    if "Cairn_Cairn" in actor.get_actor_label():
        continue
    boxes.append({"mesh": actor.get_actor_label(), "actor": actor.get_actor_label(), "component": "actor", "index": -1,
                  "at": [round(o.x), round(o.y), round(o.z - e.z)], "height": round(e.z * 2), "radius": round(max(e.x, e.y) * 0.8),
                  "c": (o.x, o.y), "z0": o.z - e.z, "z1": o.z + e.z})
log(f"살필 상자 {len(boxes)}")


def seg_hits_cyl(p0, p1, b):
    # 선분과 세로 원기둥(가운데 c · 반지름 · z0~z1)
    (x0, y0, z0), (x1, y1, z1) = p0, p1
    dx, dy = x1 - x0, y1 - y0
    fx, fy = x0 - b["c"][0], y0 - b["c"][1]
    a = dx * dx + dy * dy
    if a < 1e-6:
        return None
    t = max(0.0, min(1.0, -(fx * dx + fy * dy) / a))
    px, py = fx + dx * t, fy + dy * t
    if px * px + py * py > b["radius"] ** 2:
        return None
    z = z0 + (z1 - z0) * t
    if t > 0.97 or not (b["z0"] <= z <= b["z1"]):
        return None
    return t


blockers = {}
rows = []
for name, x, y, z in eyes:
    row = {"eye": name, "at": [round(x), round(y), round(z)], "dist_m": round(math.hypot(x - CAIRN[0], y - CAIRN[1]) / 100), "targets": {}}
    for tname, lx, ly, h in TARGETS:
        tx, ty, tz = target_world(lx, ly, h)
        hits = unreal.SystemLibrary.line_trace_multi(world, unreal.Vector(x, y, z), unreal.Vector(tx, ty, tz),
                                                     unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, True, [], unreal.DrawDebugTrace.NONE, True)
        why = []
        for hit in hits or []:
            t = hit.to_tuple()
            a = t[9]
            lab = a.get_actor_label() if a else "?"
            if "Cairn_Cairn" in lab:
                break
            key = "땅" if (a and "Landscape" in a.get_class().get_name()) else f"충돌 {lab} · {t[10].get_name() if t[10] else ''}"
            why.append(key)
        for b in boxes:
            if seg_hits_cyl((x, y, z), (tx, ty, tz), b) is not None:
                why.append(f"{b['mesh']} @({b['at'][0]}, {b['at'][1]}) h{b['height']} [{b['actor']}]")
        why = sorted(set(why))
        row["targets"][tname] = why
        for w in why:
            blockers.setdefault(w, set()).add(f"{name}/{tname}")
    rows.append(row)
    vis = [k for k, v in row["targets"].items() if not v]
    log(f"{name} ({row['dist_m']} m): 보임 {vis or '없음'} · 가림 {[(k, v[:3]) for k, v in row['targets'].items() if v]}")

top = sorted(blockers.items(), key=lambda kv: -len(kv[1]))
log("가린 것(가린 시선 수 차례):")
for w, s in top[:30]:
    log(f"   {len(s):3d}  {w}")
json.dump({"rows": rows, "blockers": [{"what": w, "count": len(s)} for w, s in top]}, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
log(f"끝 — {OUT}")
