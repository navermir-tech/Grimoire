# 화면 톤(3판 아트 톤, 2026-11-30 — docs/spec/art-direction.md 「회화적 색감 · 영화 같은 조명 · 대기 원근」): L_OpenBeta 하늘 컨트롤러 · 전역 색 보정.
#
#   UnrealEditor-Cmd.exe Grimoire.uproject -run=pythonscript -script="<경로>\Scripts\Environment\world_look.py" -unattended -nop4 -nosplash -nullrhi
#   되돌리기: GRIM_WORLD_LOOK_REVERT=1 — 처음 값(world_look_prev.json)으로, 색 보정 볼륨을 지운다.
#
# - 하늘 컨트롤러(AGrimSkyController — 해 · 하늘빛 · 대기 · 높이 안개를 시간에 따라 돌린다)의 컴포넌트 값만 맵에서 바꾼다(코드 그대로).
#   높이 안개: 조금 짙게 · 푸른 산란 · 해 쪽 따뜻한 산란 · 볼륨 안개(해 · 등불 빛줄기). 대기: 먼 곳이 더 푸르게(대기 원근). 해: 빛줄기(라이트 샤프트) 블룸.
# - 전역 색 보정 볼륨(무한, 우선순위 −1 — 하늘 컨트롤러 밤 화면 NightLook · 탑 실내 볼륨이 위): 밝은 곳 따뜻하게 · 그림자 푸르게, 채도 조금 ↑, 필름 토.
#   밤 밝기(Q101 · BUG-008 — 노출 하한)는 건드리지 않는다.
import json
import os

import unreal

HERE = os.path.dirname(os.path.abspath(__file__))
PREV = os.path.join(HERE, "world_look_prev.json")
REVERT = os.environ.get("GRIM_WORLD_LOOK_REVERT") == "1"
MAP_PATH = "/Game/Grimoire/Maps/L_OpenBeta"
TAG = "WorldLook"


def log(msg):
    unreal.log(f"world_look: {msg}")


if not unreal.EditorLoadingAndSavingUtils.load_map(MAP_PATH):
    raise RuntimeError("맵을 열지 못했다")
actor_subsystem = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
wpbl = unreal.WorldPartitionBlueprintLibrary
descs = wpbl.get_actor_descs()
if isinstance(descs, tuple):
    descs = descs[1]
wpbl.load_actors([d.guid for d in descs])
actors = actor_subsystem.get_all_level_actors()
sky = next(a for a in actors if a.get_class().get_name() == "GrimSkyController")
fog = sky.get_component_by_class(unreal.ExponentialHeightFogComponent)
atmo = sky.get_component_by_class(unreal.SkyAtmosphereComponent)
sun = sky.get_component_by_class(unreal.DirectionalLightComponent)

# (컴포넌트, 속성, 새 값)
# 아트 톤 2차 1단계(2026-12-01, docs/art/art-tone-pass2.md): 먼 곳이 더 푸르고 옅게(대기 원근) — 안개를 조금 짙게 · 높이로 덜 빠지게,
# 안개 자체 색을 옅은 하늘빛으로 아주 조금(0.4 는 하얗게 묻혔다 — 그 1/8 쯤), 대기 원근 거리 배율 2 → 3.5, 해 쪽 산란은 노을에서 빛나게 조금 ↑.
PASS2 = os.environ.get("GRIM_WORLD_LOOK_PASS2", "1") == "1"
CHANGES = [   # 첫 시도(안개 산란 밝기 0.4 · 볼륨 안개)는 앞마당이 하얗게 묻혔다 — 산란 밝기는 0(하늘 대기가 색을 준다) 그대로, 해 쪽 산란만 조금
    (fog, "fog_density", 0.032 if PASS2 else 0.024),
    (fog, "fog_height_falloff", 0.16 if PASS2 else 0.2),
    (fog, "fog_inscattering_luminance", unreal.LinearColor(0.045, 0.06, 0.085, 1.0) if PASS2 else unreal.LinearColor(0, 0, 0, 1.0)),
    (fog, "directional_inscattering_luminance", unreal.LinearColor(0.30, 0.19, 0.09, 1.0) if PASS2 else unreal.LinearColor(0.22, 0.16, 0.09, 1.0)),
    (fog, "directional_inscattering_exponent", 6.0),
    (fog, "start_distance", 3000.0 if PASS2 else 2000.0),
    (fog, "enable_volumetric_fog", False),
    (atmo, "aerial_pespective_view_distance_scale", 3.5 if PASS2 else 2.0),
    (sky, "sunset_sky_light_boost", 4.0 if PASS2 else 1.0),          # 노을 그늘 채움(하늘 컨트롤러 — 2.2 기본으로는 풀밭이 아직 검었다)
    (sun, "enable_light_shaft_bloom", True),
    (sun, "bloom_scale", 0.12),
    (sun, "bloom_threshold", 4.0),
    (sun, "volumetric_scattering_intensity", 1.4),
]


def value_json(v):
    if isinstance(v, unreal.LinearColor):
        return ["LinearColor", v.r, v.g, v.b, v.a]
    return v


