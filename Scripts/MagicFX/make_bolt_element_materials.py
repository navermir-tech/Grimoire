# 속성 볼트(Q298 「볼트 전체」, 2026-12-02)의 머티리얼 — 옛 M_Bolt_Add(물줄기 · 미풍 · 섬광이 함께 쓴다)는 건드리지 않고 새로 만든다.
#  - M_BoltEl_Add   가산 · 무광. 둘레는 속성색, 한가운데만 흰빛(CorePower 가 커서 심이 작다).
#                   발광에 EyeAdaptationInverse(Alpha = ExposureLock)를 곱해 자동 노출에 덜 휘둘린다 — 1 이면 노출과 무관하게
#                   「값 1 = 화면에서 꽉 찬 색」(magic-fx-authoring 「함정 4」). 어두운 방에서 하얗게 바래던 까닭이 이 곱이 없어서였다.
#  - M_BoltEl_Smoke 반투명 · 무광. 배경보다 어둡게 그릴 수 있다(어둠 연기 · 흙먼지 · 돌 조각) — 가산으로는 못 하는 것.
#  - 인스턴스 MI_BoltEl_<이름> — 텍스처는 볼트의 T_Bolt_*(make_bolt_fx.py) 를 그대로 쓴다.
# 값은 이 파일의 LOOKS 가 정본. 사양 art/fx/specs/spell/bolt_elements.json(Scripts/MagicFX/bolt_elements.py 가 만든다)의 "mi" 가 이 이름을 쓴다.
#
#   & "$UE\Engine\Binaries\Win64\UnrealEditor-Cmd.exe" "$PWD\Grimoire.uproject" -run=pythonscript `
#     -script="$PWD\Scripts\MagicFX\make_bolt_element_materials.py" -unattended -nop4 -nosplash -nullrhi
import os

import unreal

ROOT = "/Game/Grimoire/MagicFX/Bolt"
TEX = ROOT + "/Textures/"
MAT = ROOT + "/Materials"
MEL = unreal.MaterialEditingLibrary
EAL = unreal.EditorAssetLibrary
asset_tools = unreal.AssetToolsHelpers.get_asset_tools()
LOG = []

# 가산: (텍스처, Intensity 둘레 속성색 세기, CorePower 심 좁힘, CoreWhite 심 흰빛)
ADD_LOOKS = {
    # 노출 되돌림이라 값이 곧 「화면 값」 — 밝은 방(배경 ≈ 0.7)에서도 색이 읽히게 둘레를 3~4, 심은 좁게(CorePower 6~8)
    "Streak": ("T_Bolt_Streak", 4.0, 7.0, 2.5),
    "Wisp": ("T_Bolt_Wisp", 3.0, 6.0, 0.5),
    "Spark": ("T_Bolt_Spark", 4.0, 5.0, 2.0),
    "Ring": ("T_Bolt_Ring", 3.5, 6.0, 1.0),
    "Flare": ("T_Bolt_Flare", 3.5, 8.0, 3.0),
    "Burst": ("T_Bolt_Burst", 3.5, 6.0, 1.5),
    "Crescent": ("T_BoltEl_Crescent", 3.0, 6.0, 0.8),
    "Rune": ("T_BoltEl_RuneRing", 3.0, 6.0, 0.8),
}
# 반투명: (텍스처, Brightness 색 밝기, Density 불투명)
SMOKE_LOOKS = {
    "Smoke": ("T_Bolt_Wisp", 0.6, 0.9),
    "Chunk": ("T_Bolt_Spark", 0.8, 1.0),
    "Drop": ("T_Bolt_Flare", 1.2, 0.8),
    # 반투명 발광 — 배경을 가리고 속성색을 칠한다. 가산은 밝은 배경에서 하얗게 묻혀(magic-fx-authoring 「함정 5」) 몸통 · 불꽃 혀 · 바람결은 이것으로
    "Glow": ("T_Bolt_Wisp", 2.6, 0.85),
    "GlowFlare": ("T_Bolt_Flare", 2.6, 0.95),
    "GlowStreak": ("T_Bolt_Streak", 2.6, 0.95),
    "GlowCrescent": ("T_BoltEl_Crescent", 2.6, 0.95),   # 바람: 앞으로 휘는 초승달 바람결(art/fx/bolt_el)
    # 3 판(낮 가독성): 가운데가 넓게 꽉 찬 덩이 — 불덩이 · 불꽃 덩이 · 연기 덩이가 밝은 낮 배경을 넓게 가린다(Flare 는 심이 좁아 작은 점)
    "GlowBlob": ("T_BoltEl_Blob", 2.6, 0.97),
    "SmokeBlob": ("T_BoltEl_Blob", 0.6, 0.9),
    # 바람 고리(나는 방향에 수직 — 뒤에서 보면 뚫고 나가는 동심원)
    "GlowRing": ("T_Bolt_Ring", 2.6, 0.95),
    # 4 판: 혜성 불꽃 머리(위 = 나는 방향, 뒤로 핥는 혀) — 불덩이 온도 층의 두 반투명 겹
    "GlowFlame": ("T_BoltEl_FlameHead", 2.6, 0.97),
    # 첫 묶음(무속성): 마법진 고리(바깥 띠 · 안 띠 · 룬 눈금 · 삼각 문양)
    "GlowRune": ("T_BoltEl_RuneRing", 2.6, 0.95),
}

