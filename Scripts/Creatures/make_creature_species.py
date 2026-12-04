# M3 생물 3종(재칼로프 · 켈피 · 검은 개)의 종 정의 DA_Creature_* 를 만든다 / 고친다. 값은 이 스크립트가 정본이다(스펙 docs/spec/creatures 「M3 생물 3종」).
# 모델은 엔진 기본 도형 조합(몸 · 머리 · 다리 · 뿔 · 꼬리). 진짜 메시(REAL_MESH)가 있는 종은 그 메시 부위 하나로 바꾼다(아래 use_real_meshes).
# 색은 sRGB 16진수로 적고 선형으로 바꿔 넣는다(BasicShapeMaterial 의 Color 파라미터는 선형).
#
# 실행(에디터를 닫고, 저장소 루트에서):
#   & "C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe" "$PWD\Grimoire.uproject" -run=pythonscript -script="$PWD\Scripts\Creatures\make_creature_species.py" -unattended -nop4 -nosplash -nullrhi

import os

import unreal

SPECIES_DIR = "/Game/Grimoire/Creatures/Species"

Shape = unreal.GrimCreatureShape
Sex = unreal.GrimCreatureSexFilter


def tag(name):
    result = unreal.GrimCreatureSpecies.request_tag(name)
    if name not in result.export_text():
        raise RuntimeError("GameplayTag 없음: " + name)
    return result


def tags(*names):
    for n in names:
        tag(n)
    return unreal.GrimCreatureSpecies.make_tag_container(list(names))


def srgb(hex_text):
    """'#RRGGBB' → 선형 LinearColor"""
    h = hex_text.lstrip("#")
    def lin(c):
        c = c / 255.0
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    return unreal.LinearColor(lin(int(h[0:2], 16)), lin(int(h[2:4], 16)), lin(int(h[4:6], 16)), 1.0)


def palette(*hexes):
    return [srgb(h) for h in hexes]


def region(name, base, male=(), female=(), jitter=True):
    r = unreal.GrimCreatureColorRegion()
    r.set_editor_property("region_name", name)
    r.set_editor_property("base_palette", palette(*base))
    r.set_editor_property("male_palette", palette(*male))
    r.set_editor_property("female_palette", palette(*female))
    r.set_editor_property("jitter", jitter)
    return r


def part(name, shape, loc, scale, color, rot=(0.0, 0.0, 0.0), sex=Sex.ANY, visible_when_hidden=False):
    p = unreal.GrimCreatureBodyPart()
    p.set_editor_property("part_name", name)
    p.set_editor_property("shape", shape)
    p.set_editor_property("location", unreal.Vector(*loc))
    # rot = (pitch, yaw, roll)
    p.set_editor_property("rotation", unreal.Rotator(roll=rot[2], pitch=rot[0], yaw=rot[1]))
    p.set_editor_property("scale", unreal.Vector(*scale))
    p.set_editor_property("color_region", color)
    p.set_editor_property("sex", sex)
    p.set_editor_property("visible_when_hidden", visible_when_hidden)
    return p


def attack(name, element, damage, rng, cooldown, knockback, stimulus, weight=1.0):
    a = unreal.GrimCreatureAttack()
    a.set_editor_property("attack_name", name)
    a.set_editor_property("element", tag(element))
    a.set_editor_property("damage", damage)
    a.set_editor_property("range", rng)
    a.set_editor_property("cooldown", cooldown)
    a.set_editor_property("knockback", knockback)
    a.set_editor_property("stimulus_intensity", stimulus)
    a.set_editor_property("weight", weight)
    return a


def loot(item_id, min_count, max_count, chance):
    l = unreal.GrimCreatureLootEntry()
    l.set_editor_property("item_id", item_id)
    l.set_editor_property("min_count", min_count)
    l.set_editor_property("max_count", max_count)
    l.set_editor_property("chance", chance)
    return l


# ───────────────────────── 재칼로프 ─────────────────────────
# 소형 · 초식 · 겁 많음. 주 바람(뿔 돌진 넉백) · 부 풀(초원 · 밭 둘레, 풀씨를 먹고 퍼뜨린다). 낮, 무리 3~6. 캡슐 반지름 22 · 반높이 22.
JACKALOPE = dict(
    asset="DA_Creature_Jackalope",
    species_id="Jackalope",
    display_name="재칼로프",
    origin="북미 민담 — 사슴뿔 난 토끼",
    primary_element="Element.Wind",
    secondary_element="Element.Earth.Plant",
    size_class=unreal.GrimCreatureSizeClass.SMALL,
    ability_tags=["Creature.Ability.SeedSpread"],
    max_health=30.0, power=1.0, walk_speed=220.0, run_speed=650.0,
    temperament=unreal.GrimCreatureTemperament.TIMID,
    perception_radius=1400.0, aggro_radius=0.0, flee_health_ratio=0.0,
    attacks=[
        attack("뿔 돌진", "Element.Wind", 4.0, 90.0, 2.5, 500.0, 0.6, 2.0),
        attack("풀씨 뿌리기", "Element.Earth.Plant", 2.0, 150.0, 4.0, 0.0, 0.5, 1.0),
    ],
    diet=unreal.GrimCreatureDiet.HERBIVORE,
    activity=unreal.GrimCreatureActivity.DIURNAL,
    hide_outside_active_time=False, avoids_light=False,
    herd_size_min=3, herd_size_max=6,
    habitat_tags=["Habitat.Meadow", "Habitat.Field"],
    water_movement=unreal.GrimCreatureWaterMovement.SWIM,
    loot=[loot("JackalopeMeat", 1, 2, 1.0), loot("JackalopeFur", 1, 1, 0.7), loot("JackalopeAntler", 1, 1, 0.35)],
    color_regions=[
        region("털(등)", ["#8A6A4A", "#9C8263", "#6E5A48", "#B59B7A", "#7D7468", "#5B4636"]),
        region("배 · 꼬리", ["#E8DCC6", "#D9C9AE", "#F2EBDD", "#C9B89C"]),
        region("뿔", ["#CDBB9A", "#B8A47F", "#E0D3B8", "#A89270"], male=["#8E7652", "#7A6342", "#A0875F", "#6B563A"]),
        region("눈", ["#1C1410", "#2A1C12"], jitter=False),
    ],
    mutant_palette=palette("#F5F5F5", "#2B2B2B", "#A8C8E8", "#E8A8C0"),
    male_ratio=0.5, giant_chance=0.02,
    capsule_radius=22.0, capsule_half_height=22.0,
    body_parts=[
        part("몸", Shape.SPHERE, (0, 0, -2), (0.46, 0.28, 0.28), 0),
        part("배", Shape.SPHERE, (2, 0, -8), (0.36, 0.22, 0.17), 1),
        part("머리", Shape.SPHERE, (22, 0, 9), (0.2, 0.17, 0.17), 0),
        part("귀L", Shape.CUBE, (19, -5, 23), (0.03, 0.045, 0.16), 0, rot=(0, 0, -10)),
        part("귀R", Shape.CUBE, (19, 5, 23), (0.03, 0.045, 0.16), 0, rot=(0, 0, 10)),
        part("눈L", Shape.SPHERE, (30, -5, 12), (0.035, 0.035, 0.035), 3),
        part("눈R", Shape.SPHERE, (30, 5, 12), (0.035, 0.035, 0.035), 3),
        part("앞다리L", Shape.CUBE, (12, -7, -16), (0.06, 0.06, 0.13), 0),
        part("앞다리R", Shape.CUBE, (12, 7, -16), (0.06, 0.06, 0.13), 0),
        part("뒷다리L", Shape.CUBE, (-12, -9, -15), (0.13, 0.07, 0.14), 0),
        part("뒷다리R", Shape.CUBE, (-12, 9, -15), (0.13, 0.07, 0.14), 0),
        part("꼬리", Shape.SPHERE, (-25, 0, 3), (0.1, 0.1, 0.1), 1),
        # 수컷: 갈라진 큰 뿔 / 암컷: 작은 뿔 돌기(성별 부위)
        part("뿔L", Shape.CYLINDER, (20, -6, 27), (0.025, 0.025, 0.2), 2, rot=(0, 0, -25), sex=Sex.MALE_ONLY),
        part("뿔R", Shape.CYLINDER, (20, 6, 27), (0.025, 0.025, 0.2), 2, rot=(0, 0, 25), sex=Sex.MALE_ONLY),
        part("뿔가지L", Shape.CONE, (22, -10, 33), (0.04, 0.04, 0.08), 2, rot=(-30, 0, -10), sex=Sex.MALE_ONLY),
        part("뿔가지R", Shape.CONE, (22, 10, 33), (0.04, 0.04, 0.08), 2, rot=(-30, 0, 10), sex=Sex.MALE_ONLY),
        part("뿔돌기L", Shape.CONE, (21, -4, 20), (0.04, 0.04, 0.07), 2, sex=Sex.FEMALE_ONLY),
        part("뿔돌기R", Shape.CONE, (21, 4, 20), (0.04, 0.04, 0.07), 2, sex=Sex.FEMALE_ONLY),
    ],
    tameable=True, taming_circle=1, preferred_pact_element="Element.Wind", mountable=False,
)

# ───────────────────────── 켈피 ─────────────────────────
# 중형 · 초식 · 탈것 · 온순. 주 물(물을 뿜어 밀어내고 적신다) · 부 바람(개울 · 연못 가, 빠르게 달린다). 낮 · 해 질 녘, 물가 2~3. 캡슐 반지름 45 · 반높이 85.
KELPIE = dict(
    asset="DA_Creature_Kelpie",
    species_id="Kelpie",
    display_name="켈피",
    origin="스코틀랜드 민담 — 물가에 사는 물말",
    primary_element="Element.Water",
    secondary_element="Element.Wind",
    size_class=unreal.GrimCreatureSizeClass.MEDIUM,
    ability_tags=["Creature.Ability.WaterRun"],
    max_health=90.0, power=1.2, walk_speed=250.0, run_speed=900.0,
    temperament=unreal.GrimCreatureTemperament.DOCILE,
    perception_radius=1500.0, aggro_radius=0.0, flee_health_ratio=0.0,
    attacks=[
        attack("물 뿜기", "Element.Water", 8.0, 400.0, 3.0, 700.0, 1.0, 2.0),
        attack("돌풍 걷어차기", "Element.Wind", 6.0, 120.0, 2.0, 900.0, 0.8, 1.0),
    ],
    diet=unreal.GrimCreatureDiet.HERBIVORE,
    activity=unreal.GrimCreatureActivity.DAY_AND_DUSK,
    hide_outside_active_time=False, avoids_light=False,
    herd_size_min=2, herd_size_max=3,
    habitat_tags=["Habitat.Waterside"],
    water_movement=unreal.GrimCreatureWaterMovement.RUN_ON_SURFACE,
    # 고기는 안 됨(물에 녹는 몸 — 스펙 제안)
    # 책 확률 0.1 은 임시(Q400 「책 나누기」 — 켈피 전리품)
    loot=[loot("KelpieMane", 1, 2, 1.0), loot("KelpieWaterEssence", 1, 1, 0.5), loot("Skillbook_Pactum_Aqua", 1, 1, 0.1)],
    work_tags=["Creature.Work.Watering"],
    color_regions=[
        region("몸", ["#2F4A5C", "#3B5F6E", "#24343F", "#4C6B73", "#1E2A30", "#56707A"]),
        region("갈기", ["#2E4A3A", "#1F3329", "#3F5E4B", "#203038"], male=["#16261E", "#2A4A36", "#0F1A15", "#3A6248"]),
        region("발굽", ["#2A2A2A", "#3A3530", "#1E1E1E"]),
        region("눈", ["#9FD8E8", "#7CC2D8"], jitter=False),
    ],
    mutant_palette=palette("#E8F4F8", "#C8A040", "#7A2E5A", "#40C890"),
    male_ratio=0.5, giant_chance=0.02,
    capsule_radius=45.0, capsule_half_height=85.0,
    body_parts=[
        part("몸통", Shape.SPHERE, (0, 0, 5), (1.3, 0.52, 0.55), 0),
        part("목", Shape.CYLINDER, (52, 0, 42), (0.22, 0.22, 0.62), 0, rot=(-35, 0, 0)),
        part("머리", Shape.CUBE, (82, 0, 72), (0.46, 0.2, 0.24), 0, rot=(25, 0, 0)),
        part("눈L", Shape.SPHERE, (88, -10, 80), (0.05, 0.05, 0.05), 3),
        part("눈R", Shape.SPHERE, (88, 10, 80), (0.05, 0.05, 0.05), 3),
        part("앞다리L", Shape.CYLINDER, (42, -17, -45), (0.12, 0.12, 0.72), 0),
        part("앞다리R", Shape.CYLINDER, (42, 17, -45), (0.12, 0.12, 0.72), 0),
        part("뒷다리L", Shape.CYLINDER, (-42, -17, -45), (0.13, 0.13, 0.72), 0),
        part("뒷다리R", Shape.CYLINDER, (-42, 17, -45), (0.13, 0.13, 0.72), 0),
        part("발굽FL", Shape.CUBE, (44, -17, -82), (0.15, 0.14, 0.07), 2),
        part("발굽FR", Shape.CUBE, (44, 17, -82), (0.15, 0.14, 0.07), 2),
        part("발굽BL", Shape.CUBE, (-40, -17, -82), (0.15, 0.14, 0.07), 2),
        part("발굽BR", Shape.CUBE, (-40, 17, -82), (0.15, 0.14, 0.07), 2),
        part("꼬리", Shape.CONE, (-72, 0, 10), (0.16, 0.16, 0.6), 1, rot=(-150, 0, 0)),
        # 수컷: 길게 늘어진 해초 갈기 / 암컷: 짧은 갈기(성별 부위)
        part("갈기(긴)", Shape.CUBE, (44, 0, 58), (0.7, 0.06, 0.3), 1, rot=(-35, 0, 0), sex=Sex.MALE_ONLY),
        part("갈기(짧은)", Shape.CUBE, (48, 0, 58), (0.5, 0.05, 0.14), 1, rot=(-35, 0, 0), sex=Sex.FEMALE_ONLY),
    ],
    tameable=True, taming_circle=2, preferred_pact_element="Element.Water", mountable=True,
)

