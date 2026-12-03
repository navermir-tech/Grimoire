# 마법 생물 리깅 메시(Tripo 자동 리깅 → art/tools/blender_rig_cleanup.py)를 언리얼 스켈레탈 메시 · 스켈레톤 · 애님으로 가져온다
# — docs/art/creature-3d.md 「리깅 시범」 · 「게임 안 리깅 몸」.
#  - LOD: 자동 LOD 3 단 더(Q307 — 리토폴로지 2 ~ 3만 면 + 50 % · 25 % · 12.5 %).
#  - 재질: 리토폴로지 뒤 새 UV 라 정적 메시 텍스처를 못 쓴다 → 가져오기가 만든 MI 를 M_GrimCreature 자식으로 바꿔(마스크 값은 MI_<종> 것)
#    정적 스위치 UseSexPuff 를 켜고(성별 부위 정점 마스크 — Q254) MI_<종>_Rig 로 이름을 바꾼다.
#   $env:GRIM_RIG_GLB="C:\...\SK_BlackDog_walk.glb"; $env:GRIM_RIG_DEST="BlackDog/Rig"; $env:GRIM_RIG_SPECIES="BlackDog"
#   (그다음 $env:GRIM_RIG_SKIP_IMPORT="1" 로 한 번 더 — LOD · 재질)
#   암컷 몸(Q342): GRIM_RIG_SHARE_SKELETON=<수컷 스켈레톤 경로> — 둘째 판에서 두 스켈레톤을 호환으로 묶고 제 애님을 지움(수컷 애님을 같이 씀)
#   GRIM_RIG_SPECIES_MI=1: 슬롯 MI = MI_<종> 의 자식(덮어쓴 값 없음 — 같은 GLB · 같은 UV, 리깅 품질 몸). 견줌(Q307)용: GRIM_RIG_MI=MI_<이름>(기본 MI_<종>_Rig) · GRIM_RIG_NANITE=1(나나이트 켬 · LOD 안 만듦) · GRIM_RIG_PUFF=0(성별 부풀림 WPO 끔 —
#   나나이트에서 WPO 는 느린 프로그래머블 래스터로 간다)
#   GRIM_RIG_LODS="<LOD1.glb>;<LOD2.glb>;<LOD3.glb>": 자동 LOD 대신 블렌더가 만든 LOD 메시(art/tools/blender_feather_merge.py — 깃 날개 덮깃 줄 · 뼈 덜기)를
#   ImportLOD 로 넣는다(그 LOD 가 무게 준 뼈만 평가 — 게임 스레드). GRIM_RIG_LOD_DIST="12,30,60": LOD 가 바뀌는 거리(m, 가로 90° 시야 · 16:9 화면 크기로 바꿔 넣음)
#   UnrealEditor-Cmd.exe Grimoire.uproject -run=pythonscript -script="<경로>\Scripts\Creatures\import_creature_rig.py" -unattended -nop4 -nosplash -nullrhi
import os
import sys

import unreal

ROOT = "/Game/Grimoire/Creatures"
eal = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary
LOD_COUNT = 4  # LOD0 + 자동 3 단


def log(msg):
    unreal.log(f"import_creature_rig: {msg}")


