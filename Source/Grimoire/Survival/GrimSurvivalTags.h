#pragma once

#include "NativeGameplayTags.h"

// 생존 시스템 전용 GameplayTag. 서버가 임계값에 따라 ASC 에 복제 루스 태그로 붙인다(질병은 지속 GE 가 준다).
namespace GrimSurvivalTags
{
	GRIMOIRE_API UE_DECLARE_GAMEPLAY_TAG_EXTERN(Status_Hungry);
	GRIMOIRE_API UE_DECLARE_GAMEPLAY_TAG_EXTERN(Status_Starving);

	// 체온 단계 — 모자람 1 / 2 / 3+
	GRIMOIRE_API UE_DECLARE_GAMEPLAY_TAG_EXTERN(Status_Chilly);
	GRIMOIRE_API UE_DECLARE_GAMEPLAY_TAG_EXTERN(Status_Hypothermia);
	GRIMOIRE_API UE_DECLARE_GAMEPLAY_TAG_EXTERN(Status_Hypothermia_Severe);
	GRIMOIRE_API UE_DECLARE_GAMEPLAY_TAG_EXTERN(Status_Warm);
	GRIMOIRE_API UE_DECLARE_GAMEPLAY_TAG_EXTERN(Status_Hyperthermia);
	GRIMOIRE_API UE_DECLARE_GAMEPLAY_TAG_EXTERN(Status_Hyperthermia_Severe);

	// 피곤함 · 잠
	GRIMOIRE_API UE_DECLARE_GAMEPLAY_TAG_EXTERN(Status_Tired);
	GRIMOIRE_API UE_DECLARE_GAMEPLAY_TAG_EXTERN(Status_Exhausted);
	GRIMOIRE_API UE_DECLARE_GAMEPLAY_TAG_EXTERN(Status_Sleeping);

	// 쓰러짐
	GRIMOIRE_API UE_DECLARE_GAMEPLAY_TAG_EXTERN(Status_Downed);

	// 질병
	GRIMOIRE_API UE_DECLARE_GAMEPLAY_TAG_EXTERN(Status_Sick);
	GRIMOIRE_API UE_DECLARE_GAMEPLAY_TAG_EXTERN(Status_Sick_Stomach);
	GRIMOIRE_API UE_DECLARE_GAMEPLAY_TAG_EXTERN(Status_Sick_Cold);
	GRIMOIRE_API UE_DECLARE_GAMEPLAY_TAG_EXTERN(Status_Sick_Fever);

	// 질병 치료(Q190) — UGrimCureDiseaseEffect 의 에셋 태그. 신성 치료 마법 · 약이 이 GE 를 건다.
	GRIMOIRE_API UE_DECLARE_GAMEPLAY_TAG_EXTERN(Effect_Cure_Disease);

	// 출혈(Q295) — UGrimBleedingEffect 가 준다(상처마다 하나). 멎게 하는 GE(UGrimStopBleedingEffect)의 에셋 태그는 Effect.Cure.Bleeding.
	GRIMOIRE_API UE_DECLARE_GAMEPLAY_TAG_EXTERN(Status_Bleeding);
	GRIMOIRE_API UE_DECLARE_GAMEPLAY_TAG_EXTERN(Effect_Cure_Bleeding);
}
