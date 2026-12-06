# 시작 마법 3개(불씨 = Bolt · 물줄기 = Stream · 미풍 = Cone)와 스킬북 마법(이그니스 · 쿠라 · 라피스 · 풀멘 · 마쿨라)의 DataAsset 을 만든다 / 고친다 (docs/systems/spell-feel · magic).
# 이 스크립트가 수치의 정본이다 — 에셋을 에디터에서 고쳤다면 여기에도 옮긴다.
# 연출 묶음(VisualSet)은 연출 갈래(MagicFX)가 채운다 — 이 스크립트는 건드리지 않는다(있으면 그대로 둔다).
#
# 실행(에디터를 닫고, 저장소 루트에서):
#   & "C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe" "$PWD\Grimoire.uproject" `
#     -run=pythonscript -script="$PWD\Scripts\Magic\make_spells.py" -unattended -nop4 -nosplash -nullrhi

import os

import unreal

SPELL_DIR = "/Game/Grimoire/Magic/Spells"

# 수치는 spell-feel 「제안」값. 양초 규칙(바람 0.3~2.5 키움, 2.5 이상 꺼짐)에 맞춰 미풍은 거리별 세기:
# 1.5m 안 2.8(돌풍 — 끔) → 10m 0.6(키움). 시작점(완드 끝)에서 약 2.7m 안이면 2.5 를 넘는다.
SPELLS = [
    dict(
        asset="DA_Spell_Ember",
        name="플라미스",
        description="빠른 불꽃 화살을 쏜다. 양초 · 모닥불 · 마른 풀에 불을 붙인다.",
        spell_tag="Spell.Ember",
        element="Element.Fire",
        cooldown_tag="Cooldown.Spell.Ember",
        delivery=unreal.GrimSpellDelivery.BOLT,
        mana_cost=10.0,
        cooldown=0.6,
        cast_windup=0.1,
        radius=10.0,
        range=2500.0,
        damage=10.0,
        stimulus=1.0,
        color=unreal.LinearColor(0.88, 0.35, 0.17, 1.0),   # 불 #E0582B
        bolt_speed=7500.0,
        homing_strength=60.0,
    ),
    dict(
        asset="DA_Spell_WaterJet",
        name="아쿠엘",
        description="누르고 있는 동안 물줄기를 뿜는다. 불을 끄고 대상을 적신다.",
        spell_tag="Spell.WaterJet",
        element="Element.Water",
        cooldown_tag="Cooldown.Spell.WaterJet",
        delivery=unreal.GrimSpellDelivery.STREAM,
        channeled=True,
        mana_cost=2.0,
        channel_mana_per_second=10.0,
        cooldown=0.3,
        cast_windup=0.05,
        radius=15.0,
        range=1200.0,
        damage=4.0,
        stimulus=1.0,
        color=unreal.LinearColor(0.23, 0.48, 0.84, 1.0),   # 물 #3A7BD5
        stream_launch_speed=1400.0,
        stream_gravity_scale=1.0,
        stream_tick_interval=0.1,
        stream_segments=8,
        stream_splash_radius=40.0,
        stream_stimulus_interval=1.0,
    ),
    dict(
        asset="DA_Spell_Breeze",
        name="벤투스",
        description="바람을 원뿔로 쓸어 보낸다. 멀리서는 불꽃을 키우고, 바로 앞에서는 돌풍이 되어 끈다.",
        spell_tag="Spell.Breeze",
        element="Element.Wind",
        cooldown_tag="Cooldown.Spell.Breeze",
        delivery=unreal.GrimSpellDelivery.CONE,
        mana_cost=6.0,
        cooldown=0.8,
        cast_windup=0.1,
        radius=0.0,
        range=1000.0,
        damage=3.0,
        stimulus=1.0,
        color=unreal.LinearColor(0.49, 0.79, 0.65, 1.0),   # 바람 #7CC9A6
        cone_half_angle=30.0,
        cone_range=1000.0,
        cone_falloff=dict(near_distance=150.0, near_intensity=2.8, far_intensity=0.6, exponent=1.0),
    ),
    # M2 시험용 스킬북 마법(2서클) — 불씨를 Bolt 그대로 수치만 키웠다. 스킬북으로만 배운다(StartingSpells 에 없음).
    dict(
        asset="DA_Spell_Fireball",
        name="이그니스",
        description="화염 구체를 쏜다. 플라미스보다 느리지만 더 세게 태운다. 2서클 스킬북으로 배운다.",
        spell_tag="Spell.Fireball",
        element="Element.Fire",
        cooldown_tag="Cooldown.Spell.Fireball",
        delivery=unreal.GrimSpellDelivery.BOLT,
        circle=2,
        mana_cost=25.0,
        cooldown=2.0,
        cast_windup=0.15,
        radius=25.0,
        range=3000.0,
        damage=30.0,
        stimulus=2.0,
        color=unreal.LinearColor(1.0, 0.45, 0.1, 1.0),
        bolt_speed=5000.0,
        homing_strength=40.0,
    ),
    # 신성 3서클 쿠라(Q296 — 치료): 아군 하나(겨눈 다른 플레이어, 없으면 나)의 HP 를 조금 채우고 질병을 낫게 하며 출혈을 멎게 한다.
    # 날아가지 않는다(Ally). 연출은 이미 있는 빛 묶음 VS_Light(비어 있을 때만 넣는다 — 이펙트는 새로 만들지 않는다).
    dict(
        asset="DA_Spell_Cure",
        name="쿠라",
        description="아군 하나의 HP 를 조금 채우고 질병을 모두 낫게 하며 출혈을 멎게 한다. 겨눈 아군이 없으면 나에게. 3서클 스킬북으로 배운다.",
        spell_tag="Spell.Cure",
        element="Element.Light.Holy",
        cooldown_tag="Cooldown.Spell.Cure",
        delivery=unreal.GrimSpellDelivery.ALLY,
        circle=3,
        mana_cost=25.0,
        cooldown=6.0,
        cast_windup=0.1,
        radius=60.0,
        range=1500.0,
        damage=0.0,
        stimulus=0.0,
        color=unreal.LinearColor(1.0, 0.92, 0.6, 1.0),     # 신성 옅은 금빛
        ally_heal=15.0,
        ally_effects=[unreal.GrimCureDiseaseEffect.static_class(), unreal.GrimStopBleedingEffect.static_class()],
        default_visual_set="/Game/Grimoire/MagicFX/VisualSets/VS_Light",
    ),
    # 땅 1서클 라피스(M6 갈래 C): 포물선으로 던지는 돌덩이(Lob — 중력을 받는 투사체, 조준점에 떨어지게 각을 푼다).
    # 땅 자극 1.0 → 불붙은 것은 흙으로 덮여 꺼지고(Earth_Smother), 금 간 항아리 같은 깨지는 것은 부서진다(Fragile_BreakStone).
    # 연출은 이미 있는 땅 묶음 VS_Earth.
    dict(
        asset="DA_Spell_Lapis",
        name="라피스",
        description="돌덩이를 포물선으로 던진다. 깨지는 것을 부수고 불을 흙으로 덮어 끈다. 사서에게서 1서클 스킬북을 산다.",
        spell_tag="Spell.Lapis",
        element="Element.Earth",
        cooldown_tag="Cooldown.Spell.Lapis",
        delivery=unreal.GrimSpellDelivery.LOB,
        mana_cost=10.0,
        cooldown=1.0,
        cast_windup=0.1,
        radius=20.0,
        range=2500.0,
        damage=14.0,
        stimulus=1.0,
        color=unreal.LinearColor(0.6, 0.45, 0.25, 1.0),    # 땅 흙빛
        bolt_speed=1800.0,
        default_visual_set="/Game/Grimoire/MagicFX/VisualSets/VS_Earth",
    ),
    # 빛 3서클 풀멘(M6 갈래 C): 곧은 번개(Beam — 첫 대상에서 멈춘다). 젖은 대상(State.Wet)은 피해 ×1.5 + 0.5초 감전(마비),
    # 둘레 5m 안의 젖은 대상 둘까지 번개가 튄다(튄 피해 ×0.5). 3서클 승급 시험 보상. 연출 VS_Fulmen(금 · 흰 번개 — 빨강 없음).
    dict(
        asset="DA_Spell_Fulmen",
        name="풀멘",
        description="곧은 번개를 쏜다. 젖은 대상은 감전되어 잠깐 굳고, 둘레의 젖은 대상으로 번개가 튄다. 3서클 승급 시험에서 얻는다.",
        spell_tag="Spell.Fulmen",
        element="Element.Light",
        cooldown_tag="Cooldown.Spell.Fulmen",
        delivery=unreal.GrimSpellDelivery.BEAM,
        circle=3,
        mana_cost=30.0,
        cooldown=2.5,
        cast_windup=0.15,
        radius=20.0,
        range=2500.0,
        damage=32.0,
        stimulus=0.0,
        color=unreal.LinearColor(0.95, 0.82, 0.42, 1.0),   # 빛 금빛
        beam_max_targets=1,
        wet_shock_damage_scale=1.5,
        wet_shock_seconds=0.5,
        wet_chain_radius=500.0,
        wet_chain_max_targets=2,
        wet_chain_damage_scale=0.5,
        default_visual_set="/Game/Grimoire/MagicFX/VisualSets/VS_Fulmen",
    ),
    # 어둠 3서클 마쿨라(M6 갈래 C): 작은 피해(12 — 이그니스 30 의 절반 아래) + 10초 저주(Status.Cursed — 받는 피해 ×1.15,
    # 곱은 UGrimDamageExecution 한 곳). 사냥꾼 대장 · 유적에서 얻는다(HunterLoot.csv). 연출은 이미 있는 어둠 묶음 VS_Dark.
    dict(
        asset="DA_Spell_Macula",
        name="마쿨라",
        description="어둠의 얼룩을 쏜다. 맞은 대상은 10초 동안 받는 피해가 15 % 늘어난다. 3서클 스킬북으로 배운다.",
        spell_tag="Spell.Macula",
        element="Element.Dark",
        cooldown_tag="Cooldown.Spell.Macula",
        delivery=unreal.GrimSpellDelivery.BOLT,
        circle=3,
        mana_cost=25.0,
        cooldown=3.0,
        cast_windup=0.15,
        radius=20.0,
        range=2500.0,
        damage=12.0,
        stimulus=0.0,
        color=unreal.LinearColor(0.42, 0.31, 0.63, 1.0),   # 어둠 보라
        bolt_speed=5000.0,
        homing_strength=40.0,
        hit_effects=[unreal.GrimGE_Curse.static_class()],
        hit_effect_seconds=10.0,
        default_visual_set="/Game/Grimoire/MagicFX/VisualSets/VS_Dark",
    ),
]

