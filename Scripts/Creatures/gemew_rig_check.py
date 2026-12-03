# 젬냥 리깅 몸(art/mascot/gemew/rig/SK_Gemew.glb — blender_gemew_rig.py · blender_gemew_actions.py)을 언리얼로 가져와 확인 맵을 만든다
# — docs/art/mascot-3d.md 「리깅」.
#   세 번 돌린다(Interchange 가 스크립트 뒤에 마무리해 한 번에 고치면 사라진다 — import_creature_rig.py 와 같은 까닭):
#   $env:GRIM_GEMEW_RIG_PHASE="import"  → /Game/Grimoire/Creatures/Gemew/Rig/ 에 스켈레탈 메시 · 스켈레톤 · 애님(뼈 위계가 바뀌었으면 GRIM_GEMEW_RIG_CLEAN=1)
#   $env:GRIM_GEMEW_RIG_PHASE="setup"   → 슬롯 MI 를 판 S 재질(M_Gemew_Body_S · Membrane_S · Whisker_S) 자식으로 바꿔 MI_Gemew_<부위>_Rig,
#                                         가져온 텍스처 지움(판 S 텍스처를 같이 씀), LOD 3 단 더, 애님 이름 AS_Gemew_<동작>
#   $env:GRIM_GEMEW_RIG_PHASE="map"     → L_GemewRigCheck(낮) · GRIM_CHECK_NIGHT=1 이면 _Night: 동작 열 개를 한 줄로 + 1.8 m 마네킹,
#                                         카메라는 Saved/GemewRigCheck/stations.json(shoot_gemew_check.ps1 -Rig)
#   $env:GRIM_GEMEW_RIG_PHASE="perf"    → L_GemewPerf: 서로 80 m 떨어진 세 자리(빈 곳 · 걷는 젬냥 하나 · 걷는 검은 개 하나 — 안 그려지면 뼈 계산 안 함)
#                                         — Scripts/Perf/measure_gemew.ps1 이 자리마다 카메라를 세워 잰다
#   UnrealEditor-Cmd.exe Grimoire.uproject -run=pythonscript -script="<경로>\Scripts\Creatures\gemew_rig_check.py" -unattended -nop4 -nosplash -nullrhi
import importlib.util
import json
import math
import os

import unreal

PHASE = os.environ.get("GRIM_GEMEW_RIG_PHASE", "import")
NIGHT = bool(os.environ.get("GRIM_CHECK_NIGHT"))
ROOT = "/Game/Grimoire/Creatures/Gemew"
DEST = f"{ROOT}/Rig"
PROJ = os.path.abspath(unreal.Paths.project_dir())
GLB = os.path.join(PROJ, "art", "mascot", "gemew", "rig", "SK_Gemew.glb")
MAP = "/Game/Grimoire/Maps/L_GemewRigCheck" + ("_Night" if NIGHT else "")
LOD_COUNT = 4  # LOD0 + 자동 3 단
PARENT = {"Body": f"{ROOT}/M_Gemew_Body_S", "Membrane": f"{ROOT}/M_Gemew_Membrane_S", "Whisker": f"{ROOT}/M_Gemew_Whisker_S"}
# 확인 맵 줄(왼쪽부터): 동작 · 이름표
ROW = ["Idle", "Walk", "Sit", "SleepBelly", "SleepCurl", "Alert", "FetchCarry", "Talk", "Sulk", "WingFlap",
       "Hover", "FlyForward", "Glide", "Greet", "Startle"]  # 셋째 다섯: 날기 · 꼬리 언어(12-01)
FRONT_YAW = float(os.environ.get("GRIM_GEMEW_FRONT_YAW", "90"))  # 머리가 -X(카메라 쪽)를 보게
TURN = float(os.environ.get("GRIM_GEMEW_TURN", "35"))  # 얼굴과 옆모습이 같이 보이게 조금 돌림
# 한 번(one-shot) 동작은 그 동작다운 순간에 멈춰 둔다(되풀이하면 찍는 때에 따라 가만히와 같아 보였다) — 초
FREEZE = {"Alert": 1.4, "Sulk": 1.9, "WingFlap": 0.42, "Greet": 1.3, "Startle": 0.9}
HEAD_FWD, HEAD_Z = 42.0, 54.0  # 뿌리에서 얼굴까지(cm — 블렌더 코 y -0.46 · 눈 z 0.54)
FOV = 40.0