# ───────────────────────── 검은 개 ─────────────────────────
# 중형 · 육식 · 공격적. 주 그림자술(그림자에 숨었다가 덮친다) · 부 불(밤에만, 불씨 눈, 모닥불을 피한다). 밤, 혼자 또는 둘. 캡슐 반지름 35 · 반높이 45.
BLACK_DOG = dict(
    asset="DA_Creature_BlackDog",
    species_id="BlackDog",
    display_name="검은 개",
    origin="영국 민담 — 밤길에 나타나는 불타는 눈의 검은 개(블랙 독)",
    primary_element="Element.Dark.Shadow",
    secondary_element="Element.Fire",
    size_class=unreal.GrimCreatureSizeClass.MEDIUM,
    ability_tags=["Creature.Ability.ShadowStep"],
    max_health=70.0, power=1.4, walk_speed=150.0, run_speed=800.0,
    temperament=unreal.GrimCreatureTemperament.AGGRESSIVE,
    perception_radius=1500.0, aggro_radius=1000.0, flee_health_ratio=0.15,
    attacks=[
        attack("그림자 물기", "Element.Dark.Shadow", 9.0, 80.0, 1.6, 200.0, 0.6, 3.0),
        attack("불씨 눈빛", "Element.Fire", 6.0, 350.0, 4.0, 0.0, 1.0, 1.0),
    ],
    diet=unreal.GrimCreatureDiet.CARNIVORE,
    activity=unreal.GrimCreatureActivity.NOCTURNAL,
    hide_outside_active_time=True, avoids_light=True,
    herd_size_min=1, herd_size_max=2,
    habitat_tags=["Habitat.Road", "Habitat.Meadow"],
    water_movement=unreal.GrimCreatureWaterMovement.SWIM,
    loot=[loot("BlackDogHide", 1, 1, 1.0), loot("BlackDogFang", 1, 2, 0.6)],
    color_regions=[
        region("털", ["#141214", "#1C1A1E", "#0C0B0D", "#221E1C", "#18161A"]),
        region("눈(불씨)", ["#FF7A1A", "#FF4A10", "#FFB030", "#E83A0A"]),
        region("목털", ["#1A1618", "#26201E", "#100E10"], male=["#2E2420", "#1E1814", "#3A2C24"]),
        region("발", ["#0E0D0E", "#1A1716", "#24201C"]),
    ],
    mutant_palette=palette("#D8D8E0", "#5A1A10", "#2A3A6A", "#6AE8FF"),
    male_ratio=0.5, giant_chance=0.02,
    capsule_radius=35.0, capsule_half_height=45.0,
    body_parts=[
        part("몸통", Shape.SPHERE, (0, 0, 2), (0.95, 0.38, 0.4), 0),
        part("가슴", Shape.SPHERE, (30, 0, 8), (0.42, 0.36, 0.42), 0),
        part("머리", Shape.CUBE, (52, 0, 28), (0.32, 0.24, 0.24), 0),
        part("주둥이", Shape.CUBE, (70, 0, 22), (0.2, 0.14, 0.12), 0),
        part("귀L", Shape.CONE, (46, -9, 44), (0.08, 0.06, 0.14), 0),
        part("귀R", Shape.CONE, (46, 9, 44), (0.08, 0.06, 0.14), 0),
        # 불씨 눈 — 그림자 걸음 중에도 보인다
        part("눈L", Shape.SPHERE, (64, -7, 32), (0.05, 0.05, 0.05), 1, visible_when_hidden=True),
        part("눈R", Shape.SPHERE, (64, 7, 32), (0.05, 0.05, 0.05), 1, visible_when_hidden=True),
        part("앞다리L", Shape.CYLINDER, (30, -12, -26), (0.1, 0.1, 0.4), 0),
        part("앞다리R", Shape.CYLINDER, (30, 12, -26), (0.1, 0.1, 0.4), 0),
        part("뒷다리L", Shape.CYLINDER, (-32, -12, -26), (0.11, 0.11, 0.4), 0),
        part("뒷다리R", Shape.CYLINDER, (-32, 12, -26), (0.11, 0.11, 0.4), 0),
        part("발FL", Shape.SPHERE, (32, -12, -43), (0.1, 0.09, 0.05), 3),
        part("발FR", Shape.SPHERE, (32, 12, -43), (0.1, 0.09, 0.05), 3),
        part("발BL", Shape.SPHERE, (-30, -12, -43), (0.1, 0.09, 0.05), 3),
        part("발BR", Shape.SPHERE, (-30, 12, -43), (0.1, 0.09, 0.05), 3),
        part("꼬리", Shape.CYLINDER, (-55, 0, 14), (0.06, 0.06, 0.45), 0, rot=(-60, 0, 0)),
        # 수컷: 덥수룩한 목털 / 암컷: 가는 목털(성별 부위)
        part("목털(큰)", Shape.SPHERE, (38, 0, 22), (0.42, 0.44, 0.36), 2, sex=Sex.MALE_ONLY),
        part("목털(작은)", Shape.SPHERE, (38, 0, 20), (0.3, 0.34, 0.24), 2, sex=Sex.FEMALE_ONLY),
    ],
    tameable=True, taming_circle=3, preferred_pact_element="Element.Dark.Shadow", mountable=False,
)

# ───────────────────────── 맨드레이크 ─────────────────────────
# 식물성 마법 생물(Q210 — docs/spec/creature-behaviors). 소형 · 겁 많음. 주 풀(뽑으면 지르는 비명은 풀의 마력) · 부 땅(축축한 흙에 묻혀 산다).
# 묻혀 있다가 맞으면 튀어나와 비명(4 m · 2초 기절) → 도망 → 30초 조용하면 다시 묻힘. 비 온 뒤 많이(마른 날 상한 1/3).
# 길들이면 손재주(농사) 일꾼(작업 보드 M5), 쓰러뜨리면 약재. 몸은 3D 세션 메시(REAL_MESH — 없으면 아래 기본 도형). 키 0.4 m.
MANDRAKE = dict(
    asset="DA_Creature_Mandrake",
    species_id="Mandrake",
    display_name="맨드레이크",
    origin="유럽 전승 — 사람 모양 뿌리, 뽑히면 비명을 지른다",
    primary_element="Element.Earth.Plant",
    secondary_element="Element.Earth",
    size_class=unreal.GrimCreatureSizeClass.SMALL,
    ability_tags=["Creature.Ability.Burrow"],
    max_health=28.0, power=0.8, walk_speed=160.0, run_speed=520.0,
    temperament=unreal.GrimCreatureTemperament.TIMID,
    perception_radius=900.0, aggro_radius=0.0, flee_health_ratio=0.0,
    attacks=[
        attack("뿌리 할퀴기", "Element.Earth.Plant", 3.0, 70.0, 1.4, 150.0, 0.5, 1.0),
        attack("흙 뿌리기", "Element.Earth", 2.0, 250.0, 3.0, 0.0, 0.5, 0.5),
    ],
    diet=unreal.GrimCreatureDiet.MANAVORE,
    activity=unreal.GrimCreatureActivity.DIURNAL,
    hide_outside_active_time=False, avoids_light=False,
    herd_size_min=1, herd_size_max=2,
    habitat_tags=["Habitat.MoistSoil", "Habitat.Field", "Habitat.Waterside"],
    water_movement=unreal.GrimCreatureWaterMovement.SWIM,
    loot=[loot("MandrakeRoot", 1, 2, 1.0), loot("MandrakeLeaf", 1, 1, 0.6)],
    color_regions=[
        region("뿌리 껍질", ["#C9A46A", "#B98F57", "#D4B07A", "#A97E4A"]),
        region("잎", ["#4E8F3A", "#5FA84A", "#3F7A30", "#6FB050"], male=["#3F8A3A", "#2F7A2E"], female=["#6FB050", "#88C060"]),
        region("눈 · 옹이", ["#3A2A1A", "#2A1E12", "#4A3420"]),
    ],
    mutant_palette=palette("#E8D8C0", "#8A3A6A", "#5AB8D0"),
    male_ratio=0.5, giant_chance=0.02,
    capsule_radius=14.0, capsule_half_height=20.0,
    body_parts=[
        part("몸(뿌리)", Shape.CYLINDER, (0, 0, -2), (0.18, 0.16, 0.26), 0),
        part("머리", Shape.SPHERE, (0, 0, 14), (0.16, 0.15, 0.15), 0),
        part("눈L", Shape.SPHERE, (7, -3, 15), (0.03, 0.03, 0.03), 2),
        part("눈R", Shape.SPHERE, (7, 3, 15), (0.03, 0.03, 0.03), 2),
        part("팔L", Shape.CYLINDER, (0, -10, 0), (0.04, 0.04, 0.16), 0, rot=(0, 0, 30)),
        part("팔R", Shape.CYLINDER, (0, 10, 0), (0.04, 0.04, 0.16), 0, rot=(0, 0, -30)),
        part("다리L", Shape.CYLINDER, (0, -4, -16), (0.05, 0.05, 0.12), 0),
        part("다리R", Shape.CYLINDER, (0, 4, -16), (0.05, 0.05, 0.12), 0),
        # 잎 다발(묻혔을 때 땅 위에 남는 것)
        part("잎1", Shape.CONE, (0, 0, 28), (0.08, 0.08, 0.2), 1),
        part("잎2", Shape.CONE, (2, -5, 26), (0.07, 0.07, 0.18), 1, rot=(0, 0, -25)),
        part("잎3", Shape.CONE, (2, 5, 26), (0.07, 0.07, 0.18), 1, rot=(0, 0, 25)),
        part("잎(큰)", Shape.CONE, (-3, 0, 30), (0.09, 0.09, 0.24), 1, rot=(-20, 0, 0), sex=Sex.MALE_ONLY),
    ],
    tameable=True, taming_circle=2, preferred_pact_element="Element.Earth", mountable=False,
    # Q300: 비명은 생물 · 마법사 모두 기절. Q301 · Q312: 10초 동안 맞지도 때리지도 않고 12 m 안에 위협이 없으면 전투 끝 → 30초 뒤 다시 묻힘
    burrow=dict(enabled=True, sink_ratio=0.78, emerge_seconds=0.6, scream_radius=400.0, stun_seconds=2.0, rebury_calm_seconds=30.0,
                stun_creatures=True),
    # 「전투 끝」 판정(Q312 · Q338)은 종 데이터 칸(UGrimCreatureSpecies::CombatQuietSeconds · CombatClearRadius — BurrowTuning 에는 없음)이지만
    # 맨드레이크는 덮어쓰지 않고 공용 값(10 초 조용 · 12 m 비움 — GrimCombatSettings)을 쓴다 → 넣지 않음(0 = 공용). 시험 Grimoire.Creatures.Behavior.Assets
    work_tags=["Creature.Work.Handiwork.Farming"],
    dry_cap_scale=0.34,
)

