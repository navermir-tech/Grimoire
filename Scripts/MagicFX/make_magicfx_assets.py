# M1.5 갈래 C 「연출 · 동작」 에셋을 만든다 / 고친다. 값은 이 스크립트가 정본이다.
#  - 머티리얼: M_GrimFX_Glow(색 펄스 · 줄기 구슬) · M_GrimFX_Book(그리모어) · M_GrimFX_Decal(그을음 · 젖음)
#  - GameplayCue: GC_Spell_Cast · GC_Spell_Impact · GC_Spell_Channel (C++ 처리기의 블루프린트 자식)
#  - 연출 묶음: VS_Ember · VS_WaterJet · VS_Breeze · VS_BasicAttack · VS_Arcane · VS_Earth · VS_Dark · VS_Water · VS_Wind · VS_Light (UGrimMagicFXVisualSet) — 모두 볼트 빛 언어:
#    볼트는 make_bolt_fx.py 의 NS_Bolt_*, 발사 빛줄기 · 물줄기 · 미풍 · 속성 덧그림은 make_spell_fx.py 의
#    NS_Bolt_Launch · NS_Stream_* · NS_Cone_* · NS_Bolt_Smoke · NS_Bolt_Dust
#    VS_Arcane · VS_Earth · VS_Dark 는 정의에 묶음이 없는 볼트(파크툼 등)의 속성 기본 묶음(Q87 · Q113 — DefaultBoltVisualSets).
#  - 애님: ABP_GrimPlayer = 템플릿 ABP_Unarmed 복제 + 부모를 UGrimSpellPoseAnimInstance 로
#
# 실행(에디터를 닫고, 저장소 루트에서):
#   & "C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe" "$PWD\Grimoire.uproject" `
#     -run=pythonscript -script="$PWD\Scripts\MagicFX\make_magicfx_assets.py" -unattended -nop4 -nosplash -nullrhi
# 결과 요약은 Saved/MagicFX/make_magicfx_assets.txt 에도 남긴다.

import os
import unreal

ROOT = "/Game/Grimoire/MagicFX"
MAT_DIR = ROOT + "/Materials"
CUE_DIR = ROOT + "/Cues"
VS_DIR = ROOT + "/VisualSets"
ANIM_DIR = ROOT + "/Anim"

# 엔진 기본 파티클(임시 — 사용자 지시 2026-11-05). Niagara 플러그인 기본 템플릿 시스템.
NS = "/Niagara/DefaultAssets/Templates/Systems/"
FX_DIRECTIONAL_BURST = NS + "DirectionalBurst.DirectionalBurst"
FX_DIRECTIONAL_BURST_LW = NS + "DirectionalBurstLightweight.DirectionalBurstLightweight"
FX_RADIAL_BURST = NS + "RadialBurst.RadialBurst"
FX_SIMPLE_EXPLOSION = NS + "SimpleExplosion.SimpleExplosion"
FX_FOUNTAIN_LW = NS + "FountainLightweight.FountainLightweight"

# Niagara Examples Pack(Fab, Content/NiagaraExamples — 2026-11-05 사용자가 추가). 색은 마법 색으로 입힌다(UGrimSpellVisualSet::TintNiagara).
# 완드 섬광은 엔진 기본 그대로 — 팩의 NS_Spark_Burst 는 흰 연기가 커서 캐릭터를 가렸다(화면 확인).
PACK = "/Game/NiagaraExamples/"
FX_ROCKET_TRAIL = PACK + "FX_Weapons/Trails/NS_RocketTrail.NS_RocketTrail"
FX_RIBBON_TRAIL = PACK + "FX_Weapons/Trails/NS_SimpleRibbonTrail.NS_SimpleRibbonTrail"
FX_EXPLOSION_SMALL = PACK + "FX_Explosions/NS_Explosion_Small.NS_Explosion_Small"
FX_DIRT_EXPLOSION_SMALL = PACK + "FX_Explosions/NS_Dirt_Explosion_Small.NS_Dirt_Explosion_Small"
FX_BUBBLE_BURST = PACK + "FX_Misc/NS_Bubble_Burst.NS_Bubble_Burst"

