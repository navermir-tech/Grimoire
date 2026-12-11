// 사냥꾼 콘솔(개발 빌드, M6 갈래 H) — docs/systems/hunters 「시험용 부르기」, 2인 확인 Scripts/Factions/net_check_hunters.ps1 이 쓴다.
//   Grim.Hunters.Spawn <Tracker|Butcher|Officer> [거리 m=15] [수=1]  — 서버: 첫 플레이어 앞에 세운다(집 = 선 자리)
//   Grim.Hunters.Dump                                              — 이 프로세스에서 본 모든 사냥꾼 · 사냥꾼 전리품
//   Grim.Hunters.Shield <0|1> [플레이어 번호=0]                     — 서버: 방어막 태그(State.Shielded)를 붙이거나 뗀다(스쿠툼 자리)
//   Grim.Hunters.Damage <양> [종류|All=가까운 하나]                 — 서버: 사냥꾼에게 피해. 첫 플레이어가 친 것으로 친다(전리품 먼저)
//   Grim.Hunters.Engage                                            — 서버: 모든 사냥꾼이 첫 플레이어와 바로 싸운다
//   Grim.Hunters.Loot <종류> [번=1000]                              — 전리품을 여러 번 굴려 아이템마다 최소 · 최대 · 나온 번
//   Grim.Hunters.Clear                                             — 서버: 모두 지운다
//   Grim.Hunters.Reload                                            — 두 표를 다시 읽는다
//   Grim.Hunters.Cam [종류|Any] [거리 m=5] [옆 각도=70]               — 그 사냥꾼을 옆에서 보는 고정 카메라(화면 확인 shoot_hunters.ps1)
#include "Factions/Hunters/GrimHunter.h"
#include "Factions/Hunters/GrimHunterProjectile.h"
#include "Factions/Hunters/GrimHunterSettings.h"
#include "Items/GrimItemPickup.h"
#include "Items/GrimItemStatics.h"
#include "Survival/GrimVitalAttributeSet.h"
#include "AbilitySystemComponent.h"
#include "AbilitySystemGlobals.h"
#include "Engine/Engine.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/GameStateBase.h"
#include "GameFramework/PlayerState.h"
#include "HAL/IConsoleManager.h"

#if !UE_BUILD_SHIPPING

namespace GrimHunterDebugLocal
{
	const TCHAR* NetModeName(const UWorld* World)
	{
		return World->GetNetMode() == NM_Client ? TEXT("Client") : TEXT("Server");
	}

	template <typename FunctionType>
	void ForGameWorlds(bool bServerOnly, FunctionType Function)
	{
		if (!GEngine)
		{
			return;
		}
		for (const FWorldContext& Context : GEngine->GetWorldContexts())
		{
			UWorld* World = Context.World();
			if (World && World->IsGameWorld() && (!bServerOnly || World->GetNetMode() != NM_Client))
			{
				Function(World);
			}
		}
	}

	APawn* FindPlayerPawn(UWorld* World, int32 Index)
	{
		const AGameStateBase* GameState = World->GetGameState();
		if (!GameState || !GameState->PlayerArray.IsValidIndex(Index) || !GameState->PlayerArray[Index])
		{
			return nullptr;
		}
		return GameState->PlayerArray[Index]->GetPawn();
	}