# ───────────────────────── 어인 세이렌 ─────────────────────────
# 3번 지역(폭풍 해안) 종 — 오픈 베타는 탑 곶 남서쪽 바닷가에 미리 옮겨 둔다(Q303). 중형 · 경계(Docile + 경고 울음).
# 말하지 않는다 — 노래 · 울음만(Q211). 물 밖에서는 허리 높이에 떠서 꼬리를 물결치며 공중을 헤엄친다(팰월드 수상 팰 조사 — docs/spec/palworld-water-pals).
# 주 바람(울음 파동 · 노래 — 소리는 공기의 마법) · 부 물(바닷가에 산다, 물 뿜기). 몸길이 2.4 m 중 꼬리 2/3. 메시 없음 — 기본 도형.
SIREN = dict(
    asset="DA_Creature_Siren",
    species_id="Siren",
    display_name="세이렌",
    origin="그리스 신화 — 노래로 뱃사람을 홀리는 존재(사람 아닌 얼굴의 어인으로 각색)",
    primary_element="Element.Wind",
    secondary_element="Element.Water",
    size_class=unreal.GrimCreatureSizeClass.MEDIUM,
    ability_tags=["Creature.Ability.LureSong"],
    max_health=85.0, power=1.2, walk_speed=230.0, run_speed=620.0,
    temperament=unreal.GrimCreatureTemperament.DOCILE,
    perception_radius=1400.0, aggro_radius=0.0, flee_health_ratio=0.2,
    attacks=[
        attack("울음 파동", "Element.Wind", 7.0, 400.0, 3.0, 600.0, 0.8, 1.0),
        attack("물 뿜기", "Element.Water", 8.0, 600.0, 4.0, 300.0, 1.0, 1.0),
    ],
    diet=unreal.GrimCreatureDiet.CARNIVORE,
    activity=unreal.GrimCreatureActivity.DAY_AND_DUSK,
    hide_outside_active_time=False, avoids_light=False,
    herd_size_min=1, herd_size_max=2,
    habitat_tags=["Habitat.Coast", "Habitat.Waterside"],
    water_movement=unreal.GrimCreatureWaterMovement.SWIM,
    loot=[loot("SirenScale", 1, 3, 0.8)],
    color_regions=[
        region("비늘", ["#2E6F8E", "#3A7BD5", "#2F8A8A", "#2C5C7A", "#357F9E"]),
        region("피부", ["#D9E4E6", "#C7D8DC", "#E2E8E4", "#CFDCD8"]),
        region("지느러미", ["#7CC9A6", "#5FB8C9", "#8ED1C2"], male=["#4FD8C0", "#6FE0E8", "#3FC4A0"], female=["#9CD8C8", "#B0E0D8"]),
        region("눈", ["#E8F6FF", "#BFE8FF", "#F2E6A0"]),
    ],
    mutant_palette=palette("#E0B0D8", "#F0F0F0", "#203050", "#E8C060"),
    male_ratio=0.5, giant_chance=0.02,
    capsule_radius=35.0, capsule_half_height=55.0,
    body_parts=[
        # 상체 — 앞으로 조금 기울여 헤엄치는 자세
        part("몸통", Shape.SPHERE, (18, 0, 18), (0.46, 0.38, 0.62), 0, rot=(-20, 0, 0)),
        part("배", Shape.SPHERE, (28, 0, 10), (0.34, 0.3, 0.4), 1, rot=(-20, 0, 0)),
        part("머리", Shape.SPHERE, (40, 0, 60), (0.3, 0.27, 0.33), 1),
        part("눈L", Shape.SPHERE, (54, -8, 64), (0.06, 0.06, 0.07), 3),
        part("눈R", Shape.SPHERE, (54, 8, 64), (0.06, 0.06, 0.07), 3),
        part("지느러미 귀L", Shape.CONE, (38, -15, 66), (0.1, 0.03, 0.16), 2, rot=(0, 0, -60)),
        part("지느러미 귀R", Shape.CONE, (38, 15, 66), (0.1, 0.03, 0.16), 2, rot=(0, 0, 60)),
        part("볏(큰)", Shape.CONE, (28, 0, 88), (0.14, 0.04, 0.34), 2, rot=(-40, 0, 0), sex=Sex.MALE_ONLY),
        part("볏(작은)", Shape.CONE, (30, 0, 84), (0.1, 0.03, 0.24), 2, rot=(-40, 0, 0), sex=Sex.FEMALE_ONLY),
        part("팔L", Shape.CYLINDER, (32, -24, 26), (0.07, 0.07, 0.38), 1, rot=(35, 0, -10)),
        part("팔R", Shape.CYLINDER, (32, 24, 26), (0.07, 0.07, 0.38), 1, rot=(35, 0, 10)),
        # 꼬리 — 뒤로 갈수록 가늘다(몸 뒤쪽 부위는 꼬리 물결로 옆으로 흔들린다)
        part("꼬리1", Shape.SPHERE, (-20, 0, -8), (0.5, 0.34, 0.36), 0),
        part("꼬리2", Shape.SPHERE, (-60, 0, -16), (0.46, 0.3, 0.3), 0),
        part("꼬리3", Shape.SPHERE, (-100, 0, -20), (0.42, 0.25, 0.25), 0),
        part("꼬리4", Shape.SPHERE, (-140, 0, -20), (0.38, 0.2, 0.2), 0),
        part("꼬리5", Shape.SPHERE, (-175, 0, -18), (0.32, 0.15, 0.15), 0),
        part("등지느러미", Shape.CUBE, (-60, 0, 2), (0.6, 0.02, 0.16), 2),
        part("꼬리지느러미", Shape.CONE, (-205, 0, -16), (0.1, 0.34, 0.45), 2, rot=(90, 0, 0)),
    ],
    tameable=True, taming_circle=4, preferred_pact_element="Element.Wind", mountable=False,
    hover=dict(enabled=True, height=80.0, correction_rate=4.0, bob_amplitude=8.0, bob_period=2.4, tail_wave_amplitude=14.0, tail_wave_period=1.3, tail_wave_length=140.0),
    # Q302: 노래 끝 = 혼란(3초 · 젖으면 1.5배 · 걸음 ×0.6 — 비틀거림 세기 · 주기는 공통 ini Behavior.ConfuseStagger*)
    song=dict(enabled=True, radius=1000.0, sing_seconds=3.0, confuse_seconds=3.0, wet_confuse_scale=1.5, confuse_move_scale=0.6,
              hold_creature_seconds=3.0, cooldown=15.0, trigger_range=900.0),
    # Q304: 거점 안이면 거점 영역, 아니면 집 둘레 15 m. 주인이 그 안에서 맞으면 10초 동안 때린 상대를 노린다
    watch=dict(warn_radius=700.0, warn_cry_interval=6.0, guard_radius=1500.0, guard_alert_cooldown=30.0, owner_hurt_memory_seconds=10.0),
    work_tags=["Creature.Work.Guard"],
)

# ───────────────────────── 번개매 ─────────────────────────
# 3번 지역의 큰 매(Q382 ① — docs/spec/creature-roster). 날개 폭 5 m. 주 빛(깃의 번개) · 부 바람(날갯짓). 낮, 혼자.
# 지금은 「보고 나는 것」까지: 떠오름 → 돌아다님 → 내려앉음 → 땅에서 쉼 · 걷기(flight). 공격이 비어 있어 먼저 덤비지 않고, 맞으면 떠서 달아난다.
# 싸움 · 사냥 · 비행 탈것 · 서식지 · 전리품(번개 깃 — 아이템이 아직 없다) · 고유 능력은 나중.
THUNDER_HAWK = dict(
    asset="DA_Creature_ThunderHawk",
    species_id="ThunderHawk",
    display_name="번개매",
    origin="창작 — 천둥새(북미 원주민 전승)의 혈통을 이은 큰 매",
    primary_element="Element.Light",
    secondary_element="Element.Wind",
    size_class=unreal.GrimCreatureSizeClass.LARGE,
    ability_tags=[],
    # 걷기 188 = 걷기 동작의 땅 속도(디딘 발가락 속도) → 재생 배율 1
    max_health=220.0, power=1.8, walk_speed=188.0, run_speed=370.0,
    temperament=unreal.GrimCreatureTemperament.AGGRESSIVE,
    perception_radius=2000.0, aggro_radius=0.0, flee_health_ratio=0.2,
    attacks=[],
    diet=unreal.GrimCreatureDiet.CARNIVORE,
    activity=unreal.GrimCreatureActivity.DIURNAL,
    hide_outside_active_time=False, avoids_light=False,
    herd_size_min=1, herd_size_max=1,
    habitat_tags=["Habitat.Coast"],
    water_movement=unreal.GrimCreatureWaterMovement.SWIM,
    loot=[],
    color_regions=[
        region("깃", ["#5A4632", "#6B5238", "#4A3A2C", "#7A6244"]),
        region("번개 무늬", ["#F2D060", "#E8C040", "#F8E090"]),
        region("눈", ["#F0C030", "#E8A820"], jitter=False),
    ],
    mutant_palette=palette("#F0F0F5", "#2A2E40", "#7AB8F0"),
    male_ratio=0.5, giant_chance=0.02,
    # 몸통만 감싼다(접은 날개 폭 2.1 m · 키 3.1 m) — 편 날개는 판정이 없다
    capsule_radius=70.0, capsule_half_height=130.0,
    body_parts=[
        part("몸통", Shape.SPHERE, (0, 0, 10), (1.5, 0.9, 1.1), 0),
        part("머리", Shape.SPHERE, (70, 0, 85), (0.5, 0.45, 0.5), 0),
        part("부리", Shape.CONE, (100, 0, 82), (0.16, 0.16, 0.3), 1, rot=(-100, 0, 0)),
        part("날개L", Shape.CUBE, (-10, -70, 25), (1.0, 0.12, 0.8), 1),
        part("날개R", Shape.CUBE, (-10, 70, 25), (1.0, 0.12, 0.8), 1),
        part("다리L", Shape.CYLINDER, (0, -25, -85), (0.14, 0.14, 0.9), 0),
        part("다리R", Shape.CYLINDER, (0, 25, -85), (0.14, 0.14, 0.9), 0),
    ],
    tameable=True, taming_circle=7, preferred_pact_element="Element.Light", mountable=False,
    # 값의 뜻 · 기본값은 FGrimCreatureFlightTuning(GrimCreatureFlight.h)
    flight=dict(enabled=True, cruise_height=750.0, fly_speed=700.0, slow_speed=220.0, climb_speed=260.0, descend_speed=260.0, touchdown_speed=45.0,
                height_rate=1.2, turn_degrees_per_second=80.0, wander_radius=2500.0, goal_radius=600.0, approach_slope=0.45,
                ground_seconds=unreal.Vector2D(10.0, 20.0), air_seconds=unreal.Vector2D(18.0, 30.0), stuck_seconds=25.0),
)

# ───────────────────────── 흙닭 에르트헨 ─────────────────────────
# 1번 지역(마법탑 · 온난 지대) 종(Q386 — 로스터: 소형 키 0.6 m · 온순 · 경보 · 밭 / 탑 둘레 · 낮 · 흔함). 날지 않는 새 — 비행(flight)은 꺼 둔다.
# 주 땅(머리 위에 뜬 돌 셋 · 돌 비늘) · 부 풀(밭에서 씨 · 벌레를 쫀다). 공격이 없어 맞으면 달아난다(달리기 동작).
# 경보 = 야생 경고 울음(watch.warn_radius — 가까이 오면 울고 그만큼 물러난다). 길들인 뒤의 「밤 습격 전에 운다」 · 알(목축) · 전리품은 아직 없다
# (아이템 · 거점 습격 쪽이 먼저 — docs/systems/creatures 「흙닭 에르트헨」).
ERDHENNE = dict(
    asset="DA_Creature_Erdhenne",
    species_id="Erdhenne",
    display_name="흙닭 에르트헨",
    origin="창작 — 독일어 Erde(흙) + Henne(암탉). 머리 위에 작은 돌을 띄우고 다니는 밭의 닭",
    primary_element="Element.Earth",
    secondary_element="Element.Earth.Plant",
    size_class=unreal.GrimCreatureSizeClass.SMALL,
    ability_tags=[],
    # 걷기 36 = 걷기 동작의 땅 속도(디딘 발 속도 — 쪼며 어슬렁), 달리기 180 = 달리기 동작의 땅 속도 → 둘 다 재생 배율 1
    max_health=20.0, power=0.5, walk_speed=36.0, run_speed=180.0,
    temperament=unreal.GrimCreatureTemperament.DOCILE,
    perception_radius=1000.0, aggro_radius=0.0, flee_health_ratio=0.0,
    attacks=[],
    diet=unreal.GrimCreatureDiet.HERBIVORE,
    activity=unreal.GrimCreatureActivity.DIURNAL,
    hide_outside_active_time=False, avoids_light=False,
    herd_size_min=2, herd_size_max=4,
    habitat_tags=["Habitat.Field", "Habitat.Meadow"],
    water_movement=unreal.GrimCreatureWaterMovement.SWIM,
    loot=[],
    work_tags=["Creature.Work.Ranching"],
    color_regions=[
        region("깃", ["#7A5C3E", "#8A6A48", "#6B5238", "#9A7A56"]),
        region("돌 비늘 · 뜬 돌", ["#8E8A80", "#7C786E", "#A09A8C"]),
        region("눈", ["#2A1C12", "#1C1410"], jitter=False),
    ],
    mutant_palette=palette("#F2EEE4", "#2E2A26", "#C8A040"),
    male_ratio=0.5, giant_chance=0.02,
    # 몸통만 감싼다(키 0.62 m · 접은 날개 폭 0.36 m · 몸길이 0.56 m) — 뜬 돌은 판정이 없다
    capsule_radius=20.0, capsule_half_height=30.0,
    body_parts=[
        part("몸통", Shape.SPHERE, (0, 0, -4), (0.44, 0.32, 0.36), 0),
        part("머리", Shape.SPHERE, (16, 0, 22), (0.16, 0.14, 0.16), 0),
        part("부리", Shape.CONE, (26, 0, 21), (0.05, 0.05, 0.08), 1, rot=(-90, 0, 0)),
        part("꼬리", Shape.CUBE, (-22, 0, 8), (0.1, 0.22, 0.3), 0),
        part("다리L", Shape.CYLINDER, (0, -7, -22), (0.04, 0.04, 0.16), 1),
        part("다리R", Shape.CYLINDER, (0, 7, -22), (0.04, 0.04, 0.16), 1),
    ],
    tameable=True, taming_circle=1, preferred_pact_element="Element.Earth", mountable=False,
    # 경보: 4.5 m 안에 들어오면 5 초마다 울고 그만큼 거리를 둔다(값의 뜻은 FGrimCreatureWatchTuning). 방범(guard_radius)은 꺼 둠
    watch=dict(warn_radius=450.0, warn_cry_interval=5.0),
)

