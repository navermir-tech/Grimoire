# 참나무 에셋(아트 톤 2차 2단계, 2026-12-01 — oak_samples.py · tower_trees.py 가 쓴다)
# 원래 머리말: 참나무 표본(아트 톤 2차 2단계, 2026-12-01 — docs/art/art-tone-pass2.md 「2. 나무 · 풀」): 블렌더 표본 둘을 가져와 탑 둘레에 세워 콘셉트와 견준다.
#   python art/tools/make_tree_textures.py ; blender -b --factory-startup -P art/tools/blender_oak.py -- A B   (먼저)
#   UnrealEditor-Cmd.exe Grimoire.uproject -run=pythonscript -script="<경로>\Scripts\Environment\oak_samples.py" -unattended -nop4 -nosplash -nullrhi
#   GRIM_OAK_REVERT=1 이면 세운 표본만 지운다(에셋은 둔다).
#
# - 에셋: /Game/Grimoire/Environment/Trees — SM_GrimOak_A · B(12-10 Q458 로 지움 — 지금은 Big/Mid/Small/Bush · Apple)(나나이트 끔: 잎 카드는 가는 면), 재질 M_GrimBark · M_GrimLeafCard 와 인스턴스.
# - 잎 재질: 가림(마스크) · 양면 잎 셰이딩. 색 = 아틀라스 × 정점 색 R(수관 속 그늘 — 블렌더가 굽힌 법선과 함께 넣었다) × 잎 색조(해 받는 쪽 따뜻하게),
#   바람 = 높이 비율 × 두 사인(줄기는 덜) — 꽃 재질(M_GrimFlower)과 같은 방식.
# - 배치: 콘셉트 tower-exterior 와 같은 구도(t2-exterior 자리)에서 보이는 곳 둘 + 가까이 본 자리. 정적 액터(복제 없음), 태그 OakSample.
import math
import os
import sys

import unreal

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "Scripts", "Dressing"))
import make_flower_material as F  # noqa: E402 — 재질 노드 도우미(_expr · _tex · _bin …)

eal = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary
asset_tools = unreal.AssetToolsHelpers.get_asset_tools()
DIR = "/Game/Grimoire/Environment/Trees"
TREES = os.path.join(ROOT, "art", "trees")


def log(msg):
    unreal.log(f"oak_samples: {msg}")


def import_tex(name, normal=False):
    t = unreal.AssetImportTask()
    t.set_editor_property("filename", os.path.join(TREES, "textures", name + ".png"))
    t.set_editor_property("destination_path", DIR)
    t.set_editor_property("automated", True)
    t.set_editor_property("replace_existing", True)
    t.set_editor_property("save", False)
    asset_tools.import_asset_tasks([t])
    tex = eal.load_asset(f"{DIR}/{name}")
    if normal:
        tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_NORMALMAP)
        tex.set_editor_property("srgb", False)
    eal.save_loaded_asset(tex, False)
    return tex


def new_material(name):
    path = f"{DIR}/{name}"
    if eal.does_asset_exist(path):
        m = eal.load_asset(path)
        mel.delete_all_material_expressions(m)
    else:
        m = asset_tools.create_asset(name, DIR, unreal.Material, unreal.MaterialFactoryNew())
    m.set_editor_property("used_with_instanced_static_meshes", True)
    return m


def wind(m, X, amp, height, speed):
    wp = F._expr(m, unreal.MaterialExpressionWorldPosition, X, 800)
    opos = F._expr(m, unreal.MaterialExpressionObjectPositionWS, X, 900)
    h = F._sat(m, F._bin(m, unreal.MaterialExpressionDivide, F._bin(m, unreal.MaterialExpressionSubtract, F._mask(m, wp, "b", X + 200, 800), F._mask(m, opos, "b", X + 200, 900), X + 400, 850),
                         F._scalar(m, "WindHeight", height, X + 400, 950), X + 600, 850), X + 800, 850)
    h2 = F._bin(m, unreal.MaterialExpressionMultiply, h, h, X + 900, 850)              # 위로 갈수록 더(줄기 밑은 거의 안 움직임)
    t = F._bin(m, unreal.MaterialExpressionMultiply, F._expr(m, unreal.MaterialExpressionTime, X, 1100), F._scalar(m, "WindSpeed", speed, X, 1200), X + 200, 1100)
    ph = F._bin(m, unreal.MaterialExpressionMultiply, F._bin(m, unreal.MaterialExpressionAdd, F._mask(m, wp, "r", X + 200, 1300), F._mask(m, wp, "g", X + 200, 1400), X + 400, 1350), F._const(m, 0.0015, X + 400, 1450), X + 600, 1350)
    s1 = F._expr(m, unreal.MaterialExpressionSine, X + 800, 1100)
    F._connect(F._bin(m, unreal.MaterialExpressionAdd, t, ph, X + 700, 1150), "", s1, "")
    s2 = F._expr(m, unreal.MaterialExpressionSine, X + 800, 1250)
    F._connect(F._bin(m, unreal.MaterialExpressionAdd, F._bin(m, unreal.MaterialExpressionMultiply, t, F._const(m, 0.71, X + 500, 1250), X + 650, 1250), ph, X + 700, 1300), "", s2, "")
    sway = F._expr(m, unreal.MaterialExpressionAppendVector, X + 1000, 1150)
    F._connect(s1, "", sway, "A")
    F._connect(s2, "", sway, "B")
    sway3 = F._expr(m, unreal.MaterialExpressionAppendVector, X + 1150, 1150)
    F._connect(sway, "", sway3, "A")
    F._connect(F._const(m, 0.0, X + 1000, 1300), "", sway3, "B")
    return F._bin(m, unreal.MaterialExpressionMultiply, F._bin(m, unreal.MaterialExpressionMultiply, sway3, h2, X + 1300, 1100), F._scalar(m, "WindAmp", amp, X + 1300, 1250), X + 1500, 1150)


