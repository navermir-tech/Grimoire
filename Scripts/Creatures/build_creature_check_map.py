# 마법 생물 3D 확인 맵 L_CreatureCheck — docs/art/creature-3d.md 「확인 맵 촬영」.
#  - 종마다 「자리」 하나: 같은 메시를 0 · 90 · 180 · 270° 로 돌린 넷을 한 줄로(앞 · 옆 · 뒤 · 옆이 한 그림에) + 1.8 m 마네킹(SKM_Manny_Simple).
#  - 고른 빛(해 + 하늘빛 + 대기) · 회색 바닥 · 노출 고정. 플레이어 시작점은 자리 카메라 밖(-X 쪽 멀리) — -Live 촬영에서 그 앞에 진짜 생물을 불러낸다.
#  - 자리 좌표 · 카메라는 STATIONS 에서 계산해 Saved/CreatureCheck/stations.json 으로 남긴다 — Scripts/Creatures/shoot_creature_check.ps1 이 읽는다.
#   UnrealEditor-Cmd.exe Grimoire.uproject -run=pythonscript -script="<경로>\Scripts\Creatures\build_creature_check_map.py" -unattended -nop4 -nosplash -nullrhi
import json
import math
import os
import time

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
    ("Wolpertinger", f"{ROOT}/Wolpertinger/SM_Wolpertinger/StaticMeshes/SM_Wolpertinger", 0),
    ("Erdhenne", f"{ROOT}/Erdhenne/SM_Erdhenne/StaticMeshes/SM_Erdhenne", 0),
    ("Barometz", f"{ROOT}/Barometz/SM_Barometz/StaticMeshes/SM_Barometz", 0),
    ("Shatterling", f"{ROOT}/Shatterling/SM_Shatterling/StaticMeshes/SM_Shatterling", 0),
    ("BubbleSnout", f"{ROOT}/BubbleSnout/SM_BubbleSnout/StaticMeshes/SM_BubbleSnout", 0),
    ("EmberThief", f"{ROOT}/EmberThief/SM_EmberThief/StaticMeshes/SM_EmberThief", 0),
    ("GeodeWalker", f"{ROOT}/GeodeWalker/SM_GeodeWalker/StaticMeshes/SM_GeodeWalker", 0),
    ("MirrorPond", f"{ROOT}/MirrorPond/SM_MirrorPond/StaticMeshes/SM_MirrorPond", 0),
    # 2026-12-02 남은 16종(정적 메시 — docs 「남은 16종」)
    ("Baku", f"{ROOT}/Baku/SM_Baku/StaticMeshes/SM_Baku", 0),
    ("DryadStag", f"{ROOT}/DryadStag/SM_DryadStag/StaticMeshes/SM_DryadStag", 0),
    ("KudaFox", f"{ROOT}/KudaFox/SM_KudaFox/StaticMeshes/SM_KudaFox", 0),
    ("KikimoraHeron", f"{ROOT}/KikimoraHeron/SM_KikimoraHeron/StaticMeshes/SM_KikimoraHeron", 0),
    ("HiisiTortoise", f"{ROOT}/HiisiTortoise/SM_HiisiTortoise/StaticMeshes/SM_HiisiTortoise", 0),
    ("LouCarcolh", f"{ROOT}/LouCarcolh/SM_LouCarcolh/StaticMeshes/SM_LouCarcolh", 0),
    ("Halcyon", f"{ROOT}/Halcyon/SM_Halcyon/StaticMeshes/SM_Halcyon", 0),
    ("Siren", f"{ROOT}/Siren/SM_Siren/StaticMeshes/SM_Siren", 30),
    ("ThunderHawk", f"{ROOT}/ThunderHawk/SM_ThunderHawk/StaticMeshes/SM_ThunderHawk", 0),
    ("Thunderbird", f"{ROOT}/Thunderbird/SM_Thunderbird/StaticMeshes/SM_Thunderbird", 0),
    ("Karkinos", f"{ROOT}/Karkinos/SM_Karkinos/StaticMeshes/SM_Karkinos", 0),
    ("Otso", f"{ROOT}/Otso/SM_Otso/StaticMeshes/SM_Otso", 0),
    ("Afanc", f"{ROOT}/Afanc/SM_Afanc/StaticMeshes/SM_Afanc", 0),
    ("Raiju", f"{ROOT}/Raiju/SM_Raiju/StaticMeshes/SM_Raiju", 0),
    ("Peryton", f"{ROOT}/Peryton/SM_Peryton/StaticMeshes/SM_Peryton", 0),
    ("StormJelly", f"{ROOT}/StormJelly/SM_StormJelly/StaticMeshes/SM_StormJelly", 40),   # 떠다님 — 촉수 끝이 땅에서 40 cm
]
# 몸과 같은 원점 · 같은 변환으로 함께 세우는 따로 만든 부위(마법 층 — 대롱여우 바람 리본 카드)
PARTS = {
    "KudaFox": [f"{ROOT}/KudaFox/SM_KudaFoxRibbon/StaticMeshes/SM_KudaFoxRibbon"],
    "LouCarcolh": [f"{ROOT}/LouCarcolh/SM_LouCarcolhShell/StaticMeshes/SM_LouCarcolhShell"],   # 유리 껍데기(12-02 반투명)
    "StormJelly": [f"{ROOT}/StormJelly/SM_StormJellyBell/StaticMeshes/SM_StormJellyBell"],     # 유리 우산 · 기포
    "Erdhenne": [f"{ROOT}/Erdhenne/SM_ErdhenneStones/StaticMeshes/SM_ErdhenneStones"],       # 머리 위 떠 도는 돌 셋(12-02 블렌더 — art/tools/blender_erdhenne_stones.py)
}
# 리깅 세 길 견줌(Q253) — <종>/Rig 의 스켈레탈 메시 + 애님(이름에 이 글이 든 것, 없으면 첫 애님)
#  검은 개 = Tripo 리깅 + Tripo 걷기 · 재칼로프 = Tripo 리깅 + 블렌더 키 hop(②) · 불씨여우 = Rigify 공용 뼈대 + 개 걷기 리타깃(③)
# 이름 → (폴더, 애님 이름에 든 글, 멈춤 프레임 초 — None 이면 되풀이 재생)
#  Q307A · B · C = 면 수 견줌(docs 「Q307 견줌」) — 같은 걸음 프레임에 세워 같은 각도로 견준다
RIGS = {
    "BlackDog": ("BlackDog/Rig/SK_BlackDog_set", "setrun", None), "Jackalope": ("Jackalope/Rig/SK_Jackalope_set", "sethop", None),
    "FoxfireFox": ("FoxfireFox/Rig/SK_FoxfireFox_set", "setwalk", None),   # Q361(12-02): 옛 rigify · 검은 개 걷기 리타깃 → 새 세트 걷기
    "FoxfireFoxSet": ("FoxfireFox/Rig/SK_FoxfireFox_set", "setrun", None),  # Rigify 공용 뼈대 공용 동작 세트(Q340)
    # Q307A · B · C(검은 개 옛 걷기 · High · Tripo 견줌) 자리는 Q361 로 뺌 — 견줌은 끝났고 옛 가져오기를 지운다
}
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