eal = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)


def log(msg):
    unreal.log(f"gemew_rig_check: {msg}")


def assets():
    return [a for a in (eal.load_asset(p) for p in eal.list_assets(DEST, recursive=True)) if a]


def find(cls):
    return [a for a in assets() if isinstance(a, cls)]


if PHASE == "import":
    # 뼈 위계가 바뀌면(꼬리 7 → 12 마디, 12-01) 「기존 스켈레톤과 본 트리를 병합할 수 없습니다」로 메시가 안 들어온다 → 폴더를 비우고 새로
    if os.environ.get("GRIM_GEMEW_RIG_CLEAN") == "1" and eal.does_directory_exist(DEST):
        eal.delete_directory(DEST)
        log(f"비움 {DEST}")
    task = unreal.AssetImportTask()
    task.set_editor_property("filename", GLB)
    task.set_editor_property("destination_path", DEST)
    task.set_editor_property("automated", True)
    task.set_editor_property("replace_existing", True)
    task.set_editor_property("save", True)
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    for p in task.get_editor_property("imported_object_paths"):
        log(f"가져옴 {p}")

elif PHASE == "setup":
    sk = find(unreal.SkeletalMesh)[0]
    # 1. 재질: 판 S 재질을 스켈레탈에도 쓰게 표시하고, 슬롯 MI 의 부모를 바꾼다(슬롯 자체는 건드리지 않는다 — 파이썬으로 바꾸면 다시 열 때 비었다)
    for kind, path in PARENT.items():
        m = eal.load_asset(path)
        if not m.get_editor_property("used_with_skeletal_mesh"):
            m.set_editor_property("used_with_skeletal_mesh", True)
            mel.recompile_material(m)
            eal.save_loaded_asset(m, False)
        # 털 다발 밑면이 뒷면이라 버려지면 그 틈으로 그늘진 몸속이 검은 점으로 보였다(눕거나 휘면 — main 12-03) → 털도 양면
        if kind == "Body":
            node = mel.get_material_property_input_node(m, unreal.MaterialProperty.MP_NORMAL)
            signed = isinstance(node, unreal.MaterialExpressionMultiply)
            if not signed or not m.get_editor_property("two_sided"):
                m.set_editor_property("two_sided", True)
                if not signed:  # 옮겨 온 바깥 노멀을 뒷면에서 뒤집지 않는다(gemew_check.py 와 같게)
                    mul = mel.create_material_expression(m, unreal.MaterialExpressionMultiply, -250, 180)
                    mel.connect_material_expressions(node, "", mul, "A")
                    mel.connect_material_expressions(mel.create_material_expression(m, unreal.MaterialExpressionTwoSidedSign, -450, 300), "", mul, "B")
                    mel.connect_material_property(mul, "", unreal.MaterialProperty.MP_NORMAL)
                mel.recompile_material(m)
                eal.save_loaded_asset(m, False)
                log(f"양면 {path} · 노멀 {type(node).__name__} × TwoSidedSign")
    keep = []
    for slot in sk.get_editor_property("materials"):
        name = str(slot.get_editor_property("material_slot_name"))
        mi = slot.get_editor_property("material_interface")
        kind = "Membrane" if "Membrane" in name else "Whisker" if "Whisker" in name else "Body"
        if not isinstance(mi, unreal.MaterialInstanceConstant):
            raise RuntimeError(f"슬롯 {name} 에 MI 가 없음: {mi}")
        mel.set_material_instance_parent(mi, eal.load_asset(PARENT[kind]))
        mel.clear_all_material_instance_parameters(mi)
        mel.update_material_instance(mi)
        eal.save_loaded_asset(mi, False)
        target = f"{DEST}/MI_Gemew_{kind}_Rig"
        cur = mi.get_path_name().split(".")[0]
        if cur != target:
            if eal.does_asset_exist(target):
                eal.delete_asset(target)
            if not eal.rename_asset(cur, target):
                raise RuntimeError(f"이름 바꾸기 실패 {cur} → {target}")
        keep.append(target)
        log(f"슬롯 {name} → {target}(부모 {PARENT[kind]})")
    # 2. 가져온 텍스처 · 남은 재질은 지운다(판 S 텍스처를 부모 재질이 이미 쓴다)
    for a in assets():
        p = a.get_path_name().split(".")[0]
        if isinstance(a, unreal.Texture) or (isinstance(a, unreal.MaterialInterface) and p not in keep):
            eal.delete_asset(p)
            log(f"지움 {p}")
    # 3. LOD
    sub = unreal.get_editor_subsystem(unreal.SkeletalMeshEditorSubsystem)
    ok = sub.regenerate_lod(sk, LOD_COUNT, True, False)
    verts = [sub.get_num_verts(sk, i) for i in range(sub.get_lod_count(sk))]
    log(f"LOD 다시 만듦 {ok} — 정점 {verts}")
    eal.save_loaded_asset(sk, False)
    # 4. 애님 이름: Interchange 이름(<glb>_Anim_Gemew_<동작> 등)에서 동작 이름을 뽑아 AS_Gemew_<동작>
    for an in find(unreal.AnimSequence):
        cur = an.get_path_name().split(".")[0]
        nm = an.get_name()
        act = nm.split("Gemew_")[-1] if "Gemew_" in nm else nm
        target = f"{DEST}/Anims/AS_Gemew_{act}"
        if cur != target:
            if eal.does_asset_exist(target):
                eal.delete_asset(target)
            eal.rename_asset(cur, target)
    for an in sorted(find(unreal.AnimSequence), key=lambda a: a.get_name()):
        log(f"애님 {an.get_path_name()} 길이 {an.get_play_length():.2f} s")
    skel = sk.get_editor_property("skeleton")
    b = sk.get_bounds()
    log(f"메시 {sk.get_path_name()} · 스켈레톤 {skel.get_path_name()} · 경계 상자 {b.box_extent}")
    unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)

