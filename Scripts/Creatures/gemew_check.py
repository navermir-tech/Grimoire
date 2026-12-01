# 젬냥(마스코트) 정리 메시를 언리얼로 가져와 확인 맵을 만든다 — docs/art/mascot-3d.md 「언리얼 확인」.
#  - art/mascot/gemew/SM_Gemew_A.glb · SM_Gemew_B.glb(블렌더 정리 — art/mascot/blender_gemew.py) → /Game/Grimoire/Creatures/Gemew/SM_Gemew_<A|B>/
#  - 재질 둘(이 종 몫, 생물 공용 M_GrimCreature 와 따로): M_Gemew_Body(불투명 PBR) · M_Gemew_Membrane(날개 · 귀 막 · 지느러미 — 양면 · 반투명)
#  - 맵 L_GemewCheck(낮) · L_GemewCheck_Night(밤): A · B 를 0 · 90 · 180 · 270° 로 돌린 넷 + 1.8 m 마네킹, 고른 빛 · 회색 바닥 · 노출 고정
#    (생물 확인 맵 build_creature_check_map.py 와 같은 빛 값). 카메라는 Saved/GemewCheck/stations.json — Scripts/Creatures/shoot_gemew_check.ps1 이 읽는다.
#   $env:GRIM_CHECK_NIGHT=""(또는 "1"); UnrealEditor-Cmd.exe Grimoire.uproject -run=pythonscript -script="<경로>\Scripts\Creatures\gemew_check.py" -unattended -nop4 -nosplash -nullrhi
#   GRIM_GEMEW_IMPORT=0 이면 가져오기 · 재질은 건너뛰고 맵만(밤 판을 만들 때).
import json
import math
import os

import unreal

NIGHT = bool(os.environ.get("GRIM_CHECK_NIGHT"))
DO_IMPORT = os.environ.get("GRIM_GEMEW_IMPORT", "1") != "0"
ROOT = "/Game/Grimoire/Creatures/Gemew"
MAP = "/Game/Grimoire/Maps/L_GemewCheck_Night" if NIGHT else "/Game/Grimoire/Maps/L_GemewCheck"
MANNY = "/Game/Characters/Mannequins/Meshes/SKM_Manny_Simple"
PROJ = os.path.abspath(os.path.join(unreal.Paths.project_dir()))
VARIANTS = ["A", "B"]
FOV = 40.0

eal = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary
tools = unreal.AssetToolsHelpers.get_asset_tools()
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)


def log(msg):
    unreal.log(f"gemew_check: {msg}")


def import_glb(v):
    task = unreal.AssetImportTask()
    task.set_editor_property("filename", os.path.join(PROJ, "art", "mascot", "gemew", f"SM_Gemew_{v}.glb"))
    task.set_editor_property("destination_path", f"{ROOT}/SM_Gemew_{v}")
    task.set_editor_property("automated", True)
    task.set_editor_property("replace_existing", True)
    task.set_editor_property("save", True)
    tools.import_asset_tasks([task])
    return [unreal.load_asset(p) for p in task.get_editor_property("imported_object_paths")]


def expr(m, cls, x, y):
    return mel.create_material_expression(m, cls, x, y)


def tex_param(m, name, tex, x, y, sampler):
    t = expr(m, unreal.MaterialExpressionTextureSampleParameter2D, x, y)
    t.set_editor_property("parameter_name", name)
    t.set_editor_property("texture", tex)
    t.set_editor_property("sampler_type", sampler)
    return t


def scalar(m, name, v, x, y):
    s = expr(m, unreal.MaterialExpressionScalarParameter, x, y)
    s.set_editor_property("parameter_name", name)
    s.set_editor_property("default_value", v)
    return s


