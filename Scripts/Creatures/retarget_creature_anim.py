# 네발 생물 애님 리타깃 — Q253 ③(docs/art/creature-3d.md 「리깅 세 길 견줌」). 검은 개(Tripo 자동 리깅 뼈대)의 걷기를
# Rigify 네발 공용 뼈대(art/tools/blender_rigify_quadruped.py — 늑대 메타리그 이름)를 쓰는 종으로 옮긴다.
#  - IK 릭 둘(소스 Tripo · 대상 Rigify)에 같은 이름의 사슬(척추 · 머리 · 꼬리 · 다리 넷)을 만들고, 리타깃터가 이름으로 짝짓는다.
#  - FK 회전 복사만(IK 목표 없음) — 다리 길이 비율이 달라도 각도만 옮긴다. 발 미끄러짐은 RigBody.WalkAnimSpeed 로 맞춘다.
#  - 결과 애님은 대상 종의 Rig 폴더에 <대상메시>_<소스애님이름>.
#   $env:GRIM_RT_TARGET="FoxfireFox"  (Rig 폴더 안 스켈레탈 메시를 찾는다)
#   UnrealEditor-Cmd.exe Grimoire.uproject -run=pythonscript -script="<경로>\Scripts\Creatures\retarget_creature_anim.py" -unattended -nop4 -nosplash -nullrhi
import os

import unreal

ROOT = "/Game/Grimoire/Creatures"
RT_DIR = f"{ROOT}/Shared/Retarget"
eal = unreal.EditorAssetLibrary
tools = unreal.AssetToolsHelpers.get_asset_tools()

SOURCE = dict(
    mesh=f"{ROOT}/BlackDog/Rig/SK_BlackDog_walk/SkeletalMeshes/SK_BlackDog_walk",
    anims=[f"{ROOT}/BlackDog/Rig/SK_BlackDog_walk/SkeletalMeshes/SK_BlackDog_walk_Anim"],
    rig="IK_Quadruped_Tripo",
    root="tripo::Spine_0",
    chains={
        "Spine": ("tripo::Spine_0", "tripo::Spine_2"),
        "Head": ("tripo::Head_0", "tripo::Head_4"),
        "Tail": ("tripo::Tail_0", "tripo::Tail_3"),
        "FrontLeftLeg": ("tripo::0_Left_Limb_0", "tripo::0_Left_Limb_3"),
        "FrontRightLeg": ("tripo::0_Right_Limb_0", "tripo::0_Right_Limb_3"),
        "BackLeftLeg": ("tripo::1_Left_Limb_0", "tripo::1_Left_Limb_3"),
        "BackRightLeg": ("tripo::1_Right_Limb_0", "tripo::1_Right_Limb_3"),
    },
)
TARGET = dict(
    rig="IK_Quadruped_Rigify",
    root="spine.004",
    chains={
        "Spine": ("spine.005", "spine.008"),
        "Head": ("spine.009", "spine.011"),
        "Tail": ("spine.003", "spine"),
        "FrontLeftLeg": ("front_thigh.L", "front_toe.L"),
        "FrontRightLeg": ("front_thigh.R", "front_toe.R"),
        "BackLeftLeg": ("thigh.L", "toe.L"),
        "BackRightLeg": ("thigh.R", "toe.R"),
    },
)


def log(msg):
    unreal.log(f"retarget_creature: {msg}")


def bone_names(mesh):
    skel = mesh.get_editor_property("skeleton")
    pose = unreal.AnimPoseExtensions.get_reference_pose(skel)
    return [str(n) for n in unreal.AnimPoseExtensions.get_bone_names(pose)]


def resolve(name, names):
    # 가져오기가 뼈 이름의 「::」 · 「.」 를 바꾼다(12-01 — tripo::Spine_0 를 못 찾음) — 같은 뜻의 후보를 차례로
    for cand in (name, name.replace("::", "_"), name.replace("::", "__"), name.replace(".", "_"), name.split("::")[-1]):
        if cand in names:
            return cand
    raise RuntimeError(f"뼈 없음 {name} — 있는 뼈 {names}")


