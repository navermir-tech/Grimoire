# 탑 문턱 한 바퀴에서 「막힘」이 난 자리에서 무엇이 막는지 이름으로 찾는다 — 맵은 바꾸지 않는다(저장 없음).
#
#   powershell -File Scripts\LevelDesign\run_probe.ps1     (문지기를 거쳐 커맨드렛 하나, 로그 Saved/TowerPoi/probe.log)
#
# 자리마다: 땅(랜드스케이프)에서 플레이어 캡슐(반지름 42 · 반높이 96 cm, 발 15 cm 띄움)을 막힌 쪽으로 4 m 쓸어(WorldStatic · WorldDynamic · PhysicsBody)
# 맞은 액터 · 컴포넌트 · 메시 · 콜리전 프로필 · 인스턴스(폴리지면 그 인스턴스 자리)를 적는다. 지나간 쪽도 같이 쓸어 견준다.
# 결과는 Saved/TowerPoi/probe.json 과 로그의 「tower_poi_probe:」 줄.
import json
import math
import os
import sys

sys.dont_write_bytecode = True
import unreal  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
OUT = os.path.join(ROOT, "Saved", "TowerPoi", "probe.json")
MAP_PATH = "/Game/Grimoire/Maps/L_OpenBeta"
RADIUS, HALF = 42.0, 96.0
LENGTH = 400.0

# (이름, 시작 x, y, 향하는 x, y) — 월드 cm. 12-09 2차 한 바퀴 로그의 막힌 자리 · 그때 가려던 점
PROBES = [
    ("제단 남동 — 막힘 1(126°)", 10662, 4391, 9901, 5427),
    ("제단 남동 — 막힘 2(131°)", 10662, 4391, 9176, 6271),
    ("제단 남동 — 막힘 3(149°)", 10662, 4391, 8854, 5459),
    ("제단 남동 — 지나감(141°)", 10662, 4391, 8886, 5841),
    ("제단 남동 — 담 끝에서 오던 줄(10778,4196→)", 10778, 4196, 9901, 5427),
    ("굴 → 탑 — 막힘(연못가)", 8174, -16976, 7691, -15604),
    ("돌무더기 지도 쪽 — 맴돎", 21340, 7364, 20475, 7612),
]


def log(msg):
    unreal.log(f"tower_poi_probe: {msg}")


if not unreal.EditorLoadingAndSavingUtils.load_map(MAP_PATH):
    raise RuntimeError(f"맵을 열지 못했다: {MAP_PATH}")
world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
wpbl = unreal.WorldPartitionBlueprintLibrary
descs = wpbl.get_actor_descs()
descs = descs[1] if isinstance(descs, tuple) else descs
wpbl.load_actors([d.guid for d in descs])
log(f"액터 설명 {len(descs)} 개 불러옴")

OBJ = [unreal.ObjectTypeQuery.OBJECT_TYPE_QUERY1, unreal.ObjectTypeQuery.OBJECT_TYPE_QUERY2, unreal.ObjectTypeQuery.OBJECT_TYPE_QUERY4]


def ground_at(x, y):
    hits = unreal.SystemLibrary.line_trace_multi(world, unreal.Vector(x, y, 40000), unreal.Vector(x, y, -20000),
                                                 unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, True, [], unreal.DrawDebugTrace.NONE, True)
    for hit in hits or []:
        t = hit.to_tuple()
        if t[9] and "Landscape" in t[9].get_class().get_name():
            return t[4].z
    return None