def make_leaf(tex):
    m = new_material("M_GrimLeafCard")
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_MASKED)
    m.set_editor_property("two_sided", True)
    m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_TWO_SIDED_FOLIAGE)
    m.set_editor_property("opacity_mask_clip_value", 0.45)
    X = -1800
    uv = F._expr(m, unreal.MaterialExpressionTextureCoordinate, X, 0)
    t = F._tex(m, "LeafTex", tex, None, uv, X + 250, 0)
    mel.connect_material_property(t, "A", unreal.MaterialProperty.MP_OPACITY_MASK)
    vc = F._expr(m, unreal.MaterialExpressionVertexColor, X + 250, 400)
    # 속 그늘: lerp(InnerShade, 1, R)
    ao = F._lerp(m, F._scalar(m, "InnerShade", 0.2, X + 500, 350), F._const(m, 1.0, X + 500, 450), F._mask(m, vc, "r", X + 500, 550), X + 700, 400)
    # 해 받는 위쪽(정점 색 B) 황금 연두 ↔ 속 · 아래 짙은 녹갈색, 나무마다 색조 흔들기(자리 해시)
    sun = F._lerp(m, F._vector(m, "ShadeTint", (0.3, 0.38, 0.26), X + 500, 650), F._vector(m, "SunTint", (0.92, 0.92, 0.62), X + 500, 750), F._mask(m, vc, "b", X + 500, 850), X + 700, 700)
    opos = F._expr(m, unreal.MaterialExpressionObjectPositionWS, X, 1600)
    hsh = F._expr(m, unreal.MaterialExpressionFrac, X + 400, 1600)
    sn = F._expr(m, unreal.MaterialExpressionSine, X + 300, 1600)
    F._connect(F._bin(m, unreal.MaterialExpressionMultiply, F._bin(m, unreal.MaterialExpressionAdd, F._mask(m, opos, "r", X + 100, 1600), F._mask(m, opos, "g", X + 100, 1700), X + 200, 1650), F._const(m, 0.0137, X + 200, 1750), X + 250, 1650), "", sn, "")
    F._connect(F._bin(m, unreal.MaterialExpressionMultiply, sn, F._const(m, 43758.5, X + 300, 1700), X + 350, 1650), "", hsh, "")
    var = F._lerp(m, F._vector(m, "TintA", (1.0, 0.97, 0.88), X + 500, 1500), F._vector(m, "TintB", (0.9, 1.0, 0.92), X + 500, 1600), hsh, X + 700, 1550)
    tint = F._bin(m, unreal.MaterialExpressionMultiply, F._bin(m, unreal.MaterialExpressionMultiply, sun, var, X + 850, 900), F._vector(m, "LeafTint", (0.58, 0.72, 0.46), X + 700, 150), X + 900, 200)
    leaf_rgb = F._expr(m, unreal.MaterialExpressionDesaturation, X + 450, -120)          # 잎 그림 채도 낮춤(브로콜리 연두 → 올리브, 메인 지적)
    F._connect(t, "RGB", leaf_rgb, "")
    F._connect(F._scalar(m, "LeafDesaturate", 0.35, X + 300, -200), "", leaf_rgb, "Fraction")
    base = F._bin(m, unreal.MaterialExpressionMultiply, F._bin(m, unreal.MaterialExpressionMultiply, leaf_rgb, tint, X + 1000, 50), ao, X + 1100, 150)
    mel.connect_material_property(base, "", unreal.MaterialProperty.MP_BASE_COLOR)
    sss = F._bin(m, unreal.MaterialExpressionMultiply, base, F._vector(m, "SubsurfaceTint", (0.45, 0.58, 0.22), X + 1100, 300), X + 1300, 250)
    mel.connect_material_property(sss, "", unreal.MaterialProperty.MP_SUBSURFACE_COLOR)
    mel.connect_material_property(F._scalar(m, "Roughness", 0.75, X + 1300, 400), "", unreal.MaterialProperty.MP_ROUGHNESS)
    mel.connect_material_property(F._scalar(m, "Specular", 0.3, X + 1300, 480), "", unreal.MaterialProperty.MP_SPECULAR)
    mel.connect_material_property(wind(m, X, 9.0, 900.0, 1.1), "", unreal.MaterialProperty.MP_WORLD_POSITION_OFFSET)
    mel.recompile_material(m)
    eal.save_loaded_asset(m, False)
    return m


