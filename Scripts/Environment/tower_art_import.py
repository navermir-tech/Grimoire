# 마법탑 아트 시범(docs/art/tower-art.md): 자체 제작 텍스처 · 마스터 재질 · 재질 인스턴스 · 블렌더 키트 / Tripo 메시를 언리얼로 가져온다.
#
#   UnrealEditor-Cmd.exe Grimoire.uproject -run=pythonscript -script="<경로>\Scripts\Environment\tower_art_import.py" -unattended -nop4 -nosplash -nullrhi
#
# 만드는 것(모두 /Game/Grimoire/Environment/ 아래):
#   Materials/Textures/T_GrimEnv_*            art/env/materials/*.png (art/tools/make_env_textures.py 가 만든 절차적 PBR)
#   Materials/M_GrimEnv_Master                 마스터 재질 — 색조 · 채도 · 조각 변이(정점 색 R) · 큰 무늬 · 위면 이끼 · AO 색(푸른 그늘) · 발광
#   Materials/MI_GrimEnv_<슬롯>                슬롯 이름(Stone · Slate · Brass …)마다 인스턴스 — 모든 탑 에셋 색이 여기서 묶인다
#   Tower/<SM_이름>/StaticMeshes/SM_*          art/env/tower-kit/*.glb (art/tools/blender_tower_kit.py), Nanite, 충돌 없음(충돌은 레벨의 숨긴 상자)
# 환경 변수 GRIM_TOWER_ONLY=<이름,이름> 이면 그 메시만 다시 가져온다. GRIM_TOWER_SKIP_MESH=1 이면 재질만.
# GRIM_SCAN_SRC=<폴더> 이면 Fab 스캔 표면(SCANS — Quixel Megascans 2K 텍스처 묶음 zip 을 푼 폴더들)을 /Game/Fab/Megascans/Surfaces/ 로 가져온다.
#   없으면 이미 가져온 것을 쓴다(팩은 로컬 — docs/dev/market-assets.md). 다시 받는 법은 docs/art/credits.md 「스캔 재질」.
# GRIM_TOWER2=1 이면 마법탑 2판 키트(art/env/tower2-kit, docs/art/tower-interior.md)를 Tower2/ 로 — SM_Tower2_Collision_* 는 Nanite 없이
#   복잡 충돌을 단순으로 쓰는 충돌 전용 메시(레벨에서 숨긴다), 나머지는 충돌 없음.
import glob
import os

import unreal

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
TEX_SRC = os.path.join(ROOT, "art", "env", "materials")
TOWER2 = os.environ.get("GRIM_TOWER2") == "1"
TOWER3 = os.environ.get("GRIM_TOWER3") == "1"      # 리디자인 뼈대 키트(art/env/tower3-kit → Tower3/, docs/art/tower-redesign.md 「구현」)
STONETEST = os.environ.get("GRIM_STONETEST") == "1"   # 2a 곡면 시험 조각(art/env/tower3-stone-test → Tower3/StoneTest/)
KEEP_MAT = os.environ.get("GRIM_TOWER_KEEP_MAT") == "1"   # 마스터 재질 · 인스턴스를 다시 만들지 않고 있는 것을 쓴다(메시만 다시 가져올 때)
KIT_SRC = os.path.join(ROOT, "art", "env", "tower3-stone-test" if STONETEST else ("tower3-kit" if TOWER3 else ("tower2-kit" if TOWER2 else "tower-kit")))
TRIPO_SRC = os.path.join(ROOT, "art", "env")
MAT_DIR = "/Game/Grimoire/Environment/Materials"
TEX_DIR = MAT_DIR + "/Textures"
MESH_DIR = "/Game/Grimoire/Environment/" + ("Tower3/StoneTest" if STONETEST else ("Tower3" if TOWER3 else ("Tower2" if TOWER2 else "Tower")))

eal = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary
asset_tools = unreal.AssetToolsHelpers.get_asset_tools()
ONLY = [s for s in os.environ.get("GRIM_TOWER_ONLY", "").split(",") if s]


def log(msg):
    unreal.log(f"tower_art_import: {msg}")


# ─────────────── 텍스처 ───────────────

def import_textures():
    tasks = []
    for path in sorted(glob.glob(os.path.join(TEX_SRC, "T_GrimEnv_*.png"))):
        t = unreal.AssetImportTask()
        t.set_editor_property("filename", path)
        t.set_editor_property("destination_path", TEX_DIR)
        t.set_editor_property("automated", True)
        t.set_editor_property("replace_existing", True)
        t.set_editor_property("save", False)
        tasks.append(t)
    asset_tools.import_asset_tasks(tasks)
    out = {}
    for t in tasks:
        for p in t.get_editor_property("imported_object_paths"):
            tex = unreal.load_asset(p)
            name = tex.get_name()
            if name.endswith("_N"):
                tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_NORMALMAP)
                tex.set_editor_property("srgb", False)
                tex.set_editor_property("flip_green_channel", True)   # 만든 노멀은 OpenGL(+Y) — 언리얼은 DirectX
            elif name.endswith("_ORM") or name.endswith("_Mask"):
                tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_MASKS)
                tex.set_editor_property("srgb", False)
            tex.set_editor_property("lod_group", unreal.TextureGroup.TEXTUREGROUP_WORLD)
            eal.save_loaded_asset(tex, False)
            out[name] = tex
    log(f"텍스처 {len(out)}")
    return out


# ─────────────── 스캔 표면(Fab 무료 Megascans, 3판 아트 톤) ───────────────
# 이름 → (파일 접두, 폴더 이름, 선형 밝기 평균). 밝기 평균은 BaseColor(sRGB→선형, 휘도 0.3/0.59/0.11)의 평균 —
# 마스터 재질이 스캔 밝기를 평균으로 나눠 「무늬만」 곱하므로(색은 우리 Tint 그대로) 이 값이 맞아야 전체 밝기가 안 바뀐다.
SCAN_ROOT = "/Game/Fab/Megascans/Surfaces"
SCANS = {
    "RoughRock": ("Rough_Rock_xbkgbjq_2K", "Rough_Rock_xbkgbjq", 0.0892),          # 0.25 m 스캔, 거친 바위 결
    "SlateRoof": ("Slate_Roof_tejwdgos_2K", "Slate_Roof_tejwdgos", 0.0758),         # 2 m 스캔, 슬레이트 지붕 줄
    "WornPlanks": ("Worn_Wooden_Planks_wcvieg3n_2K", "Worn_Wooden_Planks_wcvieg3n", 0.1943),   # 2 m 스캔, 낡은 나뭇결
}
SCAN_MAPS = ("BaseColor", "Normal", "Roughness")