# 볼트 이펙트(사용자 참고 그림 2026-11-06 — 바늘 빛줄기 · 불티 · 고리). make_bolt_fx.py 가 만든다 — 그것부터 돌린다.
BOLT = "/Game/Grimoire/MagicFX/Bolt/Systems/"
FX_BOLT_CAST = BOLT + "NS_Bolt_Cast.NS_Bolt_Cast"
FX_BOLT_TRAIL = BOLT + "NS_Bolt_Trail.NS_Bolt_Trail"
FX_BOLT_IMPACT = BOLT + "NS_Bolt_Impact.NS_Bolt_Impact"
# 같은 빛 언어로 사양 파일에서 만든 것(make_spell_fx.py — art/fx/specs/spell/*.json, 2026-11-07 Q85 · Q86).
FX_BOLT_LAUNCH = BOLT + "NS_Bolt_Launch.NS_Bolt_Launch"
# 속성 덧그림(Q87 — art/fx/specs/spell/bolt_accent.json): 어둠 = 연기 가닥, 흙 = 돌가루 불티.
FX_BOLT_SMOKE = BOLT + "NS_Bolt_Smoke.NS_Bolt_Smoke"
FX_BOLT_DUST = BOLT + "NS_Bolt_Dust.NS_Bolt_Dust"
# Q192: 물 = 물방울 꼬리, 바람 = 흐린 줄무늬, 빛 = 밝은 바늘(같은 사양 파일).
FX_BOLT_DROPLET = BOLT + "NS_Bolt_Droplet.NS_Bolt_Droplet"
FX_BOLT_HAZE = BOLT + "NS_Bolt_Haze.NS_Bolt_Haze"
FX_BOLT_NEEDLE = BOLT + "NS_Bolt_Needle.NS_Bolt_Needle"
# Q298 「볼트 전체」(2026-12-02): 속성마다 몸통 · 터짐이 다른 볼트 틀 — Scripts/MagicFX/bolt_elements.py → make_spell_fx.py(GRIM_FX_SPEC=bolt_elements).
# 만들어진 속성만 그것으로 바꾸고, 아직 없으면 예전 공용 NS_Bolt_Trail · 덧그림 · NS_Bolt_Impact 그대로(el_fx).
BOLT_EL = "/Game/Grimoire/MagicFX/Bolt/Elements/"
FX_STREAM_TRAIL = "/Game/Grimoire/MagicFX/Stream/Systems/NS_Stream_Trail.NS_Stream_Trail"
FX_STREAM_IMPACT = "/Game/Grimoire/MagicFX/Stream/Systems/NS_Stream_Impact.NS_Stream_Impact"
FX_CONE_TRAIL = "/Game/Grimoire/MagicFX/Cone/Systems/NS_Cone_Trail.NS_Cone_Trail"
FX_CONE_IMPACT = "/Game/Grimoire/MagicFX/Cone/Systems/NS_Cone_Impact.NS_Cone_Impact"

# 엔진 기본 소리(임시).
SND_PING = "/Engine/EngineSounds/1kSineTonePing.1kSineTonePing"
SND_NOISE = "/Engine/EngineSounds/WhiteNoise.WhiteNoise"

ABP_TEMPLATE = "/Game/Characters/Mannequins/Anims/Unarmed/ABP_Unarmed"
ABP_GRIM = ANIM_DIR + "/ABP_GrimPlayer"

LOG = []
asset_tools = unreal.AssetToolsHelpers.get_asset_tools()
MEL = unreal.MaterialEditingLibrary
EAL = unreal.EditorAssetLibrary


def log(msg):
    LOG.append(str(msg))
    unreal.log("[MagicFX] " + str(msg))


def srgb(hex_color):
    """'#RRGGBB' → 선형 LinearColor (스펙의 속성색)."""
    h = hex_color.lstrip("#")
    out = []
    for i in (0, 2, 4):
        c = int(h[i:i + 2], 16) / 255.0
        out.append(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)
    return unreal.LinearColor(out[0], out[1], out[2], 1.0)


def load(path):
    obj = unreal.load_asset(path)
    if obj is None:
        log("!! 못 찾음: " + path)
    return obj


def get_or_create(name, folder, asset_class, factory):
    path = folder + "/" + name
    if EAL.does_asset_exist(path):
        return EAL.load_asset(path), False
    return asset_tools.create_asset(name, folder, asset_class, factory), True


# ---------------------------------------------------------------- 머티리얼

def fresh_material(name):
    mat, created = get_or_create(name, MAT_DIR, unreal.Material, unreal.MaterialFactoryNew())
    if not created:
        MEL.delete_all_material_expressions(mat)
    return mat


def vec_param(mat, name, value, x, y):
    e = MEL.create_material_expression(mat, unreal.MaterialExpressionVectorParameter, x, y)
    e.set_editor_property("parameter_name", name)
    e.set_editor_property("default_value", value)
    return e


def scalar_param(mat, name, value, x, y):
    e = MEL.create_material_expression(mat, unreal.MaterialExpressionScalarParameter, x, y)
    e.set_editor_property("parameter_name", name)
    e.set_editor_property("default_value", value)
    return e


def mul(mat, a, b, x, y, a_out="", b_out=""):
    e = MEL.create_material_expression(mat, unreal.MaterialExpressionMultiply, x, y)
    MEL.connect_material_expressions(a, a_out, e, "A")
    MEL.connect_material_expressions(b, b_out, e, "B")
    return e