# ───────────────────────── 볼퍼팅어 ─────────────────────────
# 1번 지역 종(Q389 ① — 로스터: 소형 몸길이 0.4 m · 경계 · 주변 / 채집 · 고목 / 숲 가장자리 · 낮 · 흔함). 날다람쥐 몸 + 작은 뿔 + 혈맥이 빛나는 비막.
# 주 바람(비막 활공) · 부 땅(굴 저장고). 공격이 없다 — 「경계」 = 재칼로프(겁 많음 · 알아챔 14 m)보다 가까이(9 m) 와야 달아난다.
# 활공 = 나는 종 짜임(flight)을 낮고 짧게 쓴다: 막 펴기(이륙 칸) → 활공(날갯짓 칸 — 되풀이) → 막 접기(착지 칸). 한가할 때 가끔 뜨고, 달아날 때는 바로 뜬다
# (flight 가 켜진 종은 달아날 때 달리지 않는다 — 달리기 동작은 날 수 없을 때(길들인 뒤 따라오기)만 나온다).
# 저장고(굴을 파면 씨앗 · 견과) · 전리품(비막 조각 — 아이템이 아직 없다) · 느린 걷기 / 막 가만히 동작을 트는 자리는 아직 없다(docs/systems/creatures 「볼퍼팅어」).
WOLPERTINGER = dict(
    asset="DA_Creature_Wolpertinger",
    species_id="Wolpertinger",
    display_name="볼퍼팅어",
    origin="독일 바이에른 민담 — 여러 짐승을 이어 붙인 숲의 작은 짐승",
    primary_element="Element.Wind",
    secondary_element="Element.Earth",
    size_class=unreal.GrimCreatureSizeClass.SMALL,
    ability_tags=[],
    # 걷기 85 = 한가할 때 뜀(hop — 다람쥐 뜀 0.5 초 · 한 뜀 42 cm, 12-04 메인 「깡총깡총이 야생에서 보이게」. 앞은 네발 걷기 22) · 달리기 135 = 세트 동작의 땅 속도 → 둘 다 재생 배율 1
    max_health=15.0, power=0.5, walk_speed=85.0, run_speed=135.0,
    temperament=unreal.GrimCreatureTemperament.TIMID,
    perception_radius=900.0, aggro_radius=0.0, flee_health_ratio=0.0,
    attacks=[],
    diet=unreal.GrimCreatureDiet.HERBIVORE,
    activity=unreal.GrimCreatureActivity.DIURNAL,
    hide_outside_active_time=False, avoids_light=False,
    herd_size_min=2, herd_size_max=3,
    habitat_tags=["Habitat.Meadow"],  # 숲 가장자리 태그는 아직 없다(서식지 태그는 C++ 네이티브) — 풀밭으로 둔다
    water_movement=unreal.GrimCreatureWaterMovement.SWIM,
    loot=[],
    color_regions=[
        region("털", ["#7A5A3C", "#8C6A48", "#6A4E36", "#9A7A58"]),
        region("배 · 막 안쪽", ["#E6D8C0", "#D8C8AC", "#F0E6D4"]),
        region("혈맥(빛)", ["#7ED8E8", "#6CC8DC", "#98E4F0"]),
        region("눈", ["#1C1410", "#2A1C12"], jitter=False),
    ],
    mutant_palette=palette("#F2F2F2", "#2C2C30", "#C8A8E8"),
    male_ratio=0.5, giant_chance=0.02,
    # 몸통만 감싼다(키 0.30 m · 접은 막 폭 0.42 m · 꼬리까지 0.60 m) — 편 막은 판정이 없다
    capsule_radius=15.0, capsule_half_height=15.0,
    body_parts=[
        part("몸", Shape.SPHERE, (0, 0, -1), (0.34, 0.2, 0.18), 0),
        part("배", Shape.SPHERE, (1, 0, -5), (0.26, 0.16, 0.12), 1),
        part("머리", Shape.SPHERE, (17, 0, 5), (0.14, 0.13, 0.12), 0),
        part("귀L", Shape.CUBE, (15, -5, 12), (0.02, 0.04, 0.07), 0, rot=(0, 0, -15)),
        part("귀R", Shape.CUBE, (15, 5, 12), (0.02, 0.04, 0.07), 0, rot=(0, 0, 15)),
        part("뿔L", Shape.CONE, (18, -3, 13), (0.02, 0.02, 0.06), 1),
        part("뿔R", Shape.CONE, (18, 3, 13), (0.02, 0.02, 0.06), 1),
        part("막L", Shape.CUBE, (0, -13, -4), (0.28, 0.1, 0.01), 2),
        part("막R", Shape.CUBE, (0, 13, -4), (0.28, 0.1, 0.01), 2),
        part("앞다리L", Shape.CUBE, (10, -7, -10), (0.03, 0.03, 0.09), 0),
        part("앞다리R", Shape.CUBE, (10, 7, -10), (0.03, 0.03, 0.09), 0),
        part("뒷다리L", Shape.CUBE, (-10, -7, -10), (0.04, 0.03, 0.09), 0),
        part("뒷다리R", Shape.CUBE, (-10, 7, -10), (0.04, 0.03, 0.09), 0),
        part("꼬리", Shape.CUBE, (-24, 0, 0), (0.2, 0.06, 0.04), 0),
    ],
    tameable=True, taming_circle=1, preferred_pact_element="Element.Wind", mountable=False,
    # 낮고 짧은 활공(값의 뜻은 FGrimCreatureFlightTuning): 「땅에서 떠올라 난다」 가 아니라 「뛰어올라 짧게 미끄러진다」 로 읽히게(Q391 ① 로 확정 12-04) —
    # 1.3 m 까지만 뛰어올라 2 ~ 3 초 미끄러지고 내려앉는다(짜임의 최저 순항 높이는 1 m — 비탈에서 땅이 다음 판단 전에 올라오는 몫으로 0.3 m 를 더 둠). 땅에서 25 ~ 45 초.
    # 도는 반지름 = 380 ÷ (120° = 2.09 rad/s) ≈ 1.8 m < goal_radius 3.5 m(맴돌지 않게)
    # 달아나는 동안에는 내려앉지 않는다(GrimCreatureFlightMath::NextPhase — 공중 시간 air_seconds 는 한가할 때만). 달아나기는 플레이어가 알아채는 거리(9 m) 밖으로
    # 나가야 끝나는데 공중의 목표는 처음 자리 둘레 wander_radius 안의 아무 점이라, 반경을 알아채는 거리의 두 배(18 m)로 두어 9 m 밖의 점이 많게 했다(종 값으로 할 수 있는 것은 여기까지)
    # 한 번 뛰기 = 뛰어오르기 약 1 초 + 미끄러지기 2 ~ 3 초 + 내려앉기 약 1.5 초 = 5 초 안팎(메인 12-04 — 앞 값은 내려앉을 자리가 5 ~ 15 m 밖이라 10 ~ 12 초였다):
    # land_ahead 로 내려앉을 자리를 앞쪽 130 ÷ 0.6 + 135 × 0.5 ≈ 2.8 m 에서 고르고, height_rate 3 · descend_speed 200 으로 높이를 늦지 않게 따라간다
    flight=dict(enabled=True, cruise_height=130.0, fly_speed=380.0, slow_speed=135.0, climb_speed=260.0, descend_speed=200.0, touchdown_speed=45.0,
                height_rate=3.0, turn_degrees_per_second=120.0, wander_radius=1800.0, goal_radius=350.0, approach_slope=0.6, land_ahead=True,
                ground_seconds=unreal.Vector2D(25.0, 45.0), air_seconds=unreal.Vector2D(2.0, 3.0), stuck_seconds=12.0),
)

# ───────────────────────── 불씨여우 ─────────────────────────
# 1번 지역 종(명단 docs/spec/creature-roster — 소형 몸길이 0.6 m · 경계 · 포식자 · 초원 · 구릉 굴 / 해 질 녘 · 밤). 주 불(꼬리 끝 불씨) · 부 바람.
# **임시 값(2026-12-04, 리깅 세션 제안 · 사용자 확인 전)** — 명단에는 숫자가 없다: 체력 · 힘 · 속도 · 반경 · 공격 · 무리는 재칼로프(30)와 검은 개(70) 사이에서 잡은 제안.
# 「경계」 = 온순(먼저 안 덤빔 · 맞으면 맞섬 — 세이렌과 같은 처리). 활동 = 밤(「해 질 녘 + 밤」 칸이 없다 — 낮에는 잠듦, 사라지지 않음).
# 걷기 105 = 세트 트롯의 땅 속도(재생 배율 1), 달리기 450 = 408 cm/s 로 구워진 달리기를 1.10 배로. 사냥(재칼로프 · 흙닭) · 불 지피기 작업 · 전리품은 아직 없다.
# 메시(SM_FoxfireFox): 폭 0.22 · 길이 0.90(꼬리까지) · 키 0.52 m → 캡슐 반지름 18 · 반높이 24.
FOXFIRE_FOX = dict(
    asset="DA_Creature_FoxfireFox",
    species_id="FoxfireFox",
    display_name="불씨여우",
    origin="일본 민담 — 여우가 켜는 도깨비불(키츠네비)",
    primary_element="Element.Fire",
    secondary_element="Element.Wind",
    size_class=unreal.GrimCreatureSizeClass.SMALL,
    ability_tags=[],
    max_health=40.0, power=1.0, walk_speed=105.0, run_speed=450.0,
    temperament=unreal.GrimCreatureTemperament.DOCILE,
    perception_radius=1200.0, aggro_radius=0.0, flee_health_ratio=0.0,
    attacks=[
        attack("불씨 물기", "Element.Fire", 6.0, 70.0, 1.6, 100.0, 0.6, 1.0),
    ],
    diet=unreal.GrimCreatureDiet.CARNIVORE,
    activity=unreal.GrimCreatureActivity.NOCTURNAL,
    hide_outside_active_time=False, avoids_light=False,
    herd_size_min=1, herd_size_max=2,
    habitat_tags=["Habitat.Meadow"],
    water_movement=unreal.GrimCreatureWaterMovement.SWIM,
    loot=[],
    color_regions=[
        region("털", ["#C8622A", "#B4541F", "#D87434", "#A84A1C"]),
        region("배 · 주둥이", ["#F0E2CC", "#E4D2B6", "#F6ECDC"]),
        region("꼬리 불씨", ["#FF8A2A", "#FF6A18", "#FFB040"]),
        region("눈", ["#1C1410", "#2A1C12"], jitter=False),
    ],
    mutant_palette=palette("#F2F2F2", "#2C2C30", "#7AC8FF"),
    male_ratio=0.5, giant_chance=0.02,
    capsule_radius=18.0, capsule_half_height=24.0,
    body_parts=[
        part("몸", Shape.SPHERE, (0, 0, 2), (0.5, 0.2, 0.22), 0),
        part("머리", Shape.SPHERE, (30, 0, 12), (0.18, 0.16, 0.16), 0),
        part("주둥이", Shape.CONE, (40, 0, 9), (0.07, 0.07, 0.12), 1, rot=(-90, 0, 0)),
        part("귀L", Shape.CONE, (28, -6, 23), (0.05, 0.04, 0.1), 0),
        part("귀R", Shape.CONE, (28, 6, 23), (0.05, 0.04, 0.1), 0),
        part("앞다리L", Shape.CYLINDER, (18, -7, -13), (0.05, 0.05, 0.22), 0),
        part("앞다리R", Shape.CYLINDER, (18, 7, -13), (0.05, 0.05, 0.22), 0),
        part("뒷다리L", Shape.CYLINDER, (-18, -7, -13), (0.05, 0.05, 0.22), 0),
        part("뒷다리R", Shape.CYLINDER, (-18, 7, -13), (0.05, 0.05, 0.22), 0),
        part("꼬리", Shape.SPHERE, (-36, 0, 6), (0.3, 0.12, 0.12), 0),
        part("꼬리 불씨", Shape.SPHERE, (-50, 0, 8), (0.1, 0.09, 0.09), 2),
    ],
    tameable=True, taming_circle=2, preferred_pact_element="Element.Fire", mountable=False,
)

