# 드로 콜 감사(2026-11-30 최적화 패스) — L_OpenBeta 에서 측정 자리(measure.ps1 의 door · hilltop 등)마다
# 「나나이트가 아닌 메시」 가 몇 드로 콜쯤 내는지 어림해 메시 · 폴더별로 큰 순서로 적는다. 무엇을 인스턴싱 · 컬 · 그림자 끔 할지 고르는 자료.
#
#   UnrealEditor-Cmd.exe Grimoire.uproject -run=pythonscript -script="<경로>\Scripts\Perf\drawcall_audit.py" -unattended -nop4 -nosplash -nullrhi
#   → Saved/Perf/drawcall-audit.json · .md, 로그 「drawcall_audit: <자리> 어림 <N>」
#
# 어림 규칙(실제 RHI 드로 콜과 같지 않다 — 순위를 보려는 것):
#   컴포넌트 하나(ISM · HISM · 폴리지는 인스턴스와 상관없이 하나) × 섹션 수 × 패스(기본 · 깊이 1 + 그림자 내면 1).
#   카메라에서 끝 컬 거리(없으면 무한) 안 · 수평 시야 100° 안(바운드 반지름만큼 넉넉히)인 것만 센다. 가림은 보지 않는다.
#   나나이트 메시는 드로 콜이 거의 없어 「nanite」 로 따로 센다.
import json
import math
import os

import unreal

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
MAP_PATH = "/Game/Grimoire/Maps/L_OpenBeta"

# measure.ps1 과 같은 자리(월드 cm). 이름, X, Y, Yaw, 발 높이(없으면 땅 + 170)
VIEWS = [
    ("door", 4000, 0, 0, None),
    ("hilltop", 56800, -11000, 140, None),
    ("path200", 23246, 2090, -26, None),
    ("toweryard", 4700, -600, 165, None),
]
HALF_FOV = 50.0


def log(msg):
    unreal.log(f"drawcall_audit: {msg}")


if not unreal.EditorLoadingAndSavingUtils.load_map(MAP_PATH):
    raise RuntimeError("맵을 열지 못했다")
wpbl = unreal.WorldPartitionBlueprintLibrary
descs = wpbl.get_actor_descs()
if isinstance(descs, tuple):
    descs = descs[1]
wpbl.load_actors([d.guid for d in descs])
actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors()
world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()

mesh_info = {}


def info_for(mesh):
    path = mesh.get_path_name()
    if path not in mesh_info:
        nanite = False
        try:
            nanite = bool(mesh.get_editor_property("nanite_settings").enabled)
        except Exception:  # noqa: BLE001
            pass
        try:
            sections = max(1, mesh.get_num_sections(0))
        except Exception:  # noqa: BLE001
            sections = 1
        try:
            lods = mesh.get_num_lods()
        except Exception:  # noqa: BLE001
            lods = 1
        try:
            tris = unreal.EditorStaticMeshLibrary.get_number_verts(mesh, 0)
        except Exception:  # noqa: BLE001
            tris = -1
        mesh_info[path] = {"nanite": nanite, "sections": sections, "lods": lods, "verts0": tris}
    return mesh_info[path]


def ground_z(x, y):
    hit = unreal.SystemLibrary.line_trace_single(world, unreal.Vector(x, y, 100000), unreal.Vector(x, y, -100000),
                                                  unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, False, [], unreal.DrawDebugTrace.NONE, True)
    if hit:
        return hit.to_tuple()[4].z
    return 0.0


# 컴포넌트 목록을 한 번만 모은다
records = []
for actor in actors:
    folder = str(actor.get_folder_path())
    cls = actor.get_class().get_name()
    for comp in actor.get_components_by_class(unreal.StaticMeshComponent):
        mesh = comp.static_mesh
        if not mesh or not comp.is_visible() or comp.get_editor_property("hidden_in_game"):
            continue
        info = info_for(mesh)
        instances = 1
        end_cull = 0.0
        if isinstance(comp, unreal.InstancedStaticMeshComponent):
            instances = comp.get_instance_count()
            if instances == 0:
                continue
            end_cull = float(comp.get_editor_property("instance_end_cull_distance") or 0)
        ld = float(comp.get_editor_property("ld_max_draw_distance") or 0)
        cull = min([d for d in (end_cull, ld) if d > 0], default=0.0)
        origin, extent, radius = unreal.SystemLibrary.get_component_bounds(comp)
        records.append({
            "actor": actor.get_actor_label(), "class": cls, "folder": folder, "comp": comp.get_class().get_name(),
            "mesh": mesh.get_path_name().split(".")[0], "nanite": info["nanite"], "sections": info["sections"],
            "lods": info["lods"], "verts0": info["verts0"],
            "shadow": bool(comp.get_editor_property("cast_shadow")), "instances": instances, "cull": cull,
            "x": origin.x, "y": origin.y, "z": origin.z, "r": radius,
        })
