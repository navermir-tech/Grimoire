# 리깅 확인 맵 L_RigCheck(+ _Night) — docs/art/rigging-guide.md 「언리얼 전 · 후」. 리깅 몸 × 동작을 옆에서 본 자리마다 하나씩 되풀이 재생한다.
#  - 자리 = (이름, [(스켈레탈 메시 폴더, 애님 이름에 든 글), …]) — 앞에서부터 있는 것을 쓴다(전: 옛 애님 · 후: 새 애님 이름이 다르다).
#  - 빛 · 바닥 · 노출은 L_CreatureCheck 와 같은 식(고른 해 + 하늘빛, 노출 고정). 밤 판은 달빛 · 노출 +3.
#  - 자리 좌표 · 카메라(옆 · 3/4)는 Saved/RigCheck/stations.json — Scripts/Creatures/shoot_rig_gif.ps1 이 읽는다.
#   $env:GRIM_CHECK_NIGHT = "1"(밤 판)
#   $env:GRIM_RIG_MAP = "L_RigCheckTH"(다른 맵 이름 — 자리 표는 Saved/RigCheck/stations-<이름>.json) · $env:GRIM_RIG_ONLY = "ThunderHawk"(이 글로 시작하는 자리만)
#   $env:GRIM_RIG_EXTRA = "LocalTHFlap=/Game/FabDerived/ThunderHawk/Rig|SK_ThunderHawk_localflap;…"(자리 덧붙임 — 로컬 전용 몸)
#   한 종만 언리얼에 넣어 볼 때(번개매 깃 날개 — rigging-guide 「번개매 언리얼」): 공용 맵 L_RigCheck 를 건드리지 않는다
#   UnrealEditor-Cmd.exe Grimoire.uproject -run=pythonscript -script="<경로>\Scripts\Creatures\build_rig_check_map.py" -unattended -nop4 -nosplash -nullrhi
import json
import math
import os

import unreal