	void Spawn(const TArray<FString>& Args)
	{
		const FName Kind = Args.Num() > 0 ? FName(*Args[0]) : FName(TEXT("Tracker"));
		const float Distance = (Args.Num() > 1 ? FCString::Atof(*Args[1]) : 15.f) * 100.f;
		const int32 Count = Args.Num() > 2 ? FMath::Clamp(FCString::Atoi(*Args[2]), 1, 64) : 1;
		ForGameWorlds(true, [&](UWorld* World)
		{
			APawn* Player = FindPlayerPawn(World, 0);
			if (!Player)
			{
				UE_LOG(LogGrimHunters, Warning, TEXT("Grim.Hunters.Spawn: 플레이어가 없다"));
				return;
			}
			const FVector Forward = Player->GetActorForwardVector().GetSafeNormal2D();
			for (int32 Index = 0; Index < Count; ++Index)
			{
				// 여럿이면 플레이어를 보는 반원에 고르게
				const float Spread = Count > 1 ? (Index / static_cast<float>(Count - 1) - 0.5f) * 120.f : 0.f;
				const FVector Direction = FRotator(0.f, Spread, 0.f).RotateVector(Forward);
				const FVector Probe = Player->GetActorLocation() + Direction * Distance + FVector(0.f, 0.f, 200.f);
				const FVector Feet = UGrimItemStatics::FindDropLocation(World, Probe, 0.f, Player);
				const float Yaw = (-Direction).Rotation().Yaw;
				if (AGrimHunter* Hunter = AGrimHunter::SpawnHunter(World, Kind, Feet, Yaw))
				{
					UE_LOG(LogGrimHunters, Display, TEXT("Grim.Hunters.Spawn %s #%d at %s (%.0f m)"), *Kind.ToString(), Hunter->GetSerial(), *Feet.ToCompactString(), Distance / 100.f);
				}
			}
		});
	}

	void Dump()
	{
		ForGameWorlds(false, [](UWorld* World)
		{
			const APawn* Player = FindPlayerPawn(World, 0);
			TArray<AGrimHunter*> Hunters;
			for (TActorIterator<AGrimHunter> It(World); It; ++It)
			{
				Hunters.Add(*It);
			}
			Hunters.Sort([](const AGrimHunter& A, const AGrimHunter& B) { return A.GetSerial() < B.GetSerial(); });
			for (const AGrimHunter* Hunter : Hunters)
			{
				UE_LOG(LogGrimHunters, Display, TEXT("[HunterDump] %s #%d kind=%s state=%s hp=%.1f/%.1f down=%d enraged=%d casts=%d target=%s dist=%.1f map=(%.0f,%.0f) z=%.1f"),
					NetModeName(World), Hunter->GetSerial(), *Hunter->GetKind().ToString(), GrimHunterMath::StateName(Hunter->GetState()),
					Hunter->GetHealth(), Hunter->GetMaxHealth(), Hunter->IsDown() ? 1 : 0, Hunter->IsEnraged() ? 1 : 0, Hunter->GetCastCount(),
					*GetNameSafe(Hunter->GetTarget()), Player ? FVector::Dist(Player->GetActorLocation(), Hunter->GetActorLocation()) / 100.f : -1.f,
					// 지도 자리(U = Y/100 + 1000, V = X/100 + 380 m)와 높이 m — 마루 싸움에서 절벽으로 떨어지는지 본다(갈래 Q 12-11)
					Hunter->GetActorLocation().Y / 100.f + 1000.f, Hunter->GetActorLocation().X / 100.f + 380.f, Hunter->GetActorLocation().Z / 100.f);
			}
			// 바닥의 줍기 아이템(전리품 비교)
			TMap<FName, int32> Pickups;
			for (TActorIterator<AGrimItemPickup> It(World); It; ++It)
			{
				Pickups.FindOrAdd(It->GetItem().ItemId) += It->GetItem().Count;
			}
			TArray<FString> PickupText;
			Pickups.KeySort([](const FName& A, const FName& B) { return A.LexicalLess(B); });
			for (const TPair<FName, int32>& Pair : Pickups)
			{
				PickupText.Add(FString::Printf(TEXT("%s=%d"), *Pair.Key.ToString(), Pair.Value));
			}
			// 플레이어 체력(막기 · 피하기 비교) — PlayerId 차례로(복제되어 두 쪽이 같다. 먼저 들어온 호스트가 첫 칸)
			TArray<TPair<int32, FString>> Players;
			if (const AGameStateBase* GameState = World->GetGameState())
			{
				for (const APlayerState* PlayerState : GameState->PlayerArray)
				{
					const UAbilitySystemComponent* ASC = UAbilitySystemGlobals::GetAbilitySystemComponentFromActor(PlayerState);
					if (PlayerState && ASC)
					{
						Players.Emplace(PlayerState->GetPlayerId(), FString::Printf(TEXT("p%d:%.1f%s"), PlayerState->GetPlayerId(),
							ASC->GetNumericAttribute(UGrimVitalAttributeSet::GetHealthAttribute()),
							ASC->HasMatchingGameplayTag(GrimHunterTags::State_Shielded) ? TEXT("(막음)") : TEXT("")));
					}
				}
			}
			Players.Sort([](const TPair<int32, FString>& A, const TPair<int32, FString>& B) { return A.Key < B.Key; });
			TArray<FString> PlayerText;
			for (const TPair<int32, FString>& Entry : Players)
			{
				PlayerText.Add(Entry.Value);
			}
			UE_LOG(LogGrimHunters, Display, TEXT("[HunterDump] %s count=%d blocked=%d pickups={%s} players={%s}"), NetModeName(World), Hunters.Num(),
				AGrimHunterProjectile::GetBlockedCount(), *FString::Join(PickupText, TEXT(",")), *FString::Join(PlayerText, TEXT(",")));
		});
	}