log(f"컴포넌트 {len(records)} · 메시 {len(mesh_info)}")

report = {"views": {}, "meshes": mesh_info}
md = ["# 드로 콜 감사 (어림)", "", "컴포넌트 × 섹션 × (1 + 그림자) — 시야 100° · 끝 컬 거리 안, 가림 무시. 나나이트는 따로.", ""]
for name, vx, vy, yaw, foot in VIEWS:
    cz = (foot if foot is not None else ground_z(vx, vy)) + 170.0
    fx, fy = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    groups = {}
    total = 0
    nanite_comps = 0
    for r in records:
        dx, dy, dz = r["x"] - vx, r["y"] - vy, r["z"] - cz
        dist = math.sqrt(dx * dx + dy * dy + dz * dz)
        if r["cull"] > 0 and dist - r["r"] > r["cull"]:
            continue
        d2 = math.hypot(dx, dy)
        if d2 > r["r"]:
            ang = math.degrees(math.acos(max(-1.0, min(1.0, (dx * fx + dy * fy) / d2))))
            slack = math.degrees(math.asin(min(1.0, r["r"] / d2)))
            if ang - slack > HALF_FOV:
                continue
        if r["nanite"]:
            nanite_comps += 1
            continue
        draws = r["sections"] * (2 if r["shadow"] else 1)
        total += draws
        key = (r["mesh"], r["comp"], r["folder"])
        g = groups.setdefault(key, {"mesh": r["mesh"], "comp": r["comp"], "folder": r["folder"], "comps": 0, "instances": 0,
                                    "draws": 0, "shadow": 0, "sections": r["sections"], "lods": r["lods"], "verts0": r["verts0"],
                                    "cull_min": None, "dist_min": None})
        g["comps"] += 1
        g["instances"] += r["instances"]
        g["draws"] += draws
        g["shadow"] += 1 if r["shadow"] else 0
        g["cull_min"] = r["cull"] if g["cull_min"] is None else min(g["cull_min"], r["cull"])
        g["dist_min"] = dist if g["dist_min"] is None else min(g["dist_min"], dist)
    top = sorted(groups.values(), key=lambda g: -g["draws"])
    # 폴더 앞 두 마디로 묶은 합
    by_folder = {}
    for g in top:
        f = "/".join(g["folder"].split("/")[:2]) or "(없음)"
        by_folder[f] = by_folder.get(f, 0) + g["draws"]
    report["views"][name] = {"estimate": total, "nanite_comps": nanite_comps, "by_folder": by_folder, "top": top[:60]}
    log(f"{name} 어림 {total} (나나이트 컴포넌트 {nanite_comps})")
    md += [f"## {name} — 어림 {total} · 나나이트 컴포넌트 {nanite_comps}", ""]
    md += ["| 폴더 | 어림 |", "|---|---|"] + [f"| {k} | {v} |" for k, v in sorted(by_folder.items(), key=lambda kv: -kv[1])[:15]] + [""]
    md += ["| 메시 | 컴포넌트 종류 | 폴더 | 컴포넌트 | 인스턴스 | 그림자 | 섹션 | LOD | 정점(LOD0) | 끝 컬 cm | 가장 가까이 m | 어림 |",
           "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for g in top[:40]:
        md.append(f"| {g['mesh']} | {g['comp']} | {g['folder']} | {g['comps']} | {g['instances']} | {g['shadow']} | {g['sections']} | {g['lods']} | "
                  f"{g['verts0']} | {g['cull_min']:.0f} | {g['dist_min'] / 100:.0f} | {g['draws']} |")
    md.append("")

out = os.path.join(ROOT, "Saved", "Perf")
os.makedirs(out, exist_ok=True)
with open(os.path.join(out, "drawcall-audit.json"), "w", encoding="utf-8") as f:
    json.dump(report, f, ensure_ascii=False, indent=1)
with open(os.path.join(out, "drawcall-audit.md"), "w", encoding="utf-8") as f:
    f.write("\n".join(md))
log("끝")