NIGHT = bool(os.environ.get("GRIM_CHECK_NIGHT"))
MAP_NAME = os.environ.get("GRIM_RIG_MAP", "L_RigCheck")
MAP = f"/Game/Grimoire/Maps/{MAP_NAME}" + ("_Night" if NIGHT else "")
ONLY = [x for x in os.environ.get("GRIM_RIG_ONLY", "").split(",") if x]
C = "/Game/Grimoire/Creatures"
STATIONS = [
    ("BlackDogWalk", [(f"{C}/BlackDog/Rig/SK_BlackDog_set", "settrot"), (f"{C}/BlackDog/Rig/SK_BlackDog_set", "setpreset_quadruped_walk")]),  # 게임 걷기(전 = Tripo 걷기 프리셋, 후 = 트롯 300 cm/s)
    ("JackalopeRun", [(f"{C}/Jackalope/Rig/SK_Jackalope_set", "sethopfast"), (f"{C}/Jackalope/Rig/SK_Jackalope_set", "sethop")]),  # 게임 달리기(전 = 같은 뛰기를 3 배로)
    ("BlackDogRun", [(f"{C}/BlackDog/Rig/SK_BlackDog_set", "setrun")]),
    ("JackalopeHop", [(f"{C}/Jackalope/Rig/SK_Jackalope_set", "sethop")]),
    ("FoxWalk", [(f"{C}/FoxfireFox/Rig/SK_FoxfireFox_set", "setwalk")]),
    ("FoxRun", [(f"{C}/FoxfireFox/Rig/SK_FoxfireFox_set", "setrun")]),
    ("FoxTrot", [(f"{C}/FoxfireFox/Rig/SK_FoxfireFox_set", "settrot")]),
    ("GemewWalk", [(f"{C}/Gemew/Rig", "AS_Gemew_Walk")]),
    ("GemewRun", [(f"{C}/Gemew/Rig", "AS_Gemew_Run")]),
    ("GemewGlide", [(f"{C}/Gemew/Rig", "AS_Gemew_Glide")]),
    # 페리톤 두 발 새(리깅 품질 3 판) — 종 데이터에는 아직 안 걸음(걷기 다리 늘음이 기준 위)
    ("PerytonIdle", [(f"{C}/Peryton/Rig/SK_Peryton_set", "setidle")]),
    ("PerytonWalk", [(f"{C}/Peryton/Rig/SK_Peryton_set", "setwalk")]),
    ("PerytonFlap", [(f"{C}/Peryton/Rig/SK_Peryton_set", "setflap")]),
    ("PerytonGlide", [(f"{C}/Peryton/Rig/SK_Peryton_set", "setglide")]),
    # 남은 16종 네발(생물 3D 2026-12-02) — 걷기 · 달리기
    ("BakuWalk", [(f"{C}/Baku/Rig/SK_Baku_set", "setwalk")]),
    ("BakuRun", [(f"{C}/Baku/Rig/SK_Baku_set", "setrun")]),
    ("DryadStagWalk", [(f"{C}/DryadStag/Rig/SK_DryadStag_set", "setwalk")]),
    ("DryadStagRun", [(f"{C}/DryadStag/Rig/SK_DryadStag_set", "setrun")]),
    ("KudaFoxWalk", [(f"{C}/KudaFox/Rig/SK_KudaFox_set", "setwalk")]),
    ("KudaFoxRun", [(f"{C}/KudaFox/Rig/SK_KudaFox_set", "setrun")]),
    ("RaijuWalk", [(f"{C}/Raiju/Rig/SK_Raiju_set", "setwalk")]),
    ("RaijuRun", [(f"{C}/Raiju/Rig/SK_Raiju_set", "setrun")]),
    # 리깅 품질 4 판 — 새 둘(천둥새 · 할시온, 종 데이터 없음) · 게(카르키노스). 할시온은 앉아 쉬는 새라 걷기 대신 깡충
    ("ThunderbirdWalk", [(f"{C}/Thunderbird/Rig/SK_Thunderbird_set", "setwalk")]),
    ("ThunderbirdFlap", [(f"{C}/Thunderbird/Rig/SK_Thunderbird_set", "setflap")]),
    ("ThunderbirdGlide", [(f"{C}/Thunderbird/Rig/SK_Thunderbird_set", "setglide")]),
    ("HalcyonIdle", [(f"{C}/Halcyon/Rig/SK_Halcyon_set", "setidle")]),
    ("HalcyonHop", [(f"{C}/Halcyon/Rig/SK_Halcyon_set", "sethop")]),
    ("HalcyonFlap", [(f"{C}/Halcyon/Rig/SK_Halcyon_set", "setflap")]),
    ("KarkinosWalk", [(f"{C}/Karkinos/Rig/SK_Karkinos_set", "setwalk")]),
    ("KarkinosAttack", [(f"{C}/Karkinos/Rig/SK_Karkinos_set", "setattack")]),
    # 다리 없는 몸 셋(blender_rig_body.py) — 세이렌은 애님에 30 cm 떠 있음
    ("SirenIdle", [(f"{C}/Siren/Rig/SK_Siren_set", "setidle")]),
    ("SirenSwim", [(f"{C}/Siren/Rig/SK_Siren_set", "setswim")]),
    ("LouCarcolhWalk", [(f"{C}/LouCarcolh/Rig/SK_LouCarcolh_set", "setwalk")]),
    ("LouCarcolhAttack", [(f"{C}/LouCarcolh/Rig/SK_LouCarcolh_set", "setattack")]),
    ("StormJellySwim", [(f"{C}/StormJelly/Rig/SK_StormJelly_set", "setswim")]),
    ("StormJellyAttack", [(f"{C}/StormJelly/Rig/SK_StormJelly_set", "setattack")]),
    # 생물 3D 새 메시 위 다시 맞춤(늪새 · 번개매 — 새, 아팡크 · 오초 — 선 자세 3 판)
    ("KikimoraHeronWalk", [(f"{C}/KikimoraHeron/Rig/SK_KikimoraHeron_set", "setwalk")]),
    ("ThunderHawkWalk", [(f"{C}/ThunderHawk/Rig/SK_ThunderHawk_set", "setwalk")]),
    ("ThunderHawkFlap", [(f"{C}/ThunderHawk/Rig/SK_ThunderHawk_set", "setflap")]),
    ("AfancWalk", [(f"{C}/Afanc/Rig/SK_Afanc_set", "setwalk")]),
    ("AfancRun", [(f"{C}/Afanc/Rig/SK_Afanc_set", "setrun")]),
    ("OtsoWalk", [(f"{C}/Otso/Rig/SK_Otso_set", "setwalk")]),
    ("OtsoRun", [(f"{C}/Otso/Rig/SK_Otso_set", "setrun")]),
    ("HiisiTortoiseWalk", [(f"{C}/HiisiTortoise/Rig/SK_HiisiTortoise_set", "setwalk")]),
    ("HiisiTortoiseRun", [(f"{C}/HiisiTortoise/Rig/SK_HiisiTortoise_set", "setrun")]),
    ("HiisiTortoiseDeath", [(f"{C}/HiisiTortoise/Rig/SK_HiisiTortoise_set", "setdeath")]),
    # 리깅 품질 5 판 — 네발 보통 걷기(walk — 위 「…Walk」 자리) · 느린 걷기(walkslow). 검은 개 「BlackDogWalk」 는 게임 걷기 = 트롯
    ("BlackDogWalkN", [(f"{C}/BlackDog/Rig/SK_BlackDog_set", "setwalk")]),
    ("JackalopeWalk", [(f"{C}/Jackalope/Rig/SK_Jackalope_set", "setwalk")]),
] + [(f"{n}WalkSlow", [(f"{C}/{d}/Rig/SK_{d}_set", "setwalkslow")]) for n, d in (
    ("BlackDog", "BlackDog"), ("Fox", "FoxfireFox"), ("Jackalope", "Jackalope"), ("Baku", "Baku"), ("DryadStag", "DryadStag"),
    ("KudaFox", "KudaFox"), ("Raiju", "Raiju"), ("Otso", "Otso"), ("HiisiTortoise", "HiisiTortoise"), ("Afanc", "Afanc"))]
