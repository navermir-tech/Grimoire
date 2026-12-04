"""나눠 준 판에서만 기본 무늬로 그려지는 재질을 찾아 쓰임새 표시를 켠다(docs/dev/packaging 「재질」).

에디터는 재질에 「나나이트」·「인스턴스」 표시가 없어도 그때그때 다시 만들어 그리지만, 쿡한 판은 기본 재질로 그린다
(로그 "missing usage flag ... Default Material will be used in game"). 재질 인스턴스도 따로 표시를 가진다.

    UnrealEditor-Cmd Grimoire.uproject -run=pythonscript -script="Scripts/Build/fix_material_usage.py" -nullrhi -unattended -nosplash
    # 찾기만 한다. 고치려면 스크립트 뒤에 --fix=<이름 일부>,<이름 일부>
"""
import sys
import unreal

FIX = [part for arg in sys.argv if arg.startswith("--fix=") for part in arg[len("--fix="):].split(",")]
NANITE = unreal.MaterialUsage.MATUSAGE_NANITE
INSTANCED = unreal.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES
library = unreal.MaterialEditingLibrary
registry = unreal.AssetRegistryHelpers.get_asset_registry()
registry.search_all_assets(True)

# 나눠 준 판의 로그에서 본 것 — 레벨이 직접 인스턴스로 그려서 아래 두 갈래로 안 잡힌다
SEEN_IN_LOG = [(INSTANCED, "/Game/BlackCherryBrokenTrunks01/2_Low/Materials/M_BlackCherryBrokenTrunk01_LOW")]


def of_class(package, name):
    for data in registry.get_assets_by_class(unreal.TopLevelAssetPath(package, name), False):
        if str(data.package_name).startswith("/Game/"):
            asset = data.get_asset()
            if asset:
                yield asset


wanted = {}  # (재질 경로, 쓰임새) -> (재질, 누가 쓰나)


def want_mesh(mesh, usage):
    for slot in mesh.get_editor_property("static_materials"):
        material = slot.get_editor_property("material_interface")
        if material and material.get_path_name().startswith("/Game/"):
            wanted[(material.get_path_name(), usage)] = (material, mesh.get_name())


for mesh in of_class("/Script/Engine", "StaticMesh"):
    if mesh.get_editor_property("nanite_settings").get_editor_property("enabled"):
        want_mesh(mesh, NANITE)
for kind in of_class("/Script/Foliage", "FoliageType_InstancedStaticMesh"):
    if kind.get_editor_property("mesh"):
        want_mesh(kind.get_editor_property("mesh"), INSTANCED)
for usage, path in SEEN_IN_LOG:
    wanted[(path, usage)] = (unreal.load_asset(path), "로그")

missing = 0
for (path, usage), (material, user) in sorted(wanted.items(), key=lambda item: item[0][0]):
    if not material or library.has_material_usage(material, usage):
        continue
    missing += 1
    unreal.log("MATUSAGE 빠짐 %s %s (%s)" % (usage.name, path, user))
    if any(part in path for part in FIX):
        if isinstance(material, unreal.MaterialInstanceConstant):
            library.set_material_usage_override(material, usage, True, True)
        else:
            library.set_base_material_usage(material, usage, True)
        saved = unreal.EditorAssetLibrary.save_loaded_asset(material, False)
        unreal.log("MATUSAGE 켬 %s %s 저장 %s" % (usage.name, path, saved))
unreal.log("MATUSAGE_RESULT 재질 %d 개 · 빠진 표시 %d 개" % (len(wanted), missing))