# 일부만 다시 만들 때: 환경 변수 GRIM_SPELLS=DA_Spell_Fireball(쉼표로 여럿). 비우면 전부.
ONLY = [name.strip() for name in os.environ.get("GRIM_SPELLS", "").split(",") if name.strip()]

# 정의에 없는 키의 기본값(전달 방식마다 쓰지 않는 필드도 깨끗이 맞춘다)
DEFAULTS = dict(
    circle=1,
    channeled=False,
    channel_mana_per_second=0.0,
    cast_windup=0.0,
    bolt_speed=0.0,
    homing_strength=0.0,
    stream_launch_speed=0.0,
    stream_gravity_scale=1.0,
    stream_tick_interval=0.1,
    stream_segments=8,
    stream_splash_radius=0.0,
    stream_stimulus_interval=1.0,
    cone_half_angle=30.0,
    cone_range=0.0,
    cone_falloff=dict(near_distance=0.0, near_intensity=1.0, far_intensity=1.0, exponent=1.0),
    ally_heal=0.0,
    ally_effects=[],
    beam_max_targets=0,
    hit_effects=[],
    hit_effect_seconds=0.0,
    wet_shock_damage_scale=0.0,
    wet_shock_seconds=0.0,
    wet_chain_radius=0.0,
    wet_chain_max_targets=0,
    wet_chain_damage_scale=1.0,
    default_visual_set="",
)