# 리깅 품질 5 판 3 차 — 새 다섯(생물 3D 새 메시 c96612b2 위 세트): 가만히(겨눔 접기) · 걷기(할시온 깡충) · 선 날갯짓 · 날갯짓 · 활공. 이미 있는 자리 이름은 건너뜀
_have = {n for n, _ in STATIONS}
STATIONS += [(f"{d}{a.capitalize() if a != 'wingflap' else 'WingFlap'}", [(f"{C}/{d}/Rig/SK_{d}_set", f"set{a}")])
             for d in ("ThunderHawk", "Thunderbird", "Halcyon", "Peryton", "KikimoraHeron", "Erdhenne")
             for a in ("idle", "hop" if d == "Halcyon" else "walk", "wingflap") + (() if d == "Erdhenne" else ("flap", "glide"))  # 흙닭은 날지 않는 새
             if f"{d}{a.capitalize() if a != 'wingflap' else 'WingFlap'}" not in _have]
# 볼퍼팅어(비막 네발 — blender_patagium_actions.py): 가만히 · 걷기 · 막 펴기 · 접기 · 활공 · 막 가만히
STATIONS += [(f"Wolpertinger{k}", [(f"{C}/Wolpertinger/Rig/SK_Wolpertinger_set", f"set{a}")])
             for k, a in (("Idle", "idle"), ("Walk", "walk"), ("Spread", "spread"), ("Fold", "fold"), ("Glide", "glide"), ("MembraneIdle", "membrane_idle"))]
# 덧붙이는 자리(GRIM_RIG_EXTRA="이름=폴더|애님 이름;…") — 저장소 밖 몸을 볼 때(로컬 전용 리깅 몸 /Game/FabDerived/… — import_local_body.py).
# 이 맵은 그 PC 에만 있는 에셋을 가리키므로 커밋하지 않는다(GRIM_RIG_MAP 으로 다른 이름을 준다)
STATIONS += [(e.split("=")[0], [tuple(e.split("=")[1].split("|"))]) for e in os.environ.get("GRIM_RIG_EXTRA", "").split(";") if "=" in e]
if ONLY:
    STATIONS = [s for s in STATIONS if any(s[0].startswith(o) for o in ONLY)]
