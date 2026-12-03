"""가져온 스켈레탈 메시의 LOD 바뀌는 거리를 정한다(import_creature_rig.py 가 부름, 따로 돌려도 됨).

    $env:GRIM_LOD_MESH="/Game/.../SK_ThunderHawk_set"; $env:GRIM_RIG_LOD_DIST="12,30,60"
    UnrealEditor-Cmd Grimoire.uproject -run=pythonscript -script=Scripts/Creatures/rig_lod_settings.py

파이썬에는 LODInfo 도 SetLODSettings 도 열려 있지 않다(5.8). 임시 LOD 설정 객체를 속성에 넣었다 빼면 값이 하나도 안 옮겨지고
화면 크기가 기본(0.5 · 0.25 · 0.125)으로 남는다(12-03 번개매 — 실제 11 · 22 · 45 m 에 바뀜). 그래서 설정 에셋(LODS_<메시>)을 만들어 메시가
가리키게 한다 — 메시를 읽을 때마다 엔진이 그 값을 LODInfo 에 베낀다(USkeletalMesh::PostLoad).
"""
import math
import os
import unreal

FOV = float(os.environ.get("GRIM_RIG_LOD_FOV", "85"))  # 게임 카메라 가로 시야(GrimPlayerCharacter FollowCamera)


def apply(mesh, dist):
    """거리(m) → 화면 크기: 2 × 반지름 × 화면 배수 / 거리. 화면 배수 = 0.5 × P11 = 0.5 × 16/9 ÷ tan(가로 시야 / 2)(16:9).
    반지름은 고정 경계(GrimCreature 의 bComponentUseFixedSkelBounds)가 쓰는 메시 경계."""
    eal = unreal.EditorAssetLibrary
    sub = unreal.get_editor_subsystem(unreal.SkeletalMeshEditorSubsystem)
    radius = mesh.get_bounds().sphere_radius
    mult = 0.5 * 16.0 / 9.0 / math.tan(math.radians(FOV / 2))
    groups, sizes = [], []
    for i in range(sub.get_lod_count(mesh)):
        sz = 1.0 if i == 0 else 2.0 * radius * mult / max(1.0, dist[min(i - 1, len(dist) - 1)] * 100.0)
        g = unreal.SkeletalMeshLODGroupSettings()
        g.set_editor_property("screen_size", unreal.PerPlatformFloat(default=sz))
        g.set_editor_property("lod_hysteresis", 0.05 * sz if i else 0.0)  # 되돌아올 때만 5 % 가까이(경계에서 깜박임 막기)
        rs = g.get_editor_property("reduction_settings")  # 줄이기 끔 — 켜 두면 가져온 LOD 를 또 반으로 줄여 바늘 조각
        rs.set_editor_property("num_of_triangles_percentage", 1.0)
        rs.set_editor_property("num_of_vert_percentage", 1.0)
        g.set_editor_property("reduction_settings", rs)
        groups.append(g)
        sizes.append(round(sz, 4))
    folder, name = mesh.get_path_name().split(".")[0].rsplit("/", 1)
    path = f"{folder}/LODS_{name}"
    if eal.does_asset_exist(path):
        lods = eal.load_asset(path)
    else:
        f = unreal.DataAssetFactory()
        f.set_editor_property("data_asset_class", unreal.SkeletalMeshLODSettings)
        lods = unreal.AssetToolsHelpers.get_asset_tools().create_asset(f"LODS_{name}", folder, unreal.SkeletalMeshLODSettings, f)
    lods.set_editor_property("lod_groups", groups)
    eal.save_loaded_asset(lods, False)
    mesh.set_editor_property("lod_settings", lods)
    eal.save_loaded_asset(mesh, False)
    verts = [sub.get_num_verts(mesh, i) for i in range(sub.get_lod_count(mesh))]
    unreal.log(f"rig_lod_settings: {name} 정점 {verts} · 반지름 {radius:.0f} cm · 화면 크기 {sizes} (거리 {dist} m · 가로 시야 {FOV:.0f}°)")
    return sizes, radius


if os.environ.get("GRIM_LOD_MESH"):
    apply(unreal.load_asset(os.environ["GRIM_LOD_MESH"]), [float(x) for x in os.environ.get("GRIM_RIG_LOD_DIST", "12,30,60").split(",")])