def open_empty_level():
    """확인 맵을 비운 채로 연다 — 있으면 열어서 액터를 모두 지우고, 없으면 새로 만든다.

    예전에는 delete_asset → new_level 이었는데, 같은 프로세스에서는 지운 패키지가 메모리에 남아 new_level 이 「An asset already exists at this location」
    으로 실패하고 save_current_level 도 「doesn't have a filename」 으로 실패했다 — 그런데도 끝까지 돌아 「저장」이라 찍고 stations.json 만 새로 썼다
    (2026-12-03 볼퍼팅어 그림 다시 찍을 때 — .umap 은 그대로). 지우지 않고 그 맵을 열어 비우면 한 번에 다시 만들어진다.
    """
    if unreal.EditorAssetLibrary.does_asset_exist(MAP):
        if not les.load_level(MAP):
            raise RuntimeError(f"맵을 열지 못함: {MAP}")
        gone = 0
        for actor in list(eas.get_all_level_actors()):
            if eas.destroy_actor(actor):
                gone += 1
        left = [a.get_actor_label() for a in eas.get_all_level_actors()]
        log(f"옛 맵을 열어 액터 {gone} 지움 · 남은 것 {left}")
        if left:
            raise RuntimeError(f"옛 액터가 남음(겹쳐 놓이게 된다): {left}")
    elif not les.new_level(MAP):
        raise RuntimeError(f"새 맵을 만들지 못함: {MAP}")


