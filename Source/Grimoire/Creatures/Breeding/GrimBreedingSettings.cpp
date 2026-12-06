#include "Creatures/Breeding/GrimBreedingSettings.h"
#include "HAL/IConsoleManager.h"

namespace GrimBreedingSettingsLocal
{
	/** 개발 빌드: 돌연변이 확률 덮어쓰기(-1 = 끔) */
	static TAutoConsoleVariable<float> CVarMutantChance(
		TEXT("grim.Breed.MutantChance"), -1.f,
		TEXT("번식 돌연변이 확률을 덮는다(0~1, -1 = 설정 그대로). 부모가 돌연변이여도 더하지 않고 이 값을 쓴다."),
		ECVF_Cheat);
}

FGrimBreedingTuning UGrimBreedingSettings::GetTuning()
{
	FGrimBreedingTuning Tuning = Get()->Tuning;
#if !UE_BUILD_SHIPPING
	const float Override = GrimBreedingSettingsLocal::CVarMutantChance.GetValueOnGameThread();
	if (Override >= 0.f)
	{
		Tuning.MutantChance = FMath::Clamp(Override, 0.f, 1.f);
		Tuning.MutantChancePerMutantParent = 0.f;
	}
#endif
	return Tuning;
}