# ───────────────────────── 구릉 멧돼지 ─────────────────────────
# 1번 지역 종(명단 docs/spec/creature-roster — 대형 어깨 1.5 m · 영역 · 필드 보스 · 구릉 · 고목 둘레 / 낮 · 드묾). 주 땅 · 부 풀.
# **임시 값(2026-12-04, 리깅 세션 제안 · 사용자 확인 전)** — 명단에는 숫자가 없다: 체력 220 · 힘 2.0 · 걷기 120 · 달리기 700 · 알아챔 15 m ·
# 덤빔 반경 8 m(검은 개 10 m 보다 좁게) · 공격 「엄니 돌진」(땅 14 · 닿는 거리 150 · 쿨 3 초) · 무리 1. 제안 표에 없던 칸(넉백 600 · 자극 0.8 ·
# 달아나는 체력 0 = 끝까지 맞섬 · 캡슐 · 식성)도 임시다. 「영역」 = 공격적(반경 안에 들어오면 먼저 덤빔).
# 우두머리(거대 개체 필드 보스) · 돌진 탈것 · 밭 · 운반 · 전리품은 아직 없다(범위 밖 — 걷고 · 덤비고 · 죽는 데까지).
# 걷기 120 = 87 cm/s 로 구워진 네발 걷기(다리가 닿는 폭 57 cm)를 1.38 배로, 달리기 700 = 구운 속도 그대로.
# 메시(SM_HillBoar): 폭 1.13 · 길이 2.66 · 키 1.95 m(등 바위 끝) → 캡슐 반지름 55 · 반높이 90.
HILL_BOAR = dict(
    asset="DA_Creature_HillBoar",
    species_id="HillBoar",
    display_name="구릉 멧돼지",
    origin="창작 — 에리만토스의 멧돼지(그리스 신화)의 먼 혈통",
    primary_element="Element.Earth",
    secondary_element="Element.Earth.Plant",
    size_class=unreal.GrimCreatureSizeClass.LARGE,
    ability_tags=[],
    max_health=220.0, power=2.0, walk_speed=90.0, run_speed=700.0,  # 걷기 90: 걷기 클립(87 cm/s)에 맞춤(메인 12-04 — 그 전 120 은 1.38 배로 바쁘게 돌았다)
    temperament=unreal.GrimCreatureTemperament.AGGRESSIVE,
    perception_radius=1500.0, aggro_radius=800.0, flee_health_ratio=0.0,
    attacks=[
        attack("엄니 돌진", "Element.Earth", 14.0, 150.0, 3.0, 600.0, 0.8, 1.0),
    ],
    diet=unreal.GrimCreatureDiet.HERBIVORE,
    activity=unreal.GrimCreatureActivity.DIURNAL,
    hide_outside_active_time=False, avoids_light=False,
    herd_size_min=1, herd_size_max=1,
    habitat_tags=["Habitat.Meadow"],
    water_movement=unreal.GrimCreatureWaterMovement.SWIM,
    loot=[],
    color_regions=[
        region("털", ["#5A4634", "#4E3C2C", "#66503A", "#463626"]),
        region("등 바위 · 이끼", ["#7A7A6E", "#6E7262", "#868678"]),
        region("엄니", ["#E8DCC0", "#DCCFB0", "#F0E6CE"], jitter=False),
        region("눈", ["#1C1410", "#2A1C12"], jitter=False),
    ],
    mutant_palette=palette("#E0DCD0", "#2A2622", "#8A5A2A"),
    male_ratio=0.5, giant_chance=0.02,
    capsule_radius=55.0, capsule_half_height=90.0,
    body_parts=[
        part("몸", Shape.SPHERE, (0, 0, 10), (2.0, 1.0, 1.2), 0),
        part("머리", Shape.SPHERE, (105, 0, -5), (0.7, 0.6, 0.6), 0),
        part("주둥이", Shape.CYLINDER, (140, 0, -18), (0.28, 0.28, 0.4), 0, rot=(-90, 0, 0)),
        part("엄니L", Shape.CONE, (140, -18, -8), (0.07, 0.07, 0.3), 2),
        part("엄니R", Shape.CONE, (140, 18, -8), (0.07, 0.07, 0.3), 2),
        part("등 바위", Shape.CUBE, (-10, 0, 75), (1.2, 0.4, 0.4), 1),
        part("앞다리L", Shape.CYLINDER, (60, -30, -55), (0.2, 0.2, 0.7), 0),
        part("앞다리R", Shape.CYLINDER, (60, 30, -55), (0.2, 0.2, 0.7), 0),
        part("뒷다리L", Shape.CYLINDER, (-70, -30, -55), (0.2, 0.2, 0.7), 0),
        part("뒷다리R", Shape.CYLINDER, (-70, 30, -55), (0.2, 0.2, 0.7), 0),
    ],
    tameable=True, taming_circle=3, preferred_pact_element="Element.Earth", mountable=False,
)

# ───────────────────────── 바로메츠 양 ─────────────────────────
# 1번 지역 종(명단 docs/spec/creature-roster — 중형 어깨 0.9 m · 온순 · 주변 · 목축 / 구릉 초원 · 낮 · 흔함). 주 풀(이끼 · 고사리 망토) · 부 땅.
# **임시 값(2026-12-04, 리깅 세션 제안 · 사용자 확인 전)** — 명단에는 숫자가 없다: 체력 60 · 힘 0.8 · 걷기 60 · 달리기 420 · 알아챔 10 m · 무리 3 ~ 5.
# 제안 표에 없던 칸(캡슐 · 색 · 거대 확률 0.02)도 임시다. 「온순」 = 흙닭과 같은 처리(먼저 안 덤빔 · 공격이 없어 맞으면 달아남).
# 밤에 뿌리 내리고 쉬기(지금은 다른 낮 종처럼 잠듦) · 목축(털 · 젖) · 풀밭 깎기 · 전리품은 아직 없다(범위 밖 — 걷고 · 달아나고 · 죽는 데까지).
# 걷기 60 · 달리기 420 = 구운 속도 그대로(재생 배율 1).
# 메시(SM_Barometz): 폭 0.76 · 길이 1.59(고사리 꼬리까지) · 키 1.25 m(뿔 끝) → 캡슐 반지름 35 · 반높이 60.
BAROMETZ = dict(
    asset="DA_Creature_Barometz",
    species_id="Barometz",
    display_name="바로메츠 양",
    origin="타타르의 식물 양 전설(바로메츠) — 줄기에 열리는 양",
    primary_element="Element.Earth.Plant",
    secondary_element="Element.Earth",
    size_class=unreal.GrimCreatureSizeClass.MEDIUM,
    ability_tags=[],
    max_health=60.0, power=0.8, walk_speed=60.0, run_speed=420.0,
    temperament=unreal.GrimCreatureTemperament.DOCILE,
    perception_radius=1000.0, aggro_radius=0.0, flee_health_ratio=0.0,
    attacks=[],
    diet=unreal.GrimCreatureDiet.HERBIVORE,
    activity=unreal.GrimCreatureActivity.DIURNAL,
    hide_outside_active_time=False, avoids_light=False,
    herd_size_min=3, herd_size_max=5,
    habitat_tags=["Habitat.Meadow"],
    water_movement=unreal.GrimCreatureWaterMovement.SWIM,
    loot=[],
    color_regions=[
        region("양털", ["#EFE4CC", "#E6D8BC", "#F4ECDA", "#DCCDAE"]),
        region("이끼 · 고사리 망토", ["#7C9A3A", "#6E8C32", "#8CA846", "#62802C"]),
        region("뿔", ["#8A6E4A", "#7A6040", "#9A7C56"], jitter=False),
        region("눈", ["#2A1C12", "#1C1410"], jitter=False),
    ],
    mutant_palette=palette("#3A3632", "#C8D2A0", "#E0B040"),
    male_ratio=0.5, giant_chance=0.02,
    capsule_radius=35.0, capsule_half_height=60.0,
    body_parts=[
        part("몸", Shape.SPHERE, (0, 0, 8), (1.0, 0.7, 0.75), 0),
        part("망토", Shape.SPHERE, (-5, 0, 28), (0.95, 0.72, 0.45), 1),
        part("머리", Shape.SPHERE, (58, 0, 32), (0.3, 0.26, 0.3), 0),
        part("뿔L", Shape.CYLINDER, (48, -18, 44), (0.1, 0.1, 0.3), 2, rot=(0, 0, 90)),
        part("뿔R", Shape.CYLINDER, (48, 18, 44), (0.1, 0.1, 0.3), 2, rot=(0, 0, 90)),
        part("앞다리L", Shape.CYLINDER, (32, -14, -38), (0.1, 0.1, 0.45), 0),
        part("앞다리R", Shape.CYLINDER, (32, 14, -38), (0.1, 0.1, 0.45), 0),
        part("뒷다리L", Shape.CYLINDER, (-30, -14, -38), (0.1, 0.1, 0.45), 0),
        part("뒷다리R", Shape.CYLINDER, (-30, 14, -38), (0.1, 0.1, 0.45), 0),
        part("고사리 꼬리", Shape.CONE, (-62, 0, 0), (0.18, 0.18, 0.4), 1, rot=(90, 0, 0)),
    ],
    tameable=True, taming_circle=1, preferred_pact_element="Element.Earth.Plant", mountable=False,
)

# ───────────────────────── 위스프 나방 ─────────────────────────
# 1번 지역 종(명단 docs/spec/creature-roster — 소형 날개 폭 0.15 m · 겁 많음 · 주변 · 조건부 / 연못 · 습지 둘레 · 안개 낀 밤 · 길들이기 없음 · 드묾). 주 빛 · 부 바람.
# **임시 값(2026-12-04, 리깅 세션 제안 · 사용자 확인 전)** — 명단에는 숫자가 없다: 한 마리 = 생물 액터 하나 · 무리 4 ~ 6 · 체력 3 · 걷기 60 · 달리기 250 ·
# 겁 많음 · 밤 + 낮에는 사라짐 · 길들이기 없음 · 세이렌의 공중 유영 짜임(hover)으로 허리 높이에 뜸. 제안 표에 없던 칸(힘 0.1 · 알아챔 5 m · 캡슐 8/8 ·
# 뜨는 높이 110 · 떠오르내림 10 cm / 1.6 초 · 식성 = 마나 · 거대 확률 0)도 임시다.
# 명단과 다른 점: 「안개 낀 밤」 조건 칸이 없어 밤이면 나온다(조건을 넣으려면 Source). 따라가면 숨은 상자 · 길로 이끄는 기능 · 병에 담아 등불 · 전리품은 없다(범위 밖).
# 뼈가 없다 — 정적 메시 SM_WispMoth(날개 폭 0.15 · 길이 0.09 · 두께 0.04 m) + 재질 M_WispMoth(마스크 · 양면 · 발광 · 날갯짓 WPO). 리깅 몸(RIG_BODY)이 없어 동작 칸이 없다:
# 걷기 · 달아나기 · 죽기 모두 같은 메시가 떠서 움직이고, 죽으면 그 자리에 멈춘다. 꼬리 물결은 끔(부위가 하나).
WISP_MOTH = dict(
    asset="DA_Creature_WispMoth",
    species_id="WispMoth",
    display_name="위스프 나방",
    origin="영국 민담 — 길을 잃게 하는 도깨비불 윌 오 더 위스프",
    primary_element="Element.Light",
    secondary_element="Element.Wind",
    size_class=unreal.GrimCreatureSizeClass.SMALL,
    ability_tags=[],
    max_health=3.0, power=0.1, walk_speed=60.0, run_speed=250.0,
    temperament=unreal.GrimCreatureTemperament.TIMID,
    perception_radius=500.0, aggro_radius=0.0, flee_health_ratio=0.0,
    attacks=[],
    diet=unreal.GrimCreatureDiet.MANAVORE,
    activity=unreal.GrimCreatureActivity.NOCTURNAL,
    hide_outside_active_time=True, avoids_light=False,
    herd_size_min=4, herd_size_max=6,
    habitat_tags=["Habitat.Waterside"],
    water_movement=unreal.GrimCreatureWaterMovement.SWIM,
    loot=[],
    color_regions=[
        region("날개", ["#F2F0E0", "#E8ECD8", "#F6F2E6"]),
        region("빛", ["#BFFFE8", "#A8F0FF", "#D8FFC8"]),
    ],
    mutant_palette=palette("#FFD8F0", "#FFE8A0", "#C8B0FF"),
    male_ratio=0.5, giant_chance=0.0,
    capsule_radius=8.0, capsule_half_height=8.0,
    body_parts=[
        part("몸", Shape.SPHERE, (0, 0, 0), (0.04, 0.02, 0.02), 0),
        part("날개L", Shape.CUBE, (0, -4, 0), (0.06, 0.07, 0.004), 1),
        part("날개R", Shape.CUBE, (0, 4, 0), (0.06, 0.07, 0.004), 1),
    ],
    tameable=False, taming_circle=1, preferred_pact_element="Element.Light", mountable=False,
    hover=dict(enabled=True, height=110.0, correction_rate=4.0, bob_amplitude=10.0, bob_period=1.6, tail_wave_amplitude=0.0, tail_wave_period=1.3, tail_wave_length=140.0),
)

