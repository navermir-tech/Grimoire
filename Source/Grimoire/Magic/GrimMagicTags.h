#pragma once

#include "NativeGameplayTags.h"

// Magic 시스템 전용 네이티브 GameplayTag.
namespace GrimMagicTags
{
	// GE 수치를 코드에서 넣는 SetByCaller 키
	GRIMOIRE_API UE_DECLARE_GAMEPLAY_TAG_EXTERN(SetByCaller_ManaCost);
	GRIMOIRE_API UE_DECLARE_GAMEPLAY_TAG_EXTERN(SetByCaller_Cooldown);
	GRIMOIRE_API UE_DECLARE_GAMEPLAY_TAG_EXTERN(SetByCaller_Damage);
	GRIMOIRE_API UE_DECLARE_GAMEPLAY_TAG_EXTERN(SetByCaller_ManaRegen);
	/** 지속 GE 의 초(저주 · 감전 — UGrimSpellDefinition::HitEffectSeconds · WetShockSeconds) */
	GRIMOIRE_API UE_DECLARE_GAMEPLAY_TAG_EXTERN(SetByCaller_Duration);

	// 마법별 쿨다운 태그 — UGrimSpellDefinition::CooldownTag 가 가리킨다
	GRIMOIRE_API UE_DECLARE_GAMEPLAY_TAG_EXTERN(Cooldown_Spell);
	GRIMOIRE_API UE_DECLARE_GAMEPLAY_TAG_EXTERN(Cooldown_Spell_Ember);
	GRIMOIRE_API UE_DECLARE_GAMEPLAY_TAG_EXTERN(Cooldown_Spell_WaterJet);
	GRIMOIRE_API UE_DECLARE_GAMEPLAY_TAG_EXTERN(Cooldown_Spell_Breeze);
	GRIMOIRE_API UE_DECLARE_GAMEPLAY_TAG_EXTERN(Cooldown_Spell_Fireball);
	GRIMOIRE_API UE_DECLARE_GAMEPLAY_TAG_EXTERN(Cooldown_Spell_Cure);
	GRIMOIRE_API UE_DECLARE_GAMEPLAY_TAG_EXTERN(Cooldown_Spell_Lapis);
	GRIMOIRE_API UE_DECLARE_GAMEPLAY_TAG_EXTERN(Cooldown_Spell_Fulmen);
	GRIMOIRE_API UE_DECLARE_GAMEPLAY_TAG_EXTERN(Cooldown_Spell_Macula);

	// 마법 이름 태그 (어빌리티 · GE 에셋 태그)
	GRIMOIRE_API UE_DECLARE_GAMEPLAY_TAG_EXTERN(Spell);
	GRIMOIRE_API UE_DECLARE_GAMEPLAY_TAG_EXTERN(Spell_Ember);
	GRIMOIRE_API UE_DECLARE_GAMEPLAY_TAG_EXTERN(Spell_WaterJet);
	GRIMOIRE_API UE_DECLARE_GAMEPLAY_TAG_EXTERN(Spell_Breeze);
	GRIMOIRE_API UE_DECLARE_GAMEPLAY_TAG_EXTERN(Spell_Fireball);
	GRIMOIRE_API UE_DECLARE_GAMEPLAY_TAG_EXTERN(Spell_Cure);
	GRIMOIRE_API UE_DECLARE_GAMEPLAY_TAG_EXTERN(Spell_BasicAttack);
	GRIMOIRE_API UE_DECLARE_GAMEPLAY_TAG_EXTERN(Spell_Lapis);
	GRIMOIRE_API UE_DECLARE_GAMEPLAY_TAG_EXTERN(Spell_Fulmen);
	GRIMOIRE_API UE_DECLARE_GAMEPLAY_TAG_EXTERN(Spell_Macula);

	// 맞은 대상의 ASC 상태(지속 GE 가 붙인다 — 복제되는 태그). 받는 피해 배율은 UGrimDamageExecution 한 곳에서.
	/** 마쿨라 저주: 받는 피해 × UGrimDamageSettings::CursedDamageTakenMultiplier */
	GRIMOIRE_API UE_DECLARE_GAMEPLAY_TAG_EXTERN(Status_Cursed);
	/** 풀멘 감전(젖은 대상): 잠깐 마비. 몸을 멈추는 것은 이 태그를 읽는 쪽(생물 · 사냥꾼 AI)이 맡는다 */
	GRIMOIRE_API UE_DECLARE_GAMEPLAY_TAG_EXTERN(Status_Shocked);

	// 연출 큐 — 저주가 걸린 동안 대상 몸에 어두운 표지(UGrimCueNotify_Curse, 에셋 GC_Magic_Curse)
	GRIMOIRE_API UE_DECLARE_GAMEPLAY_TAG_EXTERN(GameplayCue_Magic_Curse);

	// 무속성(R22) — 기본 공격 · 수리 같은 순수 마력. 상성표 · 반응 규칙표에 행이 없다(늘 ×1.0, 사물엔 충격만)
	GRIMOIRE_API UE_DECLARE_GAMEPLAY_TAG_EXTERN(Element_None);
}
