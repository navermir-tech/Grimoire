# 앞마당 · 탑 메시 충돌 상태 들여다보기(check_yard_floor.py 가 장면 선 쏘기로 랜드스케이프만 맞힌 까닭 찾기 + 탑 부분 재질 표). 맵 저장 없음.
#   UnrealEditor-Cmd.exe Grimoire.uproject -run=pythonscript -script="<경로>\Scripts\QA\yard_collision_probe.py" -unattended -nop4 -nosplash -nullrhi
import json
import math
import os

import unreal

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
OUT = os.path.join(ROOT, "Saved", "QA", "yard_collision_probe.json")


def log(msg):
    unreal.log(f"yard_probe: {msg}")


unreal.EditorLoadingAndSavingUtils.load_map("/Game/Grimoire/Maps/L_OpenBeta")
world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
wpbl = unreal.WorldPartitionBlueprintLibrary
descs = wpbl.get_actor_descs()
descs = descs[1] if isinstance(descs, tuple) else descs
wpbl.load_actors([d.guid for d in descs])
sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
rows = []
for a in sub.get_all_level_actors():
    if not isinstance(a, unreal.StaticMeshActor):
        continue
    l = a.get_actor_location()
    if math.hypot(l.x, l.y) > 6000:
        continue
    c = a.static_mesh_component
    mesh = c.get_editor_property("static_mesh")
    if mesh is None:
        continue
    body = mesh.get_editor_property("body_setup")
    agg = body.get_editor_property("agg_geom") if body else None
    simple = {k: len(agg.get_editor_property(k)) for k in ("sphere_elems", "box_elems", "sphyl_elems", "convex_elems")} if agg else {}
    flag = str(body.get_editor_property("collision_trace_flag")) if body else "-"
    # 부품 자체에 대고 위에서 쏘기(장면 등록과 무관) — 바운드 가운데 · 네 귀
    b = mesh.get_bounds()
    hits = []
    for fx, fy in ((0, 0), (0.5, 0), (-0.5, 0), (0, 0.5), (0, -0.5)):
        p = l + unreal.Vector(b.box_extent.x * fx * a.get_actor_scale3d().x, b.box_extent.y * fy * a.get_actor_scale3d().y, 0)
        for cx in (False, True):
            try:
                res = c.line_trace_component(unreal.Vector(p.x, p.y, l.z + 20000), unreal.Vector(p.x, p.y, l.z - 20000), cx, False, False)
                ok = res[0] if isinstance(res, tuple) else bool(res)
                hz = (res[1].z if hasattr(res[1], "z") else str([type(x).__name__ for x in res])) if isinstance(res, tuple) and ok else None
            except Exception as e:   # noqa: BLE001
                ok, hz = None, str(e)[:60]
            hits.append({"f": [fx, fy], "complex": cx, "hit": ok, "z": round(hz, 1) if isinstance(hz, float) else hz})
    mats = [m.get_name() if m else "None" for m in c.get_materials()]
    nanite = mesh.get_editor_property("nanite_settings").get_editor_property("enabled")
    rows.append({"label": a.get_actor_label(), "mesh": mesh.get_name(), "hidden_game": a.get_editor_property("hidden"), "profile": str(c.get_collision_profile_name()),
                 "enabled": str(c.get_collision_enabled()), "simple": simple, "trace_flag": flag, "nanite": nanite, "mats": mats,
                 "loc": [round(l.x), round(l.y), round(l.z)], "scale": round(a.get_actor_scale3d().x, 2), "hits": hits})
os.makedirs(os.path.dirname(OUT), exist_ok=True)
json.dump(rows, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)
for r in rows:
    if any(k in r["label"] for k in ("Plaza", "Court", "Tower3", "Collision", "FireAltar", "Porch")) or r["mesh"].startswith(("SM_Tower3", "SM_Tower2_Plaza", "SM_Tower_Court")):
        hz = [h["z"] for h in r["hits"] if h["hit"]]
        log(f"{r['label']} | {r['mesh']} | 숨김 {r['hidden_game']} | {r['profile']} {r['enabled']} | 단순 {r['simple']} | {r['trace_flag']} | 맞음 {len(hz)}/10 z {hz[:4]}")
log(f"끝 — 액터 {len(rows)}")