def make_bark(tex, ntex):
    m = new_material("M_GrimBark")
    X = -1400
    uv = F._expr(m, unreal.MaterialExpressionTextureCoordinate, X, 0)
    t = F._tex(m, "BarkTex", tex, None, uv, X + 250, 0)
    gray = F._expr(m, unreal.MaterialExpressionDesaturation, X + 400, -150)        # 밝은 갈색 → 회갈색(콘셉트 줄기)
    F._connect(t, "RGB", gray, "")
    F._connect(F._scalar(m, "BarkDesaturate", 0.45, X + 250, -150), "", gray, "Fraction")
    n = F._tex(m, "BarkNormal", ntex, None, uv, X + 250, 300)
    base = F._bin(m, unreal.MaterialExpressionMultiply, gray, F._vector(m, "BarkTint", (0.5, 0.47, 0.45), X + 500, 150), X + 700, 50)
    mel.connect_material_property(base, "", unreal.MaterialProperty.MP_BASE_COLOR)
    mel.connect_material_property(n, "RGB", unreal.MaterialProperty.MP_NORMAL)
    mel.connect_material_property(F._scalar(m, "Roughness", 0.9, X + 700, 250), "", unreal.MaterialProperty.MP_ROUGHNESS)
    mel.connect_material_property(wind(m, X, 2.0, 900.0, 1.1), "", unreal.MaterialProperty.MP_WORLD_POSITION_OFFSET)
    mel.recompile_material(m)
    eal.save_loaded_asset(m, False)
    return m


def make_apple():
    """사과(사과나무 열매 메시 — Q282): 정점 색 R = 붉은 정도(덜 익은 노란 연두 ↔ 빨강), G = 해 받는 위쪽 밝음. 바람은 잎과 같은 값(같은 자리 · 같은 원점이라 잎과 함께 흔들린다)"""
    m = new_material("M_GrimApple")
    X = -1400
    vc = F._expr(m, unreal.MaterialExpressionVertexColor, X, 200)
    col = F._lerp(m, F._vector(m, "UnripeColor", (0.36, 0.42, 0.08), X + 250, 0), F._vector(m, "RipeColor", (0.42, 0.035, 0.025), X + 250, 100), F._mask(m, vc, "r", X + 250, 200), X + 500, 50)
    lit = F._lerp(m, F._scalar(m, "AppleShade", 0.7, X + 500, 250), F._scalar(m, "AppleSun", 1.15, X + 500, 330), F._mask(m, vc, "g", X + 500, 400), X + 700, 250)
    base = F._bin(m, unreal.MaterialExpressionMultiply, col, lit, X + 900, 100)
    mel.connect_material_property(base, "", unreal.MaterialProperty.MP_BASE_COLOR)
    mel.connect_material_property(F._scalar(m, "Roughness", 0.42, X + 900, 300), "", unreal.MaterialProperty.MP_ROUGHNESS)
    mel.connect_material_property(F._scalar(m, "Specular", 0.5, X + 900, 380), "", unreal.MaterialProperty.MP_SPECULAR)
    mel.connect_material_property(wind(m, X, 9.0, 900.0, 1.1), "", unreal.MaterialProperty.MP_WORLD_POSITION_OFFSET)
    mel.recompile_material(m)
    eal.save_loaded_asset(m, False)
    return m