elif PHASE == "map":
    os.environ["GRIM_GEMEW_LIB"] = "1"
    spec = importlib.util.spec_from_file_location("gemew_check", os.path.join(PROJ, "Scripts", "Creatures", "gemew_check.py"))
    gc = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(gc)
    gc.open_env(MAP, NIGHT)
    sk = find(unreal.SkeletalMesh)[0]
    anims = {a.get_name().replace("AS_Gemew_", ""): a for a in find(unreal.AnimSequence)}
    box = sk.get_bounds().box_extent
    k = max(box.x, box.y) * 2.0 * 1.05  # 날개 편 폭만큼 띄움
    out = {"variant": "rig", "kinds": []}
    for i, name in enumerate(ROW):
        y = (i - (len(ROW) - 1) / 2) * k
        a = eas.spawn_actor_from_class(unreal.SkeletalMeshActor, unreal.Vector(0, y, 0), unreal.Rotator(0, 0, FRONT_YAW + TURN))
        c = a.skeletal_mesh_component
        c.set_editor_property("skeletal_mesh_asset", sk)
        c.set_editor_property("animation_mode", unreal.AnimationMode.ANIMATION_SINGLE_NODE)
        pd = unreal.SingleAnimationPlayData()
        pd.set_editor_property("anim_to_play", anims[name])
        pd.set_editor_property("saved_looping", name not in FREEZE)
        pd.set_editor_property("saved_playing", name not in FREEZE)
        pd.set_editor_property("saved_position", FREEZE.get(name, 0.0))
        c.set_editor_property("animation_data", pd)
        a.set_actor_label(f"Gemew_{name}")
    manny = eas.spawn_actor_from_class(unreal.SkeletalMeshActor, unreal.Vector(0, (len(ROW) / 2 + 0.3) * k, 0), unreal.Rotator(0, 0, 180))
    manny.skeletal_mesh_component.set_editor_property("skeletal_mesh_asset", unreal.load_asset(gc.MANNY))
    manny.set_actor_label("Gemew_Human")
    # 얼굴 장면용: 돌리지 않은 말하기 하나를 줄 오른쪽 끝(마네킹 너머)에
    face_y = (len(ROW) / 2 + 1.6) * k
    fa = eas.spawn_actor_from_class(unreal.SkeletalMeshActor, unreal.Vector(0, face_y, 0), unreal.Rotator(0, 0, FRONT_YAW))
    fc = fa.skeletal_mesh_component
    fc.set_editor_property("skeletal_mesh_asset", sk)
    fc.set_editor_property("animation_mode", unreal.AnimationMode.ANIMATION_SINGLE_NODE)
    pd = unreal.SingleAnimationPlayData()
    pd.set_editor_property("anim_to_play", anims["Talk"])
    pd.set_editor_property("saved_looping", True)
    pd.set_editor_property("saved_playing", True)
    fc.set_editor_property("animation_data", pd)
    fa.set_actor_label("Gemew_Face")
    h = box.z * 2

    def cam(y0, y1, zt, fov=FOV, pitch=-4.0):
        """y0 ~ y1 이 화면 폭에 들어오게 물러나고, 높이 zt 를 화면 가운데에 두는 카메라."""
        dist = (y1 - y0) / (2 * math.tan(math.radians(fov / 2))) * 1.08
        return dict(x=-dist, y=(y0 + y1) / 2, z=zt + dist * math.tan(math.radians(-pitch)), pitch=pitch, yaw=0.0, fov=fov)

    def at(i):
        return (i - (len(ROW) - 1) / 2) * k

    shots = {
        "all": cam(at(0) - k / 2, (len(ROW) / 2 + 0.8) * k, 90),
        "row1": cam(at(0) - k / 2, at(4) + k / 2, h * 0.45),
        "row2": cam(at(5) - k / 2, at(9) + k / 2, h * 0.45),
        "row3": cam(at(10) - k / 2, at(14) + k / 2, h * 0.75),
        "sleep": cam(at(3) - k / 2, at(4) + k / 2, 18.0, pitch=-14.0),
        "face": dict(x=-(HEAD_FWD + 150.0), y=face_y, z=HEAD_Z - 4.0, pitch=0.0, yaw=0.0, fov=18.0),
    }
    for kname, v in shots.items():
        out[kname] = v
        out["kinds"].append(kname)
    les.save_current_level()
    saved = os.path.join(unreal.Paths.project_saved_dir(), "GemewRigCheck")
    os.makedirs(saved, exist_ok=True)
    with open(os.path.join(saved, "stations.json"), "w", encoding="utf-8") as f:
        json.dump([out], f, ensure_ascii=False, indent=2)
    log(f"저장 {MAP} — 동작 {len(ROW)} · 간격 {k:.0f} cm · 키 {h:.0f} cm")

