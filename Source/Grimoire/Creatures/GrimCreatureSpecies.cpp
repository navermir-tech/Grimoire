#include "Creatures/GrimCreatureSpecies.h"
#include "Creatures/GrimCreatureMath.h"
#include "Creatures/GrimCreatureSettings.h"
#include "HAL/IConsoleManager.h"
#include "Misc/App.h"
#include "Misc/DataValidation.h"
#include "Misc/PackageName.h"

DEFINE_LOG_CATEGORY(LogGrimCreatures);

namespace GrimCreatureSpeciesLocal
{
	// 전후 비교 · 끄기: 0 이면 이 PC 에 로컬 몸이 있어도 종 데이터의 몸으로 그린다. 종마다 처음 읽을 때 한 번만 본다 —
	// 도는 중에 바꾸면 이미 만든 몸의 메시와 동작이 서로 다른 묶음에서 올 수 있어서다(실행 인자 -ExecCmds 로 그 종이 나오기 전에 넣는다)
	static TAutoConsoleVariable<int32> CVarLocalRigBody(TEXT("Grim.Creature.LocalRigBody"), 1,
		TEXT("로컬 전용 리깅 몸(설정 LocalRigBodyRoot) 1 켬 / 0 끔 — 종마다 처음 읽을 때 한 번 본다"));
}

const FGrimCreatureRigBody& UGrimCreatureSpecies::GetRigBody() const
{
	if (!bLocalBodyResolved)
	{
		UGrimCreatureSpecies* Self = const_cast<UGrimCreatureSpecies*>(this);
		Self->bLocalBodyResolved = true;
		Self->LocalBody = nullptr;
		const FName Id = SpeciesId.IsNone() ? GetFName() : SpeciesId;
		// 보이는 것만 바꾸므로 그리지 않는 프로세스(전용 서버 · -nullrhi 점검)는 찾지 않는다 — 그쪽은 리깅 몸을 아예 싣지 않는다
		if (FApp::CanEverRender() && GrimCreatureSpeciesLocal::CVarLocalRigBody.GetValueOnGameThread() != 0 && !UGrimCreatureSettings::Get()->LocalRigBodySkip.Contains(Id))
		{
			const FString Path = GrimCreatureMath::MakeLocalRigBodyPath(UGrimCreatureSettings::Get()->LocalRigBodyRoot, Id);
			if (!Path.IsEmpty() && FPackageName::DoesPackageExist(FPackageName::ObjectPathToPackageName(Path)))
			{
				UGrimCreatureLocalBody* Found = LoadObject<UGrimCreatureLocalBody>(nullptr, *Path, nullptr, LOAD_NoWarn);
				if (Found && Found->RigBody.IsSet())
				{
					Self->LocalBody = Found;
				}
				else
				{
					UE_LOG(LogGrimCreatures, Warning, TEXT("[%s] 로컬 몸 %s 을 못 쓴다(클래스가 다르거나 메시 칸이 빔) — 종 데이터의 몸으로"), *Id.ToString(), *Path);
				}
			}
		}
		if (FApp::CanEverRender())
		{
			if (LocalBody)
			{
				UE_LOG(LogGrimCreatures, Log, TEXT("[%s] 리깅 몸 = 로컬 %s(메시 %s)"), *Id.ToString(), *LocalBody->GetPathName(), *LocalBody->RigBody.Mesh.ToString());
			}
			else if (RigBody.IsSet())
			{
				UE_LOG(LogGrimCreatures, Log, TEXT("[%s] 리깅 몸 = 종 데이터(메시 %s)"), *Id.ToString(), *RigBody.Mesh.ToString());
			}
		}
	}
	return LocalBody ? LocalBody->RigBody : RigBody;
}

const FGrimCreatureAttack* UGrimCreatureSpecies::FindAttack(const FGameplayTag& Element) const
{
	return Attacks.FindByPredicate([&Element](const FGrimCreatureAttack& Attack) { return Attack.Element == Element; });
}

FGameplayTag UGrimCreatureSpecies::RequestTag(FName TagName)
{
	return FGameplayTag::RequestGameplayTag(TagName, false);
}

FGameplayTagContainer UGrimCreatureSpecies::MakeTagContainer(const TArray<FName>& TagNames)
{
	FGameplayTagContainer Container;
	for (const FName& Name : TagNames)
	{
		const FGameplayTag Tag = FGameplayTag::RequestGameplayTag(Name, false);
		if (Tag.IsValid())
		{
			Container.AddTag(Tag);
		}
	}
	return Container;
}

#if WITH_EDITOR
EDataValidationResult UGrimCreatureSpecies::IsDataValid(FDataValidationContext& Context) const
{
	EDataValidationResult Result = Super::IsDataValid(Context);
	auto Fail = [&Context, &Result](const FString& Message)
	{
		Context.AddError(FText::FromString(Message));
		Result = EDataValidationResult::Invalid;
	};

	if (SpeciesId.IsNone())
	{
		Fail(TEXT("SpeciesId 가 비었다"));
	}
	// R35: 속성은 하나 또는 둘, 무속성 생물은 없다.
	if (!PrimaryElement.IsValid())
	{
		Fail(TEXT("주속성이 없다(무속성 생물은 없다 — R35)"));
	}
	if (SecondaryElement.IsValid() && SecondaryElement == PrimaryElement)
	{
		Fail(TEXT("부속성이 주속성과 같다"));
	}
	if (ColorRegions.Num() < 1 || ColorRegions.Num() > 6)
	{
		Fail(TEXT("색 영역은 1~6개"));
	}
	for (const FGrimCreatureBodyPart& Part : BodyParts)
	{
		if (!ColorRegions.IsValidIndex(Part.ColorRegion))
		{
			Fail(FString::Printf(TEXT("부위 %s 의 색 영역 %d 이 없다"), *Part.PartName.ToString(), Part.ColorRegion));
		}
	}
	if (HerdSizeMax < HerdSizeMin)
	{
		Fail(TEXT("무리 크기 최대 < 최소"));
	}
	for (const FGrimCreatureAttack& Attack : Attacks)
	{
		if (!Attack.Element.IsValid())
		{
			Fail(FString::Printf(TEXT("공격 %s 에 속성이 없다"), *Attack.AttackName.ToString()));
		}
	}
	return Result;
}
#endif