def import_scans():
    src = os.environ.get("GRIM_SCAN_SRC", "")
    out = {}
    for key, (prefix, folder, _mean) in SCANS.items():
        dest = f"{SCAN_ROOT}/{folder}/Textures"
        if src:
            files = []
            for mp in SCAN_MAPS:
                hits = glob.glob(os.path.join(src, "**", f"{prefix}_{mp}.jpg"), recursive=True)
                if hits:
                    files.append(hits[0])
            tasks = []
            for f in files:
                t = unreal.AssetImportTask()
                t.set_editor_property("filename", f)
                t.set_editor_property("destination_path", dest)
                t.set_editor_property("automated", True)
                t.set_editor_property("replace_existing", True)
                t.set_editor_property("save", False)
                tasks.append(t)
            asset_tools.import_asset_tasks(tasks)
        maps = {}
        for mp in SCAN_MAPS:
            path = f"{dest}/{prefix}_{mp}"
            if not eal.does_asset_exist(path):
                continue
            tex = eal.load_asset(path)
            if src:
                if mp == "Normal":
                    tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_NORMALMAP)
                    tex.set_editor_property("srgb", False)
                    tex.set_editor_property("flip_green_channel", True)   # Megascans 원본 노멀은 OpenGL(+Y) — 높이 맵 기울기와 맞춰 봤다
                elif mp == "Roughness":
                    tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_MASKS)
                    tex.set_editor_property("srgb", False)
                tex.set_editor_property("lod_group", unreal.TextureGroup.TEXTUREGROUP_WORLD)
                tex.set_editor_property("max_texture_size", 2048)
                eal.save_loaded_asset(tex, False)
            maps[mp] = tex
        if len(maps) == len(SCAN_MAPS):
            out[key] = maps
        else:
            log(f"경고: 스캔 {key} 없음(GRIM_SCAN_SRC 로 가져온다) — 그 슬롯은 스캔 없이")
    log(f"스캔 표면 {len(out)}")
    return out


# ─────────────── 마스터 재질 ───────────────

def _expr(m, cls, x, y):
    return mel.create_material_expression(m, cls, x, y)


def _connect(a, a_out, b, b_in):
    if not mel.connect_material_expressions(a, a_out, b, b_in):
        raise RuntimeError(f"연결 실패 {a.get_name()}.{a_out} -> {b.get_name()}.{b_in}")


def _scalar(m, name, v, x, y, group="Grim"):
    n = _expr(m, unreal.MaterialExpressionScalarParameter, x, y)
    n.set_editor_property("parameter_name", name)
    n.set_editor_property("default_value", v)
    n.set_editor_property("group", group)
    return n


def _vector(m, name, rgb, x, y, group="Grim"):
    n = _expr(m, unreal.MaterialExpressionVectorParameter, x, y)
    n.set_editor_property("parameter_name", name)
    n.set_editor_property("default_value", unreal.LinearColor(rgb[0], rgb[1], rgb[2], 1.0))
    n.set_editor_property("group", group)
    return n


def _mask(m, src, chans, x, y, out=""):
    n = _expr(m, unreal.MaterialExpressionComponentMask, x, y)
    for c in "rgba":
        n.set_editor_property(c, c in chans)
    _connect(src, out, n, "")
    return n


def _bin(m, cls, a, b, x, y, a_out="", b_out=""):
    n = _expr(m, cls, x, y)
    _connect(a, a_out, n, "A")
    _connect(b, b_out, n, "B")
    return n


def _const(m, v, x, y):
    n = _expr(m, unreal.MaterialExpressionConstant, x, y)
    n.set_editor_property("r", v)
    return n


def _lerp(m, a, b, alpha, x, y, a_out="", b_out="", alpha_out=""):
    n = _expr(m, unreal.MaterialExpressionLinearInterpolate, x, y)
    _connect(a, a_out, n, "A")
    _connect(b, b_out, n, "B")
    _connect(alpha, alpha_out, n, "Alpha")
    return n


def _tex_param(m, name, tex, sampler, uv, x, y):
    n = _expr(m, unreal.MaterialExpressionTextureSampleParameter2D, x, y)
    n.set_editor_property("parameter_name", name)
    n.set_editor_property("texture", tex)
    n.set_editor_property("sampler_type", sampler)
    n.set_editor_property("group", "Grim Textures")
    if uv is not None:
        _connect(uv, "", n, "UVs")
    return n


MOSS_TEX_PATH = "/Game/Fab/Megascans/Surfaces/Mossy_Forest_Floor_vfylbge/Medium/vfylbge_tier_2/Textures/T_vfylbge_2K_B"
MOSS_TEX = None


