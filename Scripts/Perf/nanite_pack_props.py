# 탑 실내 팩 소품을 나나이트로(2026-11-30 최적화 패스, docs/systems/performance.md 규칙 1 · 27) — 마켓 팩 메시는 나나이트가 꺼져 있고
# 팩 파일은 고치지 않으므로, L_OpenBeta 의 Tower2 폴더가 쓰는 팩 메시를 /Game/Grimoire/Environment/Tower2/PackNanite/ 로 복사해 나나이트를 켠다.
# 텍스처는 팩 것을 그대로 쓴다. 팩 재질은 「나나이트에서 씀(used_with_nanite)」 표시가 없어 -game · 쿡에서 기본 재질로 바뀌므로
# 쓰는 재질만 PackNanite/Materials 로 복사해 표시를 켜고 메시 복사본 · 맵 덮어쓴 재질을 그쪽으로 돌린다 — 모습은 같고, 나나이트는 드로 콜 · 그림자 드로 콜을 거의 내지 않는다.
#
#   1) 복사(에셋만):  UnrealEditor-Cmd Grimoire.uproject -run=pythonscript -script="<경로>\Scripts\Perf\nanite_pack_props.py" -unattended -nop4 -nosplash -nullrhi
#   2) 맵에서 바꿔 끼우기: GRIM_PACK_NANITE_SWAP=1 로 같은 명령(Tower2 폴더 액터의 메시를 복사본으로). 되돌리기 GRIM_PACK_NANITE_REVERT=1
#   tower2_apply.py 로 방을 다시 놓으면 2) 와 apply_draw_distances.py 를 다시 돌린다.
# 반투명 재질이 하나라도 있는 메시(유리병 등)는 나나이트가 안 되므로 건너뛴다(로그에 남김).
import os

import unreal

MAP_PATH = "/Game/Grimoire/Maps/L_OpenBeta"
DEST = "/Game/Grimoire/Environment/Tower2/PackNanite"
FOLDERS = ("Tower2/",)
PACK_PREFIXES = ("/Game/EnchantedPotionRoom/",)
SWAP = os.environ.get("GRIM_PACK_NANITE_SWAP") == "1"
REVERT = os.environ.get("GRIM_PACK_NANITE_REVERT") == "1"
eal = unreal.EditorAssetLibrary


def log(msg):
    unreal.log(f"pack_nanite: {msg}")


def blend_ok(mesh):
    for i in range(mesh.get_num_sections(0)):
        mat = mesh.get_material(i)
        base = mat.get_base_material() if mat else None
        if base is None:
            continue
        mode = base.get_editor_property("blend_mode")
        if mode not in (unreal.BlendMode.BLEND_OPAQUE, unreal.BlendMode.BLEND_MASKED):
            return False, f"{base.get_name()} {mode}"
    return True, ""


mat_copies = {}


def nanite_material(mat):
    """팩 재질(Material · MaterialInstanceConstant)의 나나이트 표시 복사본. 엔진 · 우리 재질은 그대로"""
    if mat is None:
        return None
    path = mat.get_path_name()
    if not path.startswith(PACK_PREFIXES):
        return mat
    if path in mat_copies:
        return mat_copies[path]
    dst = f"{DEST}/Materials/{mat.get_name()}"
    if not eal.does_asset_exist(dst):
        eal.duplicate_asset(path.split(".")[0], dst)
    copy = unreal.load_asset(dst)
    if isinstance(copy, unreal.MaterialInstanceConstant):
        parent = copy.get_editor_property("parent")
        new_parent = nanite_material(parent)
        if new_parent is not parent:
            unreal.MaterialEditingLibrary.set_material_instance_parent(copy, new_parent)
    elif isinstance(copy, unreal.Material) and not copy.get_editor_property("used_with_nanite"):
        copy.set_editor_property("used_with_nanite", True)
        unreal.MaterialEditingLibrary.recompile_material(copy)
    eal.save_loaded_asset(copy, False)
    mat_copies[path] = copy
    return copy


def copy_path(src_path):
    name = src_path.split("/")[-1].split(".")[0]
    return f"{DEST}/{name}"


if not unreal.EditorLoadingAndSavingUtils.load_map(MAP_PATH):
    raise RuntimeError("맵을 열지 못했다")
wpbl = unreal.WorldPartitionBlueprintLibrary
descs = wpbl.get_actor_descs()
if isinstance(descs, tuple):
    descs = descs[1]
wpbl.load_actors([d.guid for d in descs])
actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors()

comps = []
for actor in actors:
    folder = str(actor.get_folder_path())
    if not any(folder.startswith(f) for f in FOLDERS):
        continue
    for comp in actor.get_components_by_class(unreal.StaticMeshComponent):
        if not comp.static_mesh or isinstance(comp, unreal.InstancedStaticMeshComponent):
            continue
        comps.append((actor, comp))

if REVERT:
    n = 0
    for actor, comp in comps:
        path = comp.static_mesh.get_path_name()
        if path.startswith(DEST + "/"):
            tag = next((str(t) for t in actor.tags if str(t).startswith("PackNaniteFrom=")), None)
            if tag:
                actor.modify()
                comp.modify()
                comp.set_static_mesh(unreal.load_asset(tag.split("=", 1)[1]))
                n += 1
    log(f"되돌림 {n}")
    unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
    raise SystemExit

sources = sorted({c.static_mesh.get_path_name() for _, c in comps if c.static_mesh.get_path_name().startswith(PACK_PREFIXES)})
made, skipped = {}, []
for src in sources:
    mesh = unreal.load_asset(src)
    ok, why = blend_ok(mesh)
    if not ok:
        skipped.append(f"{src.split('.')[-1]}({why})")
        continue
    dst = copy_path(src)
    if not eal.does_asset_exist(dst):
        eal.duplicate_asset(src.split(".")[0], dst)
    copy = unreal.load_asset(dst)
    for i in range(copy.get_num_sections(0)):
        old = copy.get_material(i)
        new = nanite_material(old)
        if new is not old:
            copy.set_material(i, new)
    settings = copy.get_editor_property("nanite_settings")
    if not settings.enabled:
        settings.set_editor_property("enabled", True)
        copy.set_editor_property("nanite_settings", settings)
    eal.save_loaded_asset(copy, False)
    made[src] = copy
log(f"팩 메시 {len(sources)} — 나나이트 복사 {len(made)}(재질 {len(mat_copies)}), 건너뜀 {len(skipped)}: {', '.join(skipped)}")

if SWAP:
    n = 0
    for actor, comp in comps:
        src = comp.static_mesh.get_path_name()
        if src in made:
            actor.modify()
            comp.modify()
            comp.set_static_mesh(made[src])
            # 맵에서 덮어쓴 재질도 나나이트 표시 복사본으로
            for i, mat in enumerate(comp.get_editor_property("override_materials") or []):
                new = nanite_material(mat)
                if mat is not None and new is not mat:
                    comp.set_material(i, new)
            tags = [t for t in actor.tags if not str(t).startswith("PackNaniteFrom=")]
            tags.append(unreal.Name(f"PackNaniteFrom={src}"))
            actor.set_editor_property("tags", tags)
            n += 1
    log(f"맵에서 바꿔 끼움 {n}")
unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
log("끝")
