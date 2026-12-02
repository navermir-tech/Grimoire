# 마법 생물 3D 메시(블렌더에서 정리한 GLB)를 언리얼로 가져온다 — docs/art/creature-3d.md 「2단계」.
#  - /Game/Grimoire/Creatures/<종>/ 아래(Interchange 가 StaticMeshes · Materials · Textures 를 만든다)
#  - 지금은 정적 메시(리깅 전 — 확인 맵 · 미리보기용). 리깅 길은 문서 「리깅 · 애니메이션」.
#  - GRIM_CREATURE_KIND=plain 이면 나나이트만 끈다(얇은 껍질 — 폭풍 해파리). ribbon 이면 따로 만든 반투명 리본 카드(대롱여우 바람 꼬리): Interchange 재질을 지우고 Nanite 를 끈다(재질은 make_creature_materials.py).
#  - GRIM_CREATURE_KIND=moth 면 위스프 나방: 텍스처 둘을 따로 가져와 M_WispMoth(마스크 · 양면 · 발광 · 날갯짓 WPO)를 만들어 붙이고 Nanite 를 끈다.
# 커맨드렛은 인자를 넘기기 어려워 환경 변수로 받는다:
#   $env:GRIM_CREATURE_GLB="C:\...\SM_WispMoth.glb"; $env:GRIM_CREATURE_DEST="WispMoth/SM_WispMoth"; $env:GRIM_CREATURE_KIND="moth"
#   여럿: $env:GRIM_CREATURE_BATCH="C:\...\SM_BlackDog.glb|BlackDog/SM_BlackDog|;…"
#   UnrealEditor-Cmd.exe Grimoire.uproject -run=pythonscript -script="<경로>\Scripts\Creatures\import_creature_mesh.py" -unattended -nop4 -nosplash -nullrhi
import os

import unreal

folder = name = ""
eal = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary


def log(msg):
    unreal.log(f"import_creature_mesh: {msg}")


def import_file(path, dest, dest_name=None):
    task = unreal.AssetImportTask()
    task.set_editor_property("filename", path)
    task.set_editor_property("destination_path", dest)
    if dest_name:
        task.set_editor_property("destination_name", dest_name)
    task.set_editor_property("automated", True)
    task.set_editor_property("replace_existing", True)
    task.set_editor_property("save", True)
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    return [unreal.load_asset(p) for p in task.get_editor_property("imported_object_paths")]


# ─────────────── 위스프 나방 재질 ───────────────

def _expr(m, cls, x, y):
    return mel.create_material_expression(m, cls, x, y)


def _connect(a, a_out, b, b_in):
    if not mel.connect_material_expressions(a, a_out, b, b_in):
        raise RuntimeError(f"연결 실패 {a.get_name()}.{a_out} -> {b.get_name()}.{b_in}")


def _scalar(m, pname, v, x, y):
    n = _expr(m, unreal.MaterialExpressionScalarParameter, x, y)
    n.set_editor_property("parameter_name", pname)
    n.set_editor_property("default_value", v)
    n.set_editor_property("group", "Grim")
    return n


def _const(m, v, x, y):
    n = _expr(m, unreal.MaterialExpressionConstant, x, y)
    n.set_editor_property("r", v)
    return n


def _bin(m, cls, a, b, x, y, a_out="", b_out=""):
    n = _expr(m, cls, x, y)
    _connect(a, a_out, n, "A")
    _connect(b, b_out, n, "B")
    return n


def _un(m, cls, a, x, y, a_out=""):
    n = _expr(m, cls, x, y)
    _connect(a, a_out, n, "")
    return n