dest = f"{ROOT}/{os.environ['GRIM_RIG_DEST']}"
species = os.environ.get("GRIM_RIG_SPECIES", "")
# 두 번 돌린다: ① 가져오기만 ② GRIM_RIG_SKIP_IMPORT=1 로 LOD · 재질. 한 번에 하면 Interchange 가 스크립트 뒤에 마무리하며
# 자기 재질을 슬롯에 다시 넣어(지운 재질 → 빈 슬롯 → 게임에서 회색, 12-01) 고친 것이 사라졌다.
SKIP_IMPORT = bool(os.environ.get("GRIM_RIG_SKIP_IMPORT"))
NANITE = os.environ.get("GRIM_RIG_NANITE") == "1"
PUFF = os.environ.get("GRIM_RIG_PUFF", "1") != "0"
if not SKIP_IMPORT:
    task = unreal.AssetImportTask()
    task.set_editor_property("filename", os.environ["GRIM_RIG_GLB"])
    task.set_editor_property("destination_path", dest)
    task.set_editor_property("automated", True)
    task.set_editor_property("replace_existing", True)
    task.set_editor_property("save", True)
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    paths = list(task.get_editor_property("imported_object_paths"))
else:
    # 한 Rig 폴더에 메시가 여럿(걷기 · 세트 · 암컷)이면 첫 것을 잡아 엉뚱한 메시를 고쳤다(12-01) — GLB 이름과 같은 하위 폴더만
    stem = os.path.splitext(os.path.basename(os.environ.get("GRIM_RIG_GLB", "")))[0]
    sub = f"{dest}/{stem}" if stem and eal.does_directory_exist(f"{dest}/{stem}") else dest
    paths = list(eal.list_assets(sub, recursive=True))
mesh = None
for p in paths:
    a = unreal.load_asset(p)
    extra = ""
    if isinstance(a, unreal.SkeletalMesh):
        mesh = a
        b = a.get_bounds()
        extra = f" 경계 반지름 {b.sphere_radius:.0f} · 상자 {b.box_extent}"
    elif isinstance(a, unreal.AnimSequence):
        extra = f" 길이 {a.get_play_length():.2f} s"
    log(f"{type(a).__name__} {p}{extra}")

if mesh and not SKIP_IMPORT:
    log("가져옴 — LOD · 재질은 GRIM_RIG_SKIP_IMPORT=1 로 한 번 더")
    mesh = None
# 경계 넓히기 GRIM_RIG_BOUNDS_EXT="가로,위"(cm): 게임은 고정 경계(쉰 자세 상자 — GrimCreature 의 bComponentUseFixedSkelBounds)를 쓴다.
# 나는 · 죽는 동작에서 몸이 그 상자 밖으로 나가면 그림자 캐시가 못 따라가 바닥에 옛 그림자 조각이 남는다(번개매 12-03 — 착지 · 죽은 뒤).
# 값은 art/tools/rig_pose_bounds.py 가 동작 전부를 재서 낸다. 아래쪽은 넓히지 않는다(경계 바닥이 발을 땅에 붙이는 기준).
# GRIM_RIG_BOUNDS_ONLY=1(+ GRIM_RIG_SKIP_IMPORT=1): 이미 가져온 몸에 경계만 다시(LOD 거리는 새 반지름으로 다시 셈, 재질 · LOD 메시는 그대로)
BOUNDS_ONLY = os.environ.get("GRIM_RIG_BOUNDS_ONLY") == "1"
ext = [float(x) for x in os.environ.get("GRIM_RIG_BOUNDS_EXT", "").split(",") if x.strip()]
if mesh and (len(ext) == 2 or BOUNDS_ONLY):
    ext = ext if len(ext) == 2 else [0.0, 0.0]
    before = mesh.get_bounds()
    mesh.set_editor_property("positive_bounds_extension", unreal.Vector(ext[0], ext[0], ext[1]))
    mesh.set_editor_property("negative_bounds_extension", unreal.Vector(ext[0], ext[0], 0))
    after = mesh.get_bounds()
    eal.save_loaded_asset(mesh, False)
    log(f"경계 넓힘 가로 ±{ext[0]:.0f} · 위 +{ext[1]:.0f} cm — 상자 반크기 ({before.box_extent.x:.0f}, {before.box_extent.y:.0f}, {before.box_extent.z:.0f}) → "
        f"({after.box_extent.x:.0f}, {after.box_extent.y:.0f}, {after.box_extent.z:.0f}) · 반지름 {before.sphere_radius:.0f} → {after.sphere_radius:.0f} · "
        f"바닥 z {before.origin.z - before.box_extent.z:.1f} → {after.origin.z - after.box_extent.z:.1f}")