def make_glow_material():
    """가산 · 무광. Emissive = Color × Glow × Opacity × lerp(1−Fresnel, Fresnel, RimMix)."""
    mat = fresh_material("M_GrimFX_Glow")
    mat.set_editor_property("blend_mode", unreal.BlendMode.BLEND_ADDITIVE)
    mat.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    mat.set_editor_property("two_sided", True)

    color = vec_param(mat, "Color", unreal.LinearColor(1, 1, 1, 1), -900, -200)
    glow = scalar_param(mat, "Glow", 6.0, -900, 0)
    opacity = scalar_param(mat, "Opacity", 1.0, -900, 120)
    rim = scalar_param(mat, "RimMix", 0.0, -900, 400)

    fresnel = MEL.create_material_expression(mat, unreal.MaterialExpressionFresnel, -900, 250)
    fresnel.set_editor_property("exponent", 2.0)
    inv = MEL.create_material_expression(mat, unreal.MaterialExpressionOneMinus, -700, 200)
    MEL.connect_material_expressions(fresnel, "", inv, "")
    shape = MEL.create_material_expression(mat, unreal.MaterialExpressionLinearInterpolate, -500, 250)
    MEL.connect_material_expressions(inv, "", shape, "A")
    MEL.connect_material_expressions(fresnel, "", shape, "B")
    MEL.connect_material_expressions(rim, "", shape, "Alpha")

    c1 = mul(mat, color, glow, -600, -150)
    c2 = mul(mat, c1, opacity, -400, -100)
    c3 = mul(mat, c2, shape, -200, 0)
    MEL.connect_material_property(c3, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    MEL.recompile_material(mat)
    EAL.save_loaded_asset(mat)
    log("머티리얼 " + mat.get_path_name())
    return mat


def make_book_material():
    """불투명. BaseColor = Color, Emissive = EmissiveColor × Glow (넘길 때 글자 면 발광)."""
    mat = fresh_material("M_GrimFX_Book")
    color = vec_param(mat, "Color", unreal.LinearColor(0.85, 0.76, 0.55, 1), -600, -200)
    emissive = vec_param(mat, "EmissiveColor", unreal.LinearColor(1.0, 0.8, 0.45, 1), -600, 0)
    glow = scalar_param(mat, "Glow", 0.0, -600, 200)
    rough = MEL.create_material_expression(mat, unreal.MaterialExpressionConstant, -300, 300)
    rough.set_editor_property("r", 0.8)
    e = mul(mat, emissive, glow, -300, 50)
    MEL.connect_material_property(color, "", unreal.MaterialProperty.MP_BASE_COLOR)
    MEL.connect_material_property(e, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    MEL.connect_material_property(rough, "", unreal.MaterialProperty.MP_ROUGHNESS)
    MEL.recompile_material(mat)
    EAL.save_loaded_asset(mat)
    log("머티리얼 " + mat.get_path_name())
    return mat


def make_decal_material():
    """지연 데칼 · 반투명. 둥근 자국: Opacity = saturate(1 − 2·|uv − 0.5|)^1.5 × Opacity × 데칼 수명 흐림."""
    mat = fresh_material("M_GrimFX_Decal")
    mat.set_editor_property("material_domain", unreal.MaterialDomain.MD_DEFERRED_DECAL)
    mat.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)

    color = vec_param(mat, "Color", unreal.LinearColor(0.02, 0.015, 0.01, 1), -700, -300)
    rough = scalar_param(mat, "Roughness", 0.9, -700, -100)
    opacity = scalar_param(mat, "Opacity", 0.85, -700, 450)

    uv = MEL.create_material_expression(mat, unreal.MaterialExpressionTextureCoordinate, -1300, 150)
    center = MEL.create_material_expression(mat, unreal.MaterialExpressionConstant2Vector, -1300, 280)
    center.set_editor_property("r", 0.5)
    center.set_editor_property("g", 0.5)
    dist = MEL.create_material_expression(mat, unreal.MaterialExpressionDistance, -1100, 200)
    MEL.connect_material_expressions(uv, "", dist, "A")
    MEL.connect_material_expressions(center, "", dist, "B")
    two = MEL.create_material_expression(mat, unreal.MaterialExpressionConstant, -1100, 320)
    two.set_editor_property("r", 2.0)
    scaled = mul(mat, dist, two, -950, 220)
    inv = MEL.create_material_expression(mat, unreal.MaterialExpressionOneMinus, -800, 220)
    MEL.connect_material_expressions(scaled, "", inv, "")
    sat = MEL.create_material_expression(mat, unreal.MaterialExpressionSaturate, -650, 220)
    MEL.connect_material_expressions(inv, "", sat, "")
    power = MEL.create_material_expression(mat, unreal.MaterialExpressionPower, -500, 220)
    power.set_editor_property("const_exponent", 1.5)
    MEL.connect_material_expressions(sat, "", power, "Base")
    masked = mul(mat, power, opacity, -350, 300)

    final = masked
    lifetime_class = getattr(unreal, "MaterialExpressionDecalLifetimeOpacity", None)
    if lifetime_class is not None:
        life = MEL.create_material_expression(mat, lifetime_class, -500, 450)
        final = mul(mat, masked, life, -200, 350)
    else:
        log("!! DecalLifetimeOpacity 노드 없음 — 자국이 흐려지지 않고 사라진다")

    MEL.connect_material_property(color, "", unreal.MaterialProperty.MP_BASE_COLOR)
    MEL.connect_material_property(rough, "", unreal.MaterialProperty.MP_ROUGHNESS)
    MEL.connect_material_property(final, "", unreal.MaterialProperty.MP_OPACITY)
    MEL.recompile_material(mat)
    EAL.save_loaded_asset(mat)
    log("머티리얼 " + mat.get_path_name())
    return mat


# ---------------------------------------------------------------- GameplayCue

def make_cue(name, parent):
    path = CUE_DIR + "/" + name
    if EAL.does_asset_exist(path):
        bp = EAL.load_asset(path)
    else:
        factory = unreal.BlueprintFactory()
        factory.set_editor_property("parent_class", parent.static_class())
        bp = asset_tools.create_asset(name, CUE_DIR, unreal.Blueprint, factory)
    unreal.BlueprintEditorLibrary.compile_blueprint(bp)
    EAL.save_loaded_asset(bp)
    cdo = unreal.get_default_object(unreal.EditorAssetLibrary.load_blueprint_class(path))
    log("큐 %s → 태그 %s" % (path, cdo.get_editor_property("gameplay_cue_tag")))
    return bp


# ---------------------------------------------------------------- 연출 묶음

def pulse(shape, start, end, lifetime, glow, rim=0.0, light=0.0, radius=300.0, light_offset=0.0):
    p = unreal.GrimFXPulseSpec()
    p.set_editor_property("shape", shape)
    p.set_editor_property("start_size", unreal.Vector(*start))
    p.set_editor_property("end_size", unreal.Vector(*end))
    p.set_editor_property("lifetime", lifetime)
    p.set_editor_property("glow", glow)
    p.set_editor_property("rim_mix", rim)
    p.set_editor_property("light_intensity", light)
    p.set_editor_property("light_radius", radius)
    p.set_editor_property("light_offset", light_offset)
    return p


def decal(material, color, roughness, opacity, size, lifetime, fade):
    d = unreal.GrimImpactDecalSpec()
    d.set_editor_property("material", material)
    d.set_editor_property("color", color)
    d.set_editor_property("roughness", roughness)
    d.set_editor_property("opacity", opacity)
    d.set_editor_property("size", size)
    d.set_editor_property("lifetime", lifetime)
    d.set_editor_property("fade_time", fade)
    return d


SHAPE = unreal.GrimFXPulseShape
NONE_PULSE = None  # 아래에서 pulse(SHAPE.NONE, ...) 로 채운다


def make_visual_set(name, values):
    factory = unreal.DataAssetFactory()
    factory.set_editor_property("data_asset_class", unreal.GrimMagicFXVisualSet.static_class())
    vs, _ = get_or_create(name, VS_DIR, unreal.GrimMagicFXVisualSet, factory)
    for key, value in values.items():
        vs.set_editor_property(key, value)
    EAL.save_loaded_asset(vs)
    log("연출 묶음 %s 색=%s 섬광=%s 몸통=%s 터짐=%s" % (
        vs.get_path_name(), vs.get_editor_property("element_color"),
        vs.get_editor_property("muzzle_flash"), vs.get_editor_property("trail"), vs.get_editor_property("impact")))
    return vs


def el_fx(element, part):
    """속성 볼트 틀 시스템 NS_BoltEl_<속성>_<Trail|Impact> — 없으면 None(부르는 쪽이 예전 것을 쓴다)."""
    path = "%sNS_BoltEl_%s_%s.NS_BoltEl_%s_%s" % (BOLT_EL, element, part, element, part)
    return unreal.load_asset(path) if EAL.does_asset_exist(path.rsplit(".", 1)[0]) else None


def bolt_cast(element):
    """속성 시전 섬광 NS_BoltEl_<속성>_Cast — 없으면 공용 NS_Bolt_Cast."""
    return el_fx(element, "Cast") or load(FX_BOLT_CAST)


def bolt_parts(element, accent=None):
    """(몸통, 덧그림, 터짐) — 속성 틀이 있으면 그것(덧그림은 틀 안에 들어 있어 없음), 없으면 예전 공용."""
    trail, impact = el_fx(element, "Trail"), el_fx(element, "Impact")
    if trail is not None and impact is not None:
        log("속성 볼트 틀 %s 연결" % element)
        return trail, None, impact
    return load(FX_BOLT_TRAIL), (load(accent) if accent else None), load(FX_BOLT_IMPACT)


def make_visual_sets(decal_mat):
    shake = unreal.GrimSpellCameraShake.static_class()
    ping = load(SND_PING)
    noise = load(SND_NOISE)
    off = pulse(SHAPE.NONE, (0, 0, 0), (0, 0, 0), 0.1, 0.0)
    no_decal = decal(None, unreal.LinearColor(0, 0, 0, 1), 0.9, 0.0, 60.0, 1.0, 0.0)

    # 불씨 — 주황 바늘 빛줄기 · 불티 · 고리 터짐 · 그을음. 튕기기(Bolt).
    make_visual_set("VS_Ember", {
        "element_color": srgb("#E0582B"),
        "cast_motion": unreal.GrimCastMotion.AUTO,
        "muzzle_flash": bolt_cast("Fire"),
        "trail": bolt_parts("Fire")[0],
        "trail_accent": bolt_parts("Fire")[1],
        "impact": bolt_parts("Fire")[2],
        "hide_projectile_mesh": True,
        # Q85 · Q110: 원격 시전자의 지연을 당긴 볼트만, 완드 끝부터 볼트 자리까지(맞을 곳이 가까우면 거기까지) 한 번 긋는다.
        "launch_streak": load(FX_BOLT_LAUNCH),
        "muzzle_flash_scale": 1.0,
        "trail_scale": 1.0,
        "impact_scale": 1.0,
        "one_shot_stop_seconds": 0.0,
        "cast_sound": ping, "cast_sound_volume": 0.12, "cast_sound_pitch": 1.6,
        "impact_sound": noise, "impact_sound_volume": 0.3, "impact_sound_pitch": 1.5, "impact_sound_duration": 0.15,
        "loop_sound": None,
        "camera_shake": shake, "camera_shake_scale": 1.0,
        # 구 펄스의 도형은 끈다 — 볼트 이펙트가 번쩍임 · 고리를 직접 그린다(참고 그림에 둥근 공은 없다).
        # 빛만 남긴다(Q101 — 밤에 불 마법 둘레가 확실히 밝게): 완드 섬광 10 cd · 터짐 25 cd(625 = 1 cd), 수명 동안 제곱으로 꺼진다.
        # 해가 10 lux 뿐이라 낮에도 1 m 안이 잠깐 밝아지는 정도. 모닥불은 120 cd(GrimElementalObject.cpp).
        "muzzle_pulse": pulse(SHAPE.NONE, (0, 0, 0), (0, 0, 0), 0.3, 0.0, light=6250.0, radius=700.0),
        "cast_wave": off,
        "impact_pulse": pulse(SHAPE.NONE, (0, 0, 0), (0, 0, 0), 0.6, 0.0, light=15625.0, radius=1000.0, light_offset=60.0),
        "impact_decal": decal(decal_mat, unreal.LinearColor(0.02, 0.015, 0.01, 1), 0.95, 0.9, 70.0, 12.0, 4.0),
        "stream_bead_count": 0,
    })

    # 물줄기 — 파랑. 볼트와 같은 빛 언어(Q86): 이어진 바늘 빛줄기 + 물방울 불티, 닿은 곳 물보라 · 고리 · 젖은 자국. 뻗고 유지(Stream).
    make_visual_set("VS_WaterJet", {
        "element_color": srgb("#3A7BD5"),
        "cast_motion": unreal.GrimCastMotion.AUTO,
        "muzzle_flash": load(FX_BOLT_CAST),
        "trail": load(FX_STREAM_TRAIL),
        "impact": load(FX_STREAM_IMPACT),
        "muzzle_flash_scale": 0.7,
        "trail_scale": 1.0,
        "impact_scale": 1.0,
        "one_shot_stop_seconds": 0.0,
        "cast_sound": ping, "cast_sound_volume": 0.08, "cast_sound_pitch": 0.8,
        "loop_sound": noise, "loop_sound_volume": 0.1, "loop_sound_pitch": 0.6,
        "impact_sound": noise, "impact_sound_volume": 0.2, "impact_sound_pitch": 1.0, "impact_sound_duration": 0.2,
        "camera_shake": shake, "camera_shake_scale": 0.6,
        # 구 펄스 · 구슬은 끈다 — 줄기 Niagara 가 빛줄기 · 물방울 · 물보라를 그린다.
        "muzzle_pulse": off,
        "cast_wave": off,
        "impact_pulse": off,
        "impact_decal": decal(decal_mat, unreal.LinearColor(0.01, 0.015, 0.03, 1), 0.1, 0.7, 90.0, 15.0, 6.0),
        "stream_bead_count": 0,
        "stream_bead_size": 7.0,
        "stream_bead_glow": 3.0,
        "stream_flight_time": 0.6,
        "stream_default_launch_speed": 1400.0,
        "stream_default_gravity_scale": 1.0,
    })

    # 미풍 — 연두. 볼트와 같은 빛 언어(Q86): 깃털 빛줄기 여러 가닥이 부채꼴로(원뿔 사거리 · 반각만큼) · 빛 티끌, 맞은 곳 바람 갈래 · 고리. 쓸기(Cone).
    make_visual_set("VS_Breeze", {
        "element_color": srgb("#7CC9A6"),
        "cast_motion": unreal.GrimCastMotion.AUTO,
        "muzzle_flash": load(FX_BOLT_CAST),
        "trail": load(FX_CONE_TRAIL),
        "impact": load(FX_CONE_IMPACT),
        "muzzle_flash_scale": 0.7,
        "trail_scale": 1.0,
        "impact_scale": 1.0,
        "one_shot_stop_seconds": 0.0,
        "cast_sound": ping, "cast_sound_volume": 0.08, "cast_sound_pitch": 0.5,
        "loop_sound": None,
        "impact_sound": noise, "impact_sound_volume": 0.25, "impact_sound_pitch": 0.7, "impact_sound_duration": 0.3,
        "camera_shake": shake, "camera_shake_scale": 0.8,
        # 원뿔 껍질 · 구 펄스는 끈다 — 부채꼴 깃털이 원뿔 범위를 보여 준다.
        "muzzle_pulse": off,
        "cast_wave": off,
        "impact_pulse": off,
        "impact_decal": no_decal,
        "stream_bead_count": 0,
    })

    # 기본 공격(R26, M2 갈래 K) — 순수 마력(무속성): 옅은 하늘빛 흰색 바늘 빛줄기 · 작은 터짐 · 자국 없음. 튕기기(Bolt).
    # 연타 리듬(0.3초)에 맞춰 책장 한 장을 0.15초에 넘긴다(spell-feel 「왼손 그리모어」).
    make_visual_set("VS_BasicAttack", {
        "element_color": srgb("#CFE3FF"),
        "cast_motion": unreal.GrimCastMotion.AUTO,
        "page_flip_duration": 0.15,
        "muzzle_flash": bolt_cast("Basic"),
        "trail": bolt_parts("Basic")[0],
        "trail_accent": bolt_parts("Basic")[1],
        "impact": bolt_parts("Basic")[2],
        "hide_projectile_mesh": True,
        # Q85 · Q110: 원격 시전자의 지연을 당긴 볼트만, 완드 끝부터 볼트 자리까지(맞을 곳이 가까우면 거기까지) 한 번 긋는다.
        "launch_streak": load(FX_BOLT_LAUNCH),
        "muzzle_flash_scale": 1.0 if el_fx("Basic", "Trail") else 0.8,   # 속성 틀은 DAY · 서클 사다리가 크기를 정한다
        "trail_scale": 1.0,
        "impact_scale": 1.0 if el_fx("Basic", "Impact") else 0.8,
        "cast_sound": ping, "cast_sound_volume": 0.06, "cast_sound_pitch": 2.0,
        "loop_sound": None,
        "impact_sound": noise, "impact_sound_volume": 0.15, "impact_sound_pitch": 2.0, "impact_sound_duration": 0.08,
        "camera_shake": shake, "camera_shake_scale": 0.4,
        "muzzle_pulse": off,
        "cast_wave": off,
        "impact_pulse": off,
        "impact_decal": no_decal,
        "stream_bead_count": 0,
    })

    # 속성 기본 볼트 묶음(Q87 · Q113): 정의에 묶음이 없는 볼트(파크툼 등)가 속성으로 고른다 — 불씨와 같은 NS_Bolt_* 에 색만 바꾸고,
    # 어둠은 연기 가닥 · 흙은 돌가루 불티를 덧그린다(TrailAccent). 빛 펄스는 불만 — 이 셋은 끈다. 색은 속성색 표(docs/spec/customization).
    def bolt_set(name, color, accent=None, impact_decal=no_decal, cast_pitch=1.6, impact_pitch=1.5, element=None):
        trail, trail_accent, impact = bolt_parts(element, accent) if element else (load(FX_BOLT_TRAIL), load(accent) if accent else None, load(FX_BOLT_IMPACT))
        make_visual_set(name, {
            "element_color": srgb(color),
            "cast_motion": unreal.GrimCastMotion.AUTO,
            "muzzle_flash": bolt_cast(element) if element else load(FX_BOLT_CAST),
            "trail": trail,
            "trail_accent": trail_accent,
            "impact": impact,
            "hide_projectile_mesh": True,
            "launch_streak": load(FX_BOLT_LAUNCH),
            # 속성 틀(NS_BoltEl_*)은 크기를 Engine.Owner.Scale 로 곱한다 — 크기는 DAY · 서클 사다리가 정하니 배율은 1
            "muzzle_flash_scale": 1.0 if trail_accent is None and element and el_fx(element, "Trail") else 0.9,
            "trail_scale": 1.0,
            "impact_scale": 1.0 if trail_accent is None and element and el_fx(element, "Impact") else 0.9,
            "one_shot_stop_seconds": 0.0,
            "cast_sound": ping, "cast_sound_volume": 0.1, "cast_sound_pitch": cast_pitch,
            "impact_sound": noise, "impact_sound_volume": 0.25, "impact_sound_pitch": impact_pitch, "impact_sound_duration": 0.12,
            "loop_sound": None,
            "camera_shake": shake, "camera_shake_scale": 0.8,
            "muzzle_pulse": off,
            "cast_wave": off,
            "impact_pulse": off,
            "impact_decal": impact_decal,
            "stream_bead_count": 0,
        })

    # 무속성 — 파크툼(계약) · 무속성 마법. 양피지빛 금색(파크툼 정의 색과 같은 쪽). 속성을 모를 때의 기본(FallbackVisualSet)도 이것.
    bolt_set("VS_Arcane", "#D9C68C", cast_pitch=1.3, impact_pitch=1.3, element="Arcane")
    # 땅 — 흙빛 + 떨어지는 돌가루 불티, 맞은 곳 흙 자국.
    bolt_set("VS_Earth", "#A0773F", accent=FX_BOLT_DUST,
             impact_decal=decal(decal_mat, unreal.LinearColor(0.035, 0.025, 0.012, 1), 0.95, 0.6, 70.0, 10.0, 4.0), cast_pitch=0.9, impact_pitch=0.8, element="Earth")
    # 어둠(흑마법 · 그림자술) — 보랏빛 + 뒤로 풀리는 연기 가닥.
    bolt_set("VS_Dark", "#6B4FA0", accent=FX_BOLT_SMOKE, cast_pitch=0.7, impact_pitch=0.6, element="Dark")
    # Q192(2026-11-30 — 「일단 제안대로 해봐」): 파크툼 아쿠아 · 벤투스가 단색 구로 날던 것을 볼트로, 빛도 무속성 대신 제 묶음.
    # 물 — 물빛 + 뒤로 떨어지는 물방울 꼬리, 맞은 곳 젖은 자국(물줄기와 같은 색 · 더 작게).
    bolt_set("VS_Water", "#3A7BD5", accent=FX_BOLT_DROPLET,
             impact_decal=decal(decal_mat, unreal.LinearColor(0.01, 0.015, 0.03, 1), 0.1, 0.6, 60.0, 10.0, 4.0), cast_pitch=1.4, impact_pitch=1.2, element="Water")
    # 바람 — 연둣빛 + 볼트 길 둘레의 흐린 줄무늬.
    bolt_set("VS_Wind", "#7CC9A6", accent=FX_BOLT_HAZE, cast_pitch=1.8, impact_pitch=1.7, element="Wind")
    # 빛 — 금빛 + 밝은 바늘 · 반짝임.
    bolt_set("VS_Light", "#F2D06B", accent=FX_BOLT_NEEDLE, cast_pitch=2.0, impact_pitch=1.9, element="Light")



# M6 갈래 C — 풀멘(빛 Beam) 연출 묶음과 마쿨라 저주 표지 큐. GRIM_FX_STEPS=lane_c 로 이것만 만든다(다른 묶음 · 큐는 그대로).
FX_BEAM_FULMEN = "/Game/Grimoire/MagicFX/Beam/Systems/NS_Beam_Fulmen.NS_Beam_Fulmen"


def make_lane_c():
    shake = unreal.GrimSpellCameraShake.static_class()
    ping = load(SND_PING)
    noise = load(SND_NOISE)
    off = pulse(SHAPE.NONE, (0, 0, 0), (0, 0, 0), 0.1, 0.0)
    no_decal = decal(None, unreal.LinearColor(0, 0, 0, 1), 0.9, 0.0, 60.0, 1.0, 0.0)
    _, _, impact = bolt_parts("Light", FX_BOLT_NEEDLE)
    # 풀멘 — 빛 속성색(금빛 #F2D06B, VS_Light 와 같음). 번개 줄기는 LaunchStreak(NS_Beam_Fulmen — Impact 큐가 Origin → 맞은 곳으로 긋는다).
    # 빨강 없음(적 공격 경고와 헷갈리지 않게). 밤에 둘레가 잠깐 밝게 — 터짐 빛만(불씨 터짐 25 cd 보다 조금 약하게).
    # 시전 동작은 FLICK 으로 못박는다 — AUTO 면 Beam 이 Sweep(원뿔과 같음)이 되어 시전 섬광이 Trail 을 완드 끝에 띄우는데,
    # 빛 볼트 Trail 은 투사체에 붙어 도는 고리라 멈추지 않고 남는다(12-07 화면에서 찾음). Beam 은 투사체가 없어 Trail 도 쓰지 않는다.
    make_visual_set("VS_Fulmen", {
        "element_color": srgb("#F2D06B"),
        "cast_motion": unreal.GrimCastMotion.FLICK,
        "muzzle_flash": bolt_cast("Light"),
        "trail": None,
        "trail_accent": None,
        "impact": impact,
        "hide_projectile_mesh": True,
        "launch_streak": load(FX_BEAM_FULMEN),
        "muzzle_flash_scale": 1.0,
        "trail_scale": 1.0,
        "impact_scale": 1.0,
        "one_shot_stop_seconds": 0.0,
        "cast_sound": ping, "cast_sound_volume": 0.12, "cast_sound_pitch": 2.2,
        "impact_sound": noise, "impact_sound_volume": 0.35, "impact_sound_pitch": 2.4, "impact_sound_duration": 0.1,
        "loop_sound": None,
        "camera_shake": shake, "camera_shake_scale": 1.0,
        "muzzle_pulse": pulse(SHAPE.NONE, (0, 0, 0), (0, 0, 0), 0.2, 0.0, light=6250.0, radius=700.0),
        "cast_wave": off,
        "impact_pulse": pulse(SHAPE.NONE, (0, 0, 0), (0, 0, 0), 0.35, 0.0, light=12500.0, radius=900.0, light_offset=60.0),
        "impact_decal": no_decal,
        "stream_bead_count": 0,
    })
    make_cue("GC_Magic_Curse", unreal.GrimCueNotify_Curse)


# ---------------------------------------------------------------- 애님

def make_anim_blueprint():
    if not EAL.does_asset_exist(ABP_GRIM):
        if not EAL.does_asset_exist(ABP_TEMPLATE):
            log("!! 템플릿 ABP 없음: " + ABP_TEMPLATE)
            return
        EAL.duplicate_asset(ABP_TEMPLATE, ABP_GRIM)
        log("복제 %s → %s" % (ABP_TEMPLATE, ABP_GRIM))
    bp = EAL.load_asset(ABP_GRIM)
    parent = unreal.GrimSpellPoseAnimInstance.static_class()
    unreal.BlueprintEditorLibrary.reparent_blueprint(bp, parent)
    unreal.BlueprintEditorLibrary.compile_blueprint(bp)
    EAL.save_loaded_asset(bp)
    cls = EAL.load_blueprint_class(ABP_GRIM)
    cdo = unreal.get_default_object(cls) if cls else None
    log("애님 BP %s 생성 클래스=%s 부모가 GrimSpellPoseAnimInstance=%s" % (
        ABP_GRIM, cls, isinstance(cdo, unreal.GrimSpellPoseAnimInstance)))


# ---------------------------------------------------------------- 실행

def main():
    for folder in (MAT_DIR, CUE_DIR, VS_DIR, ANIM_DIR):
        if not EAL.does_directory_exist(folder):
            EAL.make_directory(folder)

    # 일부만 다시 만들 때: 환경 변수 GRIM_FX_STEPS=visual_sets(쉼표로 여럿: materials · cues · visual_sets · lane_c · anim). 비우면 전부.
    steps = [s.strip() for s in os.environ.get("GRIM_FX_STEPS", "").split(",") if s.strip()]

    def want(step):
        return not steps or step in steps

    if want("materials"):
        make_glow_material()
        make_book_material()
        decal_mat = make_decal_material()
    else:
        decal_mat = load(MAT_DIR + "/M_GrimFX_Decal")

    if want("cues"):
        make_cue("GC_Spell_Cast", unreal.GrimCueNotify_SpellCast)
        make_cue("GC_Spell_Impact", unreal.GrimCueNotify_SpellImpact)
        make_cue("GC_Spell_Channel", unreal.GrimCueNotify_SpellChannel)

    if want("visual_sets"):
        make_visual_sets(decal_mat)
    if want("lane_c"):
        make_lane_c()
    if want("anim"):
        make_anim_blueprint()

    # 설정(DefaultGame.ini)이 이 에셋들을 가리키는지 — 설정 클래스는 파이썬에 노출되지 않아 이름으로 찾는다.
    try:
        settings = unreal.find_object(None, "/Script/Grimoire.Default__GrimMagicFXSettings")
        log("설정 DefaultVisualSets = %s" % settings.get_editor_property("default_visual_sets"))
        log("설정 GlowMaterial = %s" % settings.get_editor_property("glow_material"))
    except Exception as e:  # noqa: BLE001 — 확인용 출력일 뿐
        log("설정 확인 생략: %s" % e)

    out_dir = os.path.join(unreal.Paths.project_saved_dir(), "MagicFX")
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, "make_magicfx_assets.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(LOG))


main()