def make_rig(name, mesh, spec):
    names = bone_names(mesh)
    log(f"{mesh.get_name()} 뼈 {len(names)}: {names[:12]} …")
    spec = dict(spec, root=resolve(spec["root"], names),
                chains={k: (resolve(a, names), resolve(b, names)) for k, (a, b) in spec["chains"].items()})
    path = f"{RT_DIR}/{name}"
    # 같은 세션에서 지우고 같은 이름으로 다시 만들면 create_asset 이 None 을 준다(12-01) — 있으면 실어서 사슬만 비운다
    rig = eal.load_asset(path) if eal.does_asset_exist(path) else tools.create_asset(name, RT_DIR, unreal.IKRigDefinition, unreal.IKRigDefinitionFactory())
    c = unreal.IKRigController.get_controller(rig)
    c.set_skeletal_mesh(mesh)
    for ch in list(c.get_retarget_chains()):
        c.remove_retarget_chain(ch.get_editor_property("chain_name"))
    c.set_retarget_root(spec["root"])
    for chain, (start, end) in spec["chains"].items():
        c.add_retarget_chain(chain, start, end, "")
    log(f"IK 릭 {path}: 뿌리 {c.get_retarget_root()} · 사슬 {[str(ch) for ch in c.get_retarget_chains()]}")
    eal.save_loaded_asset(rig, False)
    return rig


target_sp = os.environ.get("GRIM_RT_TARGET", "FoxfireFox")
target_mesh_path = next(p.split(".")[0] for p in eal.list_assets(f"{ROOT}/{target_sp}/Rig", recursive=True)
                        if isinstance(eal.load_asset(p), unreal.SkeletalMesh))
src_mesh = eal.load_asset(SOURCE["mesh"])
tgt_mesh = eal.load_asset(target_mesh_path)
eal.make_directory(RT_DIR)
src_rig = make_rig(SOURCE["rig"], src_mesh, SOURCE)
tgt_rig = make_rig(TARGET["rig"] + "_" + target_sp, tgt_mesh, TARGET)

rtg_name = f"RTG_Tripo_To_{target_sp}"
rtg_path = f"{RT_DIR}/{rtg_name}"
rtg = eal.load_asset(rtg_path) if eal.does_asset_exist(rtg_path) else tools.create_asset(rtg_name, RT_DIR, unreal.IKRetargeter, unreal.IKRetargetFactory())
rc = unreal.IKRetargeterController.get_controller(rtg)
rc.remove_all_ops()
rc.set_ik_rig(unreal.RetargetSourceOrTarget.SOURCE, src_rig)
rc.set_ik_rig(unreal.RetargetSourceOrTarget.TARGET, tgt_rig)
try:
    rc.add_default_ops()
    rc.assign_ik_rig_to_all_ops(unreal.RetargetSourceOrTarget.TARGET, tgt_rig)
    rc.assign_ik_rig_to_all_ops(unreal.RetargetSourceOrTarget.SOURCE, src_rig)
except Exception as e:  # 버전마다 다르다 — 없으면 기본 단계로
    log(f"기본 단계 넣기 건너뜀: {e}")
rc.auto_map_chains(unreal.AutoMapChainType.EXACT, True)
log(f"리타깃터 {rtg_path}: 단계 {rc.get_num_retarget_ops()}")
eal.save_loaded_asset(rtg, False)

assets = [eal.find_asset_data(a) for a in SOURCE["anims"]]
try:
    out = unreal.IKRetargetBatchOperation.duplicate_and_retarget(assets, src_mesh, tgt_mesh, rtg, "", "", f"{target_sp}_", "")
except Exception as e:
    raise RuntimeError(f"리타깃 실패: {e}")
dest = target_mesh_path.rsplit("/", 1)[0]
for ad in out:
    p = str(ad.package_name)
    a = eal.load_asset(p)
    name = p.rsplit("/", 1)[1]
    new = f"{dest}/{name}"
    if p != new:
        if eal.does_asset_exist(new):
            eal.delete_asset(new)
        eal.rename_asset(p, new)
        a = eal.load_asset(new)
    log(f"리타깃 결과 {new} — {type(a).__name__} 길이 {a.get_play_length():.2f} s")
unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