SPACING_Y = 1500.0
# 한 종 맵(GRIM_RIG_MAP): 자리를 X · Y 모두 30 m 씩 대각선으로 — 한 줄(X = 0)이면 앞 보기(−Y 를 봄)에서 15 m 뒤 자리 새의 펼친 날개가
# 머리 뒤 양옆으로 가는 선처럼 비쳤다(번개매 12-03 「앞 보기 가는 선」 — 블렌더엔 없음). 대각선이면 이웃은 앞 · 옆 보기 38°(40 m — 자른 칸 밖), 3/4 보기 밖
SPACING_X = 0.0
if MAP_NAME != "L_RigCheck":
    SPACING_X = SPACING_Y = 3000.0
FOV = 30.0

eal = unreal.EditorAssetLibrary
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)


def log(msg):
    unreal.log(f"build_rig_check_map: {msg}")


def find(folder, want):
    if not eal.does_directory_exist(folder):
        return None, None
    skm, anim = None, None
    for p in eal.list_assets(folder, recursive=True):
        n = p.split(".")[-1]
        # want 끝이 $ 면 그 글로 **끝나는** 이름만(유니콘 12-04 — setcharge 가 setchargeup 에도 들어 있다)
        if (n.endswith(want[:-1]) if want.endswith("$") else want in n) and anim is None:
            a = eal.load_asset(p)
            if isinstance(a, unreal.AnimSequence):
                anim = a
        if skm is None and str(eal.find_asset_data(p).asset_class_path.asset_name) == "SkeletalMesh":
            skm = eal.load_asset(p)
    if anim is not None:  # 애님의 스켈레톤을 쓰는 메시(폴더에 메시가 여럿이면)
        sk = anim.get_editor_property("skeleton")
        for p in eal.list_assets(folder, recursive=True):
            if str(eal.find_asset_data(p).asset_class_path.asset_name) == "SkeletalMesh":
                m = eal.load_asset(p)
                if m.get_editor_property("skeleton") == sk:
                    skm = m
                    break
    return skm, anim