# ───────────────────────── 유니콘(유적 수호자) ─────────────────────────
# 오픈 베타에서는 유적의 수호자로만 나온다(Q423 — 서식지 표에 없다). 명단의 유니콘과 같은 종(Q420), 새벽 유니콘 · 어깨 2.8 m(Q418 · Q419).
# 죽이면 죽는다 · 길들일 수 있다(Q421) — 명단 10서클이라 3서클(오픈 베타)에서는 확률 0 %(서클이 넷 넘게 모자람). 주 신성 · 부 빛(명단).
# **임시 값(2026-12-04, 리깅 세션 — 사용자 확인 전)**: 체력 1500 · 힘 4.0 · 알아챔 25 m · 캡슐 · 색 · 공격 「뿔 받기」. 보스 싸움의 수치(공격 셋 · 사람 수에 따른 체력)는
# 보스 갈래의 표(Bosses.csv)가 정한다 — 여기 값은 야생 AI 로 불렀을 때(Grim.Creature.Spawn Unicorn)만 쓰인다. 걷기 147 · 달리기 1200 = 구운 클립의 땅 속도(배율 1).
# 거대 개체 0(이미 큰 개체 — 감점은 오픈 베타 뒤에 정함, m6-plan #guardian-open). 전리품 없음(보상은 상자에서 — 제안). 탈것(명단)은 길든 뒤 일이라 지금 끔.
# 메시(SM_RuinGuardian): 폭 1.38 · 길이 4.9(뿔 끝 ~ 꼬리) · 키 4.28 m(뿔 끝) · 어깨 2.8 m → 캡슐 반지름 85 · 반높이 160(몸통 · 어깨까지 — 머리 · 뿔은 밖).
UNICORN = dict(
    asset="DA_Creature_Unicorn",
    species_id="Unicorn",
    display_name="유니콘",
    origin="유럽 전승 — 유니콘. 오래전 마법사의 부탁으로 유적에 숨긴 마법책을 지킨다",
    primary_element="Element.Light.Holy",
    secondary_element="Element.Light",
    size_class=unreal.GrimCreatureSizeClass.LARGE,
    ability_tags=[],
    max_health=1500.0, power=4.0, walk_speed=147.0, run_speed=1200.0,
    temperament=unreal.GrimCreatureTemperament.DOCILE,
    perception_radius=2500.0, aggro_radius=0.0, flee_health_ratio=0.0,
    attacks=[
        attack("뿔 받기", "Element.Light.Holy", 25.0, 260.0, 3.0, 900.0, 1.0, 1.0),
    ],
    diet=unreal.GrimCreatureDiet.HERBIVORE,
    activity=unreal.GrimCreatureActivity.ALWAYS,
    hide_outside_active_time=False, avoids_light=False,
    herd_size_min=1, herd_size_max=1,
    habitat_tags=[],
    water_movement=unreal.GrimCreatureWaterMovement.SWIM,
    loot=[],
    color_regions=[
        region("털", ["#F2EEE6", "#ECE6DA", "#F6F2EA"]),
        region("갈기 · 꼬리", ["#F4F0E8", "#E8E2D6"]),
        region("뿔", ["#F0E6C8", "#E8DCB8"], jitter=False),
        region("굽", ["#4A4744", "#3E3B38"], jitter=False),
        region("눈", ["#3A2A1E", "#2E2018"], jitter=False),
    ],
    mutant_palette=palette("#F6F2EA", "#D8C890", "#B8C8E0"),
    male_ratio=0.5, giant_chance=0.0,
    capsule_radius=85.0, capsule_half_height=160.0,
    body_parts=[
        part("몸통", Shape.SPHERE, (0, 0, 20), (2.6, 1.3, 1.3), 0),
        part("목", Shape.CYLINDER, (120, 0, 120), (0.5, 0.5, 1.2), 0, rot=(-35, 0, 0)),
        part("머리", Shape.CUBE, (165, 0, 170), (0.9, 0.4, 0.45), 0, rot=(25, 0, 0)),
        part("뿔", Shape.CONE, (200, 0, 235), (0.12, 0.12, 1.1), 2, rot=(-50, 0, 0)),
        part("앞다리L", Shape.CYLINDER, (75, -30, -90), (0.25, 0.25, 1.4), 0),
        part("앞다리R", Shape.CYLINDER, (75, 30, -90), (0.25, 0.25, 1.4), 0),
        part("뒷다리L", Shape.CYLINDER, (-130, -30, -90), (0.25, 0.25, 1.4), 0),
        part("뒷다리R", Shape.CYLINDER, (-130, 30, -90), (0.25, 0.25, 1.4), 0),
    ],
    tameable=True, taming_circle=10, preferred_pact_element="Element.Light.Holy", mountable=False,
)

SPECIES = [JACKALOPE, KELPIE, BLACK_DOG, MANDRAKE, SIREN, THUNDER_HAWK, ERDHENNE, WOLPERTINGER, FOXFIRE_FOX, HILL_BOAR, BAROMETZ, WISP_MOTH, UNICORN]

ENUM_FIELDS = ("size_class", "temperament", "diet", "activity", "water_movement")
FLOAT_FIELDS = ("max_health", "power", "walk_speed", "run_speed", "perception_radius", "aggro_radius", "flee_health_ratio",
                "male_ratio", "giant_chance", "capsule_radius", "capsule_half_height", "combat_quiet_seconds", "combat_clear_radius")
INT_FIELDS = ("herd_size_min", "herd_size_max", "taming_circle")
BOOL_FIELDS = ("hide_outside_active_time", "avoids_light", "tameable", "mountable")
LIST_FIELDS = ("attacks", "loot", "color_regions", "mutant_palette", "body_parts")


def make_or_load(asset):
    path = SPECIES_DIR + "/" + asset
    if unreal.EditorAssetLibrary.does_asset_exist(path):
        return unreal.EditorAssetLibrary.load_asset(path)
    tools = unreal.AssetToolsHelpers.get_asset_tools()
    factory = unreal.DataAssetFactory()
    factory.set_editor_property("data_asset_class", unreal.GrimCreatureSpecies)
    return tools.create_asset(asset, SPECIES_DIR, unreal.GrimCreatureSpecies, factory)


def apply(species, values):
    species.set_editor_property("species_id", values["species_id"])
    species.set_editor_property("display_name", unreal.Text(values["display_name"]))
    species.set_editor_property("origin", unreal.Text(values["origin"]))
    species.set_editor_property("primary_element", tag(values["primary_element"]))
    species.set_editor_property("secondary_element", tag(values["secondary_element"]))
    species.set_editor_property("preferred_pact_element", tag(values["preferred_pact_element"]))
    species.set_editor_property("ability_tags", tags(*values["ability_tags"]))
    species.set_editor_property("habitat_tags", tags(*values["habitat_tags"]))
    for key in ENUM_FIELDS + BOOL_FIELDS + LIST_FIELDS:
        species.set_editor_property(key, values[key])
    for key in FLOAT_FIELDS:
        if key in values:
            species.set_editor_property(key, float(values[key]))
        elif key in ("combat_quiet_seconds", "combat_clear_radius"):  # 전투 끝 판정 두 값은 그 종만 덮어쓴다 — 없으면 0(공용 GrimCombatSettings)으로 되돌림
            species.set_editor_property(key, 0.0)
    for key in INT_FIELDS:
        species.set_editor_property(key, int(values[key]))
    apply_behavior(species, values)


# 종 행동(docs/spec/creature-behaviors — Q203 · Q210 · Q211). 없는 키는 기본값(꺼짐)으로 되돌린다 — 다시 돌려도 같은 결과.
BEHAVIOR_STRUCTS = (
    ("burrow", unreal.GrimCreatureBurrowTuning),
    ("hover", unreal.GrimCreatureHoverTuning),
    ("song", unreal.GrimCreatureSongTuning),
    ("watch", unreal.GrimCreatureWatchTuning),
    ("flight", unreal.GrimCreatureFlightTuning),
)


def apply_behavior(species, values):
    for key, struct_type in BEHAVIOR_STRUCTS:
        tuning = struct_type()
        for field, value in values.get(key, {}).items():
            tuning.set_editor_property(field, value)
        species.set_editor_property(key, tuning)
    species.set_editor_property("work_tags", tags(*values.get("work_tags", [])))
    species.set_editor_property("dry_cap_scale", float(values.get("dry_cap_scale", 1.0)))


# 진짜 메시(Tripo — docs/art/creature-3d 「게임 안 메시 교체」)가 있는 종은 기본 도형 부위 대신 메시 부위 하나.
# 메시는 블렌더에서 실제 크기 · 바닥 가운데 기준점으로 맞췄고 머리가 +Y 를 본다 → 캡슐 바닥(-HalfHeight)에 놓고 Yaw -90(액터 앞 +X).
# 아직 리깅 전이라 다리가 움직이지 않는다(기본 도형 몸과 같음). 색 영역 · 성별 부위는 칠하지 않는다 — Q254.
REAL_MESH = {
    "Jackalope": "/Game/Grimoire/Creatures/Jackalope/SM_Jackalope/StaticMeshes/SM_Jackalope",
    "Kelpie": "/Game/Grimoire/Creatures/Kelpie/SM_Kelpie/StaticMeshes/SM_Kelpie",
    "BlackDog": "/Game/Grimoire/Creatures/BlackDog/SM_BlackDog/StaticMeshes/SM_BlackDog",
    "Mandrake": "/Game/Grimoire/Creatures/Mandrake/SM_Mandrake/StaticMeshes/SM_Mandrake",
    "ThunderHawk": "/Game/Grimoire/Creatures/ThunderHawk/SM_ThunderHawk/StaticMeshes/SM_ThunderHawk",
    "Erdhenne": "/Game/Grimoire/Creatures/Erdhenne/SM_Erdhenne/StaticMeshes/SM_Erdhenne",  # 몸만 — 뜬 돌(SM_ErdhenneStones)은 리깅 몸에만 있다
    "Wolpertinger": "/Game/Grimoire/Creatures/Wolpertinger/SM_Wolpertinger/StaticMeshes/SM_Wolpertinger",
    "FoxfireFox": "/Game/Grimoire/Creatures/FoxfireFox/SM_FoxfireFox/StaticMeshes/SM_FoxfireFox",
    "HillBoar": "/Game/Grimoire/Creatures/HillBoar/SM_HillBoar/StaticMeshes/SM_HillBoar",
    "Barometz": "/Game/Grimoire/Creatures/Barometz/SM_Barometz/StaticMeshes/SM_Barometz",
    "WispMoth": "/Game/Grimoire/Creatures/WispMoth/SM_WispMoth/StaticMeshes/SM_WispMoth",  # 뼈 없음 — 재질 WPO 로 날갯짓
    "Unicorn": "/Game/Grimoire/Creatures/Unicorn/SM_Unicorn/StaticMeshes/SM_Unicorn",  # 유적 수호자(art/creatures/ruin-guardian/SM_RuinGuardian.glb)
}


def mesh_part(path, half_height):
    p = part("몸(메시)", Shape.CUBE, (0, 0, -half_height), (1.0, 1.0, 1.0), 0, rot=(0, -90, 0))
    p.set_editor_property("custom_mesh", unreal.load_asset(path))
    return p