def make_moth_material(tex_d, tex_e):
    path = f"{folder}/M_WispMoth"
    if eal.does_asset_exist(path):
        m = eal.load_asset(path)
        mel.delete_all_material_expressions(m)
    else:
        m = unreal.AssetToolsHelpers.get_asset_tools().create_asset("M_WispMoth", folder, unreal.Material, unreal.MaterialFactoryNew())
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_MASKED)
    m.set_editor_property("two_sided", True)
    m.set_editor_property("opacity_mask_clip_value", 0.4)
    m.set_editor_property("used_with_niagara_mesh_particles", True)

    d = _expr(m, unreal.MaterialExpressionTextureSampleParameter2D, -900, -200)
    d.set_editor_property("parameter_name", "Color")
    d.set_editor_property("texture", tex_d)
    e = _expr(m, unreal.MaterialExpressionTextureSampleParameter2D, -900, 150)
    e.set_editor_property("parameter_name", "GlowMask")
    e.set_editor_property("texture", tex_e)
    e.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_GRAYSCALE)
    mel.connect_material_property(d, "RGB", unreal.MaterialProperty.MP_BASE_COLOR)
    mel.connect_material_property(d, "A", unreal.MaterialProperty.MP_OPACITY_MASK)
    mel.connect_material_property(_const(m, 0.45, -300, 0), "", unreal.MaterialProperty.MP_ROUGHNESS)

    # 발광 = 색 × 발광 마스크 × 세기 × 색조
    tint = _expr(m, unreal.MaterialExpressionVectorParameter, -600, 300)
    tint.set_editor_property("parameter_name", "GlowTint")
    tint.set_editor_property("default_value", unreal.LinearColor(1.0, 0.82, 0.45, 1.0))
    tint.set_editor_property("group", "Grim")
    glow = _bin(m, unreal.MaterialExpressionMultiply, d, e, -500, 100, a_out="RGB", b_out="R")
    glow = _bin(m, unreal.MaterialExpressionMultiply, glow, _scalar(m, "GlowStrength", 12.0, -500, 220), -300, 100)
    glow = _bin(m, unreal.MaterialExpressionMultiply, glow, tint, -100, 150)
    mel.connect_material_property(glow, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)

    # 날갯짓 WPO — 나이아가라 메시 파티클에선 Vertex Color 노드가 파티클 색을 돌려주므로 정점 색 대신 로컬 위치로 가중치를 낸다:
    # 날개 뿌리(|X| 0.68 cm)에서 끝(7.1 cm)까지 0 → 1, 더듬이(UV 아틀라스 V > 0.73)는 0.
    lp = _expr(m, unreal.MaterialExpressionLocalPosition, -1400, 600)
    lx = _expr(m, unreal.MaterialExpressionComponentMask, -1250, 600)
    for c in "rgba":
        lx.set_editor_property(c, c == "r")
    _connect(lp, "", lx, "")
    ax = _un(m, unreal.MaterialExpressionAbs, lx, -1100, 600)
    w = _bin(m, unreal.MaterialExpressionSubtract, ax, _scalar(m, "FlapHingeCm", 0.68, -1050, 700), -900, 600)
    w = _bin(m, unreal.MaterialExpressionDivide, w, _scalar(m, "FlapSpanCm", 6.4, -900, 700), -750, 600)
    w = _un(m, unreal.MaterialExpressionSaturate, w, -600, 600)
    uv = _expr(m, unreal.MaterialExpressionTextureCoordinate, -1400, 850)
    v = _expr(m, unreal.MaterialExpressionComponentMask, -1250, 850)
    for c in "rgba":
        v.set_editor_property(c, c == "g")
    _connect(uv, "", v, "")
    # V ≤ 0.73 → 1, 더듬이 아틀라스(V > 0.73) → 0  (saturate((0.73 − V) × 1000))
    not_ant = _bin(m, unreal.MaterialExpressionSubtract, _const(m, 0.73, -1200, 950), v, -1050, 850)
    not_ant = _un(m, unreal.MaterialExpressionSaturate, _bin(m, unreal.MaterialExpressionMultiply, not_ant, _const(m, 1000.0, -1050, 950), -900, 850), -750, 850)
    w = _bin(m, unreal.MaterialExpressionMultiply, w, not_ant, -450, 650)
    # 개체마다 위상이 다르게: 물체 위치로
    obj = _expr(m, unreal.MaterialExpressionObjectPositionWS, -1400, 1050)
    phase = _bin(m, unreal.MaterialExpressionDotProduct, obj, _const3(m, (0.013, 0.017, 0.011), -1400, 1150), -1200, 1050)
    t = _bin(m, unreal.MaterialExpressionMultiply, _expr(m, unreal.MaterialExpressionTime, -1200, 1250), _scalar(m, "FlapSpeed", 16.0, -1200, 1350), -1000, 1250)
    s = _un(m, unreal.MaterialExpressionSine, _bin(m, unreal.MaterialExpressionAdd, t, phase, -850, 1200), -700, 1200)
    z = _bin(m, unreal.MaterialExpressionMultiply, _bin(m, unreal.MaterialExpressionMultiply, w, s, -500, 900), _scalar(m, "FlapAmplitudeCm", 3.5, -500, 1000), -300, 900)
    xy = _expr(m, unreal.MaterialExpressionConstant2Vector, -300, 750)  # (0, 0)
    wpo = _bin(m, unreal.MaterialExpressionAppendVector, xy, z, -100, 850)  # (0, 0, z) — 날개가 위아래로
    mel.connect_material_property(wpo, "", unreal.MaterialProperty.MP_WORLD_POSITION_OFFSET)
    mel.recompile_material(m)
    eal.save_loaded_asset(m, False)
    return m