	void Shield(const TArray<FString>& Args)
	{
		const bool bOn = Args.Num() > 0 ? FCString::Atoi(*Args[0]) != 0 : true;
		const int32 Index = Args.Num() > 1 ? FCString::Atoi(*Args[1]) : 0;
		ForGameWorlds(true, [&](UWorld* World)
		{
			const AGameStateBase* GameState = World->GetGameState();
			APlayerState* PlayerState = GameState && GameState->PlayerArray.IsValidIndex(Index) ? GameState->PlayerArray[Index].Get() : nullptr;
			UAbilitySystemComponent* ASC = UAbilitySystemGlobals::GetAbilitySystemComponentFromActor(PlayerState);
			if (!ASC)
			{
				UE_LOG(LogGrimHunters, Warning, TEXT("Grim.Hunters.Shield: 플레이어 %d 가 없다"), Index);
				return;
			}
			ASC->SetLooseGameplayTagCount(GrimHunterTags::State_Shielded, bOn ? 1 : 0, EGameplayTagReplicationState::TagOnly);
			UE_LOG(LogGrimHunters, Display, TEXT("Grim.Hunters.Shield %s — %s"), bOn ? TEXT("폄") : TEXT("걷음"), *PlayerState->GetPlayerName());
		});
	}

	void Damage(const TArray<FString>& Args)
	{
		const float Amount = Args.Num() > 0 ? FCString::Atof(*Args[0]) : 10.f;
		const FString Filter = Args.Num() > 1 ? Args[1] : FString();
		ForGameWorlds(true, [&](UWorld* World)
		{
			APawn* Player = FindPlayerPawn(World, 0);
			AGrimHunter* Nearest = nullptr;
			for (TActorIterator<AGrimHunter> It(World); It; ++It)
			{
				if (It->IsDown())
				{
					continue;
				}
				if (Filter.Equals(TEXT("All"), ESearchCase::IgnoreCase))
				{
					It->ApplyDebugDamage(Amount, Player);
					continue;
				}
				if (!Filter.IsEmpty() && It->GetKind() != FName(*Filter))
				{
					continue;
				}
				if (!Nearest || (Player && FVector::Dist(It->GetActorLocation(), Player->GetActorLocation()) < FVector::Dist(Nearest->GetActorLocation(), Player->GetActorLocation())))
				{
					Nearest = *It;
				}
			}
			if (Nearest)
			{
				Nearest->ApplyDebugDamage(Amount, Player);
			}
		});
	}

	void Engage()
	{
		ForGameWorlds(true, [](UWorld* World)
		{
			APawn* Player = FindPlayerPawn(World, 0);
			for (TActorIterator<AGrimHunter> It(World); It; ++It)
			{
				It->EngageServer(Player);
			}
		});
	}