if mesh and BOUNDS_ONLY:
    if os.environ.get("GRIM_RIG_LODS"):  # LOD 거리 표는 반지름으로 화면 크기를 센다 — 넓힌 반지름으로 다시
        sys.path.insert(0, os.path.join(unreal.SystemLibrary.get_project_directory(), "Scripts", "Creatures"))
        import rig_lod_settings
        dist = [float(x) for x in os.environ.get("GRIM_RIG_LOD_DIST", "12,30,60").split(",")]
        sizes, radius = rig_lod_settings.apply(mesh, dist)
        log(f"LOD 거리 다시 — 반지름 {radius:.0f} cm · 화면 크기 {sizes} (거리 {dist} m)")
    mesh = None
# 같은 뼈대 몸(암컷 몸 — Q342): 메시의 스켈레톤은 파이썬에서 못 바꾼다(읽기 전용) → 두 스켈레톤을 서로 「호환 스켈레톤」으로 묶어
# 수컷 애님을 암컷 몸에서 그대로 돌린다. 가져오기가 만든 암컷 애님은 지운다(같은 동작이 둘이 되지 않게)
SHARE = os.environ.get("GRIM_RIG_SHARE_SKELETON", "")
if mesh and SKIP_IMPORT and SHARE:
    male = eal.load_asset(SHARE)
    own = mesh.get_editor_property("skeleton")
    for a_, b_ in ((own, male), (male, own)):
        lst = list(a_.get_editor_property("compatible_skeletons"))
        if not any(x.get_path_name() == b_.get_path_name() for x in lst if x):
            lst.append(b_)
        a_.set_editor_property("compatible_skeletons", lst)
        eal.save_loaded_asset(a_, False)
    mesh_dir = mesh.get_path_name().split("/SkeletalMeshes/")[0]
    gone = [p.split(".")[0] for p in eal.list_assets(mesh_dir, recursive=True) if isinstance(eal.load_asset(p), unreal.AnimSequence)]
    for p in gone:
        eal.delete_asset(p)
    log(f"호환 스켈레톤 {own.get_name()} ↔ {male.get_name()} · 지운 애님 {len(gone)}")

if mesh and NANITE:
    ns = mesh.get_editor_property("nanite_settings")
    ns.set_editor_property("enabled", True)
    mesh.set_editor_property("nanite_settings", ns)
    eal.save_loaded_asset(mesh, False)
    log(f"나나이트 켬 — {mesh.get_editor_property('nanite_settings').get_editor_property('enabled')}")
elif mesh and os.environ.get("GRIM_RIG_LODS"):
    sub = unreal.get_editor_subsystem(unreal.SkeletalMeshEditorSubsystem)
    files = [f for f in os.environ["GRIM_RIG_LODS"].split(";") if f]
    if sub.get_lod_count(mesh) > 1:
        sub.remove_lods(mesh, list(range(1, sub.get_lod_count(mesh))))
    for i, f in enumerate(files, 1):
        r = sub.import_lod(mesh, i, f)
        log(f"LOD{i} 가져옴 {r} ← {os.path.basename(f)}")
    # 바뀌는 거리(m) — 설정 에셋 LODS_<메시> 로(임시 객체로는 값이 안 옮겨졌다, rig_lod_settings.py)
    dist = [float(x) for x in os.environ.get("GRIM_RIG_LOD_DIST", "12,30,60").split(",")]
    sys.path.insert(0, os.path.join(unreal.SystemLibrary.get_project_directory(), "Scripts", "Creatures"))
    import rig_lod_settings
    sizes, radius = rig_lod_settings.apply(mesh, dist)
    log(f"LOD {len(files)} 단 가져옴 — 반지름 {radius:.0f} cm · 화면 크기 {sizes} (거리 {dist} m)")
elif mesh:
    sub = unreal.get_editor_subsystem(unreal.SkeletalMeshEditorSubsystem)
    ok = sub.regenerate_lod(mesh, LOD_COUNT, True, False)
    verts = [sub.get_num_verts(mesh, i) for i in range(sub.get_lod_count(mesh))]
    log(f"LOD 다시 만듦 {ok} — 정점 {verts}")