elif PHASE == "perf":
    os.environ["GRIM_GEMEW_LIB"] = "1"
    spec = importlib.util.spec_from_file_location("gemew_check", os.path.join(PROJ, "Scripts", "Creatures", "gemew_check.py"))
    gc = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(gc)
    gc.open_env("/Game/Grimoire/Maps/L_GemewPerf", False)
    sk = find(unreal.SkeletalMesh)[0]
    walk = next(a for a in find(unreal.AnimSequence) if a.get_name() == "AS_Gemew_Walk")
    dog = eal.load_asset("/Game/Grimoire/Creatures/BlackDog/Rig/SK_BlackDog_set/SkeletalMeshes/SK_BlackDog_set")  # Q361 — 옛 SK_BlackDog_walk 대신 게임 몸
    dog_walk = eal.load_asset("/Game/Grimoire/Creatures/BlackDog/Rig/SK_BlackDog_set/SkeletalMeshes/SK_BlackDog_settrot")  # 게임 걷기(트롯 150)
    for label, mesh, anim, y in (("Gemew", sk, walk, 8000.0), ("BlackDog", dog, dog_walk, -8000.0)):
        a = eas.spawn_actor_from_class(unreal.SkeletalMeshActor, unreal.Vector(0, y, 0), unreal.Rotator(0, 0, FRONT_YAW))
        c = a.skeletal_mesh_component
        c.set_editor_property("skeletal_mesh_asset", mesh)
        c.set_editor_property("visibility_based_anim_tick_option", unreal.VisibilityBasedAnimTickOption.ONLY_TICK_POSE_WHEN_RENDERED)
        c.set_editor_property("animation_mode", unreal.AnimationMode.ANIMATION_SINGLE_NODE)
        pd = unreal.SingleAnimationPlayData()
        pd.set_editor_property("anim_to_play", anim)
        pd.set_editor_property("saved_looping", True)
        pd.set_editor_property("saved_playing", True)
        c.set_editor_property("animation_data", pd)
        a.set_actor_label(f"Perf_{label}")
    les.save_current_level()
    log("저장 /Game/Grimoire/Maps/L_GemewPerf — 빈 곳 y 0 · 젬냥 y 8000 · 검은 개 y -8000")