def tag(name):
    result = unreal.GrimSpellDefinition.request_tag_by_name(name)
    # 없는 태그면 빈 태그가 온다 — 텍스트로 내보내 이름이 들어 있는지 본다.
    if name not in result.export_text():
        raise RuntimeError("GameplayTag 없음: " + name)
    return result


def make_or_load(asset_name):
    path = SPELL_DIR + "/" + asset_name
    if unreal.EditorAssetLibrary.does_asset_exist(path):
        return unreal.EditorAssetLibrary.load_asset(path)
    tools = unreal.AssetToolsHelpers.get_asset_tools()
    factory = unreal.DataAssetFactory()
    factory.set_editor_property("data_asset_class", unreal.GrimSpellDefinition)
    return tools.create_asset(asset_name, SPELL_DIR, unreal.GrimSpellDefinition, factory)


def main():
    unreal.EditorAssetLibrary.make_directory(SPELL_DIR)
    for data in SPELLS:
        if ONLY and data["asset"] not in ONLY:
            continue
        spell = make_or_load(data["asset"])
        if spell is None:
            raise RuntimeError("에셋을 만들지 못함: " + data["asset"])

        values = dict(DEFAULTS)
        values.update(data)

        stimulus = unreal.GrimElementalStimulus()
        stimulus.set_editor_property("element", tag(values["element"]))
        stimulus.set_editor_property("intensity", values["stimulus"])
        stimulus.set_editor_property("source", unreal.GrimStimulusSource.SPELL)

        falloff = unreal.GrimConeFalloff()
        for key, value in values["cone_falloff"].items():
            falloff.set_editor_property(key, value)

        spell.set_editor_property("display_name", unreal.Text(values["name"]))
        spell.set_editor_property("description", unreal.Text(values["description"]))
        spell.set_editor_property("spell_tag", tag(values["spell_tag"]))
        spell.set_editor_property("element", tag(values["element"]))
        spell.set_editor_property("circle", values["circle"])
        spell.set_editor_property("mana_cost", values["mana_cost"])
        spell.set_editor_property("channel_mana_per_second", values["channel_mana_per_second"])
        spell.set_editor_property("cooldown", values["cooldown"])
        spell.set_editor_property("cooldown_tag", tag(values["cooldown_tag"]))
        spell.set_editor_property("cast_windup", values["cast_windup"])
        spell.set_editor_property("channeled", values["channeled"])
        spell.set_editor_property("delivery", values["delivery"])
        spell.set_editor_property("radius", values["radius"])
        spell.set_editor_property("range", values["range"])
        spell.set_editor_property("bolt_speed", values["bolt_speed"])
        spell.set_editor_property("homing_strength", values["homing_strength"])
        spell.set_editor_property("stream_launch_speed", values["stream_launch_speed"])
        spell.set_editor_property("stream_gravity_scale", values["stream_gravity_scale"])
        spell.set_editor_property("stream_tick_interval", values["stream_tick_interval"])
        spell.set_editor_property("stream_segments", values["stream_segments"])
        spell.set_editor_property("stream_splash_radius", values["stream_splash_radius"])
        spell.set_editor_property("stream_stimulus_interval", values["stream_stimulus_interval"])
        spell.set_editor_property("cone_half_angle", values["cone_half_angle"])
        spell.set_editor_property("cone_range", values["cone_range"])
        spell.set_editor_property("cone_falloff", falloff)
        spell.set_editor_property("damage", values["damage"])
        spell.set_editor_property("stimulus", stimulus)
        spell.set_editor_property("color", values["color"])
        spell.set_editor_property("ally_heal", values["ally_heal"])
        spell.set_editor_property("ally_effects", values["ally_effects"])
        spell.set_editor_property("beam_max_targets", values["beam_max_targets"])
        spell.set_editor_property("hit_effects", values["hit_effects"])
        spell.set_editor_property("hit_effect_seconds", values["hit_effect_seconds"])
        for key in ("wet_shock_damage_scale", "wet_shock_seconds", "wet_chain_radius", "wet_chain_max_targets", "wet_chain_damage_scale"):
            spell.set_editor_property(key, values[key])
        # 연출 묶음은 연출 갈래 몫 — 비어 있을 때만 기본값(이미 있는 묶음)을 넣는다
        if values["default_visual_set"] and spell.get_editor_property("visual_set") is None:
            visual = unreal.load_asset(values["default_visual_set"])
            if visual is None:
                raise RuntimeError("연출 묶음 없음: " + values["default_visual_set"])
            spell.set_editor_property("visual_set", visual)

        if not unreal.EditorAssetLibrary.save_loaded_asset(spell, only_if_is_dirty=False):
            raise RuntimeError("저장 실패: " + values["asset"])
        unreal.log("[make_spells] " + values["asset"] + " 저장 (" + str(values["delivery"]) + ")")


main()
