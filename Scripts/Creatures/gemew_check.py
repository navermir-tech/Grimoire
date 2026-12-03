# 젬냥(마스코트) 정리 메시를 언리얼로 가져와 확인 맵을 만든다 — docs/art/mascot-3d.md 「언리얼 확인」.
#  - art/mascot/gemew/SM_Gemew_A · B · C.glb(블렌더 정리 — art/mascot/blender_gemew.py) → /Game/Grimoire/Creatures/Gemew/SM_Gemew_<A|B>/
#  - 재질 넷(이 종 몫, 생물 공용 M_GrimCreature 와 따로): M_Gemew_Body(털 — AO · 가장자리 밝게 · 약한 노멀) · M_Gemew_Membrane(막 — 양면 반투명 박막) · M_Gemew_Fuzz(솜털 껍질) · M_Gemew_Whisker(수염)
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
VARIANTS = [v for v in os.environ.get("GRIM_GEMEW_VARIANTS", "C,S").split(",") if v]  # 얼굴 C 확정(2026-12-01) — C(4단계) · S(부드러운 털) 견줌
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


def custom(m, code, inputs, x, y, out=None):
    c = expr(m, unreal.MaterialExpressionCustom, x, y)
    c.set_editor_property("code", code)
    c.set_editor_property("output_type", out or unreal.CustomMaterialOutputType.CMOT_FLOAT3)
    ins = []
    for nm in inputs:
        ci = unreal.CustomInput()
        ci.set_editor_property("input_name", nm)
        ins.append(ci)
    c.set_editor_property("inputs", ins)
    return c


def fresnel(m, exponent, x, y):
    f = expr(m, unreal.MaterialExpressionFresnel, x, y)
    f.set_editor_property("exponent", exponent)
    f.set_editor_property("base_reflect_fraction", 0.04)
    return f


P = unreal.MaterialProperty
F1 = unreal.CustomMaterialOutputType.CMOT_FLOAT1
# 박막 무지갯빛(얇은 막 간섭 흉내): 보는 각(프레넬)으로 색상이 도는 코사인 팔레트. 기본색에 섞고(FilmStrength), 가장자리 빛을 조금 스스로 내
# 한낮에 흰빛으로 바래지 않게 한다(FilmEmissive). 메인 2026-12-01 「낮에도 무지갯빛이 살게」
FILM = "float3 c = 0.5 + 0.5 * cos(6.28318 * (F * Freq + float3(0.0, 0.33, 0.67)) + 1.0);"


