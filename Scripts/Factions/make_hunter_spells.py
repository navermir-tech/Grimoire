# 사냥꾼 볼트 정의 셋(불 · 바람 · 어둠)의 DataAsset 을 만든다 / 고친다 (docs/systems/hunters 「시전」).
# 플레이어 마법(Scripts/Magic/make_spells.py)과 따로 둔다 — 사냥꾼 볼트는 스킬북 · 숙련도 · 마나와 상관없다.
# 피해 · 완드 빛 · 쉬는 시간은 Content/Grimoire/Data/Hunters.csv 가 정본이다. 여기 damage · cooldown 은 정의 칸을 채울 뿐이다.
# 사냥꾼 시전 어빌리티가 완드 빛(Hunters.csv CastWindup)을 따로 기다리므로 cast_windup 은 0 이다 — 시전 큐가 한 번 더 기다리지 않게.
# 연출 묶음(VisualSet)은 비워 둔다 — 볼트는 속성별 기본 묶음(DefaultBoltVisualSets: VS_Ember · VS_Wind · VS_Dark)을 쓴다.
#
# 실행: powershell -File Scripts\Factions\make_hunter_spells.ps1 (언리얼 문지기를 거쳐 커맨드릿으로 돌린다)

import unreal

SPELL_DIR = "/Game/Grimoire/Magic/Spells/Hunter"

# 볼트 속도는 플레이어(7500)보다 훨씬 느리게 — 2500 거리에서 1초 남짓이라 보고 옆으로 피할 수 있다. 따라오지 않는다(homing 0). 잠정.
SPELLS = [
    dict(
        asset="DA_HunterSpell_Fire",
        name="사냥꾼 불 볼트",
        description="사냥꾼이 쏘는 불 볼트. 느려서 보고 피할 수 있다.",
        spell_tag="Spell.Hunter.Fire",
        element="Element.Fire",
        stimulus=1.0,
        damage=8.0,
        bolt_speed=2200.0,
        radius=12.0,
        range=2600.0,
        color=unreal.LinearColor(0.88, 0.35, 0.17, 1.0),   # 불 #E0582B
    ),
    dict(
        asset="DA_HunterSpell_Wind",
        name="사냥꾼 바람 볼트",
        description="사냥꾼(추적자)이 불 볼트와 번갈아 쏘는 바람 볼트.",
        spell_tag="Spell.Hunter.Wind",
        element="Element.Wind",
        stimulus=1.0,
        damage=8.0,
        bolt_speed=2400.0,
        radius=12.0,
        range=2600.0,
        color=unreal.LinearColor(0.62, 0.85, 0.78, 1.0),   # 바람 옅은 청록
    ),
    dict(
        asset="DA_HunterSpell_Dark",
        name="사냥꾼 어둠 볼트",
        description="사냥꾼 대장이 쏘는 어둠 볼트.",
        spell_tag="Spell.Hunter.Dark",
        element="Element.Dark",
        stimulus=0.0,
        damage=14.0,
        bolt_speed=2600.0,
        radius=14.0,
        range=2300.0,
        color=unreal.LinearColor(0.54, 0.24, 0.78, 1.0),   # 어둠 #8A3CC8
    ),
]


def tag(name):
    result = unreal.GrimSpellDefinition.request_tag_by_name(name)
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
        spell = make_or_load(data["asset"])
        if spell is None:
            raise RuntimeError("에셋을 만들지 못함: " + data["asset"])

        stimulus = unreal.GrimElementalStimulus()
        stimulus.set_editor_property("element", tag(data["element"]))
        stimulus.set_editor_property("intensity", data["stimulus"])
        stimulus.set_editor_property("source", unreal.GrimStimulusSource.SPELL)

        spell.set_editor_property("display_name", unreal.Text(data["name"]))
        spell.set_editor_property("description", unreal.Text(data["description"]))
        spell.set_editor_property("spell_tag", tag(data["spell_tag"]))
        spell.set_editor_property("element", tag(data["element"]))
        spell.set_editor_property("circle", 1)
        spell.set_editor_property("mana_cost", 0.0)
        spell.set_editor_property("channel_mana_per_second", 0.0)
        spell.set_editor_property("cooldown", 0.0)
        spell.set_editor_property("cooldown_tag", tag("Cooldown.Spell.Hunter"))
        spell.set_editor_property("cast_windup", 0.0)
        spell.set_editor_property("channeled", False)
        spell.set_editor_property("delivery", unreal.GrimSpellDelivery.BOLT)
        spell.set_editor_property("radius", data["radius"])
        spell.set_editor_property("range", data["range"])
        spell.set_editor_property("bolt_speed", data["bolt_speed"])
        spell.set_editor_property("homing_strength", 0.0)
        spell.set_editor_property("damage", data["damage"])
        spell.set_editor_property("stimulus", stimulus)
        spell.set_editor_property("color", data["color"])
        spell.set_editor_property("tracks_proficiency", False)

        if not unreal.EditorAssetLibrary.save_loaded_asset(spell, only_if_is_dirty=False):
            raise RuntimeError("저장 실패: " + data["asset"])
        unreal.log("[make_hunter_spells] " + data["asset"] + " 저장")


main()