# 리깅 몸(Q253 ① — docs/art/creature-3d 「게임 안 리깅 몸」): Tripo 리토폴로지 2만 면 + 자동 리깅 + 걷기 프리셋 → blender_rig_cleanup.py
# → import_creature_rig.py. 있으면 게임은 BodyParts 대신 이 스켈레탈 메시를 쓴다(BodyParts 의 정적 메시 부위는 그리지 않는 프로세스 대비로 남김).
# walk_anim_speed = art/tools/blender_walk_speed.py 로 잰 「땅에 닿은 발이 뒤로 가는 속도」(검은 개 걷기 73 cm/s).
# 재칼로프(Q253 ②): Tripo 네발 걷기는 개처럼 걸어 어색 → art/tools/blender_hop_cycle.py 로 만든 「hop」(0.67 s)을 걷기 자리에.
#   한 번 뛰면 몸길이쯤(약 56 cm) 나아간다고 보고 85 cm/s — 뛰는 사이 발이 땅에 없어 미끄러짐을 잴 수 없다(어색하면 고친다).
D = "/Game/Grimoire/Creatures"
# 공용 동작(Q340 — art/tools/blender_quadruped_actions.py): run · idle · death 를 더한 세트(SK_<종>_set). run_anim_speed 도 blender_walk_speed.py 로 잼
RIG_BODY = {
    "Jackalope": dict(
        mesh=f"{D}/Jackalope/Rig/SK_Jackalope_set/SkeletalMeshes/SK_Jackalope_set",
        # 암컷 뿔 절반(Q342 — blender_morph_shrink.py 가 구운 같은 뼈대 메시)
        female_mesh=f"{D}/Jackalope/Rig/SK_Jackalope_setF/SkeletalMeshes/SK_Jackalope_setF",
        # 게임은 걷기 220 · 달리기 650 cm/s 로 움직인다 — 애님 땅 속도를 같게 해 재생 배율 1(리깅 품질 2026-12-02): 뛰기 220 · 빠른 뛰기 650
        walk=f"{D}/Jackalope/Rig/SK_Jackalope_set/SkeletalMeshes/SK_Jackalope_sethop",
        run=f"{D}/Jackalope/Rig/SK_Jackalope_set/SkeletalMeshes/SK_Jackalope_sethopfast",
        idle=f"{D}/Jackalope/Rig/SK_Jackalope_set/SkeletalMeshes/SK_Jackalope_setidle",
        death=f"{D}/Jackalope/Rig/SK_Jackalope_set/SkeletalMeshes/SK_Jackalope_setdeath",
        walk_anim_speed=220.0, run_anim_speed=650.0, run_min_speed=400.0, max_play_rate=3.0),
    "BlackDog": dict(
        mesh=f"{D}/BlackDog/Rig/SK_BlackDog_set/SkeletalMeshes/SK_BlackDog_set",
        # 걷기 = 공용 동작 트롯(리깅 품질 2026-12-02 — Tripo 걷기 프리셋은 발이 8 ~ 11 cm 미끄러지고 뒷발가락이 찢어졌다, docs/art/rigging-guide.md).
        # Q362(사용자 「발이 안 밀리고 모션도 이상하지 않도록 알아서」): 트롯 300 은 다리가 닿는 디딤 39 cm 로 주기 0.29 s — 자연 주기의 0.5 배라
        # 발을 두 배 빨리 놀렸다 → 걷기 = 트롯 150 cm/s(주기 0.58 s · 자연 0.76 배), 종 걷기 속도도 150(재생 배율 1), 달리기 넘어가는 속도 300(트롯이 2 배 넘게 빨라지지 않게)
        walk=f"{D}/BlackDog/Rig/SK_BlackDog_set/SkeletalMeshes/SK_BlackDog_settrot",
        run=f"{D}/BlackDog/Rig/SK_BlackDog_set/SkeletalMeshes/SK_BlackDog_setrun",
        idle=f"{D}/BlackDog/Rig/SK_BlackDog_set/SkeletalMeshes/SK_BlackDog_setidle",
        death=f"{D}/BlackDog/Rig/SK_BlackDog_set/SkeletalMeshes/SK_BlackDog_setdeath",
        # 땅 속도(blender_quadruped_actions.py 로그 「땅 속도」 — 디딘 발이 미끄러지지 않는 속도) = 게임 이동 속도
        walk_anim_speed=150.0, run_anim_speed=800.0, run_min_speed=300.0, max_play_rate=3.0),
    "Kelpie": dict(
        # 리깅 몸(12-04 — 리깅 가이드 「켈피」): Rigify 네발 뼈 31 · 굽(ungu) 비율을 말에 맞춰 덮어씀. 동작 다섯(idle · walk · trot · run · death).
        # 걷기 칸 = 트롯(250 cm/s · 주기 0.71 s · 디딤 80 cm) — 네발 걷기(walk)는 다리가 닿는 폭 68 cm 로 101 cm/s 까지만 나와 종 걷기 속도 250 을 못 낸다(세트에 남아 있지만 칸이 없다).
        # 달리기 = 갤럽 900 cm/s(주기 0.33 s). 달리기로 넘어가는 속도 450(트롯이 1.8 배 넘게 빨라지지 않게 — 탄 채로 속도를 올릴 때 지난다)
        mesh=f"{D}/Kelpie/Rig/SK_Kelpie_set/SkeletalMeshes/SK_Kelpie_set",
        walk=f"{D}/Kelpie/Rig/SK_Kelpie_set/SkeletalMeshes/SK_Kelpie_settrot",
        run=f"{D}/Kelpie/Rig/SK_Kelpie_set/SkeletalMeshes/SK_Kelpie_setrun",
        idle=f"{D}/Kelpie/Rig/SK_Kelpie_set/SkeletalMeshes/SK_Kelpie_setidle",
        death=f"{D}/Kelpie/Rig/SK_Kelpie_set/SkeletalMeshes/SK_Kelpie_setdeath",
        walk_anim_speed=250.0, run_anim_speed=900.0, run_min_speed=450.0, max_play_rate=2.0),
    "Mandrake": dict(
        # 리깅 몸(12-04 — 리깅 가이드 「맨드레이크」): 두 발 사람 꼴 뼈 30(blender_rig_biped.py · blender_biped_actions.py). 동작 넷(idle · walk · run · death).
        # 엉덩이 높이 12 cm 라 종 걷기 160 cm/s 가 이미 종종걸음(Fr 2.1) — 걷기 칸 = 종종걸음 160(6 프레임 0.25 s).
        # 달리기 = 243 cm/s 로 구운 6 프레임(24 fps 가 담는 가장 짧은 주기)을 종 달리기 520 에서 2.14 배로 돌린다(주기 0.117 s ≈ 이 속도의 자연 주기) → max_play_rate 2.3
        mesh=f"{D}/Mandrake/Rig/SK_Mandrake_set/SkeletalMeshes/SK_Mandrake_set",
        walk=f"{D}/Mandrake/Rig/SK_Mandrake_set/SkeletalMeshes/SK_Mandrake_setwalk",
        run=f"{D}/Mandrake/Rig/SK_Mandrake_set/SkeletalMeshes/SK_Mandrake_setrun",
        idle=f"{D}/Mandrake/Rig/SK_Mandrake_set/SkeletalMeshes/SK_Mandrake_setidle",
        death=f"{D}/Mandrake/Rig/SK_Mandrake_set/SkeletalMeshes/SK_Mandrake_setdeath",
        walk_anim_speed=160.0, run_anim_speed=243.0, run_min_speed=300.0, max_play_rate=2.3),
    "Siren": dict(
        # 다리 없는 몸(리깅 품질 4 판 — art/tools/blender_rig_body.py · blender_body_actions.py). 뜨는 높이는 게임이 정한다(hover — 캡슐을 80 cm 띄우고
        # 메시 경계 바닥을 캡슐 바닥에 붙임) — 애님에는 굽지 않는다. 걷기 자리 = 헤엄, 달리기 자리 = 빨리 헤엄 —
        # 발이 땅에 없어 미끄러짐이 없으므로 애님 속도 = 종 이동 속도(걷기 230 · 달리기 620)로 두어 재생 배율 1
        mesh=f"{D}/Siren/Rig/SK_Siren_set/SkeletalMeshes/SK_Siren_set",
        walk=f"{D}/Siren/Rig/SK_Siren_set/SkeletalMeshes/SK_Siren_setswim",
        run=f"{D}/Siren/Rig/SK_Siren_set/SkeletalMeshes/SK_Siren_setswimfast",
        idle=f"{D}/Siren/Rig/SK_Siren_set/SkeletalMeshes/SK_Siren_setidle",
        death=f"{D}/Siren/Rig/SK_Siren_set/SkeletalMeshes/SK_Siren_setdeath",
        walk_anim_speed=230.0, run_anim_speed=620.0, run_min_speed=450.0, max_play_rate=1.2),
    "ThunderHawk": dict(
        # 걷기 땅 속도 188 cm/s(디딘 발가락 속도). 달리기 동작은 없다 — 달아날 때는 떠서 난다. 이륙 · 착지 칸은 비움(전용 동작이 없다 — 바로 날갯짓 · 땅 동작)
        mesh=f"{D}/ThunderHawk/Rig/SK_ThunderHawk_set/SkeletalMeshes/SK_ThunderHawk_set",
        walk=f"{D}/ThunderHawk/Rig/SK_ThunderHawk_set/SkeletalMeshes/SK_ThunderHawk_setwalk",
        idle=f"{D}/ThunderHawk/Rig/SK_ThunderHawk_set/SkeletalMeshes/SK_ThunderHawk_setidle",
        death=f"{D}/ThunderHawk/Rig/SK_ThunderHawk_set/SkeletalMeshes/SK_ThunderHawk_setdeath",
        flap=f"{D}/ThunderHawk/Rig/SK_ThunderHawk_set/SkeletalMeshes/SK_ThunderHawk_setflap",
        glide=f"{D}/ThunderHawk/Rig/SK_ThunderHawk_set/SkeletalMeshes/SK_ThunderHawk_setglide",
        walk_anim_speed=188.0, max_play_rate=2.0),
    "Erdhenne": dict(
        # 날지 않는 새(Q386 — 리깅 가이드 「흙닭 게임 종」). 걷기 땅 속도 36 cm/s(16 프레임 · 디딤 14.9 cm), 달리기 180 cm/s(6 프레임 · 디딤 22.5 cm —
        # art/tools/blender_bird_actions.py --walk-speed 180 으로 구운 걷기를 달리기 자리에). 날갯짓(wingflap) 동작은 세트에 있지만 게임에 넣을 칸이 없다.
        # 머리 위 뜬 돌 셋은 같은 메시의 따로 리깅한 부위(뼈 stone_1 ~ 3 · 슬롯 ErdhenneStones — art/tools/blender_rig_rigid_parts.py)
        mesh=f"{D}/Erdhenne/Rig/SK_Erdhenne_set/SkeletalMeshes/SK_Erdhenne_set",
        walk=f"{D}/Erdhenne/Rig/SK_Erdhenne_set/SkeletalMeshes/SK_Erdhenne_setwalk",
        run=f"{D}/Erdhenne/Rig/SK_Erdhenne_set/SkeletalMeshes/SK_Erdhenne_setrun",
        idle=f"{D}/Erdhenne/Rig/SK_Erdhenne_set/SkeletalMeshes/SK_Erdhenne_setidle",
        death=f"{D}/Erdhenne/Rig/SK_Erdhenne_set/SkeletalMeshes/SK_Erdhenne_setdeath",
        walk_anim_speed=36.0, run_anim_speed=180.0, run_min_speed=100.0, max_play_rate=2.0),
    "Wolpertinger": dict(
        # 네발 + 비막(Q389 ① — 리깅 가이드 「볼퍼팅어 비막」 · 막 7 판 세트: 뼈 41 · 동작 9 · 슬롯 몸 + WolpertingerMembrane).
        # 걷기 땅 속도 21.8 cm/s(주기 0.54 s) · 달리기 135 cm/s(다람쥐 뜀 0.42 s · 한 뜀 56 cm — 12-04, 앞은 회전 갤럽 0.29 s). 멈춤 문턱(idle_speed)은 기본 15 → 8(걷기 22 가 문턱 바로 위라 멈춤과 오락가락하지 않게).
        # 나는 칸: 이륙 = 막 펴기(spread 0.5 s 한 번) · 날갯짓 = 활공(glide 1.5 s 되풀이) · 착지 = 막 접기(fold 0.5 s 한 번).
        # 활공 칸(glide)은 비운다 — 같은 동작을 두 칸에 넣으면 내려오기 시작할 때 칸이 바뀌며 동작이 처음부터 다시 돈다.
        # 느린 걷기(walkslow) · 막 가만히(membrane_idle)는 세트에 있지만 게임에 넣을 칸이 없다.
        mesh=f"{D}/Wolpertinger/Rig/SK_Wolpertinger_set/SkeletalMeshes/SK_Wolpertinger_set",
        # 걷기 칸 = 한가할 때 뜀(hop — 85 cm/s · 0.5 초 · 한 뜀 42 cm · 뜬 동안 땅과의 틈 4 ~ 7 cm). 네발 걷기(walk 21.8 cm/s)는 세트에 남아 있지만 칸이 없다.
        walk=f"{D}/Wolpertinger/Rig/SK_Wolpertinger_set/SkeletalMeshes/SK_Wolpertinger_sethop",
        run=f"{D}/Wolpertinger/Rig/SK_Wolpertinger_set/SkeletalMeshes/SK_Wolpertinger_setrun",
        idle=f"{D}/Wolpertinger/Rig/SK_Wolpertinger_set/SkeletalMeshes/SK_Wolpertinger_setidle",
        death=f"{D}/Wolpertinger/Rig/SK_Wolpertinger_set/SkeletalMeshes/SK_Wolpertinger_setdeath",
        flap=f"{D}/Wolpertinger/Rig/SK_Wolpertinger_set/SkeletalMeshes/SK_Wolpertinger_setglide",
        takeoff=f"{D}/Wolpertinger/Rig/SK_Wolpertinger_set/SkeletalMeshes/SK_Wolpertinger_setspread",
        land=f"{D}/Wolpertinger/Rig/SK_Wolpertinger_set/SkeletalMeshes/SK_Wolpertinger_setfold",
        walk_anim_speed=85.0, run_anim_speed=135.2, run_min_speed=110.0, idle_speed=8.0, max_play_rate=2.0),
    "FoxfireFox": dict(
        # 네발 뼈 31(리깅 품질 12-02 세트 — 리깅 가이드 「불씨여우 게임 종」). 동작 여섯(idle · walk · walkslow · trot · run · death).
        # 걷기 칸 = 트롯 105 cm/s(9 프레임 0.38 s · 디딤 17.7 cm · 주기 ÷ 자연 0.82) — 리깅 기준 #speeds 에 적어 둔 자연 트롯. 네발 걷기(walk · walkslow)는 세트에 남아 있지만 칸이 없다.
        # 달리기 = 450 을 청했지만 다리가 닿는 폭(18.4 cm · 24 fps 6 프레임)이 408 cm/s 까지만 내어 408 로 구워짐 → 종 달리기 450 에서 1.10 배.
        # 달리기로 넘어가는 속도 200(트롯이 1.9 배 넘게 빨라지지 않게)
        mesh=f"{D}/FoxfireFox/Rig/SK_FoxfireFox_set/SkeletalMeshes/SK_FoxfireFox_set",
        walk=f"{D}/FoxfireFox/Rig/SK_FoxfireFox_set/SkeletalMeshes/SK_FoxfireFox_settrot",
        run=f"{D}/FoxfireFox/Rig/SK_FoxfireFox_set/SkeletalMeshes/SK_FoxfireFox_setrun",
        idle=f"{D}/FoxfireFox/Rig/SK_FoxfireFox_set/SkeletalMeshes/SK_FoxfireFox_setidle",
        death=f"{D}/FoxfireFox/Rig/SK_FoxfireFox_set/SkeletalMeshes/SK_FoxfireFox_setdeath",
        walk_anim_speed=105.0, run_anim_speed=408.0, run_min_speed=200.0, max_play_rate=2.0),
    "HillBoar": dict(
        # 네발 뼈 31(12-04 — 리깅 가이드 「구릉 멧돼지」): Rigify 네발 · 굽(ungu) 기본 비율 · 면 4만(줄이기 전에 정점 붙임 --weld-first — 털 조각 사이 실금). 동작 넷(idle · walk · run · death).
        # 걷기 = 네발 걷기 87 cm/s(23 프레임 0.96 s · 디딤 56.5 cm — 120 을 청했지만 다리가 닿는 폭이 87 까지만) → 종 걷기 90 에서 1.03 배(메인 12-04 — 종 걷기를 120 에서 90 으로 내림. 120 이면 1.38 배).
        # 달리기 = 700 cm/s(9 프레임 0.38 s). 달리기로 넘어가는 속도 240(걷기가 2 배 넘게 빨라지지 않게)
        mesh=f"{D}/HillBoar/Rig/SK_HillBoar_set/SkeletalMeshes/SK_HillBoar_set",
        walk=f"{D}/HillBoar/Rig/SK_HillBoar_set/SkeletalMeshes/SK_HillBoar_setwalk",
        run=f"{D}/HillBoar/Rig/SK_HillBoar_set/SkeletalMeshes/SK_HillBoar_setrun",
        idle=f"{D}/HillBoar/Rig/SK_HillBoar_set/SkeletalMeshes/SK_HillBoar_setidle",
        death=f"{D}/HillBoar/Rig/SK_HillBoar_set/SkeletalMeshes/SK_HillBoar_setdeath",
        walk_anim_speed=87.0, run_anim_speed=700.0, run_min_speed=240.0, max_play_rate=2.5),
    "Barometz": dict(
        # 네발 뼈 31(12-04 — 리깅 가이드 「바로메츠 양」): Rigify 네발 · 굽(ungu) 기본 비율 · 면 4만(--weld-first — 양털 · 고사리 조각 사이 실금) · 꼬리는 몸 가운데 줄 위쪽만(--tail-min-z 0.55 — 고사리 꼬리).
        # 동작 넷(idle · walk · run · death). 걷기 = 네발 걷기 60 cm/s(20 프레임 0.83 s · 디딤 34 cm), 달리기 = 420 cm/s(9 프레임 0.38 s) — 둘 다 종 속도에서 1 배.
        # 달리기로 넘어가는 속도 120(걷기가 2 배 넘게 빨라지지 않게)
        mesh=f"{D}/Barometz/Rig/SK_Barometz_set/SkeletalMeshes/SK_Barometz_set",
        walk=f"{D}/Barometz/Rig/SK_Barometz_set/SkeletalMeshes/SK_Barometz_setwalk",
        run=f"{D}/Barometz/Rig/SK_Barometz_set/SkeletalMeshes/SK_Barometz_setrun",
        idle=f"{D}/Barometz/Rig/SK_Barometz_set/SkeletalMeshes/SK_Barometz_setidle",
        death=f"{D}/Barometz/Rig/SK_Barometz_set/SkeletalMeshes/SK_Barometz_setdeath",
        walk_anim_speed=60.0, run_anim_speed=420.0, run_min_speed=120.0, max_play_rate=2.0),
    "Unicorn": dict(
        # 유적 수호자(12-04 — 리깅 가이드 「유니콘」): Rigify 네발 뼈 31 + 뿔 뼈 horn(머리뼈의 자식) · 말 비율(--ratio 켈피 값) · 어깨 · 엉덩이 관절 높이와 목 · 머리 자리는 메시에서 재서 줌(--joint-z · --landmark).
        # 동작 12: idle · walk · trot · run · death(큰 몸 쓰러짐 2.75 s) + 보스 동작 sleep · wake · tired · beam · chargeup · charge · stomp(이 칸에는 없다 — 보스 갈래가 에셋 경로로 쓴다).
        # 걷기 = 네발 걷기 147 cm/s(33 프레임 1.38 s · 디딤 138 cm), 달리기 = 갤럽 1200 cm/s(12 프레임 0.5 s) — 둘 다 종 속도에서 1 배. 달리기로 넘어가는 속도 300(걷기가 2 배 넘게 빨라지지 않게)
        mesh=f"{D}/Unicorn/Rig/SK_Unicorn_set/SkeletalMeshes/SK_Unicorn_set",
        walk=f"{D}/Unicorn/Rig/SK_Unicorn_set/SkeletalMeshes/SK_Unicorn_setwalk",
        run=f"{D}/Unicorn/Rig/SK_Unicorn_set/SkeletalMeshes/SK_Unicorn_setrun",
        idle=f"{D}/Unicorn/Rig/SK_Unicorn_set/SkeletalMeshes/SK_Unicorn_setidle",
        death=f"{D}/Unicorn/Rig/SK_Unicorn_set/SkeletalMeshes/SK_Unicorn_setdeath",
        walk_anim_speed=147.0, run_anim_speed=1200.0, run_min_speed=300.0, max_play_rate=2.0),
}