def make_material(name, base, rm, nrm, membrane):
    path = f"{ROOT}/{name}"
    if eal.does_asset_exist(path):
        eal.delete_asset(path)
    m = tools.create_asset(name, ROOT, unreal.Material, unreal.MaterialFactoryNew())
    tb = tex_param(m, "BaseColor", base, -800, -200, unreal.MaterialSamplerType.SAMPLERTYPE_COLOR)
    tr = tex_param(m, "RM", rm, -800, 100, unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)
    tn = tex_param(m, "Normal", nrm, -800, 400, unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL)
    mel.connect_material_property(tn, "RGB", unreal.MaterialProperty.MP_NORMAL)
    if membrane:
        # 진주 막: 양면 · 반투명, 조금 밝고 매끈하게(무지갯빛은 텍스처 색 그대로). 불투명도는 파라미터
        m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
        m.set_editor_property("two_sided", True)
        tlm = unreal.TranslucencyLightingMode
        mode = getattr(tlm, "TLM_SURFACE_PER_PIXEL_LIGHTING", None) or getattr(tlm, "TLM_SURFACE", None)
        if mode is not None:
            m.set_editor_property("translucency_lighting_mode", mode)
        mul = expr(m, unreal.MaterialExpressionMultiply, -400, -200)
        mel.connect_material_expressions(tb, "RGB", mul, "A")
        mel.connect_material_expressions(scalar(m, "Brightness", 1.0, -600, -60), "", mul, "B")
        mel.connect_material_property(mul, "", unreal.MaterialProperty.MP_BASE_COLOR)
        mel.connect_material_property(scalar(m, "Opacity", 0.92, -400, 200), "", unreal.MaterialProperty.MP_OPACITY)
        mel.connect_material_property(scalar(m, "Roughness", 0.28, -400, 300), "", unreal.MaterialProperty.MP_ROUGHNESS)
        mel.connect_material_property(scalar(m, "Specular", 0.6, -400, 360), "", unreal.MaterialProperty.MP_SPECULAR)
    else:
        mel.connect_material_property(tb, "RGB", unreal.MaterialProperty.MP_BASE_COLOR)
        mel.connect_material_property(tr, "G", unreal.MaterialProperty.MP_ROUGHNESS)
        mel.connect_material_property(tr, "B", unreal.MaterialProperty.MP_METALLIC)
    mel.recompile_material(m)
    eal.save_asset(path)
    return m


def setup_variant(v):
    import_glb(v)
    # 다시 가져오면 바뀐 것만 돌려준다 — 폴더를 통째로 읽는다
    assets = [unreal.load_asset(p) for p in eal.list_assets(f"{ROOT}/SM_Gemew_{v}", recursive=True)]
    assets = [a for a in assets if a]
    sm = next((a for a in assets if isinstance(a, unreal.StaticMesh)), None)
    texs = [a for a in assets if isinstance(a, unreal.Texture2D)]
    log(f"{v}: 가져옴 {[a.get_name() for a in assets]}")
    texs = [t for t in texs if not t.get_name().endswith("1")]
    base = next(t for t in texs if t.get_name().endswith("_D"))
    rm = next(t for t in texs if t.get_name().endswith("_RM"))
    nrm = next(t for t in texs if t.get_name().endswith("_N"))
    nrm.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_NORMALMAP)
    nrm.set_editor_property("srgb", False)
    rm.set_editor_property("srgb", False)
    for t in (base, rm, nrm):
        eal.save_asset(t.get_path_name())
    mb = make_material(f"M_Gemew_Body_{v}", base, rm, nrm, False)
    mm = make_material(f"M_Gemew_Membrane_{v}", base, rm, nrm, True)
    mats = sm.get_editor_property("static_materials")
    for i, s in enumerate(mats):
        slot = str(s.get_editor_property("material_slot_name"))
        s.set_editor_property("material_interface", mm if "Membrane" in slot else mb)
        mats[i] = s
    sm.set_editor_property("static_materials", mats)
    ns = sm.get_editor_property("nanite_settings")
    ns.set_editor_property("enabled", False)  # 반투명 막 · 곧 스켈레탈로 바뀜
    sm.set_editor_property("nanite_settings", ns)
    eal.save_asset(sm.get_path_name())
    # Interchange 가 만든 glTF 재질 · 겹친 텍스처(이름 끝 1)는 지운다(헷갈림 방지)
    for a in assets:
        nm = a.get_name()
        if (isinstance(a, unreal.MaterialInterface) and a not in (mb, mm)) or (isinstance(a, unreal.Texture2D) and nm.endswith("1")):
            eal.delete_asset(a.get_path_name())
    return sm