def _const3(m, v, x, y):
    n = _expr(m, unreal.MaterialExpressionConstant3Vector, x, y)
    n.set_editor_property("constant", unreal.LinearColor(v[0], v[1], v[2], 1.0))
    return n


def run(SRC, DEST, KIND=""):
    global folder, name
    if not SRC or not os.path.exists(SRC) or "/" not in DEST:
        raise RuntimeError(f"있는 GLB 와 <종>/<이름> 을 준다: {SRC} {DEST}")
    species, name = DEST.rsplit("/", 1)
    folder = f"/Game/Grimoire/Creatures/{species}"
    imported = import_file(SRC, folder, name)
    meshes = [a for a in imported if isinstance(a, unreal.StaticMesh)]
    if not meshes:
        raise RuntimeError(f"정적 메시가 안 나왔다: {[a.get_path_name() for a in imported if a]}")
    mesh = meshes[0]


    if KIND == "moth":
        src_dir = os.path.dirname(SRC)
        tex = {}
        for tname in ("T_WispMoth_D", "T_WispMoth_E"):
            got = [a for a in import_file(os.path.join(src_dir, tname + ".png"), folder + "/Textures", tname) if isinstance(a, unreal.Texture2D)]
            t = got[0]
            if tname.endswith("_E"):
                t.set_editor_property("srgb", False)
                t.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_GRAYSCALE)
            eal.save_loaded_asset(t, False)
            tex[tname] = t
        mat = make_moth_material(tex["T_WispMoth_D"], tex["T_WispMoth_E"])
        mesh.set_material(0, mat)
        eal.save_loaded_asset(mesh, False)
        # Interchange 가 GLB 에 든 그림으로 만든 재질 · 텍스처(<이름>/Materials · Textures)는 쓰지 않는다 — 지운다
        for sub in ("Materials", "Textures"):
            d = f"{folder}/{name}/{sub}"
            if eal.does_directory_exist(d):
                eal.delete_directory(d)
        settings = mesh.get_editor_property("nanite_settings")
        settings.set_editor_property("enabled", False)  # 1,160 면 · 마스크 · WPO — 나이아가라 떼로 쓴다
        mesh.set_editor_property("nanite_settings", settings)
    elif KIND == "plain":
        # 블렌더 직접 모델링의 얇은 껍질(폭풍 해파리 우산 2.5 cm) — 나나이트가 얇은 막을 줄이며 구멍을 냈다(2026-12-02). 1.2 만 면이라 끈다.
        # 텍스처는 남긴다(make_creature_materials.py 가 T_<종>_BC · _N · _RM 으로 이름을 바꿔 쓴다).
        settings = mesh.get_editor_property("nanite_settings")
        settings.set_editor_property("enabled", False)
        mesh.set_editor_property("nanite_settings", settings)
    elif KIND == "ribbon":
        # 따로 만든 반투명 부위(대롱여우 바람 리본 카드 — blender_ribbon_cards.py): 재질은 make_creature_materials.py 의 M_GrimWindRibbon.
        # 반투명은 나나이트가 못 그린다 → 끈다. Interchange 재질 · 텍스처는 지운다.
        for sub in ("Materials", "Textures"):
            d = f"{folder}/{name}/{sub}"
            if eal.does_directory_exist(d):
                eal.delete_directory(d)
        settings = mesh.get_editor_property("nanite_settings")
        settings.set_editor_property("enabled", False)
        mesh.set_editor_property("nanite_settings", settings)
    else:
        settings = mesh.get_editor_property("nanite_settings")
        settings.set_editor_property("enabled", True)
        mesh.set_editor_property("nanite_settings", settings)
    eal.save_loaded_asset(mesh, False)
    box = mesh.get_bounding_box()
    size = box.max - box.min
    log(f"{mesh.get_path_name()} 크기 {size.x:.1f}×{size.y:.1f}×{size.z:.1f} cm, 재질 {mesh.get_material(0).get_path_name() if mesh.get_material(0) else '-'}")
    unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)


# 하나: GRIM_CREATURE_GLB · GRIM_CREATURE_DEST · GRIM_CREATURE_KIND, 여럿: GRIM_CREATURE_BATCH="<glb>|<종>/<이름>|<kind>;…"
batch = os.environ.get("GRIM_CREATURE_BATCH", "")
if batch:
    for item in [b for b in batch.split(";") if b.strip()]:
        parts = item.split("|") + [""]
        run(parts[0], parts[1], parts[2])
else:
    run(os.environ.get("GRIM_CREATURE_GLB", ""), os.environ.get("GRIM_CREATURE_DEST", ""), os.environ.get("GRIM_CREATURE_KIND", ""))
