# 마법 생물 3D 확인 맵 L_CreatureCheck — docs/art/creature-3d.md 「확인 맵 촬영」.
#  - 종마다 「자리」 하나: 같은 메시를 0 · 90 · 180 · 270° 로 돌린 넷을 한 줄로(앞 · 옆 · 뒤 · 옆이 한 그림에) + 1.8 m 마네킹(SKM_Manny_Simple).
#  - 고른 빛(해 + 하늘빛 + 대기) · 회색 바닥 · 노출 고정. 플레이어 시작점은 자리 카메라 밖(-X 쪽 멀리) — -Live 촬영에서 그 앞에 진짜 생물을 불러낸다.
#  - 자리 좌표 · 카메라는 STATIONS 에서 계산해 Saved/CreatureCheck/stations.json 으로 남긴다 — Scripts/Creatures/shoot_creature_check.ps1 이 읽는다.
#   UnrealEditor-Cmd.exe Grimoire.uproject -run=pythonscript -script="<경로>\Scripts\Creatures\build_creature_check_map.py" -unattended -nop4 -nosplash -nullrhi
import json
import math
import os

import unreal

# GRIM_CHECK_NIGHT=1 이면 밤 판 L_CreatureCheck_Night(어둡고 푸른 달빛 · 하늘빛 — 발광 세기를 낮 · 밤으로 견줄 때). 자리 · 카메라는 같다
NIGHT = bool(os.environ.get("GRIM_CHECK_NIGHT"))
MAP = "/Game/Grimoire/Maps/L_CreatureCheck_Night" if NIGHT else "/Game/Grimoire/Maps/L_CreatureCheck"
ROOT = "/Game/Grimoire/Creatures"
MANNY = "/Game/Characters/Mannequins/Meshes/SKM_Manny_Simple"
# (종, 메시 경로, 떠 있는 높이 cm)
STATIONS = [
    ("BlackDog", f"{ROOT}/BlackDog/SM_BlackDog/StaticMeshes/SM_BlackDog", 0),
    ("Jackalope", f"{ROOT}/Jackalope/SM_Jackalope/StaticMeshes/SM_Jackalope", 0),
    ("Kelpie", f"{ROOT}/Kelpie/SM_Kelpie/StaticMeshes/SM_Kelpie", 0),
    ("HillBoar", f"{ROOT}/HillBoar/SM_HillBoar/StaticMeshes/SM_HillBoar", 0),
    ("Mandrake", f"{ROOT}/Mandrake/SM_Mandrake/StaticMeshes/SM_Mandrake", 0),
    ("FoxfireFox", f"{ROOT}/FoxfireFox/SM_FoxfireFox/StaticMeshes/SM_FoxfireFox", 0),
    ("WispMoth", f"{ROOT}/WispMoth/SM_WispMoth/StaticMeshes/SM_WispMoth", 110),
]
SPACING_Y = 4000.0
FOV = 50.0

eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)


def log(msg):
    unreal.log(f"build_creature_check_map: {msg}")


def spawn_mesh(mesh, loc, yaw, label, folder):
    a = eas.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(*loc), unreal.Rotator(0, 0, yaw))
    a.static_mesh_component.set_static_mesh(mesh)
    a.set_actor_label(label)
    a.set_folder_path(folder)
    return a