def describe(t):
    actor, comp, item = t[9], t[10], t[13]
    d = {"actor": actor.get_name() if actor else None,
         "label": actor.get_actor_label() if actor else None,
         "class": actor.get_class().get_name() if actor else None,
         "folder": str(actor.get_folder_path()) if actor else None,
         "component": comp.get_name() if comp else None,
         "component_class": comp.get_class().get_name() if comp else None,
         "distance": round(t[3], 1), "initial_overlap": bool(t[1]),
         "at": [round(t[5].x), round(t[5].y), round(t[5].z)], "item": item}
    if comp:
        try:
            d["profile"] = str(comp.get_collision_profile_name())
            d["collision_enabled"] = str(comp.get_collision_enabled())
        except Exception:  # noqa: BLE001
            pass
        mesh = None
        try:
            mesh = comp.get_editor_property("static_mesh")
        except Exception:  # noqa: BLE001
            pass
        if mesh:
            d["mesh"] = mesh.get_path_name()
        if item is not None and item >= 0 and isinstance(comp, unreal.InstancedStaticMeshComponent):
            try:
                tr = comp.get_instance_transform(item, True)
                tr = tr[1] if isinstance(tr, tuple) else tr
                d["instance_at"] = [round(tr.translation.x), round(tr.translation.y), round(tr.translation.z)]
                d["instance_scale"] = [round(tr.scale3d.x, 2), round(tr.scale3d.y, 2), round(tr.scale3d.z, 2)]
            except Exception as e:  # noqa: BLE001
                d["instance_err"] = str(e)
    return d


results = []
for name, x, y, tx, ty in PROBES:
    g = ground_at(x, y)
    if g is None:
        log(f"{name}: 땅 없음")
        results.append({"probe": name, "error": "땅 없음"})
        continue
    dx, dy = tx - x, ty - y
    n = math.hypot(dx, dy) or 1.0
    yaw = math.degrees(math.atan2(dy, dx))
    z = g + HALF + 15.0
    start = unreal.Vector(x, y, z)
    end = unreal.Vector(x + dx / n * LENGTH, y + dy / n * LENGTH, z)
    hits = unreal.SystemLibrary.capsule_trace_multi_for_objects(world, start, end, RADIUS, HALF, OBJ, True, [],
                                                                unreal.DrawDebugTrace.NONE, True)
    found = [describe(h.to_tuple()) for h in hits or []]
    # 발목 높이 장애(턱)도 보게 — 땅 위 20 · 50 cm 로 선 하나씩
    ankle = []
    for h_cm in (20.0, 50.0):
        line = unreal.SystemLibrary.line_trace_multi_for_objects(world, unreal.Vector(x, y, g + h_cm), unreal.Vector(x + dx / n * LENGTH, y + dy / n * LENGTH, g + h_cm),
                                                                 OBJ, True, [], unreal.DrawDebugTrace.NONE, True)
        ankle += [dict(describe(h.to_tuple()), height=h_cm) for h in line or []]
    # 앞 4 m 땅 높이(비탈 · 턱)
    slope = []
    for k in range(1, 9):
        gx, gy = x + dx / n * 50 * k, y + dy / n * 50 * k
        gz = ground_at(gx, gy)
        slope.append(None if gz is None else round(gz - g))
    entry = {"probe": name, "start": [x, y, round(g)], "yaw": round(yaw), "capsule_hits": found, "line_hits": ankle, "ground_rise_cm_every_50cm": slope}
    results.append(entry)
    log(f"{name}: 땅 {g:.0f} · 쪽 {yaw:.0f}° · 캡슐 맞음 {len(found)} · 선 맞음 {len(ankle)} · 땅 오름(50 cm 마다) {slope}")
    for f in found + ankle:
        log(f"   {'선 ' + str(int(f['height'])) + ' cm' if 'height' in f else '캡슐'} {f['distance']} cm — {f['label']} [{f['class']}] {f['component']}({f['component_class']}) "
            f"메시 {f.get('mesh')} 프로필 {f.get('profile')} 폴더 {f['folder']} 인스턴스 {f['item']} {f.get('instance_at', '')} 맞은 점 {f['at']}")

os.makedirs(os.path.dirname(OUT), exist_ok=True)
json.dump(results, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
log(f"끝 — {OUT}")