def make_material(name, base, orm, nrm, kind, noise=None):
    """kind: body(털 — AO · 가장자리 밝게 · 약한 노멀) · membrane(막 — 양면 반투명 박막) · fuzz(솜털 껍질 — 가장자리에만 점 잡음) · whisker(수염)"""
    path = f"{ROOT}/{name}"
    if eal.does_asset_exist(path):
        eal.delete_asset(path)
    m = tools.create_asset(name, ROOT, unreal.Material, unreal.MaterialFactoryNew())
    tb = tex_param(m, "BaseColor", base, -1200, -200, unreal.MaterialSamplerType.SAMPLERTYPE_COLOR)
    tr = tex_param(m, "ORM", orm, -1200, 100, unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)
    tn = tex_param(m, "Normal", nrm, -1200, 400, unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL)
    if kind != "body" and kind != "fuzz":
        mel.connect_material_property(tn, "RGB", P.MP_NORMAL)
    if kind == "membrane":
        m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
        m.set_editor_property("two_sided", True)
        tlm = unreal.TranslucencyLightingMode
        mode = getattr(tlm, "TLM_SURFACE_PER_PIXEL_LIGHTING", None) or getattr(tlm, "TLM_SURFACE", None)
        if mode is not None:
            m.set_editor_property("translucency_lighting_mode", mode)
        f = fresnel(m, 1.5, -800, 300)
        col = custom(m, FILM + " return lerp(Base * 0.85, Base * (0.55 + 0.9 * c), Strength * (0.35 + 0.65 * F));", ["Base", "F", "Freq", "Strength"], -400, -200)
        mel.connect_material_expressions(tb, "RGB", col, "Base")
        mel.connect_material_expressions(f, "", col, "F")
        mel.connect_material_expressions(scalar(m, "FilmFreq", 1.6, -800, 0), "", col, "Freq")
        mel.connect_material_expressions(scalar(m, "FilmStrength", 1.0, -800, 100), "", col, "Strength")
        mel.connect_material_property(col, "", P.MP_BASE_COLOR)
        em = custom(m, FILM + " return c * Base * F * E;", ["Base", "F", "Freq", "E"], -400, 100)
        mel.connect_material_expressions(tb, "RGB", em, "Base")
        mel.connect_material_expressions(f, "", em, "F")
        mel.connect_material_expressions(scalar(m, "FilmFreqEmissive", 1.6, -800, 200), "", em, "Freq")
        mel.connect_material_expressions(scalar(m, "FilmEmissive", 0.2, -800, 250), "", em, "E")
        mel.connect_material_property(em, "", P.MP_EMISSIVE_COLOR)
        op = custom(m, "return lerp(Center, Edge, F);", ["F", "Center", "Edge"], -400, 300, F1)
        mel.connect_material_expressions(f, "", op, "F")
        mel.connect_material_expressions(scalar(m, "OpacityCenter", 0.8, -800, 350), "", op, "Center")
        mel.connect_material_expressions(scalar(m, "OpacityEdge", 0.95, -800, 400), "", op, "Edge")
        mel.connect_material_property(op, "", P.MP_OPACITY)
        mel.connect_material_property(scalar(m, "Roughness", 0.2, -400, 450), "", P.MP_ROUGHNESS)
        mel.connect_material_property(scalar(m, "Specular", 0.8, -400, 500), "", P.MP_SPECULAR)
    elif kind == "whisker":
        # 수염: 흰 · 조금 비침(끝으로 가늘어지는 형상이 「끝으로 갈수록 반투명」을 대신한다)
        m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
        tlm = unreal.TranslucencyLightingMode
        mode = getattr(tlm, "TLM_SURFACE_PER_PIXEL_LIGHTING", None) or getattr(tlm, "TLM_SURFACE", None)
        if mode is not None:
            m.set_editor_property("translucency_lighting_mode", mode)
        col = expr(m, unreal.MaterialExpressionVectorParameter, -600, -200)
        col.set_editor_property("parameter_name", "Color")
        col.set_editor_property("default_value", unreal.LinearColor(0.93, 0.92, 0.9, 1))
        mel.connect_material_property(col, "", P.MP_BASE_COLOR)
        mel.connect_material_property(scalar(m, "Opacity", 0.85, -600, 0), "", P.MP_OPACITY)
        mel.connect_material_property(scalar(m, "Roughness", 0.35, -600, 100), "", P.MP_ROUGHNESS)
    else:
        # 털(기본 셰이딩 — 프로젝트가 Substrate 라 자동 변환): 기본색 × AO(다발 사이 그늘 · 끝 밝음) + 가장자리(프레넬)에서 밝은 쪽으로(솜털 빛 흉내).
        # 노멀 지도는 NormalStrength 로 약하게 — 가는 털 가시의 잔 그늘(털끝 「그을림」)을 줄인다. 몸 노멀은 블렌더에서 매끄러운 대리 메시에서 옮겼다.
        # (Substrate 슬랩의 Fuzz 를 직접 이어 봤지만 확인 맵에서 몸 전체가 검게 나왔다 — 2026-12-01, 기본 노드로 돌아옴)
        one = expr(m, unreal.MaterialExpressionConstant, -900, -160); one.set_editor_property("r", 1.0)
        aol = expr(m, unreal.MaterialExpressionLinearInterpolate, -750, -150)
        mel.connect_material_expressions(one, "", aol, "A")
        mel.connect_material_expressions(tr, "R", aol, "B")
        mel.connect_material_expressions(scalar(m, "AOStrength", float(os.environ.get("GRIM_GEMEW_AO", "0.25")), -900, -100), "", aol, "Alpha")
        m.set_editor_property("two_sided", True)  # 한 면이면 털 다발 밑면 틈으로 그늘진 몸속이 검은 점으로 보인다(12-03)
        m1 = expr(m, unreal.MaterialExpressionMultiply, -600, -200)
        mel.connect_material_expressions(tb, "RGB", m1, "A")
        mel.connect_material_expressions(aol, "", m1, "B")
        bc = expr(m, unreal.MaterialExpressionMultiply, -450, -200)
        mel.connect_material_expressions(m1, "", bc, "A")
        mel.connect_material_expressions(scalar(m, "Brightness", 1.08, -600, -50), "", bc, "B")
        tint = expr(m, unreal.MaterialExpressionVectorParameter, -900, 300)
        tint.set_editor_property("parameter_name", "FuzzTint")
        tint.set_editor_property("default_value", unreal.LinearColor(1.2, 1.15, 1.17, 1))
        lite = expr(m, unreal.MaterialExpressionMultiply, -450, 250)
        mel.connect_material_expressions(bc, "", lite, "A")
        mel.connect_material_expressions(tint, "", lite, "B")
        fr = fresnel(m, 3.0, -800, 400)
        fa = expr(m, unreal.MaterialExpressionMultiply, -600, 400)
        mel.connect_material_expressions(fr, "", fa, "A")
        mel.connect_material_expressions(scalar(m, "FuzzAmount", 0.8, -800, 480), "", fa, "B")
        fin = expr(m, unreal.MaterialExpressionLinearInterpolate, -250, -100)
        mel.connect_material_expressions(bc, "", fin, "A")
        mel.connect_material_expressions(lite, "", fin, "B")
        mel.connect_material_expressions(fa, "", fin, "Alpha")
        mel.connect_material_property(fin, "", P.MP_BASE_COLOR)
        mel.connect_material_property(tr, "G", P.MP_ROUGHNESS)
        mel.connect_material_property(scalar(m, "Specular", 0.3, -250, 100), "", P.MP_SPECULAR)
        flat = expr(m, unreal.MaterialExpressionConstant3Vector, -900, 120); flat.set_editor_property("constant", unreal.LinearColor(0, 0, 1, 1))
        nflat = expr(m, unreal.MaterialExpressionLinearInterpolate, -600, 100)
        mel.connect_material_expressions(flat, "", nflat, "A")
        mel.connect_material_expressions(tn, "RGB", nflat, "B")
        mel.connect_material_expressions(scalar(m, "NormalStrength", float(os.environ.get("GRIM_GEMEW_NORMAL", "0.15")), -900, 180), "", nflat, "Alpha")
        # 몸 노멀은 매끄러운 대리 메시에서 옮긴 바깥 방향 — 양면 재질이 뒷면에서 뒤집으면 털 틈이 빛을 등져 검은 점이 된다 → 뒤집기를 되돌린다
        nsign = expr(m, unreal.MaterialExpressionMultiply, -250, 180)
        mel.connect_material_expressions(nflat, "", nsign, "A")
        mel.connect_material_expressions(expr(m, unreal.MaterialExpressionTwoSidedSign, -450, 300), "", nsign, "B")
        mel.connect_material_property(nsign, "", P.MP_NORMAL)
        mel.connect_material_property(tr, "R", P.MP_AMBIENT_OCCLUSION)
        if kind == "fuzz":
            # 솜털 껍질: 점 잡음 × 가장자리(프레넬) → 마스크 — 실루엣에만 보송한 털
            m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_MASKED)
            uv = expr(m, unreal.MaterialExpressionTextureCoordinate, -1500, 600)
            uv.set_editor_property("u_tiling", 64.0)
            uv.set_editor_property("v_tiling", 64.0)
            tz = tex_param(m, "FurNoise", noise, -1200, 600, unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)
            mel.connect_material_expressions(uv, "", tz, "UVs")
            f = fresnel(m, 2.5, -1200, 900)
            a = custom(m, "return saturate(N * F * S);", ["N", "F", "S"], -800, 700, F1)
            mel.connect_material_expressions(tz, "R", a, "N")
            mel.connect_material_expressions(f, "", a, "F")
            mel.connect_material_expressions(scalar(m, "FuzzStrength", float(os.environ.get("GRIM_GEMEW_FUZZ", "1.6")), -1100, 800), "", a, "S")
            # 시간 디더(DitherTemporalAA)는 파이썬에서 식이 아니라 머티리얼 함수라 쓰지 않는다 — 점이 작아 마스크 문턱만으로 충분
            m.set_editor_property("opacity_mask_clip_value", 0.3)
            mel.connect_material_property(a, "", P.MP_OPACITY_MASK)
    mel.recompile_material(m)
    eal.save_asset(path)
    return m