	void Loot(const TArray<FString>& Args)
	{
		const FName Kind = Args.Num() > 0 ? FName(*Args[0]) : FName(TEXT("Tracker"));
		const int32 Times = Args.Num() > 1 ? FMath::Clamp(FCString::Atoi(*Args[1]), 1, 100000) : 1000;
		const FGrimHunterCatalog& Catalog = UGrimHunterSettings::GetCatalog();
		const FGrimHunterDef* Def = Catalog.FindHunter(Kind);
		const FGrimHunterLootRow* Row = Def ? Catalog.FindLoot(Def->Loot) : nullptr;
		if (!Row)
		{
			UE_LOG(LogGrimHunters, Warning, TEXT("Grim.Hunters.Loot: %s 의 전리품 줄이 없다"), *Kind.ToString());
			return;
		}
		struct FStat { int32 Min = MAX_int32; int32 Max = 0; int32 Hits = 0; };
		TMap<FName, FStat> Stats;
		TArray<FName> Skipped;
		FRandomStream Rng(1234);
		for (int32 Index = 0; Index < Times; ++Index)
		{
			for (const FGrimHunterLootDrop& Drop : GrimHunterMath::RollLoot(*Row, Rng, UGrimHunterSettings::Get()->SolItem, [](FName Item) { return UGrimItemStatics::IsKnownItem(Item); }, &Skipped))
			{
				FStat& Stat = Stats.FindOrAdd(Drop.Item);
				Stat.Min = FMath::Min(Stat.Min, Drop.Count);
				Stat.Max = FMath::Max(Stat.Max, Drop.Count);
				++Stat.Hits;
			}
		}
		for (const TPair<FName, FStat>& Pair : Stats)
		{
			UE_LOG(LogGrimHunters, Display, TEXT("[HunterLoot] %s %s min=%d max=%d rate=%.3f"), *Kind.ToString(), *Pair.Key.ToString(), Pair.Value.Min, Pair.Value.Max, Pair.Value.Hits / static_cast<float>(Times));
		}
		for (const FName& Item : Skipped)
		{
			UE_LOG(LogGrimHunters, Display, TEXT("[HunterLoot] %s %s skipped(아이템 표에 없음)"), *Kind.ToString(), *Item.ToString());
		}
	}

	void Clear()
	{
		ForGameWorlds(true, [](UWorld* World)
		{
			int32 Count = 0;
			for (TActorIterator<AGrimHunter> It(World); It; ++It)
			{
				It->Destroy();
				++Count;
			}
			UE_LOG(LogGrimHunters, Display, TEXT("Grim.Hunters.Clear %d"), Count);
		});
	}

	/** 그 종류에서 가장 나중에 선 사냥꾼(쓰러지지 않은 것을 먼저)을 대상 쪽에서 옆으로 돈 자리에서 보는 고정 카메라(Grim.Cam) — 화면 확인용 */
	void Cam(const TArray<FString>& Args)
	{
		const FString KindText = Args.Num() > 0 ? Args[0] : TEXT("Any");
		const bool bAny = KindText.Equals(TEXT("Any"), ESearchCase::IgnoreCase);
		const float Distance = (Args.Num() > 1 ? FCString::Atof(*Args[1]) : 5.f) * 100.f;
		const float Side = Args.Num() > 2 ? FCString::Atof(*Args[2]) : 70.f;
		ForGameWorlds(true, [&](UWorld* World)
		{
			AGrimHunter* Best = nullptr;
			for (TActorIterator<AGrimHunter> It(World); It; ++It)
			{
				AGrimHunter* Hunter = *It;
				if (Hunter->IsActorBeingDestroyed() || (!bAny && Hunter->GetKind() != FName(*KindText)))
				{
					continue;
				}
				const bool bBetter = !Best || (Best->IsDown() && !Hunter->IsDown()) || (Best->IsDown() == Hunter->IsDown() && Hunter->GetSerial() > Best->GetSerial());
				if (bBetter)
				{
					Best = Hunter;
				}
			}
			if (!Best)
			{
				UE_LOG(LogGrimHunters, Warning, TEXT("Grim.Hunters.Cam: %s 사냥꾼이 없다"), *KindText);
				return;
			}
			const APawn* Player = FindPlayerPawn(World, 0);
			const FVector Center = Best->GetActorLocation();
			FVector Toward = Player ? (Player->GetActorLocation() - Center).GetSafeNormal2D() : Best->GetActorForwardVector().GetSafeNormal2D();
			if (Toward.IsNearlyZero())
			{
				Toward = FVector::ForwardVector;
			}
			// 대상 쪽에서 옆으로 Side 도 돈 자리, 완드 높이(몸 가운데 + 40)를 본다
			const FVector Camera = Center + FRotator(0.f, Side, 0.f).RotateVector(Toward) * Distance + FVector(0.f, 0.f, 60.f);
			const FRotator Look = (Center + FVector(0.f, 0.f, 40.f) - Camera).Rotation();
			GEngine->Exec(World, *FString::Printf(TEXT("Grim.Cam %.0f %.0f %.0f %.1f %.1f 50"), Camera.X, Camera.Y, Camera.Z, Look.Pitch, Look.Yaw));
			UE_LOG(LogGrimHunters, Display, TEXT("Grim.Hunters.Cam #%d %s at %s ← 카메라 %s"), Best->GetSerial(), *Best->GetKind().ToString(), *Center.ToCompactString(), *Camera.ToCompactString());
		});
	}