# GRIM_RIG_SPECIES_MI=1(리깅 품질 4 판 — 메인 2026-12-02): 리깅 GLB 가 생물 3D 의 SM_<종>.glb 에서 와 UV 가 같으면 MI_<종>(마법 층 포함)을 그대로 쓴다.
# 슬롯을 MI_<종> 으로 바꾸는 것은 파이썬에서 저장되지 않아(다시 열면 빈 슬롯 — 12-01, 12-02 다시 봄) 슬롯의 가져오기 MI 를 MI_<종> 의 자식으로 바꾸고
# 덮어쓴 값을 모두 지워(텍스처 · 마법 층 값 · 스위치 모두 MI_<종> 것을 물려받음) MI_<종>_Set 으로 이름을 바꾼다. 가져오기 텍스처(Tripo 원본 색)는
# 아무도 안 가리키면 지운다 — 예전 Set MI 는 그 원본 텍스처를 써서 생물 3D 가 고친 색(T_<종>_BC)과 달랐다
USE_SPECIES_MI = os.environ.get("GRIM_RIG_SPECIES_MI") == "1"
if mesh and species and USE_SPECIES_MI:
    base_mi = eal.load_asset(f"{ROOT}/{species}/MI_{species}")
    # 슬롯마다: 같은 이름 슬롯의 정적 메시 MI 를 부모로(라이쥬 꼬리 슬롯 RaijuTail → MI_Raiju_Tail), 없으면 MI_<종>
    sm_map = {}
    for p in eal.list_assets(f"{ROOT}/{species}/SM_{species}", recursive=True):
        a = eal.load_asset(p)
        if isinstance(a, unreal.StaticMesh):
            for sm_slot in a.get_editor_property("static_materials"):
                sm_map[str(sm_slot.get_editor_property("material_slot_name")).lower()] = sm_slot.get_editor_property("material_interface")
    # GRIM_RIG_OWN_SLOTS="<슬롯>=<재질 에셋 경로>;…": 그 종에만 있는 따로 리깅한 부위(흙닭 뜬 돌 — 제 UV · 제 텍스처)는 몸 MI 를 물려받으면
    # 몸 텍스처가 입혀진다 → 이름이 같은 슬롯은 적어 준 재질(그 부위 정적 메시의 재질)을 부모로 하고 MI_<슬롯>_Set 으로 둔다(12-03).
    own = {}
    for pair in os.environ.get("GRIM_RIG_OWN_SLOTS", "").split(";"):
        if "=" in pair:
            k, v = pair.split("=", 1)
            a = eal.load_asset(v.strip())
            if a is None:
                raise RuntimeError(f"GRIM_RIG_OWN_SLOTS 재질이 없음: {v}")
            own[k.strip().lower()] = (k.strip(), a)
    done = []
    keep = set()  # 깃 텍스처 — 이름 바꾼 MI 의 참조를 자산 레지스트리가 아직 몰라 아래 「안 가리키면 지움」에 걸린다(12-03 번개매)
    for sk_slot in mesh.get_editor_property("materials"):
        slot_mi = sk_slot.get_editor_property("material_interface")
        if not isinstance(slot_mi, unreal.MaterialInstanceConstant):
            continue
        sname = str(sk_slot.get_editor_property("material_slot_name")).lower()
        parent = sm_map.get(sname) or next((v for k, v in sm_map.items() if k and (k in sname or sname in k) and v), None)
        if parent is None or not parent.get_name().startswith(f"MI_{species}"):
            parent = base_mi
        mi_path = f"{ROOT}/{species}/{parent.get_name()}_Set"
        if sname in own:
            parent = own[sname][1]
            mi_path = f"{ROOT}/{species}/MI_{own[sname][0]}_Set"
        mel.set_material_instance_parent(slot_mi, parent)
        mel.clear_all_material_instance_parameters(slot_mi)
        if sname == "feathers":
            # 깃 카드 슬롯(art/tools/blender_feather_wing.py — 깃 전용 아틀라스를 wingref 에서 구움): 부모 MI_<종>(마법 층 · 밤 빛 값을 물려받음)에
            # 텍스처만 깃 셋(<…>_feathers_bc · _n · _rm)으로 — 정적 메시에는 이 슬롯이 없다(docs/art/rigging-guide.md 「v9」)
            ftex = {}
            mdir = mesh.get_path_name().split("/SkeletalMeshes/")[0]
            for p in eal.list_assets(mdir, recursive=True):
                a = eal.load_asset(p)
                if isinstance(a, unreal.Texture2D) and "feathers" in a.get_name().lower():
                    n = a.get_name().lower()
                    ftex["BaseColor" if n.endswith("_bc") else "Normal" if n.endswith("_n") else "RM" if n.endswith("_rm") else "?"] = a
            for k, t in ftex.items():
                if k != "?":
                    mel.set_material_instance_texture_parameter_value(slot_mi, k, t)
                    keep.add(t.get_path_name().split(".")[0])
            # QA-RIG-071: 평평한 깃 카드는 해를 고르게 받아 털(어두운 결이 구워진 몸 텍스처)보다 밝다 — 마스크 밖(회색) 색만 부모 값 × GRIM_RIG_FEATHER_TINT
            ftint = float(os.environ.get("GRIM_RIG_FEATHER_TINT", "1") or "1")
            if ftint != 1.0:
                pv = mel.get_material_instance_vector_parameter_value(parent, "UnmaskedTint")
                mel.set_material_instance_vector_parameter_value(slot_mi, "UnmaskedTint", unreal.LinearColor(pv.r * ftint, pv.g * ftint, pv.b * ftint, pv.a))
            # 평평한 카드의 비낀 반사(스페큘러)는 색 곱으로 안 준다 — 거칠기 곱(GRIM_RIG_FEATHER_ROUGH)을 부모 값 × 로
            frough = float(os.environ.get("GRIM_RIG_FEATHER_ROUGH", "1") or "1")
            if frough != 1.0:
                rv = mel.get_material_instance_scalar_parameter_value(parent, "RoughnessScale")
                mel.set_material_instance_scalar_parameter_value(slot_mi, "RoughnessScale", rv * frough)
            mi_path = f"{ROOT}/{species}/MI_{species}_Feathers"
            log(f"깃 슬롯 텍스처 {[(k, t.get_name()) for k, t in ftex.items()]} · 회색 곱 {ftint} · 거칠기 곱 {frough}")
        mel.update_material_instance(slot_mi)
        eal.save_loaded_asset(slot_mi, False)
        old_path = slot_mi.get_path_name().split(".")[0]
        if old_path != mi_path:
            if eal.does_asset_exist(mi_path):
                eal.delete_asset(mi_path)
            if not eal.rename_asset(old_path, mi_path):
                raise RuntimeError(f"이름 바꾸기 실패 {old_path} → {mi_path}")
        done.append(f"{sname} → {parent.get_name()}")
    if not done:
        raise RuntimeError(f"슬롯에 MI 가 없음: {[m.get_editor_property('material_interface') for m in mesh.get_editor_property('materials')]}")
    eal.save_loaded_asset(mesh, False)
    mesh_dir = mesh.get_path_name().split("/SkeletalMeshes/")[0]
    gone = []
    for sub_dir in ("Materials", "Textures"):
        d = f"{mesh_dir}/{sub_dir}"
        if not eal.does_directory_exist(d):
            continue
        for p in eal.list_assets(d, recursive=True):
            pp = p.split(".")[0]
            if pp in keep:
                continue
            if not eal.find_package_referencers_for_asset(pp, False):
                eal.delete_asset(pp)
                gone.append(pp.split("/")[-1])
    mats = mesh.get_editor_property("materials")
    log(f"재질(덮어쓴 값 없는 자식) {done} · 슬롯 {[m.get_editor_property('material_interface').get_name() if m.get_editor_property('material_interface') else None for m in mats]} · 지운 가져오기 {gone}")
