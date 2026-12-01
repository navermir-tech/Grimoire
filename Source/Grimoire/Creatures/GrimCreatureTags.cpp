#include "Creatures/GrimCreatureTags.h"

namespace GrimCreatureTags
{
	UE_DEFINE_GAMEPLAY_TAG_COMMENT(Element_Earth_Plant, "Element.Earth.Plant", "풀 속성(땅 계열 — 10속성 확정)");
	UE_DEFINE_GAMEPLAY_TAG_COMMENT(Element_Dark_Shadow, "Element.Dark.Shadow", "그림자술 속성(어둠 계열 — 10속성 확정)");

	UE_DEFINE_GAMEPLAY_TAG_COMMENT(Creature_Ability_SeedSpread, "Creature.Ability.SeedSpread", "씨앗 퍼뜨리기 — 지나간 자리 마른 풀에 풀 자극(재칼로프)");
	UE_DEFINE_GAMEPLAY_TAG_COMMENT(Creature_Ability_WaterRun, "Creature.Ability.WaterRun", "물 위 달리기 — 물 볼륨 위를 달린다(켈피, 탑승은 다음 묶음)");
	UE_DEFINE_GAMEPLAY_TAG_COMMENT(Creature_Ability_ShadowStep, "Creature.Ability.ShadowStep", "그림자 걸음 — 어두운 곳에서 잠깐 안 보인다(검은 개)");
	UE_DEFINE_GAMEPLAY_TAG_COMMENT(Creature_Ability_GiantRoar, "Creature.Ability.GiantRoar", "거대 개체가 더 가지는 기술 자리(아직 효과 없음)");

	UE_DEFINE_GAMEPLAY_TAG_COMMENT(Creature_State_ShadowHidden, "Creature.State.ShadowHidden", "그림자 걸음으로 숨은 중(조준 · 락온 안 됨)");
	UE_DEFINE_GAMEPLAY_TAG_COMMENT(Creature_State_Dead, "Creature.State.Dead", "죽음");
	UE_DEFINE_GAMEPLAY_TAG_COMMENT(Creature_State_Weakened, "Creature.State.Weakened", "체력이 약해짐 문턱(30%) 이하 — 길들이기 확률이 오를 자리");

	UE_DEFINE_GAMEPLAY_TAG_COMMENT(Habitat_Meadow, "Habitat.Meadow", "초원");
	UE_DEFINE_GAMEPLAY_TAG_COMMENT(Habitat_Field, "Habitat.Field", "밭 둘레");
	UE_DEFINE_GAMEPLAY_TAG_COMMENT(Habitat_Waterside, "Habitat.Waterside", "개울 · 연못 가");
	UE_DEFINE_GAMEPLAY_TAG_COMMENT(Habitat_Road, "Habitat.Road", "밤길 · 길가");
	UE_DEFINE_GAMEPLAY_TAG_COMMENT(Habitat_MoistSoil, "Habitat.MoistSoil", "축축한 흙 — 밭 둘레 · 물가 흙(맨드레이크)");
	UE_DEFINE_GAMEPLAY_TAG_COMMENT(Habitat_Coast, "Habitat.Coast", "바닷가 · 바위섬 · 등대 폐허(세이렌)");

	UE_DEFINE_GAMEPLAY_TAG_COMMENT(Creature_Ability_Burrow, "Creature.Ability.Burrow", "묻힘 — 잎 다발만 내놓고 묻혀 있다가 맞으면 튀어나와 비명(맨드레이크)");
	UE_DEFINE_GAMEPLAY_TAG_COMMENT(Creature_Ability_HoverSwim, "Creature.Ability.HoverSwim", "공중 유영 — 물 밖에서 떠서 헤엄치듯 움직인다(세이렌)");
	UE_DEFINE_GAMEPLAY_TAG_COMMENT(Creature_Ability_LureSong, "Creature.Ability.LureSong", "홀림 노래 — 노래가 끝날 때 둘레 플레이어 혼란 · 생물 붙잡힘(세이렌)");
	UE_DEFINE_GAMEPLAY_TAG_COMMENT(Creature_State_Buried, "Creature.State.Buried", "땅에 묻혀 잎 다발만 보임");
	UE_DEFINE_GAMEPLAY_TAG_COMMENT(Creature_State_Stunned, "Creature.State.Stunned", "비명 · 노래에 기절 · 붙잡힘(생물)");
	UE_DEFINE_GAMEPLAY_TAG_COMMENT(Creature_Work_Handiwork_Farming, "Creature.Work.Handiwork.Farming", "일 적성: 손재주 — 농사(밭갈이). 작업 보드는 M5");
	UE_DEFINE_GAMEPLAY_TAG_COMMENT(Creature_Work_Guard, "Creature.Work.Guard", "일 적성: 방범 — 풀어놓거나 기다리게 하면 둘레를 지킨다");

	UE_DEFINE_GAMEPLAY_TAG_COMMENT(Status_Stunned, "Status.Stunned", "기절 — 맨드레이크 비명. 움직임 · 시전이 멈춘다(CastBlockingTags)");
	UE_DEFINE_GAMEPLAY_TAG_COMMENT(Status_Confused, "Status.Confused", "혼란 — 세이렌 노래(Q302). 머리를 감싸 아파하고 소리가 먹먹해지며 비틀거린다(느려짐)");
	UE_DEFINE_GAMEPLAY_TAG_COMMENT(Faction_Intruder, "Faction.Intruder", "침입자 — 방범 생물이 거점 안에서 노린다(Q304). 나중의 약탈자 NPC 가 ASC 태그나 액터 태그로 단다");
	UE_DEFINE_GAMEPLAY_TAG_COMMENT(State_EarsCovered, "State.EarsCovered", "귀 막음 — 비명 · 노래에 걸리지 않는다(나중 스킬이 붙일 자리)");
}