def main():
    if unreal.EditorAssetLibrary.does_asset_exist(MAP):
        unreal.EditorAssetLibrary.delete_asset(MAP)
    les.new_level(MAP)

    # 빛 · 하늘 · 바닥 · 노출
    sun = eas.spawn_actor_from_class(unreal.DirectionalLight, unreal.Vector(0, 0, 1000), unreal.Rotator(0, -38, -35))
    sun.set_actor_label("Sun")
    sun.light_component.set_editor_property("intensity", 0.25 if NIGHT else 6.0)
    if NIGHT:
        sun.light_component.set_editor_property("light_color", unreal.Color(r=150, g=175, b=255, a=255))
    sun.light_component.set_editor_property("atmosphere_sun_light", True)
    sky = eas.spawn_actor_from_class(unreal.SkyLight, unreal.Vector(0, 0, 500), unreal.Rotator(0, 0, 0))
    sky.light_component.set_editor_property("real_time_capture", True)
    sky.light_component.set_editor_property("intensity", 0.12 if NIGHT else 1.2)
    eas.spawn_actor_from_class(unreal.SkyAtmosphere, unreal.Vector(0, 0, 0), unreal.Rotator(0, 0, 0))
    floor = eas.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(0, SPACING_Y * 3, 0), unreal.Rotator(0, 0, 0))
    floor.static_mesh_component.set_static_mesh(unreal.load_asset("/Engine/BasicShapes/Plane"))
    floor.set_actor_scale3d(unreal.Vector(400, 400, 1))
    floor.set_actor_label("Floor")
    floor.static_mesh_component.set_material(0, unreal.load_asset("/Engine/BasicShapes/BasicShapeMaterial"))
    ppv = eas.spawn_actor_from_class(unreal.PostProcessVolume, unreal.Vector(0, 0, 0), unreal.Rotator(0, 0, 0))
    ppv.set_editor_property("unbound", True)
    s = ppv.get_editor_property("settings")
    s.set_editor_property("override_auto_exposure_method", True)
    s.set_editor_property("auto_exposure_method", unreal.AutoExposureMethod.AEM_MANUAL)
    s.set_editor_property("override_auto_exposure_apply_physical_camera_exposure", True)
    s.set_editor_property("auto_exposure_apply_physical_camera_exposure", False)
    s.set_editor_property("override_auto_exposure_bias", True)
    s.set_editor_property("auto_exposure_bias", 3.0 if NIGHT else 0.0)  # 밤: 눈이 어둠에 익은 정도(풍경은 어둡게 보이되 형태는 읽히게)
    ppv.set_editor_property("settings", s)
    # 플레이어는 바닥 위 · 자리 카메라 밖(-X 쪽 멀리). -Live 촬영은 여기서 앞(+X)에 생물을 불러낸다
    eas.spawn_actor_from_class(unreal.PlayerStart, unreal.Vector(-15000, -6000, 100), unreal.Rotator(0, 0, 0))

    manny = unreal.load_asset(MANNY)
    out = []
    for i, (sp, path, lift) in enumerate(STATIONS):
        mesh = unreal.load_asset(path)
        if not mesh:
            log(f"메시 없음 {path}")
            continue
        box = mesh.get_bounding_box()
        size = box.max - box.min
        foot = max(size.x, size.y)
        k = max(foot * 1.15, 18.0)  # 돌린 넷이 겹치지 않는 간격(나방 15 cm 도 가까이 잡히게)
        yc = i * SPACING_Y
        for j, yaw in enumerate((0, 90, 180, 270)):
            spawn_mesh(mesh, (0, yc + (j - 1.5) * k, lift - box.min.z), yaw, f"{sp}_{yaw}", f"Stations/{sp}")
        my = yc + 2.5 * k + 40
        m = eas.spawn_actor_from_class(unreal.SkeletalMeshActor, unreal.Vector(0, my, 0), unreal.Rotator(0, 0, 180))
        m.skeletal_mesh_component.set_editor_property("skeletal_mesh_asset", manny)
        m.set_actor_label(f"{sp}_Human180")
        m.set_folder_path(f"Stations/{sp}")
        # 카메라: 자리 가운데를 -X 쪽에서 +X 로 본다(그림 오른쪽 = +Y)
        left, right = yc - 2.0 * k, my + 50
        height = max(size.z + lift, 185.0)
        width = right - left
        dist = max(width / (2 * math.tan(math.radians(FOV / 2))) * 1.12, height * 1.6)
        cam = dict(x=-dist, y=(left + right) / 2, z=height * 0.5 + dist * 0.06, pitch=-4.0, yaw=0.0, fov=FOV)
        # 가까이: 돌린 넷만(마네킹 빼고) 화면에 꽉 차게
        cl, cr = yc - 2.0 * k, yc + 2.0 * k
        ch = size.z  # 떠 있는 높이(lift)는 빼고 몸 높이만으로 잡는다
        cdist = max((cr - cl) / (2 * math.tan(math.radians(FOV / 2))) * 1.08, ch * 1.8)
        close = dict(x=-cdist, y=yc, z=lift + ch * 0.55 + cdist * 0.08, pitch=-6.0, yaw=0.0, fov=FOV)
        out.append(dict(species=sp, size=[size.x, size.y, size.z], spacing=k, cam=cam, close=close))
        log(f"{sp}: 크기 {size.x:.0f}×{size.y:.0f}×{size.z:.0f} cm · 간격 {k:.0f} · 카메라 거리 {dist:.0f}")
    les.save_current_level()
    saved = os.path.join(unreal.Paths.project_saved_dir(), "CreatureCheck")
    os.makedirs(saved, exist_ok=True)
    with open(os.path.join(saved, "stations.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    log(f"저장 {MAP} · stations.json {len(out)}")


main()