def main():
    if eal.does_asset_exist(MAP):
        eal.delete_asset(MAP)
    # 커맨드렛 delete_asset 이 디스크 .umap 을 못 지우면 new_level 이 「이미 있음」으로 실패하고 옛 맵이 남는다(12-02 — 옛 맵에 새 자리 표로 찍혀 어긋남)
    disk = os.path.join(os.path.abspath(unreal.Paths.project_content_dir()), MAP.replace("/Game/", "") + ".umap")
    if os.path.exists(disk):
        os.remove(disk)
    if not les.new_level(MAP):
        # 옛 맵을 지운 같은 프로세스에서는 패키지가 메모리에 남아 new_level 이 실패한다(12-02 3 판 — 첫 실행은 지우기만) → 한 번 더 돌리면 만든다
        log("옛 맵을 지웠다 — 이 스크립트를 한 번 더 돌린다")
        return
    sun = eas.spawn_actor_from_class(unreal.DirectionalLight, unreal.Vector(0, 0, 1000), unreal.Rotator(0, -38, -35))
    sun.light_component.set_editor_property("intensity", 0.25 if NIGHT else 6.0)
    if NIGHT:
        sun.light_component.set_editor_property("light_color", unreal.Color(r=150, g=175, b=255, a=255))
    sun.light_component.set_editor_property("atmosphere_sun_light", True)
    sky = eas.spawn_actor_from_class(unreal.SkyLight, unreal.Vector(0, 0, 500), unreal.Rotator(0, 0, 0))
    sky.light_component.set_editor_property("real_time_capture", True)
    sky.light_component.set_editor_property("intensity", 0.12 if NIGHT else 1.2)
    eas.spawn_actor_from_class(unreal.SkyAtmosphere, unreal.Vector(0, 0, 0), unreal.Rotator(0, 0, 0))
    floor = eas.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(SPACING_X * len(STATIONS) / 2, SPACING_Y * len(STATIONS) / 2, 0), unreal.Rotator(0, 0, 0))
    floor.static_mesh_component.set_static_mesh(unreal.load_asset("/Engine/BasicShapes/Plane"))
    floor.set_actor_scale3d(unreal.Vector(max(200, (SPACING_X * len(STATIONS) + 20000) / 100), (SPACING_Y * len(STATIONS) + 20000) / 100, 1))
    floor.static_mesh_component.set_material(0, unreal.load_asset("/Engine/BasicShapes/BasicShapeMaterial"))
    ppv = eas.spawn_actor_from_class(unreal.PostProcessVolume, unreal.Vector(0, 0, 0), unreal.Rotator(0, 0, 0))
    ppv.set_editor_property("unbound", True)
    s = ppv.get_editor_property("settings")
    s.set_editor_property("override_auto_exposure_method", True)
    s.set_editor_property("auto_exposure_method", unreal.AutoExposureMethod.AEM_MANUAL)
    s.set_editor_property("override_auto_exposure_apply_physical_camera_exposure", True)
    s.set_editor_property("auto_exposure_apply_physical_camera_exposure", False)
    s.set_editor_property("override_auto_exposure_bias", True)
    s.set_editor_property("auto_exposure_bias", 3.0 if NIGHT else 0.0)
    s.set_editor_property("override_motion_blur_amount", True)
    s.set_editor_property("motion_blur_amount", 0.0)
    ppv.set_editor_property("settings", s)
    eas.spawn_actor_from_class(unreal.PlayerStart, unreal.Vector(-8000, -3000, 100), unreal.Rotator(0, 0, 0))
    out = []
    for i, (name, cands) in enumerate(STATIONS):
        skm = anim = None
        # 정적 메시 자리(12-05 유니콘 뿔 빛 — 리깅 몸과 같은 재질이 정적 몸에서도 같게 보이는지): 후보를 ("<정적 메시 에셋 경로>", "static") 으로 준다
        static = next((eal.load_asset(folder) for folder, want in cands if want == "static" and eal.does_asset_exist(folder)), None)
        if not isinstance(static, unreal.StaticMesh):
            static = None
        for folder, want in ([] if static else cands):
            skm, anim = find(folder, want)
            if skm and anim:
                break
        if not (skm and anim) and not static:
            log(f"{name}: 메시 · 애님 없음 {cands}")
            continue
        b = (static or skm).get_bounds()
        ext = b.box_extent
        y = i * SPACING_Y
        sx = i * SPACING_X
        # 머리 +Y(가져온 그대로) → 옆에서 보려면 카메라를 -X 에 두고 메시를 그대로(머리가 화면 오른쪽 +Y)
        if static:
            a = eas.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(sx, y - b.origin.y, ext.z - b.origin.z), unreal.Rotator(0, 0, 0))
            a.static_mesh_component.set_static_mesh(static)
        else:
            a = eas.spawn_actor_from_class(unreal.SkeletalMeshActor, unreal.Vector(sx, y - b.origin.y, ext.z - b.origin.z), unreal.Rotator(0, 0, 0))
            c = a.skeletal_mesh_component
            c.set_editor_property("skeletal_mesh_asset", skm)
            # 경계 = 게임과 같이 메시의 가져온 경계(GrimCreature 의 bComponentUseFixedSkelBounds). 기본(물리 애셋 몸체로 잼)은 날개 · 꼬리를 빼
            # 경계가 작아 LOD 가 일찍 바뀌었다(번개매 8.2 m 에서 LOD1 — 표는 12 m, rigging-guide 「흰 점」 12-03)
            c.set_editor_property("component_use_fixed_skel_bounds", True)
            c.set_editor_property("animation_mode", unreal.AnimationMode.ANIMATION_SINGLE_NODE)
            d = unreal.SingleAnimationPlayData()
            d.set_editor_property("anim_to_play", anim)
            d.set_editor_property("saved_looping", True)
            d.set_editor_property("saved_playing", True)
            c.set_editor_property("animation_data", d)
        a.set_actor_label(f"Rig_{name}")
        size = max(ext.y * 2, ext.z * 2 * 1.6)
        dist = size / (2 * math.tan(math.radians(FOV / 2))) * 1.25
        h = ext.z * 2
        if name.endswith(("Flap", "Glide")):  # 두 발 새 날기는 뿌리가 키의 0.3 만큼 떠 있다(blender_bird_actions.flap · glide)
            dist *= 1.3
            h *= 1.6
        cam = dict(x=sx + -dist, y=y, z=h * 0.45 + dist * 0.05, pitch=-3.0, yaw=0.0, fov=FOV)
        q = dist * 0.75
        cam34 = dict(x=sx + -q, y=y - q * 0.75, z=h * 0.6 + q * 0.15, pitch=-8.0, yaw=37.0, fov=FOV)
        # 게임 거리: 3 인칭 기본 붐 270 cm(GrimPlayerCharacter) 뒤 + 생물까지 3 m — 사람 눈높이 170 cm 위 카메라, FOV 90
        game = dict(x=sx + -(570.0 + ext.x), y=y - 120.0, z=170.0 + 60.0, pitch=-6.0, yaw=12.0, fov=90.0)
        # 접힌 날개 근접(메인 — 접힌 날개 속 주름을 보려고): 3/4 앞에서 몸 높이 60 % 를 몸 크기 0.45 거리로
        wing = dict(x=sx + -dist * 0.45, y=y - dist * 0.22, z=h * 0.80, pitch=-6.0, yaw=24.0, fov=FOV)  # 몸 높이 80 % — 62 % / −12° 는 늪새 긴 다리만 찍혔다
        # 위 · 앞(볼퍼팅어 활공 실루엣 — 콘셉트 위 · 앞 그림과 견줌): 위는 곧장 내려다봄, 앞은 머리 쪽(+X 가 앞)에서 몸 높이
        top = dict(x=sx, y=y, z=h * 0.5 + dist * 1.1, pitch=-89.0, yaw=0.0, fov=FOV)
        front = dict(x=sx, y=y + dist * 0.9, z=h * 0.55, pitch=-4.0, yaw=-90.0, fov=FOV)  # 옆 카메라(−X 에서 +X 를 봄) 화면 오른쪽 = +Y = 머리 쪽
        # 게임 거리 세 방향(번개매 언리얼 — 메인 12-03 「게임 카메라 높이 · 거리로 앞 · 옆 · 3/4」): 눈 230 cm, 몸 가운데까지 수평 570 cm + 몸 반 폭, FOV 90
        gd = 570.0 + max(ext.x, ext.y)
        gp = -math.degrees(math.atan2(230.0 - h * 0.5, gd))
        gside = dict(x=sx + -gd, y=y, z=230.0, pitch=gp, yaw=0.0, fov=90.0)
        gfront = dict(x=sx, y=y + gd, z=230.0, pitch=gp, yaw=-90.0, fov=90.0)
        g34 = dict(x=sx + -gd * 0.7071, y=y + gd * 0.7071, z=230.0, pitch=gp, yaw=-45.0, fov=90.0)
        out.append(dict(name=name, mesh=(static or skm).get_path_name(), anim="" if static else anim.get_path_name(), length=1.0 if static else anim.get_play_length(),
                        cam=cam, cam34=cam34, game=game, wing=wing, top=top, front=front, gside=gside, gfront=gfront, g34=g34))
        log(f"{name}: {static.get_name()} · 정적 메시" if static else f"{name}: {skm.get_name()} · {anim.get_name()} {anim.get_play_length():.2f} s")
    les.save_current_level()
    saved = os.path.join(unreal.Paths.project_saved_dir(), "RigCheck")
    os.makedirs(saved, exist_ok=True)
    with open(os.path.join(saved, "stations.json" if MAP_NAME == "L_RigCheck" else f"stations-{MAP_NAME}.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    log(f"저장 {MAP} · 자리 {len(out)}")


main()