def value_from(v):
    if isinstance(v, list) and v and v[0] == "LinearColor":
        return unreal.LinearColor(*v[1:])
    return v


# 지난 색 보정 볼륨 걷기 — 외부 액터 파일은 저장 뒤 직접 지운다(destroy 만 하면 남아 볼륨이 셋 겹쳐 있었다, 2026-12-01)
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
old_files = []
for a in [a for a in actors if a.actor_has_tag(TAG)]:
    package = a.get_package().get_name()
    if package.startswith("/Game/__ExternalActors__/"):
        old_files.append(os.path.join(ROOT, "Content", *package[len("/Game/"):].split("/")) + ".uasset")
    actor_subsystem.destroy_actor(a)


def remove_old_files():
    gone = sum(1 for p in old_files if os.path.exists(p) and (os.remove(p) or True))
    log(f"지난 외부 액터 파일 {gone} 지움")

sky.modify()
if REVERT:
    if os.path.exists(PREV):
        prev = json.load(open(PREV, encoding="utf-8"))
        for comp, prop, _ in CHANGES:
            key = f"{comp.get_name()}.{prop}"
            if key in prev:
                comp.modify()
                comp.set_editor_property(prop, value_from(prev[key]))
        os.remove(PREV)
    unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
    remove_old_files()
    log("되돌림 끝")
    raise SystemExit(0)

prev = json.load(open(PREV, encoding="utf-8")) if os.path.exists(PREV) else {}
for comp, prop, value in CHANGES:
    key = f"{comp.get_name()}.{prop}"
    try:
        old = comp.get_editor_property(prop)
    except Exception as e:  # noqa: BLE001
        log(f"경고: {key} 없음 {e}")
        continue
    prev.setdefault(key, value_json(old))
    comp.modify()
    comp.set_editor_property(prop, value)
json.dump(prev, open(PREV, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

# 전역 색 보정(무한 볼륨)
v = actor_subsystem.spawn_actor_from_class(unreal.PostProcessVolume, unreal.Vector(0, 0, 0), unreal.Rotator(0, 0, 0))
v.set_editor_property("unbound", True)
v.set_editor_property("priority", -1.0)
st = v.get_editor_property("settings")
for prop, value in (
        ("color_gain_highlights", unreal.Vector4(1.05, 1.0, 0.92, 1.0)),      # 밝은 곳 따뜻하게
        ("color_gamma_shadows", unreal.Vector4(0.96, 0.99, 1.08, 1.0)),       # 그림자 푸르게
        ("color_gain_shadows", unreal.Vector4(0.94, 0.98, 1.08, 1.0)),
        ("color_saturation", unreal.Vector4(1.06, 1.06, 1.06, 1.0)),
        ("color_contrast", unreal.Vector4(1.04, 1.04, 1.04, 1.0)),
        ("film_toe", 0.6),
        ("bloom_intensity", 0.8),
        ("vignette_intensity", 0.35),
):
    st.set_editor_property("override_" + prop, True)
    st.set_editor_property(prop, value)
if PASS2:
    # 회화풍 LUT(art/tools/make_grade_lut.py — 원색 초록 누르기 · 분할 톤 · 부드러운 S 곡선 · 검정 들어 올림)
    lut_png = os.path.join(ROOT, "art", "env", "grade", "T_Grim_GradeLUT.png")
    task = unreal.AssetImportTask()
    task.set_editor_property("filename", lut_png)
    task.set_editor_property("destination_path", "/Game/Grimoire/Environment/Grade")
    task.set_editor_property("replace_existing", True)
    task.set_editor_property("automated", True)
    task.set_editor_property("save", False)
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    lut = unreal.EditorAssetLibrary.load_asset("/Game/Grimoire/Environment/Grade/T_Grim_GradeLUT")
    lut.set_editor_property("lod_group", unreal.TextureGroup.TEXTUREGROUP_COLOR_LOOKUP_TABLE)
    lut.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_VECTOR_DISPLACEMENTMAP)   # 압축 없이(띠 무늬 없게)
    lut.set_editor_property("mip_gen_settings", unreal.TextureMipGenSettings.TMGS_NO_MIPMAPS)
    unreal.EditorAssetLibrary.save_loaded_asset(lut)
    st.set_editor_property("override_color_grading_lut", True)
    st.set_editor_property("color_grading_lut", lut)
    st.set_editor_property("override_color_grading_intensity", True)
    st.set_editor_property("color_grading_intensity", float(os.environ.get("GRIM_GRADE_LUT_INTENSITY", "0.85")))
    st.set_editor_property("color_saturation", unreal.Vector4(1.0, 1.0, 1.0, 1.0))      # 채도는 LUT 가 맡는다(초록만 눌러야 한다)
v.set_editor_property("settings", st)
v.set_actor_label("WorldLook_Grade")
v.set_folder_path("Environment")
v.set_editor_property("tags", [unreal.Name(TAG)])
v.set_editor_property("is_spatially_loaded", False)
if not unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True):
    raise RuntimeError("저장 실패")
remove_old_files()
log("끝 — 하늘 컨트롤러 값 %d · 색 보정 볼륨 1" % len(CHANGES))