	FAutoConsoleCommand GCam(TEXT("Grim.Hunters.Cam"), TEXT("Grim.Hunters.Cam [종류|Any] [거리 m=5] [옆 각도=70] — 가장 나중에 선 그 종류 사냥꾼을 보는 고정 카메라(Grim.Cam, 인자 없는 Grim.Cam 으로 돌아옴)"), FConsoleCommandWithArgsDelegate::CreateStatic(&Cam));
	FAutoConsoleCommand GSpawn(TEXT("Grim.Hunters.Spawn"), TEXT("Grim.Hunters.Spawn <Tracker|Butcher|Officer> [거리 m=15] [수=1] — 서버: 첫 플레이어 앞에 사냥꾼을 세운다"), FConsoleCommandWithArgsDelegate::CreateStatic(&Spawn));
	FAutoConsoleCommand GDump(TEXT("Grim.Hunters.Dump"), TEXT("사냥꾼 · 바닥 전리품을 로그에([HunterDump])"), FConsoleCommandDelegate::CreateStatic(&Dump));
	FAutoConsoleCommand GShield(TEXT("Grim.Hunters.Shield"), TEXT("Grim.Hunters.Shield <0|1> [플레이어 번호] — 서버: 방어막 태그(스쿠툼 자리)"), FConsoleCommandWithArgsDelegate::CreateStatic(&Shield));
	FAutoConsoleCommand GDamage(TEXT("Grim.Hunters.Damage"), TEXT("Grim.Hunters.Damage <양> [종류|All] — 서버: 사냥꾼에게 피해(첫 플레이어가 친 것으로)"), FConsoleCommandWithArgsDelegate::CreateStatic(&Damage));
	FAutoConsoleCommand GEngage(TEXT("Grim.Hunters.Engage"), TEXT("서버: 모든 사냥꾼이 첫 플레이어와 바로 싸운다"), FConsoleCommandDelegate::CreateStatic(&Engage));
	FAutoConsoleCommand GLoot(TEXT("Grim.Hunters.Loot"), TEXT("Grim.Hunters.Loot <종류> [번] — 전리품을 여러 번 굴린 범위([HunterLoot])"), FConsoleCommandWithArgsDelegate::CreateStatic(&Loot));
	FAutoConsoleCommand GClear(TEXT("Grim.Hunters.Clear"), TEXT("서버: 사냥꾼을 모두 지운다"), FConsoleCommandDelegate::CreateStatic(&Clear));
	FAutoConsoleCommand GReload(TEXT("Grim.Hunters.Reload"), TEXT("Hunters.csv · HunterLoot.csv 를 다시 읽는다"), FConsoleCommandDelegate::CreateStatic(&UGrimHunterSettings::ReloadCatalog));
}

#endif
