# 탑이 늘 보이나(Q200 「길과 시야」, 2026-12-01 — docs/art/tower-surroundings.md): 보는 자리마다 탑 몸(땅 + 15 m 위)을 가리는 꾸밈이 있나.
#
#   UnrealEditor-Cmd.exe Grimoire.uproject -run=pythonscript -script="<경로>\Scripts\QA\check_tower_sightlines.py" -unattended -nop4 -nosplash -nullrhi
#   → 로그 「tower_sightlines: PASS」 또는 「FAIL n」 + Saved/TowerSurround/sightlines.json
#
# 보는 것: 탑 둘레 꾸밈 액터(태그 TowerSurround) · 앞마당 나무(TowerYard3) · 탑에서 300 m 안 키 큰 폴리지(나무 · 떠 있는 룬 돌)의 꼭대기.
# 규칙(tower_surround_place.py 와 같다): 보는 자리 → 탑 선 ±12° 안, 그 사이에 있고, 꼭대기가 「눈높이 1.8 m → 탑 몸(탑 땅 + 15 m)」 선보다 높으면 가린다.
import json
import math
import os

import unreal

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
OUT = os.path.join(ROOT, "Saved", "TowerSurround", "sightlines.json")
VIEWS = {"yard": (9000, 600), "road": (21000, 3000), "300": (29000, -7500), "600": (42000, 42000)}
CONE, EYE, KEEP_Z = 12.0, 180.0, 1500.0
TALL_MESHES = ("SM_Tree_", "SM_Tower2_FloatRune", "SM_Tower2_YardTree")   # 탑 둘레 300 m 안의 키 큰 폴리지(꽃나무 D26 도 같은 메시 — 함께 본다)


def log(msg):
    unreal.log(f"tower_sightlines: {msg}")


unreal.EditorLoadingAndSavingUtils.load_map("/Game/Grimoire/Maps/L_OpenBeta")
world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
wpbl = unreal.WorldPartitionBlueprintLibrary
d = wpbl.get_actor_descs()
wpbl.load_actors([x.guid for x in (d[1] if isinstance(d, tuple) else d)])
actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors()
ground0 = next(a for a in actors if a.get_actor_label() == "Tut_Yard").get_actor_location().z


def ground_at(x, y):
    hits = unreal.SystemLibrary.line_trace_multi(world, unreal.Vector(x, y, ground0 + 20000), unreal.Vector(x, y, ground0 - 20000),
                                                 unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, True, [], unreal.DrawDebugTrace.NONE, True)
    for hit in hits or []:
        t = hit.to_tuple()
        if len(t) > 9 and t[9] and "Landscape" in t[9].get_class().get_name():
            return t[4].z
    return None


objects = []   # (이름, x, y, 꼭대기 z)
for a in actors:
    # 숨긴 충돌 상자 · 보이지 않는 볼륨(풀 빼기 등)은 빼고
    if (a.actor_has_tag("TowerSurround") or a.actor_has_tag("TowerYard3")) and "TreeBlock" not in a.get_actor_label() and not isinstance(a, unreal.Volume) and "Exclusion" not in a.get_class().get_name():
        o, e = a.get_actor_bounds(False)
        objects.append((a.get_actor_label(), o.x, o.y, o.z + e.z))
    if a.get_class().get_name() == "InstancedFoliageActor":
        for c in a.get_components_by_class(unreal.InstancedStaticMeshComponent):
            mesh = c.get_editor_property("static_mesh")
            if mesh is None or not mesh.get_name().startswith(TALL_MESHES):
                continue
            box = mesh.get_bounding_box()
            h = box.max.z
            for i in range(c.get_instance_count()):
                t = c.get_instance_transform(i, True)
                if math.hypot(t.translation.x, t.translation.y) > 30000:
                    continue
                top = t.translation.z + h * t.scale3d.z
                objects.append((f"{mesh.get_name()}#{i}", t.translation.x, t.translation.y, top))

tz = ground0 + KEEP_Z
fails = []
for name, (vx, vy) in VIEWS.items():
    vz = (ground_at(vx, vy) or ground0) + EYE
    d_t = math.hypot(vx, vy)
    for label, x, y, top in objects:
        px, py = x - vx, y - vy
        d_p = math.hypot(px, py)
        if d_p < 1 or d_p > d_t:
            continue
        if (-vx * px - vy * py) / (d_t * d_p) <= math.cos(math.radians(CONE)):
            continue
        if (top - vz) / d_p > (tz - vz) / d_t:
            fails.append({"view": name, "object": label, "x": round(x), "y": round(y), "top": round(top)})
os.makedirs(os.path.dirname(OUT), exist_ok=True)
json.dump({"checked": len(objects), "fails": fails}, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
for f in fails[:20]:
    log(f"가림: {f}")
log(f"검사 {len(objects)} — " + ("PASS" if not fails else f"FAIL {len(fails)}"))
