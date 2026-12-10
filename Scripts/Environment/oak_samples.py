# 참나무 표본(아트 톤 2차 2단계, 2026-12-01 — docs/art/art-tone-pass2.md 「2. 나무 · 풀」): 블렌더 표본을 가져와 탑 둘레에 세워 콘셉트와 견준다.
#   UnrealEditor-Cmd.exe Grimoire.uproject -run=pythonscript -script="<경로>\Scripts\Environment\oak_samples.py" -unattended -nop4 -nosplash -nullrhi
#   GRIM_OAK_REVERT=1 이면 세운 표본만 지운다(에셋은 둔다). 에셋 · 재질 함수는 oak_assets.py.
import math
import os
import sys

import unreal

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from oak_assets import ROOT, import_tex, import_tree, log, make_bark, make_leaf  # noqa: E402

TAG = "OakSample"
REVERT = os.environ.get("GRIM_OAK_REVERT") == "1"
if not REVERT:  # 2026-12-10 Q458: 첫 표본 A/B/C 메시는 그림체 판정에서 지웠다(뜬 잎 덩이 · 말뚝 뿌리 · 볼록 덩이 충돌 = BUG-015). 다시 가져오지 않는다 — 지금 나무는 tower_trees.py
    raise SystemExit("oak_samples.py: 첫 표본 A/B/C 는 Q458 로 지웠다 — 다시 가져오지 않는다(docs/art/art-tone-pass2.md)")
PLACES = [("A", 9800, -4200, 20.0, 1.0), ("B", 7600, -7600, 140.0, 1.05), ("C", 8600, -5600, 75.0, 1.0), ("C", 10900, -3300, 300.0, 0.8),
          ("A", 12500, 1500, 250.0, 0.88), ("B", 11400, -6400, 205.0, 0.9)]
actor_subsystem = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)

unreal.EditorLoadingAndSavingUtils.load_map("/Game/Grimoire/Maps/L_OpenBeta")
world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
actor_subsystem = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
wpbl = unreal.WorldPartitionBlueprintLibrary
d = wpbl.get_actor_descs()
wpbl.load_actors([x.guid for x in (d[1] if isinstance(d, tuple) else d)])
old_files = []
for a in [a for a in actor_subsystem.get_all_level_actors() if a.actor_has_tag(TAG)]:
    pkg = a.get_package().get_name()
    if pkg.startswith("/Game/__ExternalActors__/"):
        old_files.append(os.path.join(ROOT, "Content", *pkg[len("/Game/"):].split("/")) + ".uasset")
    actor_subsystem.destroy_actor(a)

if not REVERT:
    leaf = make_leaf(import_tex("T_GrimOak_Leaves"))
    bark = make_bark(import_tex("T_GrimOak_Bark"), import_tex("T_GrimOak_Bark_N", normal=True))
    meshes = {k: import_tree(f"SM_GrimOak_{k}", bark, leaf) for k in ("A", "B", "C")}
    for k, x, y, yaw, s in PLACES:
        hit = unreal.SystemLibrary.line_trace_single(world, unreal.Vector(x, y, 60000), unreal.Vector(x, y, -60000), unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, False, [], unreal.DrawDebugTrace.NONE, True)
        t = hit.to_tuple()
        z = t[4].z if t[0] else 4500.0
        a = actor_subsystem.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(x, y, z - 20), unreal.Rotator(0, 0, yaw))
        a.static_mesh_component.set_static_mesh(meshes[k])
        a.set_actor_scale3d(unreal.Vector(s, s, s))
        a.set_actor_label(f"OakSample_{k}_{int(x)}")
        a.set_folder_path("Environment/OakSample")
        a.set_editor_property("tags", [unreal.Name(TAG)])
        c = a.get_component_by_class(unreal.StaticMeshComponent)
        c.set_editor_property("cast_shadow", True)
        log(f"{k}: ({x}, {y}, {z:.0f}) 탑에서 {math.hypot(x, y) / 100:.0f} m")
if not unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True):
    raise RuntimeError("저장 실패")
gone = sum(1 for p in old_files if os.path.exists(p) and (os.remove(p) or True))
log(f"지난 외부 액터 파일 {gone} 지움 · 끝")
