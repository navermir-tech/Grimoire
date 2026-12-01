# 리깅 몸(스켈레탈 메시)의 둘째 재질 슬롯 손보기 — import_creature_rig.py(공용, 첫 슬롯만) 다음에 돈다(생물 3D 2026-12-02, 라이쥬 꼬리).
#  - import_creature_rig.py 는 텍스처를 이름 끝(basecolor · normal · _rm)으로 고르고 못 고르면 sRGB 로 가른다 — 둘째 슬롯 텍스처(T_Raiju_Tail_BC …)가
#    알파벳 순으로 먼저 나와 몸 MI 에 꼬리 텍스처가 들어갈 수 있다 → 몸 MI(MI_<종>_Set)의 텍스처를 몸 것(<Tripo>_basecolor · _normal · _rm)으로 다시 넣는다.
#  - 둘째 슬롯(이름에 부위가 든 것 — RaijuTail)이 가리키는 가져오기 MI 를 M_GrimCreature 자식으로 바꾸고 부위 텍스처(T_<종>_<부위>_*) ·
#    정적 메시 MI_<종>_<부위> 의 값을 넣은 뒤 MI_<종>_<부위>_Set 으로 이름을 바꾼다(슬롯은 건드리지 않는다 — 파이썬으로 바꾸면 저장 뒤 비었다, import_creature_rig.py 주석).
#   GRIM_RIG_EXTRA="Raiju/Rig/SK_Raiju_set|Raiju|Tail|MI_Raiju_Set;…"  UnrealEditor-Cmd.exe Grimoire.uproject -run=pythonscript -script=<이 파일> -unattended -nop4 -nosplash -nullrhi
import os

import unreal

eal = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary
ROOT = "/Game/Grimoire/Creatures"


def log(msg):
    unreal.log(f"rig_extra_slots: {msg}")


def run(dest, species, part, body_mi_name):
    folder = f"{ROOT}/{dest}"
    meshes = [eal.load_asset(p) for p in eal.list_assets(folder, recursive=True)]
    mesh = next((m for m in meshes if isinstance(m, unreal.SkeletalMesh)), None)
    if mesh is None:
        raise RuntimeError(f"스켈레탈 메시 없음 {folder}")
    texs = [m for m in meshes if isinstance(m, unreal.Texture2D)]
    body = {}
    partt = {}
    for t in texs:
        n = t.get_name().lower()
        if f"_{part.lower()}_" in n:
            key = "BC" if n.endswith("_bc") else "N" if n.endswith("_n") else "RM" if n.endswith("_rm") else None
            if key:
                partt[key] = t
        else:
            key = "BC" if n.endswith("basecolor") else "N" if n.endswith("normal") else "RM" if n.endswith("_rm") else None
            if key:
                body[key] = t
    log(f"몸 텍스처 {[(k, v.get_name()) for k, v in body.items()]} · {part} {[(k, v.get_name()) for k, v in partt.items()]}")
    master = eal.load_asset(f"{ROOT}/Shared/M_GrimCreature")
    names = {"BC": "BaseColor", "N": "Normal", "RM": "RM"}
    # 몸 MI 텍스처 바로잡기
    body_mi = eal.load_asset(f"{ROOT}/{species}/{body_mi_name}")
    if body_mi:
        for k, v in body.items():
            mel.set_material_instance_texture_parameter_value(body_mi, names[k], v)
        mel.update_material_instance(body_mi)
        eal.save_loaded_asset(body_mi, False)
    # 둘째 슬롯
    mats = mesh.get_editor_property("materials")
    slot = next((m for m in mats if part.lower() in str(m.get_editor_property("material_slot_name")).lower()), None)
    if slot is None:
        raise RuntimeError(f"슬롯 「{part}」 없음: {[str(m.get_editor_property('material_slot_name')) for m in mats]}")
    mi = slot.get_editor_property("material_interface")
    if not isinstance(mi, unreal.MaterialInstanceConstant):
        raise RuntimeError(f"슬롯 「{part}」 가 MI 가 아님: {mi}")
    src = eal.load_asset(f"{ROOT}/{species}/MI_{species}_{part}")
    mel.set_material_instance_parent(mi, master)
    for k, v in partt.items():
        if k == "N":
            v.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_NORMALMAP)
            v.set_editor_property("srgb", False)
        if k == "RM":
            v.set_editor_property("srgb", False)
        eal.save_loaded_asset(v, False)
        mel.set_material_instance_texture_parameter_value(mi, names[k], v)
    if src:
        for name in mel.get_scalar_parameter_names(src):
            mel.set_material_instance_scalar_parameter_value(mi, name, mel.get_material_instance_scalar_parameter_value(src, name))
        for name in mel.get_vector_parameter_names(src):
            mel.set_material_instance_vector_parameter_value(mi, name, mel.get_material_instance_vector_parameter_value(src, name))
    mel.set_material_instance_static_switch_parameter_value(mi, "UseSexPuff", False)
    mel.update_material_instance(mi)
    eal.save_loaded_asset(mi, False)
    want = f"{ROOT}/{species}/MI_{species}_{part}_Set"
    old = mi.get_path_name().split(".")[0]
    if old != want:
        if eal.does_asset_exist(want):
            eal.delete_asset(want)
        if not eal.rename_asset(old, want):
            raise RuntimeError(f"이름 바꾸기 실패 {old} → {want}")
    eal.save_loaded_asset(mesh, False)
    log(f"{species}: 슬롯 「{part}」 ← {want}(값 {src.get_name() if src else '-'}) · 몸 {body_mi_name} 텍스처 바로잡음")


for item in [x for x in os.environ.get("GRIM_RIG_EXTRA", "").split(";") if x.strip()]:
    d, sp, part, bmi = item.split("|")
    run(d, sp, part, bmi)
unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
