# 탑 앞마당 원판 북쪽 테 — 돌계단 · 축대 가져오기 + 놓기(12-11 17차, art/tools/blender_court_rim.py 의 GLB).
#   UnrealEditor-Cmd.exe Grimoire.uproject -run=pythonscript -script="<경로>\Scripts\LevelDesign\court_rim_place.py" -unattended -nop4 -nosplash -nullrhi
# - 메시: /Game/Grimoire/Environment/Tower/CourtRim/<이름>/StaticMeshes/<이름> — 재질 칸 StoneTint → MI_GrimEnv_StoneTint(탑 기단과 같은 정점 색 돌), Nanite.
#   계단은 충돌 없음(걷기는 yard_floor_fix.py 의 단 코 선 숨긴 경사판 YardFix_CourtStepsRamp_*), 축대 · 막음벽은 복잡 충돌(돌아가는 턱).
# - 액터: 원판(TA_Tower_Court_00)과 같은 자리 · 요만 돌림. 이름 CourtRim_*, 폴더 TowerPoi/CourtRim, 태그 CourtRim — 다시 돌리면 지난 것을 걷고 다시 놓는다.
# 환경 변수: GRIM_COURT_RIM_SKIP_IMPORT=1 이면 가져오기 없이 놓기만.
import json
import os

import unreal

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
SRC = os.path.join(ROOT, "art", "env", "court-rim")
DST = "/Game/Grimoire/Environment/Tower/CourtRim"
MAT = "/Game/Grimoire/Environment/Materials/MI_GrimEnv_StoneTint"
TAG = "CourtRim"
REPORT = os.path.join(ROOT, "Saved", "TowerPoi", "court_rim.json")

# (메시, 요, 이름 뒤) — 방위는 원판 가운데 기준, 월드 +X = 0°, +Y 쪽 +. 범위의 까닭은 Saved/QA/court_rim_probe.md(맨땅) · check_yard_floor before(테 높이)
#   계단 ±18° → 요 15: −3° ~ 33°(큰길 축 11° · 폭 4 m + 화단 FlowerBed 60° 의 끝 33° 까지 — 화단과 계단 사이 끼는 틈을 없앰)
#   연석 밑 축대 ±15° → 요 −18: −33° ~ −3°(그 너머 −87° ~ −33° 는 화단 FlowerBed −60° 가 연석에 붙어 가림)
#   화단 바깥 밑 축대 ±7.5° · 화단 끝 막음벽: 화단 ±60° 의 북쪽 끝이 뜬 만큼(probe)
PIECES = [
    ("SM_Tower_CourtSteps", 15.0, "Steps"),
    ("SM_Tower_CourtWall", -18.0, "Wall_W"),
    # 화단(방위 ±33° ~ ±87°) 바깥 밑 — 맨땅 probe(12-11): r 10.85 땅이 ±33° −0.76 · ±48° −0.47 · ±60° −0.29 · ±72° −0.15 · ±78° 0
    # → 돌 테 밑(−0.03) 그림자 틈이 ±78° 까지 남는다. 15° 조각 셋(33° ~ 78°), 그 너머는 땅에 묻힌다
    ("SM_Tower_BedWall", 40.5, "BedWall_E1"),
    ("SM_Tower_BedWall", 55.5, "BedWall_E2"),
    ("SM_Tower_BedWall", 70.5, "BedWall_E3"),
    ("SM_Tower_BedWall", -40.5, "BedWall_W1"),
    ("SM_Tower_BedWall", -55.5, "BedWall_W2"),
    ("SM_Tower_BedWall", -70.5, "BedWall_W3"),
    ("SM_Tower_BedEndWall", 33.9, "BedEnd_E"),
    ("SM_Tower_BedEndWall", -33.9, "BedEnd_W"),
]
NAMES = sorted({p[0] for p in PIECES})

eal = unreal.EditorAssetLibrary
tools = unreal.AssetToolsHelpers.get_asset_tools()


def log(msg):
    unreal.log(f"court_rim_place: {msg}")


# ───── 1. 가져오기 ─────
mat = unreal.load_asset(MAT)
if mat is None:
    raise RuntimeError(f"{MAT} 없음")