# 굴절(4 판 — 바람): 반투명 · 무광, 픽셀 노멀 오프셋. 노멀 = (0, 0, 1) → 렌즈 노멀(N_BoltEl_Lens)을 파티클 알파 × Strength 만큼,
# 굴절 = 1 + Bend. 색은 거의 없다(Tint × 알파) — 밝기와 상관없이 뒤 풍경이 일렁여 「공기가 밀린다」가 읽힌다.
DISTORT_LOOKS = {"Distort": (0.9, 0.5, 0.03)}   # 첫 묶음: Bend 0.35 → 0.5(메인 — 조금만)   # (Strength, Bend, Tint)


def log(msg):
    LOG.append(str(msg))
    unreal.log("[BoltElMat] " + str(msg))


def expr(mat, cls, x, y, **props):
    e = MEL.create_material_expression(mat, cls, x, y)
    for k, v in props.items():
        e.set_editor_property(k, v)
    return e


def link(a, b, b_in="", a_out=""):
    if not MEL.connect_material_expressions(a, a_out, b, b_in):
        log("!! 연결 실패 %s.%s → %s.%s" % (a.get_name(), a_out, b.get_name(), b_in))


def fresh(name, blend):
    path = MAT + "/" + name
    if EAL.does_asset_exist(path):
        mat = EAL.load_asset(path)
        MEL.delete_all_material_expressions(mat)
    else:
        mat = asset_tools.create_asset(name, MAT, unreal.Material, unreal.MaterialFactoryNew())
    mat.set_editor_property("blend_mode", blend)
    mat.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    mat.set_editor_property("two_sided", True)
    for flag in ("used_with_niagara_sprites", "used_with_niagara_ribbons", "used_with_niagara_mesh_particles"):
        mat.set_editor_property(flag, True)
    return mat


def exposure_lock(mat, value, x=-150, y=300):
    """발광 × EyeAdaptationInverse(Alpha = ExposureLock)."""
    lock = expr(mat, unreal.MaterialExpressionScalarParameter, x - 250, y + 150, parameter_name="ExposureLock", default_value=1.0)
    inv = expr(mat, unreal.MaterialExpressionEyeAdaptationInverse, x, y)
    if not (MEL.connect_material_expressions(value, "", inv, "LightValue")
            or MEL.connect_material_expressions(value, "", inv, "LightValueInput")):
        log("!! EyeAdaptationInverse 입력 연결 실패 " + mat.get_name())
        return value
    MEL.connect_material_expressions(lock, "", inv, "Alpha")
    return inv