def make_master(tex, scans=None):
    global MOSS_TEX
    MOSS_TEX = unreal.load_asset(MOSS_TEX_PATH) or tex["T_GrimEnv_Leaf_BC"]
    path = MAT_DIR + "/M_GrimEnv_Master"
    if eal.does_asset_exist(path):
        m = eal.load_asset(path)
        mel.delete_all_material_expressions(m)
    else:
        m = asset_tools.create_asset("M_GrimEnv_Master", MAT_DIR, unreal.Material, unreal.MaterialFactoryNew())
    m.set_editor_property("two_sided", False)
    m.set_editor_property("used_with_instanced_static_meshes", True)   # 앞마당 나무 · 마나 길 판석 · 떠 있는 룬 돌을 폴리지(HISM)로 — 없으면 게임에서 기본 재질(2026-12-01)
    X = -2400
    # UV(1 UV = 2 m 를 메시가 이미 준다) × UVScale
    tc = _expr(m, unreal.MaterialExpressionTextureCoordinate, X, 0)
    uv = _bin(m, unreal.MaterialExpressionMultiply, tc, _scalar(m, "UVScale", 1.0, X, 120), X + 200, 0)
    bc = _tex_param(m, "BaseColorTex", tex["T_GrimEnv_Stone_BC"], unreal.MaterialSamplerType.SAMPLERTYPE_COLOR, uv, X + 400, -300)
    nrm = _tex_param(m, "NormalTex", tex["T_GrimEnv_Stone_N"], unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL, uv, X + 400, 300)
    orm = _tex_param(m, "ORMTex", tex["T_GrimEnv_Stone_ORM"], unreal.MaterialSamplerType.SAMPLERTYPE_MASKS, uv, X + 400, 700)
    # 큰 무늬(월드 좌표 / MacroScale) — R 넓은 얼룩, B 이끼 자리. 세 방향에서 찍어 면 방향으로 섞는다:
    # 위에서만 찍으면 벽에서 세로로 늘어난 줄이 된다(2026-12-03, 사용자 「측면 질감이 늘어나서 오류처럼 보이는 거」)
    wp = _expr(m, unreal.MaterialExpressionWorldPosition, X, 1100)
    wdiv = _bin(m, unreal.MaterialExpressionDivide, wp, _scalar(m, "MacroScale", 1800.0, X + 200, 1220), X + 300, 1100)
    vnm = _expr(m, unreal.MaterialExpressionVertexNormalWS, X, 1500)
    n2 = _bin(m, unreal.MaterialExpressionMultiply, vnm, vnm, X + 150, 1500)
    n4 = _bin(m, unreal.MaterialExpressionMultiply, n2, n2, X + 300, 1500)
    one3 = _expr(m, unreal.MaterialExpressionConstant3Vector, X + 300, 1620)
    one3.set_editor_property("constant", unreal.LinearColor(1.0, 1.0, 1.0, 1.0))
    wsum = _expr(m, unreal.MaterialExpressionDotProduct, X + 450, 1560)
    _connect(n4, "", wsum, "A")
    _connect(one3, "", wsum, "B")
    blend = None
    for i, (chans, axis) in enumerate((("rg", "b"), ("rb", "g"), ("gb", "r"))):
        t = _tex_param(m, "MacroTex", tex["T_GrimEnv_Macro_Mask"], unreal.MaterialSamplerType.SAMPLERTYPE_MASKS, _mask(m, wdiv, chans, X + 450, 1100 + i * 130), X + 600, 1100 + i * 130)
        part = _bin(m, unreal.MaterialExpressionMultiply, t, _mask(m, n4, axis, X + 600, 1500 + i * 60), X + 800, 1100 + i * 130, a_out="RGB")
        blend = part if blend is None else _bin(m, unreal.MaterialExpressionAdd, blend, part, X + 950, 1100 + i * 130)
    macro = _bin(m, unreal.MaterialExpressionDivide, blend, wsum, X + 1100, 1200)
    macro_r, macro_b = _mask(m, macro, "r", X + 1250, 1150), _mask(m, macro, "b", X + 1250, 1250)
    vc = _expr(m, unreal.MaterialExpressionVertexColor, X, -900)
    # 스캔 표면(3판 아트 톤): 결(밝기 무늬) · 노멀 · 거칠기만 겹친다. 색은 Tint 그대로(M_GrimEnv_Master 색 묶음 유지). ScanAmount 0 이면 꺼진다.
    sc0 = (scans or {}).get("RoughRock", {})
    suv = _bin(m, unreal.MaterialExpressionMultiply, uv, _scalar(m, "ScanTiles", 4.0, X, -1500), X + 200, -1500)
    s_bc = _tex_param(m, "ScanBaseTex", sc0.get("BaseColor", tex["T_GrimEnv_Stone_BC"]), unreal.MaterialSamplerType.SAMPLERTYPE_COLOR, suv, X + 400, -1700)
    s_n = _tex_param(m, "ScanNormalTex", sc0.get("Normal", tex["T_GrimEnv_Stone_N"]), unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL, suv, X + 400, -1400)
    s_r = _tex_param(m, "ScanRoughTex", sc0.get("Roughness", tex["T_GrimEnv_Stone_ORM"]), unreal.MaterialSamplerType.SAMPLERTYPE_MASKS, suv, X + 400, -1100)
    scan_amt = _scalar(m, "ScanAmount", 0.0, X + 600, -1250)

    # 바탕색: 채도 빼기 → 색조 → 조각 변이 → 큰 무늬 → AO 색(푸른 그늘)
    X2 = -1700
    desat = _expr(m, unreal.MaterialExpressionDesaturation, X2, -300)
    _connect(bc, "RGB", desat, "")
    _connect(_scalar(m, "Desaturate", 0.0, X2 - 200, -180), "", desat, "Fraction")
    tinted = _bin(m, unreal.MaterialExpressionMultiply, desat, _vector(m, "Tint", (1, 1, 1), X2 - 200, -80), X2 + 200, -300)
    # 정점 색 직접 칠하기(잎 · 꽃 · 책): 회색 텍스처 밝기 × 정점 RGB
    vc_rgb = _mask(m, vc, "rgb", X2 - 200, -900)
    lum = _expr(m, unreal.MaterialExpressionDesaturation, X2, -700)
    _connect(bc, "RGB", lum, "")
    _connect(_const(m, 1.0, X2 - 200, -620), "", lum, "Fraction")
    direct = _bin(m, unreal.MaterialExpressionMultiply, _bin(m, unreal.MaterialExpressionMultiply, lum, vc_rgb, X2 + 200, -800), _const(m, 1.15, X2 + 200, -680), X2 + 400, -800)
    use_vc = _scalar(m, "UseVertexColor", 0.0, X2 + 400, -620)
    base0 = _lerp(m, tinted, direct, use_vc, X2 + 600, -300)
    # 스캔 결: 1 + (밝기 / ScanMean − 1) × ScanContrast, 0.4~1.6 로 묶고 ScanAmount 로 섞는다
    s_lum = _expr(m, unreal.MaterialExpressionDesaturation, X2, -1700)
    _connect(s_bc, "RGB", s_lum, "")
    _connect(_const(m, 1.0, X2 - 200, -1600), "", s_lum, "Fraction")
    s_rel = _bin(m, unreal.MaterialExpressionSubtract, _bin(m, unreal.MaterialExpressionDivide, _mask(m, s_lum, "r", X2 + 200, -1700), _scalar(m, "ScanMean", 0.09, X2 + 200, -1580), X2 + 400, -1700),
                 _const(m, 1.0, X2 + 400, -1580), X2 + 600, -1700)
    s_det0 = _bin(m, unreal.MaterialExpressionAdd, _const(m, 1.0, X2 + 800, -1580),
                  _bin(m, unreal.MaterialExpressionMultiply, s_rel, _scalar(m, "ScanContrast", 0.6, X2 + 600, -1580), X2 + 800, -1700), X2 + 1000, -1700)
    s_det = _expr(m, unreal.MaterialExpressionClamp, X2 + 1200, -1700)
    s_det.set_editor_property("min_default", 0.4)
    s_det.set_editor_property("max_default", 1.6)
    _connect(s_det0, "", s_det, "")
    s_mix = _lerp(m, _const(m, 1.0, X2 + 1200, -1550), s_det, scan_amt, X2 + 1400, -1600)
    base = _bin(m, unreal.MaterialExpressionMultiply, base0, s_mix, X2 + 800, -300)
    # 조각 변이: 1 + (VC.R − 0.5) × 2 × VariationAmount   (정점 색 직접 칠하기면 끈다)
    var_amt = _bin(m, unreal.MaterialExpressionMultiply, _scalar(m, "VariationAmount", 0.12, X2, 100),
                   _bin(m, unreal.MaterialExpressionSubtract, _const(m, 1.0, X2, 200), use_vc, X2 + 200, 200), X2 + 400, 100)
    vr = _bin(m, unreal.MaterialExpressionSubtract, vc, _const(m, 0.5, X2, 300), X2 + 200, 300, a_out="R")
    var = _bin(m, unreal.MaterialExpressionAdd, _const(m, 1.0, X2 + 400, 400),
               _bin(m, unreal.MaterialExpressionMultiply, _bin(m, unreal.MaterialExpressionMultiply, vr, _const(m, 2.0, X2 + 400, 300), X2 + 600, 300), var_amt, X2 + 800, 200), X2 + 1000, 300)
    mr = _bin(m, unreal.MaterialExpressionSubtract, macro_r, _const(m, 0.5, X2, 1100), X2 + 200, 1100)
    macro_f = _bin(m, unreal.MaterialExpressionAdd, _const(m, 1.0, X2 + 400, 1200),
                   _bin(m, unreal.MaterialExpressionMultiply, mr, _scalar(m, "MacroStrength", 0.25, X2 + 200, 1220), X2 + 400, 1100), X2 + 600, 1100)
    col = _bin(m, unreal.MaterialExpressionMultiply, _bin(m, unreal.MaterialExpressionMultiply, base, var, X2 + 1200, -300), macro_f, X2 + 1400, -300)
    # 위를 보는 면에 이끼(큰 무늬 B 얼룩) — 「Detailed Environment Art」
    vn = _expr(m, unreal.MaterialExpressionVertexNormalWS, X2, 1500)
    up = _mask(m, vn, "b", X2 + 200, 1500)
    up_ramp = _expr(m, unreal.MaterialExpressionSaturate, X2 + 800, 1500)
    _connect(_bin(m, unreal.MaterialExpressionMultiply, _bin(m, unreal.MaterialExpressionSubtract, up, _const(m, 0.55, X2 + 200, 1620), X2 + 400, 1500), _const(m, 3.0, X2 + 400, 1620), X2 + 600, 1500), "", up_ramp, "")
    moss_mask = _bin(m, unreal.MaterialExpressionMultiply, _bin(m, unreal.MaterialExpressionMultiply, up_ramp, macro_b, X2 + 1000, 1500), _scalar(m, "MossAmount", 0.0, X2 + 800, 1650), X2 + 1200, 1500)
    moss_sat = _expr(m, unreal.MaterialExpressionSaturate, X2 + 1400, 1500)
    _connect(moss_mask, "", moss_sat, "")
    # 이끼 색: 스캔 이끼 텍스처(Megascans Mossy Forest Floor, 로컬 팩 — docs/art/credits.md) × MossColor 밝기, 메시 UV(1 = 2 m)로 — 벽에서도 늘어나지 않는다
    mxy = _bin(m, unreal.MaterialExpressionMultiply, tc, _bin(m, unreal.MaterialExpressionDivide, _const(m, 200.0, X2 + 400, 1900), _scalar(m, "MossScale", 300.0, X2 + 400, 2000), X2 + 600, 1950), X2 + 800, 1900)
    moss_tex = _tex_param(m, "MossTex", MOSS_TEX, unreal.MaterialSamplerType.SAMPLERTYPE_COLOR, mxy, X2 + 1000, 1900)
    moss_col = _bin(m, unreal.MaterialExpressionMultiply, _mask(m, moss_tex, "rgb", X2 + 1200, 1900), _vector(m, "MossColor", (1.0, 1.0, 1.0), X2 + 1200, 2020), X2 + 1400, 1900)
    col_moss0 = _lerp(m, col, moss_col, moss_sat, X2 + 1600, -300)
    # 아래쪽 때 · 이끼(3판 아트 톤): 메시 원점(탑 · 소품 밑동)에서 GrimeHeight m 까지 어두운 때 + 큰 무늬 B 자리엔 이끼
    # (전에는 ObjectPositionWS = 상자 가운데라 큰 메시는 아래 절반이 통째로 때였다)
    opos = _expr(m, unreal.MaterialExpressionTransformPosition, X2, 2200)
    opos.set_editor_property("transform_source_type", unreal.MaterialPositionTransformSource.TRANSFORMPOSSOURCE_LOCAL)
    opos.set_editor_property("transform_type", unreal.MaterialPositionTransformSource.TRANSFORMPOSSOURCE_WORLD)
    zero3 = _expr(m, unreal.MaterialExpressionConstant3Vector, X2 - 200, 2200)
    _connect(zero3, "", opos, "")
    hgt = _bin(m, unreal.MaterialExpressionDivide, _bin(m, unreal.MaterialExpressionSubtract, _mask(m, wp, "b", X2, 2100), _mask(m, opos, "b", X2 + 200, 2200), X2 + 400, 2150),
               _bin(m, unreal.MaterialExpressionMultiply, _scalar(m, "GrimeHeight", 3.5, X2 + 400, 2300), _const(m, 100.0, X2 + 400, 2400), X2 + 600, 2300), X2 + 800, 2150)
    g0 = _expr(m, unreal.MaterialExpressionSaturate, X2 + 1000, 2150)
    _connect(_bin(m, unreal.MaterialExpressionSubtract, _const(m, 1.0, X2 + 800, 2300), hgt, X2 + 900, 2250), "", g0, "")
    grime = _bin(m, unreal.MaterialExpressionMultiply, _bin(m, unreal.MaterialExpressionMultiply, g0, g0, X2 + 1100, 2150), _scalar(m, "GrimeAmount", 0.0, X2 + 1100, 2300), X2 + 1200, 2150)
    col_dirty = _bin(m, unreal.MaterialExpressionMultiply, col_moss0, _vector(m, "GrimeColor", (0.55, 0.52, 0.46), X2 + 1400, 2300), X2 + 1600, 2200)
    col_g = _lerp(m, col_moss0, col_dirty, grime, X2 + 1700, -200)
    moss_low = _bin(m, unreal.MaterialExpressionMultiply, grime, macro_b, X2 + 1500, 2400)
    col_moss = _lerp(m, col_g, moss_col, moss_low, X2 + 1800, -200)
    # AO 색: 오목한 곳을 검정이 아니라 푸른 그늘로(Painterly — 따뜻한 빛 · 푸른 그림자)
    ao_tint = _lerp(m, _vector(m, "AOTint", (0.62, 0.66, 0.82), X2 + 1600, 400), _const(m, 1.0, X2 + 1600, 520), orm, X2 + 1800, 400, alpha_out="R")
    final_col = _bin(m, unreal.MaterialExpressionMultiply, col_moss, ao_tint, X2 + 2000, -300)
    mel.connect_material_property(final_col, "", unreal.MaterialProperty.MP_BASE_COLOR)
    # 거칠기 · 금속 · AO
    rough_s = _lerp(m, _mask(m, orm, "g", X2 + 1400, 760), _mask(m, s_r, "r", X2 + 1400, 860), scan_amt, X2 + 1600, 760)
    rough = _bin(m, unreal.MaterialExpressionMultiply, rough_s, _scalar(m, "RoughnessScale", 1.0, X2 + 1600, 900), X2 + 1800, 800)
    rough_moss = _lerp(m, rough, _const(m, 0.95, X2 + 1800, 920), moss_sat, X2 + 2000, 800)
    rough_sat = _expr(m, unreal.MaterialExpressionSaturate, X2 + 2200, 800)
    _connect(rough_moss, "", rough_sat, "")
    mel.connect_material_property(rough_sat, "", unreal.MaterialProperty.MP_ROUGHNESS)
    metal = _bin(m, unreal.MaterialExpressionMultiply, orm, _scalar(m, "MetallicScale", 0.0, X2 + 1600, 1000), X2 + 1800, 1000, a_out="B")
    mel.connect_material_property(metal, "", unreal.MaterialProperty.MP_METALLIC)
    mel.connect_material_property(orm, "R", unreal.MaterialProperty.MP_AMBIENT_OCCLUSION)
    # 노멀 세기: (n.xy × NormalStrength, n.z)
    nxy = _bin(m, unreal.MaterialExpressionMultiply, _mask(m, nrm, "rg", X2, 600), _scalar(m, "NormalStrength", 1.0, X2, 720), X2 + 200, 600)
    nz = _mask(m, nrm, "b", X2, 820)
    # 스캔 노멀 더하기(화이트아웃 근사: xy 더하고 정규화) — ScanNormalStrength × ScanAmount
    s_nxy = _bin(m, unreal.MaterialExpressionMultiply, _mask(m, s_n, "rg", X2, 400),
                 _bin(m, unreal.MaterialExpressionMultiply, _scalar(m, "ScanNormalStrength", 1.0, X2, 500), scan_amt, X2 + 200, 500), X2 + 200, 400)
    nxy2 = _bin(m, unreal.MaterialExpressionAdd, nxy, s_nxy, X2 + 400, 500)
    nn = _expr(m, unreal.MaterialExpressionAppendVector, X2 + 400, 650)
    _connect(nxy2, "", nn, "A")
    _connect(nz, "", nn, "B")
    nnn = _expr(m, unreal.MaterialExpressionNormalize, X2 + 600, 650)
    _connect(nn, "", nnn, "")
    mel.connect_material_property(nnn, "", unreal.MaterialProperty.MP_NORMAL)
    # 발광(창 · 유리 구): EmissiveColor × EmissiveStrength
    em = _bin(m, unreal.MaterialExpressionMultiply, _vector(m, "EmissiveColor", (1.0, 0.62, 0.3), X2 + 1600, 1200), _scalar(m, "EmissiveStrength", 0.0, X2 + 1600, 1320), X2 + 1800, 1200)
    mel.connect_material_property(em, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    mel.recompile_material(m)
    eal.save_loaded_asset(m, False)
    log("마스터 재질 M_GrimEnv_Master")
    return m


# 슬롯 이름 → (텍스처 세트, 파라미터). 색은 콘셉트 tower-exterior: 양피지색 돌 · 남색 슬레이트 · 놋쇠 · 잉크빛 창틀
MATERIALS = {
    "Stone": ("Stone", dict(Tint=(0.90, 0.77, 0.58), VariationAmount=0.2, MossAmount=0.6, MacroStrength=0.4, NormalStrength=1.4, GrimeAmount=0.75, GrimeHeight=4.0, MossColor=(0.85, 0.95, 0.7))),
    "StoneDark": ("Stone", dict(Tint=(0.60, 0.55, 0.48), VariationAmount=0.16, MossAmount=0.8, MacroStrength=0.4, NormalStrength=1.4, GrimeAmount=0.8, GrimeHeight=4.0, MossColor=(0.85, 0.95, 0.7))),
    "Flagstone": ("Stone", dict(Tint=(0.70, 0.65, 0.57), VariationAmount=0.24, MossAmount=0.0, MacroStrength=0.4, RoughnessScale=0.95, NormalStrength=1.3)),
    "Slate": ("Slate", dict(Tint=(0.27, 0.33, 0.70), VariationAmount=0.12, MossAmount=0.25, MacroStrength=0.2, UVScale=1.0)),
    "Wood": ("Wood", dict(Tint=(1.0, 0.92, 0.86), VariationAmount=0.14, MacroStrength=0.1)),
    "WoodInk": ("Wood", dict(Tint=(0.30, 0.36, 0.62), VariationAmount=0.06, Desaturate=0.6, MacroStrength=0.1)),
    "Brass": ("Metal", dict(Tint=(1.0, 0.76, 0.40), MetallicScale=1.0, VariationAmount=0.06, RoughnessScale=0.85, MacroStrength=0.1)),
    "Iron": ("Metal", dict(Tint=(0.20, 0.20, 0.22), MetallicScale=0.85, VariationAmount=0.05, RoughnessScale=1.4, MacroStrength=0.0)),
    "Glass": ("Leaf", dict(Tint=(0.07, 0.08, 0.11), RoughnessScale=0.2, VariationAmount=0.0, EmissiveColor=(1.0, 0.62, 0.30), EmissiveStrength=1.6, MacroStrength=0.0)),
    "Cloth": ("Cloth", dict(UseVertexColor=1.0, MacroStrength=0.0)),
    "Banner": ("Cloth", dict(BaseColorTex="T_GrimEnv_Banner_BC", VariationAmount=0.0, MacroStrength=0.0)),
    "Rug": ("Cloth", dict(BaseColorTex="T_GrimEnv_Rug_BC", VariationAmount=0.0, MacroStrength=0.0)),
    "Leaf": ("Leaf", dict(UseVertexColor=1.0, MacroStrength=0.0, RoughnessScale=1.1)),
    "Soil": ("Stone", dict(Tint=(0.36, 0.26, 0.18), Desaturate=0.3, VariationAmount=0.1, RoughnessScale=1.2, MacroStrength=0.3)),
    "StoneIn": ("Stone", dict(Tint=(0.92, 0.82, 0.66), VariationAmount=0.18, MossAmount=0.0, MacroStrength=0.25, NormalStrength=1.2)),   # 2판 실내 돌(이끼 없음)
    "RuneBlue": ("Metal", dict(Tint=(0.45, 0.62, 1.0), MetallicScale=0.6, RoughnessScale=0.5, VariationAmount=0.0, EmissiveColor=(0.35, 0.6, 1.0), EmissiveStrength=3.0, MacroStrength=0.0)),
    "Rune": ("Metal", dict(Tint=(1.0, 0.78, 0.42), MetallicScale=1.0, RoughnessScale=0.7, VariationAmount=0.0, EmissiveColor=(1.0, 0.7, 0.3), EmissiveStrength=0.15, MacroStrength=0.0)),
}


# 슬롯 → (스캔, 파라미터). UV 1 = 2 m(키트). ScanTiles = 그 2 m 에 스캔을 몇 번 깔지.
#   바위 결 0.25 m 스캔 → 0.5 m 에 한 장(4) · 슬레이트 2 m 스캔 → 4 m 에 한 장(0.5, 줄 약 25 cm — 멀리서도 줄이 읽히게 키웠다) · 나뭇결 2 m → 2 m(1)
SCAN_SLOTS = {
    "Stone": ("RoughRock", dict(ScanAmount=1.0, ScanTiles=4.0, ScanContrast=0.55, ScanNormalStrength=0.9)),
    "StoneDark": ("RoughRock", dict(ScanAmount=1.0, ScanTiles=4.0, ScanContrast=0.55, ScanNormalStrength=0.9)),
    "StoneIn": ("RoughRock", dict(ScanAmount=1.0, ScanTiles=4.0, ScanContrast=0.45, ScanNormalStrength=0.7)),
    "Flagstone": ("RoughRock", dict(ScanAmount=1.0, ScanTiles=3.0, ScanContrast=0.5, ScanNormalStrength=0.8)),
    "Slate": ("SlateRoof", dict(ScanAmount=1.0, ScanTiles=0.5, ScanContrast=1.6, ScanNormalStrength=1.6)),
    "Wood": ("WornPlanks", dict(ScanAmount=1.0, ScanTiles=1.0, ScanContrast=1.3, ScanNormalStrength=0.8)),
    "WoodInk": ("WornPlanks", dict(ScanAmount=1.0, ScanTiles=1.0, ScanContrast=1.0, ScanNormalStrength=0.6)),
}


def make_instances(master, tex, scans=None):
    out = {}
    for slot, (tset, params) in MATERIALS.items():
        name = f"MI_GrimEnv_{slot}"
        path = f"{MAT_DIR}/{name}"
        mi = eal.load_asset(path) if eal.does_asset_exist(path) else asset_tools.create_asset(name, MAT_DIR, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
        mel.set_material_instance_parent(mi, master)
        mel.set_material_instance_texture_parameter_value(mi, "BaseColorTex", tex[params.get("BaseColorTex", f"T_GrimEnv_{tset}_BC")])
        mel.set_material_instance_texture_parameter_value(mi, "NormalTex", tex[f"T_GrimEnv_{tset}_N"])
        mel.set_material_instance_texture_parameter_value(mi, "ORMTex", tex[f"T_GrimEnv_{tset}_ORM"])
        sc = SCAN_SLOTS.get(slot)
        if sc and scans and sc[0] in scans:
            mp = scans[sc[0]]
            mel.set_material_instance_texture_parameter_value(mi, "ScanBaseTex", mp["BaseColor"])
            mel.set_material_instance_texture_parameter_value(mi, "ScanNormalTex", mp["Normal"])
            mel.set_material_instance_texture_parameter_value(mi, "ScanRoughTex", mp["Roughness"])
            params = dict(params, ScanMean=SCANS[sc[0]][2], **sc[1])
        for k, v in params.items():
            if k == "BaseColorTex":
                continue
            if isinstance(v, tuple):
                mel.set_material_instance_vector_parameter_value(mi, k, unreal.LinearColor(v[0], v[1], v[2], 1.0))
            else:
                mel.set_material_instance_scalar_parameter_value(mi, k, float(v))
        mel.update_material_instance(mi)
        eal.save_loaded_asset(mi, False)
        out[slot] = mi
    log(f"재질 인스턴스 {len(out)}")
    return out


# ─────────────── 메시 ───────────────

def kit_sources():
    srcs = {os.path.splitext(os.path.basename(p))[0]: p for p in glob.glob(os.path.join(KIT_SRC, "SM_*.glb"))}
    # Tripo 결과(정리된 GLB 가 있으면) — art/env/tower-yard-<이름>/SM_*.glb
    for p in ([] if (TOWER2 or TOWER3 or STONETEST) else glob.glob(os.path.join(TRIPO_SRC, "tower-yard-*", "SM_*.glb"))):
        srcs[os.path.splitext(os.path.basename(p))[0]] = p
    return srcs


SOLID_PREFIXES = ("SM_Tower2_Well", "SM_Tower2_StandingStone", "SM_Tower2_Woodpile", "SM_Camp_Tent", "SM_Camp_Crate", "SM_Camp_DryingRack", "SM_Tut_")   # 사냥꾼 야영지(아트 톤 2차 5단계) — 그레이박스 원뿔 · 상자도 막았다


def import_mesh(name, src, mis):
    folder = f"{MESH_DIR}"
    task = unreal.AssetImportTask()
    task.set_editor_property("filename", src)
    task.set_editor_property("destination_path", folder)
    task.set_editor_property("destination_name", name)
    task.set_editor_property("automated", True)
    task.set_editor_property("replace_existing", True)
    task.set_editor_property("save", False)
    asset_tools.import_asset_tasks([task])
    paths = list(task.get_editor_property("imported_object_paths"))
    mesh = next((unreal.load_asset(p) for p in paths if isinstance(unreal.load_asset(p), unreal.StaticMesh)), None)
    if mesh is None:
        raise RuntimeError(f"정적 메시가 안 나왔다: {name} {paths}")
    tripo = "tower-yard-" in src.replace("\\", "/")
    # 재질: 슬롯 이름 → 우리 인스턴스. Tripo 메시는 자기 PBR 텍스처 재질을 그대로 두되 부모를 마스터 재질 계열로 맞추지는 않는다(아래 tripo_material)
    mats = mesh.get_editor_property("static_materials")
    for i, sm in enumerate(mats):
        slot = str(sm.get_editor_property("material_slot_name"))
        key = slot.split(".")[0]
        if key in mis:
            sm.set_editor_property("material_interface", mis[key])
            mats[i] = sm
        elif tripo:
            pass
        else:
            unreal.log_warning(f"tower_art_import: {name} 슬롯 {slot} 에 맞는 인스턴스 없음")
    mesh.set_editor_property("static_materials", mats)
    collision_only = "_Collision_" in name
    nanite = mesh.get_editor_property("nanite_settings")
    # 가는 조각(난간 동자 · 창살 · 유리 · 잎 — 「_Thin」)은 나나이트를 끈다: 나나이트가 가는 면을 가시 · 칼날로 줄였다(2026-11-30 검수)
    nanite.set_editor_property("enabled", not collision_only and "_Thin" not in name)
    mesh.set_editor_property("nanite_settings", nanite)
    unreal.EditorStaticMeshLibrary.remove_collisions(mesh)  # 커맨드렛엔 StaticMeshEditorSubsystem 이 없다
    body = mesh.get_editor_property("body_setup")
    if body:
        # 충돌 전용 메시는 면 그대로(복잡을 단순으로 — 속을 채우는 볼록 껍질이 없다, BUG-013), 나머지는 충돌 없음
        body.set_editor_property("collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE if collision_only else unreal.CollisionTraceFlag.CTF_USE_SIMPLE_AS_COMPLEX)
    # 탑 둘레 꾸밈(Q200)의 큰 소품은 상자 충돌 하나(폰이 지나가지 않게 — 키트 메시 자체, 숨긴 상자 없이). 제단 · 광장 · 화단 · 판석은 밟고 지나간다
    if name.startswith(SOLID_PREFIXES) and "_Thin" not in name:
        try:
            unreal.EditorStaticMeshLibrary.add_simple_collisions(mesh, unreal.ScriptingCollisionShapeType.BOX)
        except Exception as e:  # noqa: BLE001
            log(f"경고: {name} 충돌 상자 실패 {e}")
    eal.save_loaded_asset(mesh, False)
    # 가져오기가 만든 재질 · 텍스처(키트는 슬롯 이름만 든 빈 재질) — 키트는 지운다, Tripo 는 텍스처를 쓴다
    if not tripo:
        for p in paths:
            a = unreal.load_asset(p)
            if isinstance(a, (unreal.MaterialInterface, unreal.Texture)):
                eal.delete_asset(p.split(".")[0])
    box = mesh.get_bounding_box()
    size = box.max - box.min
    log(f"{name}: {size.x:.0f}×{size.y:.0f}×{size.z:.0f} cm (최소 {box.min.x:.0f}, {box.min.y:.0f}, {box.min.z:.0f}) 슬롯 {[str(s.get_editor_property('material_slot_name')) for s in mats]}")
    return mesh


def axis_check(mesh_path):
    """블렌더 +Y 가 언리얼 +Y 인지 — 아궁이(SM_TowerIn_Hearth) 쇠 막대는 블렌더 y = +0.3 m"""
    mesh = unreal.load_asset(mesh_path)
    if mesh is None:
        return
    for i, sm in enumerate(mesh.get_editor_property("static_materials")):
        if "Iron" in str(sm.get_editor_property("material_slot_name")):
            try:
                result = unreal.ProceduralMeshLibrary.get_section_from_static_mesh(mesh, 0, i)
                verts = result[0]
                ys = [v.y for v in verts]
                log(f"축 검사: 아궁이 쇠 막대 평균 Y = {sum(ys) / max(len(ys), 1):.1f} cm (블렌더 +30 cm)")
            except Exception as e:  # noqa: BLE001
                log(f"축 검사 못 함: {e}")


def make_glass_clear():
    """2판 창 · 관측실 유리: 반투명(바깥이 보인다) — 마스터는 불투명이라 따로. 슬롯 GlassClear"""
    path = MAT_DIR + "/M_GrimEnv_GlassClear"
    m = eal.load_asset(path) if eal.does_asset_exist(path) else asset_tools.create_asset("M_GrimEnv_GlassClear", MAT_DIR, unreal.Material, unreal.MaterialFactoryNew())
    mel.delete_all_material_expressions(m)
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
    m.set_editor_property("translucency_lighting_mode", unreal.TranslucencyLightingMode.TLM_SURFACE)
    m.set_editor_property("two_sided", True)
    for prop, value, y in ((unreal.MaterialProperty.MP_OPACITY, 0.14, 0), (unreal.MaterialProperty.MP_ROUGHNESS, 0.05, 120), (unreal.MaterialProperty.MP_SPECULAR, 0.9, 240), (unreal.MaterialProperty.MP_METALLIC, 0.0, 360)):
        e = mel.create_material_expression(m, unreal.MaterialExpressionConstant, -300, y)
        e.set_editor_property("r", value)
        mel.connect_material_property(e, "", prop)
    c = mel.create_material_expression(m, unreal.MaterialExpressionConstant3Vector, -300, -140)
    c.set_editor_property("constant", unreal.LinearColor(0.55, 0.66, 0.72, 1.0))
    mel.connect_material_property(c, "", unreal.MaterialProperty.MP_BASE_COLOR)
    mel.recompile_material(m)
    eal.save_loaded_asset(m, False)
    log("반투명 유리 M_GrimEnv_GlassClear")
    return m


def make_light_shaft():
    """탑 가운데 빛기둥(SM_Tower3_LightPillar_Thin, 원통 r 0.7 m): 가늘고 밝은 심 + 옅은 청록 번짐(원화 int-hall-r3).
    원통 면이 아니라 「눈길이 기둥 축을 얼마나 비껴가는가」로 밝기를 정해 가장자리가 부드럽다. 안쪽 면만 그려 기둥 앞에 선 사람을 덮지 않고,
    축에 다가가면 옅어진다(원판을 탈 때 — Q387). 노출을 되돌려 낮 · 밤 · 방마다 같은 밝기로 보인다. 슬롯 LightShaft"""
    path = MAT_DIR + "/M_GrimEnv_LightShaft"
    m = eal.load_asset(path) if eal.does_asset_exist(path) else asset_tools.create_asset("M_GrimEnv_LightShaft", MAT_DIR, unreal.Material, unreal.MaterialFactoryNew())
    mel.delete_all_material_expressions(m)
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_ADDITIVE)
    m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    m.set_editor_property("two_sided", True)

    def node(cls, x, y, **props):
        n = mel.create_material_expression(m, cls, x, y)
        for k, v in props.items():
            n.set_editor_property(k, v)
        return n

    inputs = {"WP": node(unreal.MaterialExpressionWorldPosition, -900, -200), "CP": node(unreal.MaterialExpressionCameraPositionWS, -900, -80),
              "OP": node(unreal.MaterialExpressionObjectPositionWS, -900, 20), "Side": node(unreal.MaterialExpressionTwoSidedSign, -900, 120), "T": node(unreal.MaterialExpressionTime, -900, 200),
              "Core": node(unreal.MaterialExpressionScalarParameter, -900, 280, parameter_name="CoreIntensity", default_value=2.6),
              "Halo": node(unreal.MaterialExpressionScalarParameter, -900, 380, parameter_name="HaloIntensity", default_value=0.42),
              "Tint": node(unreal.MaterialExpressionVectorParameter, -900, 480, parameter_name="Tint", default_value=unreal.LinearColor(0.05, 0.72, 0.85, 1))}
    beam = node(unreal.MaterialExpressionCustom, -500, 0, description="LightPillar", output_type=unreal.CustomMaterialOutputType.CMOT_FLOAT3, code="""
float2 ToAxis = OP.xy - CP.xy;
float2 Ray = normalize(WP.xy - CP.xy + 1e-4);
float Off = abs(Ray.x * ToAxis.y - Ray.y * ToAxis.x) * 0.01;                     // 눈길이 축을 비껴가는 거리(m)
float Dist = length(ToAxis) * 0.01;
float CoreR = max(0.085, Dist * 0.002);                                          // 멀면 화면 한 점보다 가늘어지지 않게
float Edge = saturate(1 - Off * Off / 0.46);                                     // 원통 가장자리(0.7 m)에서 0
float Flow = 0.9 + 0.1 * sin(WP.z * 0.021 - T * 3.0) * sin(WP.z * 0.0067 - T * 1.3);   // 위로 흐르는 옅은 결
float3 C = lerp(Tint, 1, 0.35) * Core * exp(-Off * Off / (CoreR * CoreR)) + Tint * Halo * exp(-Off * Off / 0.11) * Edge * Edge;
return C * Flow * saturate(-Side) * saturate((Dist - 1.0) / 4.0);""")
    ins = []
    for name in inputs:
        ci = unreal.CustomInput()
        ci.set_editor_property("input_name", name)
        ins.append(ci)
    beam.set_editor_property("inputs", ins)
    for name, n in inputs.items():
        if not mel.connect_material_expressions(n, "", beam, name):
            raise RuntimeError(f"빛기둥 입력 {name} 못 이음")
    exposure = node(unreal.MaterialExpressionEyeAdaptationInverse, -200, 0)
    pins = [str(x) for x in mel.get_material_expression_input_names(exposure)]
    if not mel.connect_material_expressions(beam, "", exposure, pins[0]):
        raise RuntimeError(f"노출 되돌리기 못 이음 {pins}")
    mel.connect_material_property(exposure, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    mel.recompile_material(m)
    eal.save_loaded_asset(m, False)
    log("빛줄기 M_GrimEnv_LightShaft")
    return m


if KEEP_MAT:
    if os.environ.get("GRIM_TOWER_SHAFT") == "1":      # 빛줄기 재질만 다시
        make_light_shaft()
    if os.environ.get("GRIM_TOWER_MASTER") == "1":     # 마스터 그래프만 다시(텍스처 · 인스턴스 값은 그대로)
        make_master({p.split("/")[-1].split(".")[0]: eal.load_asset(p) for p in eal.list_assets(TEX_DIR, recursive=False, include_folder=False)}, import_scans())
    mis = {}
    for p in eal.list_assets(MAT_DIR, recursive=False, include_folder=False):
        n = p.split("/")[-1].split(".")[0]
        if n.startswith("MI_GrimEnv_"):
            mis[n[len("MI_GrimEnv_"):]] = eal.load_asset(p)
    for slot, name in (("GlassClear", "M_GrimEnv_GlassClear"), ("LightShaft", "M_GrimEnv_LightShaft")):
        if eal.does_asset_exist(f"{MAT_DIR}/{name}"):
            mis[slot] = eal.load_asset(f"{MAT_DIR}/{name}")
    log(f"재질 그대로 씀: {sorted(mis)}")
else:
    tex = import_textures()
    scans = import_scans()
    master = make_master(tex, scans)
    mis = make_instances(master, tex, scans)
    if TOWER2 or TOWER3:
        mis["GlassClear"] = make_glass_clear()
        mis["LightShaft"] = make_light_shaft()
def own_parent(mi):
    """GLB 가져오기(Tripo 소품)가 만든 재질은 부모가 엔진 재질이라 우리가 「나나이트에 씀」을 켤 수 없다 — 부모 사슬을 MAT_DIR 에 복사해 바꿔 단다(텍스처 · 값은 인스턴스에 그대로)"""
    parent = mi.get_editor_property("parent")
    if parent is None or parent.get_path_name().startswith("/Game/"):
        return
    name = ("MI_GrimGltf_" if isinstance(parent, unreal.MaterialInstanceConstant) else "M_GrimGltf_") + parent.get_name()
    path = f"{MAT_DIR}/{name}"
    copy = eal.load_asset(path) if eal.does_asset_exist(path) else asset_tools.duplicate_asset(name, MAT_DIR, parent)
    if isinstance(copy, unreal.MaterialInstanceConstant):
        own_parent(copy)
    eal.save_loaded_asset(copy, False)
    mel.set_material_instance_parent(mi, copy)
    mel.update_material_instance(mi)
    eal.save_loaded_asset(mi, False)
    log(f"부모 재질 옮김: {mi.get_name()} {parent.get_path_name()} → {path}")


def nanite_usage():
    """나나이트 메시가 쓰는 재질에 「나나이트에 씀」을 켜고 저장한다. 에디터는 메모리에서만 켜 주고, 게임은 꺼져 있으면 간략 메시를 그린다(난간 살이 사라지고 아치가 각진다)"""
    n = 0
    for root in ("/Game/Grimoire/Environment/Tower", "/Game/Grimoire/Environment/Tower3"):
        for path in eal.list_assets(root, recursive=True):
            mesh = unreal.load_asset(path)
            if not isinstance(mesh, unreal.StaticMesh) or not mesh.get_editor_property("nanite_settings").get_editor_property("enabled"):
                continue
            for sm in mesh.get_editor_property("static_materials"):
                mi = sm.get_editor_property("material_interface")
                if isinstance(mi, unreal.MaterialInstanceConstant) and mi.get_path_name().startswith("/Game/Grimoire/"):
                    own_parent(mi)
                base = mi.get_base_material() if mi else None
                if base and base.get_path_name().startswith("/Game/Grimoire/") and base.get_name() not in DONE_USAGE:
                    DONE_USAGE.add(base.get_name())
                    base.set_editor_property("used_with_nanite", True)
                    mel.recompile_material(base)
                    eal.save_loaded_asset(base, False)
                    n += 1
    log(f"나나이트 사용 켠 재질 {n}: {sorted(DONE_USAGE)}")


DONE_USAGE = set()
# 파일에 이미 「나나이트에 씀」이 켜져 있는 재질 — 메시를 읽기 전에 본다(메시를 읽으면 에디터가 메모리에서 켜 버려 구분이 안 된다). 다시 저장하지 않는다(내용은 같은데 해시만 바뀌어 다른 세션과 부딪힌다)
DONE_USAGE |= {m.get_name() for m in (unreal.load_asset(p) for root in ("/Game/Grimoire/Environment/Materials", "/Game/Grimoire/Environment/Tower3") for p in eal.list_assets(root, recursive=True)
                                      if "/M_" in p) if isinstance(m, unreal.Material) and m.get_editor_property("used_with_nanite")}
if os.environ.get("GRIM_TOWER_SKIP_MESH") != "1":
    count = 0
    for name, src in sorted(kit_sources().items()):
        if ONLY and name not in ONLY:
            continue
        import_mesh(name, src, mis)
        count += 1
    log(f"메시 {count}")
    axis_check(f"{MESH_DIR}/SM_TowerIn_Hearth/StaticMeshes/SM_TowerIn_Hearth")
nanite_usage()
unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
log("끝")