meshes = {}
for name in NAMES:
    path = f"{DST}/{name}/StaticMeshes/{name}"
    if os.environ.get("GRIM_COURT_RIM_SKIP_IMPORT") != "1":
        task = unreal.AssetImportTask()
        task.set_editor_property("filename", os.path.join(SRC, name + ".glb"))
        task.set_editor_property("destination_path", DST)            # Interchange 가 <이름>/StaticMeshes/<이름> 을 붙인다(17차 첫 판은 두 겹이 됨)
        task.set_editor_property("destination_name", name)
        task.set_editor_property("automated", True)
        task.set_editor_property("replace_existing", True)
        task.set_editor_property("save", True)
        tools.import_asset_tasks([task])
        got = [unreal.load_asset(p) for p in task.get_editor_property("imported_object_paths")]
        sm = [a for a in got if isinstance(a, unreal.StaticMesh)]
        if not sm:
            raise RuntimeError(f"{name}: 정적 메시가 안 나왔다 {[str(p) for p in task.get_editor_property('imported_object_paths')]}")
        mesh = sm[0]
        mats = mesh.get_editor_property("static_materials")
        for i, s in enumerate(mats):
            s.set_editor_property("material_interface", mat)
            mats[i] = s
        mesh.set_editor_property("static_materials", mats)
        nanite = mesh.get_editor_property("nanite_settings")
        nanite.set_editor_property("enabled", True)
        mesh.set_editor_property("nanite_settings", nanite)
        body = mesh.get_editor_property("body_setup")
        if body:
            body.set_editor_property("collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
        eal.save_loaded_asset(mesh, False)
        for p in task.get_editor_property("imported_object_paths"):
            a = unreal.load_asset(p)
            if a and not isinstance(a, unreal.StaticMesh):
                eal.delete_asset(str(p).split(".")[0])          # Interchange 가 만든 재질 · 텍스처
        meshes[name] = mesh
        b = mesh.get_bounding_box()
        log(f"가져옴 {mesh.get_path_name()} 크기 {b.max.x - b.min.x:.0f}×{b.max.y - b.min.y:.0f}×{b.max.z - b.min.z:.0f} cm")
    else:
        meshes[name] = unreal.load_asset(path)
        if meshes[name] is None:
            raise RuntimeError(f"{path} 없음 — 가져오기를 먼저")

# ───── 2. 놓기 ─────
unreal.EditorLoadingAndSavingUtils.load_map("/Game/Grimoire/Maps/L_OpenBeta")
wpbl = unreal.WorldPartitionBlueprintLibrary
descs = wpbl.get_actor_descs()
descs = descs[1] if isinstance(descs, tuple) else descs
wpbl.load_actors([d.guid for d in descs])
sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
actors = sub.get_all_level_actors()
court = next((a for a in actors if a and a.get_actor_label() == "TA_Tower_Court_00"), None)
if court is None:
    raise RuntimeError("TA_Tower_Court_00 없음")
loc, rot = court.get_actor_location(), court.get_actor_rotation()
old_files = []
for a in actors:
    if a and a.actor_has_tag(TAG):
        pkg = a.get_package().get_name()
        if pkg.startswith("/Game/__ExternalActors__/"):
            old_files.append(os.path.join(ROOT, "Content", *pkg[len("/Game/"):].split("/")) + ".uasset")
        sub.destroy_actor(a)
report = []
for name, yaw, suffix in PIECES:
    p = sub.spawn_actor_from_class(unreal.StaticMeshActor, loc, unreal.Rotator(0.0, 0.0, rot.yaw + yaw))
    p.set_actor_label(f"CourtRim_{suffix}")
    p.set_folder_path("TowerPoi/CourtRim")
    p.set_editor_property("tags", [unreal.Name(TAG)])
    c = p.static_mesh_component
    c.set_editor_property("static_mesh", meshes[name])
    if name == "SM_Tower_CourtSteps":
        c.set_collision_profile_name("NoCollision")      # 걷기는 숨긴 단 코 선 경사판
    else:
        c.set_collision_profile_name("BlockAll")
    report.append({"label": f"CourtRim_{suffix}", "mesh": name, "yaw": rot.yaw + yaw})
if not unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True):
    raise RuntimeError("저장 실패")
for f in old_files:
    if os.path.exists(f):
        os.remove(f)
# 17차 첫 판이 두 겹 폴더(<이름>/StaticMeshes/<이름>/StaticMeshes/<이름>)에 가져온 것 — 액터를 새 메시로 바꿔 저장한 뒤 지운다
for name in NAMES:
    old_dir = f"{DST}/{name}/StaticMeshes/{name}"
    if eal.does_directory_exist(old_dir):
        eal.delete_directory(old_dir)
        log(f"두 겹 폴더 지움 {old_dir}")
os.makedirs(os.path.dirname(REPORT), exist_ok=True)
json.dump(report, open(REPORT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
log(f"놓음 {len(report)} · 지난 것 {len(old_files)} 지움")