def build_map(meshes):
    if eal.does_asset_exist(MAP):
        # 지우고 새로 만들기는 맵이 메모리에 남아 막힐 때가 있다(밤 판) — 열어서 액터를 비우고 다시 채운다
        unreal.EditorLoadingAndSavingUtils.load_map(MAP)
        for a in eas.get_all_level_actors():
            eas.destroy_actor(a)
    else:
        les.new_level(MAP)
    sun = eas.spawn_actor_from_class(unreal.DirectionalLight, unreal.Vector(0, 0, 1000), unreal.Rotator(0, -38, -35))
    sun.light_component.set_editor_property("intensity", 0.25 if NIGHT else 6.0)
    if NIGHT:
        sun.light_component.set_editor_property("light_color", unreal.Color(r=150, g=175, b=255, a=255))
    sun.light_component.set_editor_property("atmosphere_sun_light", True)
    sky = eas.spawn_actor_from_class(unreal.SkyLight, unreal.Vector(0, 0, 500), unreal.Rotator(0, 0, 0))
    sky.light_component.set_editor_property("real_time_capture", True)
    sky.light_component.set_editor_property("intensity", 0.12 if NIGHT else 1.2)
    eas.spawn_actor_from_class(unreal.SkyAtmosphere, unreal.Vector(0, 0, 0), unreal.Rotator(0, 0, 0))
    floor = eas.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(0, 0, 0), unreal.Rotator(0, 0, 0))
    floor.static_mesh_component.set_static_mesh(unreal.load_asset("/Engine/BasicShapes/Plane"))
    floor.set_actor_scale3d(unreal.Vector(200, 200, 1))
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
    ppv.set_editor_property("settings", s)
    eas.spawn_actor_from_class(unreal.PlayerStart, unreal.Vector(-9000, -6000, 100), unreal.Rotator(0, 0, 0))
    manny = unreal.load_asset(MANNY)
    out = []
    for i, (v, sm) in enumerate(meshes):
        box = sm.get_bounding_box()
        size = box.max - box.min
        k = max(size.x, size.y) * 1.1
        yc = i * 2000.0
        # 정면이 -X(카메라 쪽)를 보게: glTF 정면(-Y 블렌더) → 언리얼 +Y 앞? 가져온 뒤 yaw 로 맞춘다(아래 FRONT_YAW)
        for j, yaw in enumerate((0, 90, 180, 270)):
            a = eas.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(0, yc + (j - 1.5) * k, -box.min.z), unreal.Rotator(0, 0, FRONT_YAW + yaw))
            a.static_mesh_component.set_static_mesh(sm)
            a.set_actor_label(f"Gemew{v}_{yaw}")
        my = yc + 2.0 * k + 30
        m = eas.spawn_actor_from_class(unreal.SkeletalMeshActor, unreal.Vector(0, my, 0), unreal.Rotator(0, 0, 180))
        m.skeletal_mesh_component.set_editor_property("skeletal_mesh_asset", manny)
        m.set_actor_label(f"Gemew{v}_Human")
        left, right = yc - 2.0 * k, my + 50
        dist = max((right - left) / (2 * math.tan(math.radians(FOV / 2))) * 1.1, 185 * 1.6)
        cam = dict(x=-dist, y=(left + right) / 2, z=100 + dist * 0.03, pitch=-3.0, yaw=0.0, fov=FOV)
        cl, cr = yc - 2.0 * k, yc + 2.0 * k
        cdist = (cr - cl) / (2 * math.tan(math.radians(FOV / 2))) * 1.05
        close = dict(x=-cdist, y=yc, z=size.z * 0.5 + cdist * 0.05, pitch=-4.0, yaw=0.0, fov=FOV)
        # 얼굴 가까이 — 정면(0°) 메시의 머리(높이의 약 70 %, 몸 앞쪽)
        face_y = yc - 1.5 * k  # 0° 메시 자리
        face = dict(x=-(size.x / 2 + 110.0), y=face_y, z=size.z * 0.68, pitch=0.0, yaw=0.0, fov=16.0)  # 머리 앞 약 1 m, 좁은 화각
        out.append(dict(variant=v, size=[size.x, size.y, size.z], spacing=k, cam=cam, close=close, face=face))
        log(f"{v}: 크기 {size.x:.0f}×{size.y:.0f}×{size.z:.0f} cm")
    les.save_current_level()
    saved = os.path.join(unreal.Paths.project_saved_dir(), "GemewCheck")
    os.makedirs(saved, exist_ok=True)
    with open(os.path.join(saved, "stations.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    log(f"저장 {MAP} · stations {len(out)}")


# 블렌더 좌표(-Y 가 머리) → glTF → 언리얼: 머리가 -X 를 보게 돌리는 각도(확인 그림을 보고 맞춤)
FRONT_YAW = float(os.environ.get("GRIM_GEMEW_FRONT_YAW", "90"))

if DO_IMPORT:
    meshes = [(v, setup_variant(v)) for v in VARIANTS]
else:
    meshes = []
    for v in VARIANTS:
        found = [unreal.load_asset(p) for p in eal.list_assets(f"{ROOT}/SM_Gemew_{v}", recursive=True)]
        meshes.append((v, next(a for a in found if isinstance(a, unreal.StaticMesh))))
build_map(meshes)