def make_add(default_tex):
    """Emissive = (색 × Intensity + Mask^CorePower × CoreWhite) × Mask × 파티클 알파 × 깊이 흐림 × 노출 되돌림."""
    mat = fresh("M_BoltEl_Add", unreal.BlendMode.BLEND_ADDITIVE)
    tex = expr(mat, unreal.MaterialExpressionTextureSampleParameter2D, -1400, 0, parameter_name="Mask", texture=default_tex,
               sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_GRAYSCALE)
    pc = expr(mat, unreal.MaterialExpressionParticleColor, -1400, 300)
    intensity = expr(mat, unreal.MaterialExpressionScalarParameter, -1400, 420, parameter_name="Intensity", default_value=1.5)
    core_pow = expr(mat, unreal.MaterialExpressionScalarParameter, -1400, 520, parameter_name="CorePower", default_value=7.0)
    core_white = expr(mat, unreal.MaterialExpressionScalarParameter, -1400, 620, parameter_name="CoreWhite", default_value=1.0)
    fade_dist = expr(mat, unreal.MaterialExpressionScalarParameter, -1400, 760, parameter_name="DepthFade", default_value=16.0)

    power = expr(mat, unreal.MaterialExpressionPower, -1100, 480)
    link(tex, power, "Base", "R")
    link(core_pow, power, "Exp")
    hot = expr(mat, unreal.MaterialExpressionMultiply, -950, 520)
    link(power, hot, "A")
    link(core_white, hot, "B")
    tint = expr(mat, unreal.MaterialExpressionMultiply, -950, 320)
    link(pc, tint, "A", "RGB")
    link(intensity, tint, "B")
    col = expr(mat, unreal.MaterialExpressionAdd, -800, 380)
    link(tint, col, "A")
    link(hot, col, "B")
    mask = expr(mat, unreal.MaterialExpressionMultiply, -950, 120)
    link(tex, mask, "A", "R")
    link(pc, mask, "B", "A")
    lit = expr(mat, unreal.MaterialExpressionMultiply, -650, 250)
    link(col, lit, "A")
    link(mask, lit, "B")
    depth = expr(mat, unreal.MaterialExpressionDepthFade, -800, 760)
    link(fade_dist, depth, "FadeDistance")
    final = expr(mat, unreal.MaterialExpressionMultiply, -450, 300)
    link(lit, final, "A")
    link(depth, final, "B")
    out = exposure_lock(mat, final)
    MEL.connect_material_property(out, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    MEL.recompile_material(mat)
    EAL.save_loaded_asset(mat)
    log("머티리얼 " + mat.get_path_name())
    return mat


def make_smoke(default_tex):
    """반투명: Emissive = 파티클 색 × Brightness × 노출 되돌림, Opacity = Mask × 파티클 알파 × Density × 깊이 흐림."""
    mat = fresh("M_BoltEl_Smoke", unreal.BlendMode.BLEND_TRANSLUCENT)
    tex = expr(mat, unreal.MaterialExpressionTextureSampleParameter2D, -1200, 0, parameter_name="Mask", texture=default_tex,
               sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_GRAYSCALE)
    pc = expr(mat, unreal.MaterialExpressionParticleColor, -1200, 300)
    bright = expr(mat, unreal.MaterialExpressionScalarParameter, -1200, 420, parameter_name="Brightness", default_value=0.6)
    density = expr(mat, unreal.MaterialExpressionScalarParameter, -1200, 520, parameter_name="Density", default_value=0.9)
    fade_dist = expr(mat, unreal.MaterialExpressionScalarParameter, -1200, 640, parameter_name="DepthFade", default_value=24.0)

    col = expr(mat, unreal.MaterialExpressionMultiply, -900, 320)
    link(pc, col, "A", "RGB")
    link(bright, col, "B")
    out = exposure_lock(mat, col, -600, 320)
    MEL.connect_material_property(out, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)

    a = expr(mat, unreal.MaterialExpressionMultiply, -900, 80)
    link(tex, a, "A", "R")
    link(pc, a, "B", "A")
    b = expr(mat, unreal.MaterialExpressionMultiply, -750, 120)
    link(a, b, "A")
    link(density, b, "B")
    depth = expr(mat, unreal.MaterialExpressionDepthFade, -900, 640)
    link(fade_dist, depth, "FadeDistance")
    op = expr(mat, unreal.MaterialExpressionMultiply, -550, 120)
    link(b, op, "A")
    link(depth, op, "B")
    MEL.connect_material_property(op, "", unreal.MaterialProperty.MP_OPACITY)
    MEL.recompile_material(mat)
    EAL.save_loaded_asset(mat)
    log("머티리얼 " + mat.get_path_name())
    return mat


def make_distort(normal_tex):
    mat = fresh("M_BoltEl_Distort", unreal.BlendMode.BLEND_TRANSLUCENT)
    try:
        mat.set_editor_property("refraction_method", unreal.RefractionMode.RM_PIXEL_NORMAL_OFFSET)
    except Exception as e:  # noqa: BLE001 — 판마다 이름이 다르다
        log("!! refraction_method: %s" % e)
    tex = expr(mat, unreal.MaterialExpressionTextureSampleParameter2D, -1300, 0, parameter_name="LensNormal", texture=normal_tex,
               sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL)
    pc = expr(mat, unreal.MaterialExpressionParticleColor, -1300, 300)
    strength = expr(mat, unreal.MaterialExpressionScalarParameter, -1300, 420, parameter_name="Strength", default_value=0.9)
    bend = expr(mat, unreal.MaterialExpressionScalarParameter, -1300, 520, parameter_name="Bend", default_value=0.35)
    tint = expr(mat, unreal.MaterialExpressionScalarParameter, -1300, 620, parameter_name="Tint", default_value=0.03)
    flat = expr(mat, unreal.MaterialExpressionConstant3Vector, -1000, -150, constant=unreal.LinearColor(0, 0, 1, 0))
    amt = expr(mat, unreal.MaterialExpressionMultiply, -1000, 350)
    link(pc, amt, "A", "A")
    link(strength, amt, "B")
    lerp = expr(mat, unreal.MaterialExpressionLinearInterpolate, -800, 0)
    link(flat, lerp, "A")
    link(tex, lerp, "B", "RGB")
    link(amt, lerp, "Alpha")
    MEL.connect_material_property(lerp, "", unreal.MaterialProperty.MP_NORMAL)
    one = expr(mat, unreal.MaterialExpressionConstant, -1000, 520, r=1.0)
    ior = expr(mat, unreal.MaterialExpressionAdd, -800, 520)
    link(one, ior, "A")
    link(bend, ior, "B")
    MEL.connect_material_property(ior, "", unreal.MaterialProperty.MP_REFRACTION)
    col = expr(mat, unreal.MaterialExpressionMultiply, -800, 300)
    link(pc, col, "A", "RGB")
    link(tint, col, "B")
    MEL.connect_material_property(exposure_lock(mat, col, -600, 300), "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    op = expr(mat, unreal.MaterialExpressionMultiply, -800, 650)
    link(pc, op, "A", "A")
    link(tint, op, "B")
    MEL.connect_material_property(op, "", unreal.MaterialProperty.MP_OPACITY)
    MEL.recompile_material(mat)
    EAL.save_loaded_asset(mat)
    log("머티리얼 " + mat.get_path_name())
    return mat


def make_instance(parent, key, tex, scalars, tex_param="Mask"):
    name = "MI_BoltEl_" + key
    path = MAT + "/" + name
    if EAL.does_asset_exist(path):
        mi = EAL.load_asset(path)
    else:
        mi = asset_tools.create_asset(name, MAT, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    mi.set_editor_property("parent", parent)
    MEL.set_material_instance_texture_parameter_value(mi, tex_param, tex)
    for k, v in scalars.items():
        MEL.set_material_instance_scalar_parameter_value(mi, k, v)
    EAL.save_loaded_asset(mi)
    log("인스턴스 %s %s" % (path, scalars))


def import_own_textures():
    """속성 볼트만 쓰는 텍스처 art/fx/bolt_el/*.png(밝기 = 알파) → /Textures/T_BoltEl_*. 초승달 바람결 등."""
    src = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "art", "fx", "bolt_el")
    tasks = []
    for name in sorted(os.listdir(src)):
        if name.endswith(".png"):
            t = unreal.AssetImportTask()
            t.set_editor_property("filename", os.path.abspath(os.path.join(src, name)))
            t.set_editor_property("destination_path", ROOT + "/Textures")
            t.set_editor_property("replace_existing", True)
            t.set_editor_property("automated", True)
            t.set_editor_property("save", False)
            tasks.append(t)
    asset_tools.import_asset_tasks(tasks)
    for t in tasks:
        for path in t.get_editor_property("imported_object_paths"):
            tex = unreal.load_asset(path)
            if isinstance(tex, unreal.Texture2D):
                tex.set_editor_property("srgb", False)
                normal = tex.get_name().startswith("N_")
                tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_NORMALMAP if normal
                                        else unreal.TextureCompressionSettings.TC_GRAYSCALE)
                tex.set_editor_property("lod_group", unreal.TextureGroup.TEXTUREGROUP_EFFECTS)
                tex.set_editor_property("address_x", unreal.TextureAddress.TA_CLAMP)
                tex.set_editor_property("address_y", unreal.TextureAddress.TA_CLAMP)
                EAL.save_loaded_asset(tex)
                log("텍스처 " + path)


def main():
    import_own_textures()
    tex = {n: EAL.load_asset(TEX + n) for n in ("T_Bolt_Streak", "T_Bolt_Wisp", "T_Bolt_Spark", "T_Bolt_Ring", "T_Bolt_Flare", "T_Bolt_Burst",
                                                 "T_BoltEl_Crescent", "T_BoltEl_Blob", "T_BoltEl_FlameHead", "N_BoltEl_Lens", "T_BoltEl_RuneRing")}
    missing = [k for k, v in tex.items() if v is None]
    if missing:
        raise RuntimeError("텍스처 없음 %s — make_bolt_fx.py 를 먼저" % missing)
    add = make_add(tex["T_Bolt_Streak"])
    for key, (t, inten, cpow, cwhite) in ADD_LOOKS.items():
        make_instance(add, key, tex[t], {"Intensity": inten, "CorePower": cpow, "CoreWhite": cwhite})
    smoke = make_smoke(tex["T_Bolt_Wisp"])
    for key, (t, bright, dens) in SMOKE_LOOKS.items():
        make_instance(smoke, key, tex[t], {"Brightness": bright, "Density": dens})
    distort = make_distort(tex["N_BoltEl_Lens"])
    for key, (strength, bend, tint) in DISTORT_LOOKS.items():
        make_instance(distort, key, tex["N_BoltEl_Lens"], {"Strength": strength, "Bend": bend, "Tint": tint}, tex_param="LensNormal")
    out_dir = os.path.join(unreal.Paths.project_saved_dir(), "MagicFX")
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, "make_bolt_element_materials.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(LOG))


main()