if mesh and species and not USE_SPECIES_MI:
    texs = {}
    mesh_dir = mesh.get_path_name().split("/SkeletalMeshes/")[0]
    for p in eal.list_assets(mesh_dir, recursive=True):
        a = eal.load_asset(p)
        if isinstance(a, unreal.Texture2D):
            n = a.get_name().lower()  # Interchange 이름: <파일>_basecolor · _normal · _rm
            cs = a.get_editor_property("compression_settings")
            key = ("BC" if n.endswith("basecolor") else "N" if n.endswith("normal") else "RM" if n.endswith("_rm") else
                   "N" if cs == unreal.TextureCompressionSettings.TC_NORMALMAP else "BC" if a.get_editor_property("srgb") else "RM")
            texs.setdefault(key, a)
    log(f"텍스처 {[(k, v.get_name()) for k, v in texs.items()]}")
    base_mi = eal.load_asset(f"{ROOT}/{species}/MI_{species}")
    mi_path = f"{ROOT}/{species}/{os.environ.get('GRIM_RIG_MI', f'MI_{species}_Rig')}"
    # 슬롯은 건드리지 않는다 — 스켈레탈 메시 슬롯을 파이썬으로 바꾸면 메모리에선 바뀌어도 다시 열면 비어 있었다(12-01, 두 번 돌려도 같음 →
    # 게임에서 회색 기본 재질). 대신 슬롯이 가리키는 가져오기 재질(MI)을 M_GrimCreature 자식으로 바꿔 값을 넣고 MI_<종>_Rig 로 이름을 바꾼다
    # (이름 바꾸기는 참조를 따라 고친다).
    slot_mi = next((m.get_editor_property("material_interface") for m in mesh.get_editor_property("materials")
                    if isinstance(m.get_editor_property("material_interface"), unreal.MaterialInstanceConstant)), None)
    if slot_mi is None:
        raise RuntimeError(f"슬롯에 MI 가 없음: {[m.get_editor_property('material_interface') for m in mesh.get_editor_property('materials')]}")
    mi = slot_mi
    mel.set_material_instance_parent(mi, base_mi.get_editor_property("parent"))
    for k in ("BC", "N", "RM"):
        if k in texs:
            mel.set_material_instance_texture_parameter_value(mi, {"BC": "BaseColor", "N": "Normal", "RM": "RM"}[k], texs[k])
    for name in mel.get_scalar_parameter_names(base_mi):
        mel.set_material_instance_scalar_parameter_value(mi, name, mel.get_material_instance_scalar_parameter_value(base_mi, name))
    for name in mel.get_vector_parameter_names(base_mi):
        mel.set_material_instance_vector_parameter_value(mi, name, mel.get_material_instance_vector_parameter_value(base_mi, name))
    mel.set_material_instance_static_switch_parameter_value(mi, "UseSexPuff", PUFF)
    mel.update_material_instance(mi)
    eal.save_loaded_asset(mi, False)
    old_path = mi.get_path_name().split(".")[0]
    if old_path != mi_path:
        if eal.does_asset_exist(mi_path):
            eal.delete_asset(mi_path)  # 지난번 따로 만든 MI(아무 슬롯도 안 가리킴)
        if not eal.rename_asset(old_path, mi_path):
            raise RuntimeError(f"이름 바꾸기 실패 {old_path} → {mi_path}")
    eal.save_loaded_asset(mesh, False)
    mats = mesh.get_editor_property("materials")
    log(f"재질 {mi_path} (슬롯 {len(mats)} → {[m.get_editor_property('material_interface').get_name() for m in mats]})")

for p in eal.list_assets(dest, recursive=True):
    log(f"자산 {p}")
unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