def import_png(path, dest):
    task = unreal.AssetImportTask()
    task.set_editor_property("filename", path)
    task.set_editor_property("destination_path", dest)
    task.set_editor_property("automated", True)
    task.set_editor_property("replace_existing", True)
    task.set_editor_property("save", True)
    tools.import_asset_tasks([task])
    return unreal.load_asset(f"{dest}/{os.path.splitext(os.path.basename(path))[0]}")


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
    orm = next((t for t in texs if t.get_name().endswith("_ORM")), None) or next(t for t in texs if t.get_name().endswith("_RM"))
    nrm = next(t for t in texs if t.get_name().endswith("_N"))
    nrm.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_NORMALMAP)
    nrm.set_editor_property("srgb", False)
    orm.set_editor_property("srgb", False)
    for t in (base, orm, nrm):
        eal.save_asset(t.get_path_name())
    # 솜털 껍질 칸(블렌더 --shells 1 이상)이 있을 때만 잡음 텍스처 · 껍질 재질을 만든다(기본 끔 — 4단계)
    # (다시 가져온 메시에는 옛 판의 재질 칸이 남을 수 있어 GLB 의 재질 목록으로 본다)
    with open(os.path.join(PROJ, "art", "mascot", "gemew", f"SM_Gemew_{v}.glb"), "rb") as fh:
        fh.read(12)
        clen = int.from_bytes(fh.read(4), "little"); fh.read(4)
        has_fuzz = any("Fuzz" in m_.get("name", "") for m_ in json.loads(fh.read(clen)).get("materials", []))
    noise = import_png(os.path.join(PROJ, "art", "mascot", "gemew", "T_Gemew_FurNoise.png"), ROOT) if has_fuzz else None
    if noise:
        noise.set_editor_property("srgb", False)
        eal.save_asset(noise.get_path_name())
    mb = make_material(f"M_Gemew_Body_{v}", base, orm, nrm, "body")
    mm = make_material(f"M_Gemew_Membrane_{v}", base, orm, nrm, "membrane")
    mf = make_material(f"M_Gemew_Fuzz_{v}", base, orm, nrm, "fuzz", noise) if noise else mb
    mw = make_material(f"M_Gemew_Whisker_{v}", base, orm, nrm, "whisker")
    mats = sm.get_editor_property("static_materials")
    for i, s in enumerate(mats):
        slot = str(s.get_editor_property("material_slot_name"))
        s.set_editor_property("material_interface", mm if "Membrane" in slot else mf if "Fuzz" in slot else mw if "Whisker" in slot else mb)
        mats[i] = s
    sm.set_editor_property("static_materials", mats)
    ns = sm.get_editor_property("nanite_settings")
    ns.set_editor_property("enabled", False)  # 반투명 막 · 곧 스켈레탈로 바뀜
    sm.set_editor_property("nanite_settings", ns)
    eal.save_asset(sm.get_path_name())
    # 껍질이 없으면 예전 판의 껍질 재질 · 잡음 텍스처를 지운다
    if not has_fuzz:
        for old in (f"{ROOT}/M_Gemew_Fuzz_{v}", f"{ROOT}/T_Gemew_FurNoise"):
            if eal.does_asset_exist(old):
                eal.delete_asset(old)
    # Interchange 가 만든 glTF 재질 · 쓰지 않는 텍스처(겹친 「…1 · …2」 · 옛 _RM · 블렌더에 남은 원본 지도 · 껍질 잡음을 섞은 것)는 지운다(헷갈림 방지)
    for a in assets:
        nm = a.get_name()
        if (isinstance(a, unreal.MaterialInterface) and a not in (mb, mm, mf, mw)) or (isinstance(a, unreal.Texture2D) and a not in (base, orm, nrm)):
            eal.delete_asset(a.get_path_name())
    return sm


def open_env(map_path=None, night=None):
    """확인 맵을 열어 비우고(없으면 새로) 빛 · 하늘 · 바닥 · 노출 고정을 놓는다 — 리깅 확인 맵(gemew_rig_check.py)도 같은 빛."""
    MAP = map_path or globals()["MAP"]
    NIGHT = globals()["NIGHT"] if night is None else night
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


def build_map(meshes):
    open_env()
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

# GRIM_GEMEW_LIB=1: 재질 · 맵 함수만 빌려 쓴다(리깅 확인 gemew_rig_check.py)
if not os.environ.get("GRIM_GEMEW_LIB"):
    if DO_IMPORT:
        meshes = [(v, setup_variant(v)) for v in VARIANTS]
    else:
        meshes = []
        for v in VARIANTS:
            found = [unreal.load_asset(p) for p in eal.list_assets(f"{ROOT}/SM_Gemew_{v}", recursive=True)]
            meshes.append((v, next(a for a in found if isinstance(a, unreal.StaticMesh))))
    build_map(meshes)
