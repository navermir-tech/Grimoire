# 로컬 전용 리깅 몸(이 PC 에만 있는 파생 메시 — docs/systems/creatures.md 「로컬 전용 리깅 몸」 · docs/art/rigging-guide.md 「번개매 날개 통째 이식」)을
# 언리얼로 가져오고, 종 이름 규칙 자리에 UGrimCreatureLocalBody 데이터 에셋을 만든다. 저장소에는 이 스크립트와 경로 글자만 — 메시 · 뼈 · 키는 안 올린다.
#  - 자리: [/Script/Grimoire.GrimCreatureSettings] LocalRigBodyRoot(ini — 기본 /Game/FabDerived, .gitignore 가 통째 무시) 아래
#      <뿌리>/<종>/Rig/<GLB 이름>/…        메시 · 스켈레톤 · 애님 · 가져오기 재질
#      <뿌리>/<대상 종>/DA_<대상 종>_LocalBody  게임이 종 이름으로 찾는 묶음(메시 + 동작 한 벌)
#  - 두 번 돌린다(import_creature_rig.py 와 같은 까닭 — Interchange 가 스크립트 뒤에 슬롯 재질을 다시 넣는다): ① GRIM_LOCAL_PHASE=import ② setup
#  - 재질: 슬롯은 건드리지 않고 슬롯이 가리키는 가져오기 MI 를 고친다(슬롯 바꾸기는 파이썬에서 저장 안 됨).
#      우리 몸 슬롯 → MI_<종>(GRIM_LOCAL_BODY_MI)의 자식 · 덮어쓴 값 없음.
#      기증자 슬롯(GRIM_LOCAL_DONOR_SLOTS) → 섞기(Blend) 부모는 잘라내기(Mask)로 바꾸고 바탕색 곱(BaseColorFactor)에 GRIM_LOCAL_TINT(몸 색에 맞춤).
#  - 게임 규칙 값은 여기서 오지 않는다 — 데이터 에셋에는 보이는 것(메시 · 동작 · 자리)만. 자리(캡슐 가운데 → 발)는 종 데이터에서 읽어 옮긴다.
#   $env:GRIM_LOCAL_GLB="C:\...\SK_ThunderHawk_local.glb"; $env:GRIM_LOCAL_SPECIES="ThunderHawk"; $env:GRIM_LOCAL_PHASE="import"   (그다음 "setup")
#   GRIM_LOCAL_AS="Jackalope": 데이터 에셋을 다른 종 이름으로(이 몸을 그 종이 쓰게 — 종 데이터가 없는 새를 게임에서 볼 때 · 확인용)
#   GRIM_LOCAL_ANIMS="idle=idle;walk=walk;death=death;flap=flap;glide=glide;takeoff=takeoff;land=land"(칸=GLB 동작 이름) · GRIM_LOCAL_WALK_SPEED=150
#   GRIM_LOCAL_OWN_SLOTS="ErdhenneStones=/Game/…/M_ErdhenneStones": 따로 리깅한 부위 슬롯은 그 재질의 자식으로(몸 MI 아님)
#   UnrealEditor-Cmd.exe Grimoire.uproject -run=pythonscript -script="<경로>\Scripts\Creatures\import_local_body.py" -unattended -nop4 -nosplash -nullrhi
import os

import unreal

eal = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary
CREATURES = "/Game/Grimoire/Creatures"
SLOTS = {"idle": "idle_anim", "walk": "walk_anim", "run": "run_anim", "death": "death_anim",
         "flap": "flap_anim", "glide": "glide_anim", "takeoff": "takeoff_anim", "land": "land_anim"}


def log(msg):
    unreal.log(f"import_local_body: {msg}")