def import_tree(name, bark, leaf, apple=None):
    task = unreal.AssetImportTask()
    task.set_editor_property("filename", os.path.join(TREES, f"{name}.glb"))
    task.set_editor_property("destination_path", DIR)
    task.set_editor_property("destination_name", name)
    task.set_editor_property("automated", True)
    task.set_editor_property("replace_existing", True)
    task.set_editor_property("save", False)
    asset_tools.import_asset_tasks([task])
    paths = list(task.get_editor_property("imported_object_paths"))
    mesh = next((unreal.load_asset(p) for p in paths if isinstance(unreal.load_asset(p), unreal.StaticMesh)), None)
    if mesh is None:
        raise RuntimeError(f"정적 메시가 안 나왔다: {name} {paths}")
    mats = mesh.get_editor_property("static_materials")
    for i, sm in enumerate(mats):
        slot = str(sm.get_editor_property("material_slot_name"))
        sm.set_editor_property("material_interface", apple if ("Apple" in slot and apple) else leaf if "Leaf" in slot else bark)
        mats[i] = sm
    mesh.set_editor_property("static_materials", mats)
    nanite = mesh.get_editor_property("nanite_settings")
    nanite.set_editor_property("enabled", False)
    mesh.set_editor_property("nanite_settings", nanite)
    unreal.EditorStaticMeshLibrary.remove_collisions(mesh)
    eal.save_loaded_asset(mesh, False)
    for p in paths:                                   # 가져오기가 만든 빈 재질 · 텍스처는 지운다
        a = unreal.load_asset(p)
        if isinstance(a, (unreal.MaterialInterface, unreal.Texture)) and "/Trees/" in p and not p.split(".")[0].endswith(("M_GrimBark", "M_GrimLeafCard", "M_GrimApple", "T_GrimOak_Leaves", "T_GrimOak_Bark", "T_GrimOak_Bark_N")):
            eal.delete_asset(p.split(".")[0])
    box = mesh.get_bounding_box()
    log(f"{name}: {box.max.x - box.min.x:.0f}×{box.max.y - box.min.y:.0f}×{box.max.z - box.min.z:.0f} cm, 슬롯 {[str(s.get_editor_property('material_slot_name')) for s in mats]}")
    return mesh




def tree_info(name):
    import json
    p = os.path.join(TREES, f"{name}.json")
    return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else None


def finish_tree(mesh, name):
    """LOD 셋(자동 줄임 50 · 25 %) + 줄기만 캡슐 충돌(잎은 막지 않는다 — 플레이어가 줄기를 지나가지 못하게)"""
    try:
        opts = unreal.EditorScriptingMeshReductionOptions()
        opts.set_editor_property("auto_compute_lod_screen_size", False)
        sets = []
        for pct, screen in ((1.0, 1.0), (0.5, 0.35), (0.25, 0.15)):
            o = unreal.EditorScriptingMeshReductionSettings()
            o.set_editor_property("percent_triangles", pct)
            o.set_editor_property("screen_size", screen)
            sets.append(o)
        opts.set_editor_property("reduction_settings", sets)
        unreal.EditorStaticMeshLibrary.set_lods(mesh, opts)
    except Exception as e:  # noqa: BLE001
        log(f"경고: {name} LOD 실패 {e}")
    # 작은 · 중간 나무 · 덤불의 먼 LOD(LOD2 — 화면 15 % 아래)는 그림자를 던지지 않는다(언덕 그림자 깊이 여유, 메인 지적 — 멀리선 그림자 차이가 거의 없다)
    if any(k in name for k in ("Small", "Mid", "Bush")):
        lib = getattr(unreal, "StaticMeshEditorSubsystem", None)
        tool = unreal.get_editor_subsystem(lib) if lib else None
        fn = getattr(tool, "enable_section_cast_shadow", None) if tool else None
        fn = fn or getattr(unreal.EditorStaticMeshLibrary, "enable_section_cast_shadow", None)
        if fn:
            try:
                for sec in range(mesh.get_num_sections(2)):
                    fn(mesh, False, 2, sec)
            except Exception as e:  # noqa: BLE001
                log(f"경고: {name} 먼 LOD 그림자 끄기 실패 {e}")
        else:
            log(f"경고: {name} 섹션 그림자 함수 없음")
    info = tree_info(name)
    body = mesh.get_editor_property("body_setup")
    if info and body:
        geom = body.get_editor_property("agg_geom")
        cap = unreal.KSphylElem()
        h = max(info["fork_z"], 0.5) * 100.0
        cap.set_editor_property("center", unreal.Vector(0, 0, h / 2))
        cap.set_editor_property("radius", max(info["trunk_r"], 0.1) * 100.0 * 0.9)
        cap.set_editor_property("length", max(h - info["trunk_r"] * 100.0, 10.0))
        geom.set_editor_property("sphyl_elems", [cap])
        # 가져오기(Interchange)가 remove_collisions 뒤에 나무 전체 볼록 껍질을 붙여 놓는다 — 수관이 보이지 않는 벽이 돼 나무 6 m 밖에서 걸음이 멈췄다(12-09).
        # 줄기 캡슐 말고는 모두 지운다. 이미 들어간 메시는 tree_collision.py 로 검사 · 고친다.
        geom.set_editor_property("convex_elems", [])
        geom.set_editor_property("box_elems", [])
        geom.set_editor_property("sphere_elems", [])
        body.set_editor_property("agg_geom", geom)
        body.set_editor_property("collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_SIMPLE_AS_COMPLEX)
    eal.save_loaded_asset(mesh, False)