# 진짜 메시 몸 개체 색 · 성별 부위(Q254): 색 영역 번호(아래 color_regions 순서) · 성별 부풀림 cm(리깅 몸 정점 마스크 — 검은 개 목 = 수컷 덥수룩한 목털)
# 성별 부풀림은 리깅 메시에 정점 마스크(blender_rig_cleanup.py --mask-bones)가 있을 때만 — 마스크 없는 스켈레탈 메시는 정점 색이 흰색이라 몸 전체가 부푼다.
MESH_VARIATION = {
    # 검은 개: 목털 4 cm 는 안 보였다(마스크 최대 0.7 → 2.8 cm) → 8. 털 팔레트가 거의 검정이라 선형 비율이 크다(#231F1D ÷ #141214 = 3.4 배 → 회갈색) → 세기 0.35
    "BlackDog": dict(body_tint_region=0, mask_hue_region=1, tint_strength=0.35, male_sex_puff=8.0, female_sex_puff=0.0),
    "Jackalope": dict(body_tint_region=0, mask_hue_region=2),  # 털 팔레트 폭이 넓어 색 차이가 잘 보인다(검은 개는 거의 검정)
}


def apply_mesh_look(species, values):
    rig = RIG_BODY.get(values["species_id"]) if not os.environ.get("GRIM_CREATURE_PRIMITIVE") else None
    body = unreal.GrimCreatureRigBody()
    if rig and unreal.EditorAssetLibrary.does_asset_exist(rig["mesh"]):
        body.set_editor_property("mesh", unreal.load_asset(rig["mesh"]))
        body.set_editor_property("walk_anim", unreal.load_asset(rig["walk"]))
        body.set_editor_property("walk_anim_speed", rig["walk_anim_speed"])
        body.set_editor_property("max_play_rate", rig.get("max_play_rate", 2.5))
        for key, prop in (("run", "run_anim"), ("idle", "idle_anim"), ("death", "death_anim"), ("female_mesh", "female_mesh"),
                          ("flap", "flap_anim"), ("glide", "glide_anim"), ("takeoff", "takeoff_anim"), ("land", "land_anim")):
            if rig.get(key):
                body.set_editor_property(prop, unreal.load_asset(rig[key]))
        for key in ("run_anim_speed", "run_min_speed", "idle_speed"):
            if key in rig:
                body.set_editor_property(key, rig[key])
        body.set_editor_property("location", unreal.Vector(0, 0, -values["capsule_half_height"]))
        body.set_editor_property("rotation", unreal.Rotator(roll=0, pitch=0, yaw=-90))  # 머리 +Y → 액터 +X(정적 메시 부위 rot=(0, -90, 0) 과 같음)
        unreal.log("[make_creature_species] %s — 리깅 몸 %s" % (values["asset"], rig["mesh"]))
    species.set_editor_property("rig_body", body)
    look = unreal.GrimCreatureMeshVariation()
    for k, v in MESH_VARIATION.get(values["species_id"], {}).items():
        look.set_editor_property(k, v)
    species.set_editor_property("mesh_variation", look)


def use_real_meshes():
    if os.environ.get("GRIM_CREATURE_PRIMITIVE"):  # 비교 시험용 — 기본 도형 몸으로
        unreal.log("[make_creature_species] GRIM_CREATURE_PRIMITIVE — 진짜 메시 안 씀")
        return
    for values in SPECIES:
        path = REAL_MESH.get(values["species_id"])
        if path and unreal.EditorAssetLibrary.does_asset_exist(path):
            values["body_parts"] = [mesh_part(path, values["capsule_half_height"])]
            unreal.log("[make_creature_species] %s — 진짜 메시 %s" % (values["asset"], path))


def main():
    unreal.EditorAssetLibrary.make_directory(SPECIES_DIR)
    use_real_meshes()
    # GRIM_CREATURE_ONLY="Mandrake,Siren" — 그 종만 다시 저장(다른 종 에셋 바이너리를 건드리지 않게)
    only = {s.strip() for s in os.environ.get("GRIM_CREATURE_ONLY", "").split(",") if s.strip()}
    for values in SPECIES:
        if only and values["species_id"] not in only:
            continue
        if os.environ.get("GRIM_CREATURE_NO_FLIGHT"):  # 시험용 — 나는 짜임을 끄고 저장(달아날 때의 달리기 동작을 게임 루프로 볼 때). 본 뒤 변수 없이 다시 돌려 되돌린다
            values = {k: v for k, v in values.items() if k != "flight"}
            unreal.log("[make_creature_species] GRIM_CREATURE_NO_FLIGHT — %s 나는 짜임 끔(시험용, 커밋하지 않는다)" % values["asset"])
        species = make_or_load(values["asset"])
        if species is None:
            raise RuntimeError("에셋을 만들지 못함: " + values["asset"])
        apply(species, values)
        apply_mesh_look(species, values)
        if not unreal.EditorAssetLibrary.save_loaded_asset(species, only_if_is_dirty=False):
            raise RuntimeError("저장 실패: " + values["asset"])
        unreal.log("[make_creature_species] %s 저장 — 부위 %d · 색 영역 %d · 공격 %d · 전리품 %d" % (
            values["asset"], len(values["body_parts"]), len(values["color_regions"]), len(values["attacks"]), len(values["loot"])))


main()
