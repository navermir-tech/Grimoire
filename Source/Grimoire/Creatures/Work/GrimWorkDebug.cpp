// 일꾼 개발용 콘솔(docs/systems/creature-work 「콘솔」).

#include "Creatures/Work/GrimWorkBoard.h"
#include "Creatures/Work/GrimWorkOrderComponent.h"
#include "Creatures/Work/GrimWorkSettings.h"
#include "Creatures/GrimCreature.h"
#include "Creatures/GrimCreatureSettings.h"
#include "Creatures/GrimCreatureSpecies.h"
#include "Base/GrimBaseStations.h"
#include "AbilitySystemComponent.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/PlayerState.h"
#include "HAL/IConsoleManager.h"

#if !UE_BUILD_SHIPPING

namespace GrimWorkDebugLocal // 유니티 빌드 이름 충돌 방지
{
	/** Grim.Work.Set <일> <0|1> — 이 기기의 플레이어로서 거점의 모든 일꾼에게(화면의 단추와 같은 길) */
	void Set(const TArray<FString>& Args, UWorld* World)
	{
		const APlayerController* Player = World ? World->GetFirstPlayerController() : nullptr;
		UGrimWorkOrderComponent* Order = Player && Player->PlayerState ? Player->PlayerState->FindComponentByClass<UGrimWorkOrderComponent>() : nullptr;
		if (Args.Num() < 2 || !Order)
		{
			UE_LOG(LogGrimWork, Warning, TEXT("Grim.Work.Set <일> <0|1> — 일꾼 시키기 컴포넌트 %s"), Order ? TEXT("있음") : TEXT("없음"));
			return;
		}
		for (AGrimCreature* Creature : TActorRange<AGrimCreature>(World))
		{
			if (UGrimWorkBoard::FindFor(*Creature))
			{
				Order->ServerSetWork(Creature, FName(*Args[0]), FCString::Atoi(*Args[1]) != 0);
			}
		}
	}

	/** Grim.Work.Plant [작물=Grain] [자람 초=0] — 서버: 빈 밭마다 심는다 */
	void Plant(const TArray<FString>& Args, UWorld* World)
	{
		for (AGrimFarmPlot* Plot : TActorRange<AGrimFarmPlot>(World))
		{
			if (Plot->HasAuthority() && Plot->Plant(Args.IsValidIndex(0) ? FName(*Args[0]) : FName(TEXT("Grain"))) && Args.IsValidIndex(1))
			{
				Plot->AdvanceGrowth(FCString::Atof(*Args[1]));
			}
		}
	}

	/** Grim.Work.Aptitude <종> <적성 태그> — 이 기기에서만, 켜 둔 동안 종에 적성을 더한다(종 데이터에 넣기 전 시험) */
	void Aptitude(const TArray<FString>& Args)
	{
		UGrimCreatureSpecies* Species = Args.Num() >= 2 ? UGrimCreatureSettings::Get()->FindSpecies(FName(*Args[0])) : nullptr;
		if (Species)
		{
			Species->WorkTags.AddTag(FGameplayTag::RequestGameplayTag(FName(*Args[1]), false));
		}
	}

	/** Grim.Work.Dump — 이 기기가 보는 일꾼과 밭 */
	void Dump(UWorld* World)
	{
		if (!World)
		{
			return;
		}
		const TCHAR* Side = World->GetNetMode() == NM_Client ? TEXT("Client") : TEXT("Server");
		for (AGrimCreature* Creature : TActorRange<AGrimCreature>(World))
		{
			const UGrimWorkBoard* Board = UGrimWorkBoard::FindFor(*Creature);
			for (const FGrimWorkDefinition& Work : Board ? UGrimWorkSettings::GetWorks() : TArray<FGrimWorkDefinition>())
			{
				if (Creature->GetSpecies() && Creature->GetSpecies()->WorkTags.HasTag(Work.Row.WorkTag))
				{
					UE_LOG(LogGrimWork, Display, TEXT("[WorkDump %s] 일꾼 %s.%d %s 켜짐=%d 하는중=%d"), Side, *Creature->GetInstance().SpeciesId.ToString(), Creature->GetInstance().Seed, *Work.Id.ToString(),
						Board->IsOn(*Creature, Work.Id) ? 1 : 0, Creature->GetAbilitySystemComponent()->HasMatchingGameplayTag(Work.Row.WorkTag) ? 1 : 0);
				}
			}
		}
		for (const AGrimFarmPlot* Plot : TActorRange<AGrimFarmPlot>(World))
		{
			UE_LOG(LogGrimWork, Display, TEXT("[WorkDump %s] 밭 %s 작물=%s 물기=%.0f 젖음=%d"), Side, *Plot->GetActorLocation().ToCompactString(), *Plot->GetCropId().ToString(), Plot->GetMoisture(), Plot->GetMoisture() > 0.f ? 1 : 0);
		}
	}
}

static FAutoConsoleCommandWithWorldAndArgs GGrimWorkSetCommand(TEXT("Grim.Work.Set"), TEXT("거점의 모든 일꾼에게 일을 켜고 끈다: <일> <0|1>"),
	FConsoleCommandWithWorldAndArgsDelegate::CreateStatic(&GrimWorkDebugLocal::Set));
static FAutoConsoleCommandWithWorldAndArgs GGrimWorkPlantCommand(TEXT("Grim.Work.Plant"), TEXT("서버: 빈 밭마다 심는다. [작물=Grain] [자람 초=0]"),
	FConsoleCommandWithWorldAndArgsDelegate::CreateStatic(&GrimWorkDebugLocal::Plant));
static FAutoConsoleCommand GGrimWorkAptitudeCommand(TEXT("Grim.Work.Aptitude"), TEXT("이 기기에서만 종에 일 적성을 더한다: <종> <적성 태그>"),
	FConsoleCommandWithArgsDelegate::CreateStatic(&GrimWorkDebugLocal::Aptitude));
static FAutoConsoleCommandWithWorld GGrimWorkDumpCommand(TEXT("Grim.Work.Dump"), TEXT("이 기기가 보는 일꾼과 밭을 적는다"),
	FConsoleCommandWithWorldDelegate::CreateStatic(&GrimWorkDebugLocal::Dump));

#endif