def main():
    started = time.time()
    open_empty_level()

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
    prev_yc = prev_right = 0.0
    for i, (sp, path, lift) in enumerate(STATIONS):
        mesh = unreal.load_asset(path)
        if not mesh:
            log(f"메시 없음 {path}")
            continue
        box = mesh.get_bounding_box()
        size = box.max - box.min
        foot = max(size.x, size.y)
        k = max(foot * 1.15, 18.0)  # 돌린 넷이 겹치지 않는 간격(나방 15 cm 도 가까이 잡히게)
        # 자리 간격은 SPACING_Y 이상, 큰 종(거울못 지름 8 m)은 앞 자리 오른쪽 끝 + 이 자리 왼쪽 끝 + 10 m
        yc = 0.0 if not out else max(prev_yc + SPACING_Y, prev_right + 2.0 * k + 1000.0)
        prev_yc = yc
        parts = [unreal.load_asset(pp) for pp in PARTS.get(sp, []) if unreal.EditorAssetLibrary.does_asset_exist(pp)]
        for j, yaw in enumerate((0, 90, 180, 270)):
            spawn_mesh(mesh, (0, yc + (j - 1.5) * k, lift - box.min.z), yaw, f"{sp}_{yaw}", f"Stations/{sp}")
            for pi, part in enumerate(parts):
                spawn_mesh(part, (0, yc + (j - 1.5) * k, lift - box.min.z), yaw, f"{sp}_{yaw}_part{pi}", f"Stations/{sp}")
        my = yc + 2.5 * k + 40
        prev_right = my + 100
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
    # 리깅 시범(docs 「리깅 시범」): <종>/Rig 폴더의 스켈레탈 메시를 그 폴더 애님(걷기)을 되풀이 재생하게 — 옆 · 앞 둘 + 마네킹
    for sp, (sub, want, freeze) in RIGS.items():
        folder = f"{ROOT}/{sub}"
        if not unreal.EditorAssetLibrary.does_directory_exist(folder):
            log(f"리깅 폴더 없음 {folder}")
            continue
        assets = [unreal.load_asset(p) for p in unreal.EditorAssetLibrary.list_assets(folder, recursive=True)]
        skm = next((a for a in assets if isinstance(a, unreal.SkeletalMesh)), None)
        anims = [a for a in assets if isinstance(a, unreal.AnimSequence)]
        anim = next((a for a in anims if want in a.get_name()), anims[0] if anims else None)
        if not skm:
            log(f"리깅 메시 없음 {folder}")
            continue
        b = skm.get_bounds()
        ext = b.box_extent
        k = max(ext.x, ext.y) * 2 * 1.15
        yc = max(prev_yc + SPACING_Y, prev_right + 2.0 * k + 1000.0)
        prev_yc = yc
        for j, yaw in enumerate((0, 90)):
            # 경계 상자 바닥(origin.z - ext.z)이 땅(0)에 오게
            a = eas.spawn_actor_from_class(unreal.SkeletalMeshActor, unreal.Vector(0, yc + (j - 0.5) * k, ext.z - b.origin.z), unreal.Rotator(0, 0, yaw))
            c = a.skeletal_mesh_component
            c.set_editor_property("skeletal_mesh_asset", skm)
            if anim:
                c.set_editor_property("animation_mode", unreal.AnimationMode.ANIMATION_SINGLE_NODE)
                d = unreal.SingleAnimationPlayData()
                d.set_editor_property("anim_to_play", anim)
                d.set_editor_property("saved_looping", True)
                d.set_editor_property("saved_playing", freeze is None)
                if freeze is not None:
                    d.set_editor_property("saved_position", freeze)
                c.set_editor_property("animation_data", d)
            a.set_actor_label(f"{sp}Rig_{yaw}")
            a.set_folder_path(f"Stations/{sp}Rig")
        my = yc + 1.5 * k + 40
        prev_right = my + 100
        m = eas.spawn_actor_from_class(unreal.SkeletalMeshActor, unreal.Vector(0, my, 0), unreal.Rotator(0, 0, 180))
        m.skeletal_mesh_component.set_editor_property("skeletal_mesh_asset", manny)
        m.set_actor_label(f"{sp}Rig_Human180")
        m.set_folder_path(f"Stations/{sp}Rig")
        height = max(ext.z * 2, 185.0)
        left, right = yc - 1.0 * k, my + 50
        dist = max((right - left) / (2 * math.tan(math.radians(FOV / 2))) * 1.12, height * 1.6)
        cam = dict(x=-dist, y=(left + right) / 2, z=height * 0.5 + dist * 0.06, pitch=-4.0, yaw=0.0, fov=FOV)
        cdist = max(2 * k / (2 * math.tan(math.radians(FOV / 2))) * 1.08, ext.z * 2 * 1.8)
        close = dict(x=-cdist, y=yc, z=ext.z * 2 * 0.55 + cdist * 0.08, pitch=-6.0, yaw=0.0, fov=FOV)
        out.append(dict(species=f"{sp}Rig", size=[ext.x * 2, ext.y * 2, ext.z * 2], spacing=k, cam=cam, close=close))
        log(f"{sp}Rig: 스켈레탈 {skm.get_path_name()} · 애님 {anim.get_path_name() if anim else '-'} · 크기 {ext.x * 2:.0f}×{ext.y * 2:.0f}×{ext.z * 2:.0f}")
    span = (out[-1]["cam"]["y"] if out else 0) + 20000
    floor.set_actor_location(unreal.Vector(0, span / 2 - 10000, 0), False, False)
    floor.set_actor_scale3d(unreal.Vector(400, max(400, (span + 20000) / 100), 1))
    # 저장이 안 됐는데 「저장」이라 찍지 않는다 — 돌려준 값과 디스크의 .umap 시각을 둘 다 본다(안 됐으면 예외 → 커맨드렛 종료 코드 0 이 아님)
    disk = os.path.join(os.path.abspath(unreal.Paths.project_content_dir()), MAP.replace("/Game/", "") + ".umap")
    if not les.save_current_level():
        raise RuntimeError(f"맵 저장 실패: {MAP} — stations.json 은 쓰지 않았다")
    if not os.path.exists(disk) or os.path.getmtime(disk) < started - 1.0:
        raise RuntimeError(f"맵 파일이 안 바뀜: {disk} — stations.json 은 쓰지 않았다")
    saved = os.path.join(unreal.Paths.project_saved_dir(), "CreatureCheck")
    os.makedirs(saved, exist_ok=True)
    with open(os.path.join(saved, "stations.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    log(f"저장 {MAP}(.umap {os.path.getsize(disk)} 바이트) · stations.json {len(out)}")


main()
