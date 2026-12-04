"""나눠 준 판에서만 기본 무늬로 그려지는 재질을 찾아 쓰임새 표시를 켠다(docs/dev/packaging 「재질」).

에디터는 재질에 「나나이트」·「인스턴스」 표시가 없어도 그때그때 다시 만들어 그리지만, 쿡한 판은 기본 재질로 그린다
(로그 "missing usage flag ... Default Material will be used in game").

    UnrealEditor-Cmd Grimoire.uproject -run=pythonscript -script="Scripts/Build/fix_material_usage.py" -nullrhi -unattended -nosplash
    # 끝에 MATUSAGE_RESULT 줄. 인자 --check 면 고치지 않고 찾기만
"""
import sys
import unreal

CHECK_ONLY = "--check" in sys.argv
registry = unreal.AssetRegistryHelpers.get_asset_registry()
registry.search_all_assets(True)
library = unreal.MaterialEditingLibrary


def of_class(package, name):
    return registry.get_assets_by_class(unreal.TopLevelAssetPath(package, name), False)


def base_materials(mesh):
    for slot in mesh.get_editor_property("static_materials"):
        material = slot.get_editor_property("material_interface")
        if material and material.get_base_material():
            yield material.get_base_material()


wanted = {}  # 재질 -> {쓰임새 이름}


def want(material, usage, why):
    if str(material.get_path_name()).startswith("/Game/"):
        wanted.setdefault(material, {})[usage] = why


# 나나이트 메시에 붙은 재질
for data in of_class("/Script/Engine", "StaticMesh"):
    if not str(data.package_name).startswith("/Game/"):
        continue
    mesh = data.get_asset()
    if mesh and mesh.get_editor_property("nanite_settings").get_editor_property("enabled"):
        for material in base_materials(mesh):
            want(material, "NANITE", mesh.get_name())

# 폴리지로 심는 메시(인스턴스로 그린다)
for data in of_class("/Script/Foliage", "FoliageType_InstancedStaticMesh"):
    kind = data.get_asset()
    mesh = kind.get_editor_property("mesh") if kind else None
    if mesh:
        for material in base_materials(mesh):
            want(material, "INSTANCED_STATIC_MESHES", mesh.get_name())

# 로그에서 본 것 — 레벨이 직접 인스턴스로 그린다
for path in ["/Game/BlackCherryBrokenTrunks01/2_Low/Materials/M_BlackCherryBrokenTrunk01_LOW"]:
    material = unreal.load_asset(path)
    if material:
        want(material, "INSTANCED_STATIC_MESHES", "로그")

fixed = 0
for material, usages in wanted.items():
    changed = False
    for usage, why in usages.items():
        flag = "used_with_nanite" if usage == "NANITE" else "used_with_instanced_static_meshes"
        if material.get_editor_property(flag):
            continue
        unreal.log("MATUSAGE 빠짐 %s %s (%s)" % (usage, material.get_path_name(), why))
        fixed += 1
        if not CHECK_ONLY:
            material.set_editor_property(flag, True)
            changed = True
    if changed:
        unreal.EditorAssetLibrary.save_loaded_asset(material, False)
unreal.log("MATUSAGE_RESULT 재질 %d 개 · 빠진 표시 %d 개%s" % (len(wanted), fixed, "" if CHECK_ONLY else " 고침"))
