#pragma once

#include "NativeGameplayTags.h"

/**
 * 젬냥 동행 태그(docs/systems/companion · 명명 docs/dev/conventions).
 * - Companion.Ability.* : 지금 하는 돕기 · 연출 행동(서버가 젬냥 ASC 에 복제 루스 태그로 단다 — 계약 전에는 비용 · 예측이 없어 어빌리티 클래스 없이 태그만)
 * - Companion.Mood.*    : 지금 기분(얼굴 시트 여덟 감정) — 결정 빛 · 표정 · 대사 고르기는 각 기기가 이 태그를 보고 한다
 * - Companion.Effect.*  : 계약 후 성장 트리 효과 자리(묶음 2 — 아직 없음)
 */
namespace GrimCompanionTags
{
	GRIMOIRE_API UE_DECLARE_GAMEPLAY_TAG_EXTERN(Companion_Ability_Follow);
	GRIMOIRE_API UE_DECLARE_GAMEPLAY_TAG_EXTERN(Companion_Ability_Fly);
	GRIMOIRE_API UE_DECLARE_GAMEPLAY_TAG_EXTERN(Companion_Ability_Wait);
	GRIMOIRE_API UE_DECLARE_GAMEPLAY_TAG_EXTERN(Companion_Ability_Gift);
	GRIMOIRE_API UE_DECLARE_GAMEPLAY_TAG_EXTERN(Companion_Ability_Callout);
	GRIMOIRE_API UE_DECLARE_GAMEPLAY_TAG_EXTERN(Companion_Ability_Pet);
	GRIMOIRE_API UE_DECLARE_GAMEPLAY_TAG_EXTERN(Companion_Ability_SleepTogether);
	GRIMOIRE_API UE_DECLARE_GAMEPLAY_TAG_EXTERN(Companion_Ability_Campfire);

	GRIMOIRE_API UE_DECLARE_GAMEPLAY_TAG_EXTERN(Companion_Mood);
	GRIMOIRE_API UE_DECLARE_GAMEPLAY_TAG_EXTERN(Companion_Mood_Calm);
	GRIMOIRE_API UE_DECLARE_GAMEPLAY_TAG_EXTERN(Companion_Mood_Joy);
	GRIMOIRE_API UE_DECLARE_GAMEPLAY_TAG_EXTERN(Companion_Mood_Curious);
	GRIMOIRE_API UE_DECLARE_GAMEPLAY_TAG_EXTERN(Companion_Mood_Surprise);
	GRIMOIRE_API UE_DECLARE_GAMEPLAY_TAG_EXTERN(Companion_Mood_Sleepy);
	GRIMOIRE_API UE_DECLARE_GAMEPLAY_TAG_EXTERN(Companion_Mood_Wary);
	GRIMOIRE_API UE_DECLARE_GAMEPLAY_TAG_EXTERN(Companion_Mood_Sulky);
	GRIMOIRE_API UE_DECLARE_GAMEPLAY_TAG_EXTERN(Companion_Mood_Affection);
}
