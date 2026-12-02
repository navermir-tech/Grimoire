# Q361 지운 뒤 확인 — 확인 맵 · 종 데이터가 빠진 리깅 애셋을 가리키지 않는가(docs/art/rigging-guide.md 「Q361」).
#   UnrealEditor-Cmd.exe Grimoire.uproject -run=pythonscript -script="<경로>\Scripts\Creatures\verify_rig_refs.py" -unattended -nop4 -nosplash -nullrhi
# 맵마다 스켈레탈 메시 액터의 메시 · 재생 애님이 비었는지, 종 데이터(DA_Creature_*)의 RigBody 메시 · 애님이 불려오는지 센다.
import unreal

MAPS = ["/Game/Grimoire/Maps/L_CreatureCheck", "/Game/Grimoire/Maps/L_CreatureCheck_Night", "/Game/Grimoire/Maps/L_RigCheck",
        "/Game/Grimoire/Maps/L_RigCheck_Night", "/Game/Grimoire/Maps/L_GemewRigCheck"]
eal = unreal.EditorAssetLibrary
bad = 0


def log(msg):
    unreal.log(f"verify_rig_refs: {msg}")


for m in MAPS:
    if not eal.does_asset_exist(m):
        log(f"맵 없음 {m}")
        continue
    unreal.EditorLoadingAndSavingUtils.load_map(m)
    actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors()
    n = empty = 0
    for a in actors:
        for c in a.get_components_by_class(unreal.SkeletalMeshComponent):
            n += 1
            mesh = c.get_editor_property("skeletal_mesh_asset")
            anim = None
            try:
                anim = c.get_editor_property("animation_data").get_editor_property("anim_to_play")
            except Exception:
                pass
            if mesh is None or (c.get_editor_property("animation_mode") == unreal.AnimationMode.ANIMATION_SINGLE_NODE and anim is None):
                empty += 1
                log(f"  빈 자리 {m} · {a.get_actor_label()} 메시={mesh is not None} 애님={anim is not None}")
    bad += empty
    log(f"{m}: 스켈레탈 {n} · 빈 것 {empty}")
for p in eal.list_assets("/Game/Grimoire/Creatures/Species", recursive=False, include_folder=False):
    sp = eal.load_asset(p.split(".")[0])
    if not isinstance(sp, unreal.GrimCreatureSpecies):
        continue
    rb = sp.get_editor_property("rig_body")
    mesh = rb.get_editor_property("mesh")
    if mesh is None:
        continue
    miss = [k for k in ("walk_anim", "run_anim", "idle_anim", "death_anim") if rb.get_editor_property(k) is None]
    log(f"{sp.get_name()}: 리깅 몸 {mesh.get_name()} · 빈 애님 {miss or '없음'}")
log(f"끝 — 빈 자리 {bad}")
