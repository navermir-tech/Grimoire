# 젬냥 리깅 몸을 다시 가져올 때 지킬 것(Q360 · main 12-02): 가져오기(gemew_rig_check.py import · setup)는 MI_Gemew_<부위>_Rig 를 새로 만들고
# 값을 비우므로, 동행 세션이 넣은 결정 빛 수치(CrystalGlowStrength · CrystalSpill · CrystalMask 텍스처 — make_gemew_crystal.py)를 앞뒤로 보존한다.
#   $env:GRIM_GEMEW_KEEP = "save"    → 가져오기 앞: MI 수치 · 뼈 이름 · 재질 슬롯을 Saved/GemewImportKeep/before.json 에
#   $env:GRIM_GEMEW_KEEP = "restore" → setup 뒤: MI 수치를 되돌리고, 뼈 이름(더한 것만 있는지) · 슬롯 이름 · 경로 · mouth_socket 을 견줘 적는다
#   UnrealEditor-Cmd.exe Grimoire.uproject -run=pythonscript -script="<경로>\Scripts\Creatures\gemew_import_keep.py" -unattended -nop4 -nosplash -nullrhi
import json
import os

import unreal

MODE = os.environ.get("GRIM_GEMEW_KEEP", "save")
D = "/Game/Grimoire/Creatures/Gemew/Rig"
SK = f"{D}/SK_Gemew/SkeletalMeshes/SK_Gemew"
OUT = os.path.join(os.path.abspath(unreal.Paths.project_saved_dir()), "GemewImportKeep")
os.makedirs(OUT, exist_ok=True)
eal = unreal.EditorAssetLibrary
MEL = unreal.MaterialEditingLibrary


def log(m):
    unreal.log(f"gemew_import_keep: {m}")


def find_sk():
    if eal.does_asset_exist(SK):
        return eal.load_asset(SK)
    for p in eal.list_assets(D, recursive=True, include_folder=False):
        a = eal.load_asset(p.split(".")[0])
        if isinstance(a, unreal.SkeletalMesh):
            return a
    return None


def snapshot():
    sk = find_sk()
    bones = []
    if sk:
        # 뼈 이름: 잠깐 액터를 세워 메시 컴포넌트에서 읽는다(GetNumBones · GetBoneName — 언리얼 가져오기 뒤 이름, 점 → 밑줄)
        eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
        act = eas.spawn_actor_from_class(unreal.SkeletalMeshActor, unreal.Vector(0, 0, -100000), unreal.Rotator(0, 0, 0))
        comp = act.get_editor_property("skeletal_mesh_component")
        comp.set_skinned_asset_and_update(sk)
        bones = [str(comp.get_bone_name(i)) for i in range(comp.get_num_bones())]
        eas.destroy_actor(act)
    slots = []
    if sk:
        for s in sk.get_editor_property("materials"):
            mi = s.get_editor_property("material_interface")
            slots.append([str(s.get_editor_property("material_slot_name")), mi.get_path_name() if mi else None])
    mis = {}
    for kind in ("Body", "Membrane", "Whisker"):
        p = f"{D}/MI_Gemew_{kind}_Rig"
        if not eal.does_asset_exist(p):
            continue
        mi = eal.load_asset(p)
        vals = {"scalar": {}, "vector": {}, "texture": {}}
        for nm in MEL.get_scalar_parameter_names(mi):
            vals["scalar"][str(nm)] = MEL.get_material_instance_scalar_parameter_value(mi, nm)
        for nm in MEL.get_vector_parameter_names(mi):
            c = MEL.get_material_instance_vector_parameter_value(mi, nm)
            vals["vector"][str(nm)] = [c.r, c.g, c.b, c.a]
        for nm in MEL.get_texture_parameter_names(mi):
            t = MEL.get_material_instance_texture_parameter_value(mi, nm)
            vals["texture"][str(nm)] = t.get_path_name() if t else None
        # 덮어쓴 값만(부모 기본값과 다른 것)은 MI 의 override 목록에서
        over = {"scalar": [str(x.get_editor_property("parameter_info").get_editor_property("name")) for x in mi.get_editor_property("scalar_parameter_values")],
                "vector": [str(x.get_editor_property("parameter_info").get_editor_property("name")) for x in mi.get_editor_property("vector_parameter_values")],
                "texture": [str(x.get_editor_property("parameter_info").get_editor_property("name")) for x in mi.get_editor_property("texture_parameter_values")]}
        mis[kind] = {"parent": mi.get_editor_property("parent").get_path_name() if mi.get_editor_property("parent") else None, "values": vals, "override": over}
    return {"bones": bones, "slots": slots, "mi": mis}


path = os.path.join(OUT, "before.json")
if MODE == "save":
    snap = snapshot()
    json.dump(snap, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    log(f"저장 뼈 {len(snap['bones'])} · 슬롯 {snap['slots']} · MI 덮어쓴 값 { {k: v['override'] for k, v in snap['mi'].items()} }")
else:
    before = json.load(open(path, encoding="utf-8"))
    for kind, info in before["mi"].items():
        p = f"{D}/MI_Gemew_{kind}_Rig"
        if not eal.does_asset_exist(p):
            log(f"MI 없음 {p}")
            continue
        mi = eal.load_asset(p)
        for nm in info["override"]["scalar"]:
            MEL.set_material_instance_scalar_parameter_value(mi, nm, info["values"]["scalar"][nm])
        for nm in info["override"]["vector"]:
            c = info["values"]["vector"][nm]
            MEL.set_material_instance_vector_parameter_value(mi, nm, unreal.LinearColor(*c))
        for nm in info["override"]["texture"]:
            tp = info["values"]["texture"][nm]
            if tp:
                MEL.set_material_instance_texture_parameter_value(mi, nm, eal.load_asset(tp.split(".")[0]))
        MEL.update_material_instance(mi)
        eal.save_loaded_asset(mi, False)
        log(f"되돌림 {kind}: {info['override']}")
    after = snapshot()
    json.dump(after, open(os.path.join(OUT, "after.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    b0, b1 = set(before["bones"]), set(after["bones"])
    log(f"뼈 전 {len(b0)} · 후 {len(b1)} · 빠짐 {sorted(b0 - b1)} · 더함 {sorted(b1 - b0)}")
    log(f"슬롯 전 {before['slots']}")
    log(f"슬롯 후 {after['slots']}")
    log(f"mouth_socket {'mouth_socket' in b1}")
    for kind in before["mi"]:
        a, b = before["mi"][kind], after["mi"].get(kind, {})
        same = a.get("values") == b.get("values") and a.get("parent") == b.get("parent")
        log(f"MI {kind}: 부모 {b.get('parent')} · 값 같음 {same}")