def local_root():
    # 설정 클래스는 파이썬에 이름으로 안 나온다(BlueprintType 아님) → 클래스를 경로로 실어 기본 객체에서 읽고, 안 되면 ini 를 직접 읽는다
    try:
        cdo = unreal.get_default_object(unreal.load_class(None, "/Script/Grimoire.GrimCreatureSettings"))
        return str(cdo.get_editor_property("local_rig_body_root"))
    except Exception as e:  # noqa: BLE001
        log(f"설정 객체에서 못 읽음({e}) — Config/DefaultGame.ini 를 읽는다")
    section, value = "", ""
    with open(os.path.join(unreal.Paths.project_config_dir(), "DefaultGame.ini"), encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line.startswith("["):
                section = line
            elif section == "[/Script/Grimoire.GrimCreatureSettings]" and line.startswith("LocalRigBodyRoot="):
                value = line.split("=", 1)[1].strip().strip('"')
    return value


root = local_root().rstrip("/")
if not root.startswith("/"):
    raise RuntimeError(f"LocalRigBodyRoot 가 비었다({root!r}) — Config/DefaultGame.ini [/Script/Grimoire.GrimCreatureSettings]")
species = os.environ["GRIM_LOCAL_SPECIES"]
target = os.environ.get("GRIM_LOCAL_AS") or species
glb = os.environ["GRIM_LOCAL_GLB"]
stem = os.path.splitext(os.path.basename(glb))[0]
phase = os.environ.get("GRIM_LOCAL_PHASE", "import")
dest = f"{root}/{species}/Rig"

if phase == "import":
    task = unreal.AssetImportTask()
    task.set_editor_property("filename", glb)
    task.set_editor_property("destination_path", dest)
    task.set_editor_property("automated", True)
    task.set_editor_property("replace_existing", True)
    task.set_editor_property("save", True)
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    for p in task.get_editor_property("imported_object_paths"):
        a = unreal.load_asset(p)
        extra = f" 길이 {a.get_play_length():.2f} s" if isinstance(a, unreal.AnimSequence) else ""
        if isinstance(a, unreal.SkeletalMesh):
            extra = f" 경계 상자 {a.get_bounds().box_extent}"
        log(f"{type(a).__name__} {p}{extra}")
    log("가져옴 — 재질 · 데이터 에셋은 GRIM_LOCAL_PHASE=setup 으로 한 번 더")
else:
    sub = f"{dest}/{stem}"
    mesh, anims = None, {}
    for p in eal.list_assets(sub, recursive=True):
        a = eal.load_asset(p)
        if isinstance(a, unreal.SkeletalMesh):
            mesh = a
        elif isinstance(a, unreal.AnimSequence):
            anims[a.get_name().lower()] = a
    if mesh is None:
        raise RuntimeError(f"메시 없음 {sub} — 먼저 GRIM_LOCAL_PHASE=import")

    # ── 재질 ──
    donor = [s.strip().lower() for s in os.environ.get("GRIM_LOCAL_DONOR_SLOTS", "feather,body").split(",") if s.strip()]
    tint = [float(x) for x in os.environ.get("GRIM_LOCAL_TINT", "1,1,1").split(",")]
    body_mi = eal.load_asset(os.environ.get("GRIM_LOCAL_BODY_MI") or f"{CREATURES}/{species}/MI_{species}")
    # GRIM_LOCAL_OWN_SLOTS="<슬롯>=<재질 에셋 경로>;…": 그 종에만 있는 따로 리깅한 부위(흙닭 뜬 돌 — 제 UV · 제 텍스처)는 몸 MI 대신 그 재질의 자식으로
    # (import_creature_rig.py 의 GRIM_RIG_OWN_SLOTS 와 같은 뜻 — 2026-12-04)
    own_slots = {}
    for pair in os.environ.get("GRIM_LOCAL_OWN_SLOTS", "").split(";"):
        if "=" in pair:
            k, v = pair.split("=", 1)
            a = eal.load_asset(v.strip())
            if a is None:
                raise RuntimeError(f"GRIM_LOCAL_OWN_SLOTS 재질이 없음: {v}")
            own_slots[k.strip().lower()] = a
    done = []
    for slot in mesh.get_editor_property("materials"):
        mi = slot.get_editor_property("material_interface")
        sname = str(slot.get_editor_property("material_slot_name"))
        if not isinstance(mi, unreal.MaterialInstanceConstant):
            done.append(f"{sname}: MI 아님({mi.get_name() if mi else None})")
            continue
        if sname.lower() in donor:
            parent = mi.get_editor_property("parent")
            ppath = parent.get_path_name().split(".")[0] if parent else ""
            # 깃 카드: 섞기(반투명)는 겹친 깃 순서가 뒤집히고 그림자를 안 받는다 → 잘라내기(Mask)
            mask = ppath.replace("_Blend", "_Mask")
            mask_mi = unreal.load_asset(mask) if mask != ppath else None  # 엔진 플러그인 콘텐츠라 does_asset_exist 는 거짓을 준다 — 실어 본다
            if mask_mi is not None:
                mel.set_material_instance_parent(mi, mask_mi)
                ppath = mask
            name = next((n for n in mel.get_vector_parameter_names(mi) if "basecolorfactor" in str(n).lower().replace(" ", "")), None)
            if name is None:
                raise RuntimeError(f"{sname}: 바탕색 곱 값을 못 찾음 — 벡터 값 {[str(n) for n in mel.get_vector_parameter_names(mi)]}")
            mel.set_material_instance_vector_parameter_value(mi, name, unreal.LinearColor(tint[0], tint[1], tint[2], 1.0))
            done.append(f"{sname}: {ppath.split('/')[-1]} · {name} × {tint}")
        elif sname.lower() in own_slots:
            mel.set_material_instance_parent(mi, own_slots[sname.lower()])
            mel.clear_all_material_instance_parameters(mi)
            done.append(f"{sname}: {own_slots[sname.lower()].get_name()} 의 자식(제 재질)")
        else:
            if body_mi is None:
                raise RuntimeError(f"몸 재질 없음 — GRIM_LOCAL_BODY_MI 또는 {CREATURES}/{species}/MI_{species}")
            mel.set_material_instance_parent(mi, body_mi)
            mel.clear_all_material_instance_parameters(mi)
            done.append(f"{sname}: {body_mi.get_name()} 의 자식")
        mel.update_material_instance(mi)
        eal.save_loaded_asset(mi, False)
    # 경계 넓히기 "가로,위"(cm): 게임은 고정 경계(쉰 자세 상자)를 쓴다 — 나는 동작에서 편 날개 · 숙인 몸이 그 밖으로 나가면
    # 그림자 캐시가 못 따라가 바닥에 그림자 조각이 남는다. 아래쪽은 넓히지 않는다(경계 바닥이 발을 땅에 붙이는 기준이다)
    ext = [float(x) for x in os.environ.get("GRIM_LOCAL_BOUNDS_EXT", "").split(",") if x.strip()]
    if len(ext) == 2:
        before = mesh.get_bounds()
        mesh.set_editor_property("positive_bounds_extension", unreal.Vector(ext[0], ext[0], ext[1]))
        mesh.set_editor_property("negative_bounds_extension", unreal.Vector(ext[0], ext[0], 0))
        after = mesh.get_bounds()
        log(f"경계 넓힘 가로 ±{ext[0]:.0f} · 위 +{ext[1]:.0f} cm — 상자 반크기 {before.box_extent} → {after.box_extent} · 바닥 z {before.origin.z - before.box_extent.z:.1f} → {after.origin.z - after.box_extent.z:.1f}")
    eal.save_loaded_asset(mesh, False)
    log(f"재질 {done}")

    # ── 데이터 에셋(메시 + 동작 한 벌) ──
    pairs = dict(kv.split("=") for kv in os.environ.get(
        "GRIM_LOCAL_ANIMS", "idle=idle;walk=walk;death=death;flap=flap;glide=glide;takeoff=takeoff;land=land").split(";") if "=" in kv)
    body = unreal.GrimCreatureRigBody()
    body.set_editor_property("mesh", mesh)
    used = []
    for key, action in pairs.items():
        a = anims.get((stem + action).lower())
        if a is None:
            raise RuntimeError(f"동작 없음 {stem}{action} — 있는 것 {sorted(anims)}")
        body.set_editor_property(SLOTS[key], a)
        used.append(f"{key}={a.get_name()}({a.get_play_length():.2f} s)")
    body.set_editor_property("walk_anim_speed", float(os.environ.get("GRIM_LOCAL_WALK_SPEED", "150")))
    # 자리 · 방향: 대상 종의 종 데이터에서(리깅 몸이 걸려 있으면 그 값, 아니면 캡슐 반 높이만큼 아래) — 없으면 0(발은 게임이 땅에 붙인다)
    # 속도 값도 같다(2026-12-04): 로컬 몸의 다리 · 몸 키는 우리 세트 것이라 애님 땅 속도가 종 데이터의 리깅 몸과 같다 — 걷기 · 달리기 애님 속도,
    # 달리기로 넘어가는 속도, 재생 배율 상한을 그대로 옮긴다(GRIM_LOCAL_WALK_SPEED 를 주면 걷기만 그 값). 수치를 여기 적지 않는다.
    loc, rot = unreal.Vector(0, 0, 0), unreal.Rotator(roll=0, pitch=0, yaw=-90)
    sp = eal.load_asset(f"{CREATURES}/Species/DA_Creature_{target}") if eal.does_asset_exist(f"{CREATURES}/Species/DA_Creature_{target}") else None
    speeds = "기본"
    if sp is not None:
        own = sp.get_editor_property("rig_body")
        if eal.does_asset_exist(own.get_editor_property("mesh").get_path_name().split(".")[0] or "/x"):
            loc, rot = own.get_editor_property("location"), own.get_editor_property("rotation")
            keys = ["run_anim_speed", "run_min_speed", "max_play_rate"] + ([] if os.environ.get("GRIM_LOCAL_WALK_SPEED") else ["walk_anim_speed"])
            for k in keys:
                body.set_editor_property(k, own.get_editor_property(k))
            speeds = "종 데이터에서 " + " · ".join(f"{k} {body.get_editor_property(k):g}" for k in ["walk_anim_speed", "run_anim_speed", "run_min_speed", "max_play_rate"])
        else:
            loc = unreal.Vector(0, 0, -float(sp.get_editor_property("capsule_half_height")))
    body.set_editor_property("location", loc)
    body.set_editor_property("rotation", rot)

    da_dir, da_name = f"{root}/{target}", f"DA_{target}_LocalBody"
    da = eal.load_asset(f"{da_dir}/{da_name}") if eal.does_asset_exist(f"{da_dir}/{da_name}") else None
    if da is None:
        factory = unreal.DataAssetFactory()
        factory.set_editor_property("data_asset_class", unreal.GrimCreatureLocalBody)
        da = unreal.AssetToolsHelpers.get_asset_tools().create_asset(da_name, da_dir, unreal.GrimCreatureLocalBody, factory)
    da.set_editor_property("rig_body", body)
    eal.save_loaded_asset(da, False)
    log(f"데이터 에셋 {da_dir}/{da_name} — 메시 {mesh.get_name()} · 동작 {used} · 자리 {loc} · 속도 {speeds} · 종 데이터 {'있음' if sp else '없음'}")

unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
