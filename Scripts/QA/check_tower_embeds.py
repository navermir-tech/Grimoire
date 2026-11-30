# 마법탑 장식이 벽 속에 묻혔나(3판, 2026-11-30) — L_OpenBeta 의 Tower2 장식(방 꾸밈 · 깃발 · 시설 겉모양)을 모두 본다.
#
#   UnrealEditor-Cmd.exe Grimoire.uproject -run=pythonscript -script="<경로>\Scripts\QA\check_tower_embeds.py" -unattended -nop4 -nosplash -nullrhi
#   → 로그 「tower_embed: PASS」 또는 「tower_embed: FAIL <개수>」, 자세한 것은 Saved/TowerEmbed/report.json
#   예전 평면으로 보기(고치기 전 그림과 견줄 때): 환경 변수 GRIM_TOWER_PLAN_DIR = 그 때의 tower2_plan.py 가 든 폴더
#
# 벽은 평면 자료(tower2_plan.py)의 셈 고체(Scripts/Tutorial/tower2_embed.py): 바깥벽 · 회랑 고리벽 · 칸막이.
# 장식의 점(메시 바운드 꼭짓점 여덟 · 면 가운데 여섯)이 벽 속으로 TOL(2 cm) 넘게 들어가면 묻힘.
import json
import math
import os
import sys

import unreal

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
plan_dir = os.environ.get("GRIM_TOWER_PLAN_DIR")
if plan_dir:
    sys.path.insert(0, plan_dir)
sys.path.insert(1 if plan_dir else 0, os.path.join(ROOT, "Scripts", "Tutorial"))
import tower2_embed as EMB  # noqa: E402
import tower2_plan as P  # noqa: E402

MAP_PATH = "/Game/Grimoire/Maps/L_OpenBeta"
FOLDERS = ("Tower2/Rooms", "Tower2/Shell/Banners", "Tower2/Stations")


def log(msg):
    unreal.log(f"tower_embed: {msg}")


if not unreal.EditorLoadingAndSavingUtils.load_map(MAP_PATH):
    raise RuntimeError("맵을 열지 못했다")
actor_subsystem = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
wpbl = unreal.WorldPartitionBlueprintLibrary
descs = wpbl.get_actor_descs()
if isinstance(descs, tuple):
    descs = descs[1]
wpbl.load_actors([d.guid for d in descs])
actors = actor_subsystem.get_all_level_actors()
yard = [a for a in actors if a.get_actor_label() == "Tut_Yard"]
ground = yard[0].get_actor_location().z
if plan_dir:
    P.FLOOR_Z["F1"] = getattr(P, "F1_RAISE", 0.0)


def points(actor):
    comp = actor.static_mesh_component
    box = comp.static_mesh.get_bounding_box()
    lo, hi = box.min, box.max
    xf = comp.get_world_transform()
    xs, ys, zs = (lo.x, hi.x), (lo.y, hi.y), (lo.z, hi.z)
    mx, my, mz = (lo.x + hi.x) / 2, (lo.y + hi.y) / 2, (lo.z + hi.z) / 2
    # 격자 5 × 5 × 4(꼭짓점 · 모서리 · 면 · 속) — 꼭짓점만 보면 가운데를 지나는 얇은 칸막이를 놓친다. 마지막이 가운데
    lerp = lambda a_, b_, n: [a_ + (b_ - a_) * i / (n - 1) for i in range(n)]  # noqa: E731
    local = [(x, y, z) for x in lerp(*xs, 5) for y in lerp(*ys, 5) for z in lerp(*zs, 4)] + [(mx, my, mz)]
    out = []
    for x, y, z in local:
        w = unreal.MathLibrary.transform_location(xf, unreal.Vector(x, y, z))
        out.append((w.x / 100.0, w.y / 100.0, (w.z - ground) / 100.0))
    return out


checked, bad = 0, []
for a in actors:
    if not isinstance(a, unreal.StaticMeshActor) or not a.actor_has_tag("Tower2"):
        continue
    folder = str(a.get_folder_path())
    if not folder.startswith(FOLDERS):
        continue
    comp = a.static_mesh_component
    if comp.static_mesh is None or not comp.is_visible():
        continue
    pts = points(a)
    hits = [h for h in EMB.penetrations(pts, pts[-1]) if h[1] > EMB.TOL]
    checked += 1
    if hits:
        name, depth, _ = max(hits, key=lambda h: h[1])
        mesh = comp.static_mesh.get_name()
        bad.append({"label": a.get_actor_label(), "mesh": mesh, "folder": folder, "wall": name, "depth_cm": round(depth * 100, 1)})

bad.sort(key=lambda b: -b["depth_cm"])
out_dir = os.path.join(ROOT, "Saved", "TowerEmbed")
os.makedirs(out_dir, exist_ok=True)
tag = os.environ.get("GRIM_TOWER_EMBED_TAG", "now")
with open(os.path.join(out_dir, f"report-{tag}.json"), "w", encoding="utf-8") as f:
    json.dump({"checked": checked, "embedded": bad}, f, ensure_ascii=False, indent=1)
for b in bad[:40]:
    log(f"  묻힘 {b['depth_cm']:>5} cm  {b['wall']:<16} {b['label']} ({b['mesh']})")
log(f"장식 {checked} 개 검사, 묻힘 {len(bad)}")
log("PASS" if not bad else f"FAIL {len(bad)}")
