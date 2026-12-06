// 마법 디버그 콘솔 명령 — 헤드리스 리슨 서버 + 클라이언트로 완드 부착 · 전달 방식 복제를 확인할 때 쓴다
// (Scripts/Integration/net_check.ps1 · net_check_delivery.ps1). 지연(초)을 받는 건 -ExecCmds 가 맵 · 접속보다 먼저 실행되기 때문이다.

#include "Magic/GrimWand.h"
#include "MagicFX/GrimMagicFXSettings.h"
#include "Magic/GrimSpellAbility.h"
#include "Magic/GrimSpellDefinition.h"
#include "Magic/GrimSpellDelivery.h"
#include "Magic/GrimSpellProjectile.h"
#include "MagicFX/GrimMagicFXStatics.h"
#include "MagicFX/GrimMagicFXVisualSet.h"
#include "Core/GrimSpellFXTypes.h"
#include "Core/GrimElementalTypes.h"
#include "Survival/GrimVitalAttributeSet.h"
#include "AbilitySystemComponent.h"
#include "AbilitySystemGlobals.h"
#include "Components/SkeletalMeshComponent.h"
#include "Containers/Ticker.h"
#include "Engine/Engine.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Components/CapsuleComponent.h"
#include "GameFramework/Character.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/PlayerState.h"
#include "HAL/IConsoleManager.h"
#include "NiagaraComponent.h"

#if !UE_BUILD_SHIPPING

DEFINE_LOG_CATEGORY_STATIC(LogGrimMagicDebug, Log, All);

namespace GrimMagicDebugLocal // 유니티 빌드에서 GrimInteractionDebug 의 같은 이름 도우미와 부딪히지 않게 이름을 붙인다
{
	const TCHAR* NetModeName(const UWorld* World)
	{
		switch (World->GetNetMode())
		{
		case NM_Client: return TEXT("Client");
		case NM_ListenServer: return TEXT("ListenServer");
		case NM_DedicatedServer: return TEXT("DedicatedServer");
		default: return TEXT("Standalone");
		}
	}

	/** Delay 초 뒤(0 이면 바로) 이 프로세스의 게임 월드마다 Fn 을 부른다 */
	void RunInGameWorlds(float Delay, TFunction<void(UWorld*)> Fn)
	{
		auto RunNow = [Fn]()
		{
			for (const FWorldContext& Context : GEngine->GetWorldContexts())
			{
				if (UWorld* World = Context.World(); World && World->IsGameWorld())
				{
					Fn(World);
				}
			}
		};
		if (Delay <= 0.f)
		{
			RunNow();
			return;
		}
		FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateLambda([RunNow](float)
		{
			RunNow();
			return false;
		}), Delay);
	}

	void RunLater(float Delay, TFunction<void()> Fn)
	{
		FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateLambda([Fn](float)
		{
			Fn();
			return false;
		}), FMath::Max(Delay, 0.001f));
	}

	float ParseFloat(const TArray<FString>& Args, int32 Index, float Default)
	{
		return Args.IsValidIndex(Index) ? FCString::Atof(*Args[Index]) : Default;
	}

	/** 클래스 이름에 Filter 가 든 액터 중 월드 원점에 가장 가까운 것 — 서버 · 클라이언트가 같은 것을 고른다 */
	AActor* FindTestTarget(UWorld* World, const FString& Filter)
	{
		if (Filter.IsEmpty() || Filter == TEXT("None"))
		{
			return nullptr;
		}
		// 「OtherPlayer」: 이 프로세스의 로컬 폰 말고 가장 가까운 다른 플레이어 폰(아군 마법 — 쿠라 2인 점검, Q296)
		if (Filter == TEXT("OtherPlayer"))
		{
			const APlayerController* LocalPC = World->GetFirstPlayerController();
			const APawn* Me = LocalPC ? LocalPC->GetPawn() : nullptr;
			AActor* Nearest = nullptr;
			double NearestSq = TNumericLimits<double>::Max();
			for (TActorIterator<APawn> It(World); It; ++It)
			{
				if (*It == Me || !It->GetPlayerState())
				{
					continue;
				}
				const double DistSq = Me ? FVector::DistSquared(It->GetActorLocation(), Me->GetActorLocation()) : It->GetActorLocation().SizeSquared();
				if (DistSq < NearestSq)
				{
					NearestSq = DistSq;
					Nearest = *It;
				}
			}
			return Nearest;
		}
		AActor* Best = nullptr;
		double BestDistSq = TNumericLimits<double>::Max();
		for (TActorIterator<AActor> It(World); It; ++It)
		{
			// 컨트롤러는 건너뛴다 — 「Creature」가 GrimCreatureAIController 에도 걸려, 서버에서는 폰이 아니라 소환 자리에 남은 컨트롤러를 겨눴다(12-07 화면)
			if (It->IsA<AController>() || !It->GetClass()->GetName().Contains(Filter))
			{
				continue;
			}
			const double DistSq = It->GetActorLocation().SizeSquared();
			if (DistSq < BestDistSq)
			{
				BestDistSq = DistSq;
				Best = *It;
			}
		}
		return Best;
	}

	void DumpWandsInWorld(UWorld* World)
	{
		const TCHAR* NetMode = NetModeName(World);
		for (TActorIterator<AGrimWand> It(World); It; ++It)
		{
			const USceneComponent* Parent = It->GetRootComponent()->GetAttachParent();
			const FName Socket = It->GetRootComponent()->GetAttachSocketName();
			// 손 소켓에서 완드 원점까지 거리 — 제대로 붙었으면 0 이다.
			const float Offset = Parent ? FVector::Dist(Parent->GetSocketLocation(Socket), It->GetActorLocation()) : -1.f;
			UE_LOG(LogGrimMagicDebug, Display, TEXT("[%s] %s owner=%s parent=%s socket=%s offset=%.1fcm muzzle=%s"),
				NetMode, *It->GetName(), *GetNameSafe(It->GetOwner()),
				Parent ? *FString::Printf(TEXT("%s.%s"), *GetNameSafe(Parent->GetOwner()), *Parent->GetName()) : TEXT("None"),
				*Socket.ToString(), Offset, *It->GetMuzzleTransform().GetLocation().ToCompactString());

			// 쥐는 자세를 정할 때 쓰는 값: 손 소켓 공간에서 본 엄지 · 가운뎃손가락 · 완드 끝 · 폰 앞 방향.
			if (const USkeletalMeshComponent* SkelMesh = Cast<USkeletalMeshComponent>(Parent))
			{
				const FTransform Hand = SkelMesh->GetSocketTransform(Socket);
				auto Local = [&Hand](const FVector& World) { return Hand.InverseTransformPositionNoScale(World).GetSafeNormal(); };
				UE_LOG(LogGrimMagicDebug, Display, TEXT("[%s]   hand space: thumb=%s middle=%s muzzle=%s pawnFwd=%s pawnUp=%s"), NetMode,
					*Local(SkelMesh->GetSocketLocation(TEXT("thumb_02_r"))).ToCompactString(),
					*Local(SkelMesh->GetSocketLocation(TEXT("middle_02_r"))).ToCompactString(),
					*Local(It->GetMuzzleTransform().GetLocation()).ToCompactString(),
					*Hand.InverseTransformVectorNoScale(SkelMesh->GetOwner()->GetActorForwardVector()).ToCompactString(),
					*Hand.InverseTransformVectorNoScale(SkelMesh->GetOwner()->GetActorUpVector()).ToCompactString());
			}
		}
	}

	/** Grim.Magic.DumpWands [Delay] — 이 프로세스에서 본 완드의 부착 부모 · 소켓 · 손에서 떨어진 거리 */
	void DumpWandsCommand(const TArray<FString>& Args)
	{
		RunInGameWorlds(ParseFloat(Args, 0, 0.f), [](UWorld* World) { DumpWandsInWorld(World); });
	}

	/**
	 * Grim.Magic.Place <TargetClass> <DistanceCm> [Delay] — 서버: 원격 클라이언트 폰을 대상(원점에 가장 가까운 그 클래스)의 −X 쪽
	 * Distance 만큼 떨어진 곳으로 옮기고 대상을 보게 한다.
	 */
	void PlaceCommand(const TArray<FString>& Args)
	{
		if (Args.Num() < 2)
		{
			UE_LOG(LogGrimMagicDebug, Warning, TEXT("사용: Grim.Magic.Place <대상 클래스 이름 일부> <거리cm> [지연초]"));
			return;
		}
		const FString Filter = Args[0];
		const float Distance = FCString::Atof(*Args[1]);
		RunInGameWorlds(ParseFloat(Args, 2, 0.f), [Filter, Distance](UWorld* World)
		{
			if (World->GetNetMode() == NM_Client)
			{
				return;
			}
			AActor* Target = FindTestTarget(World, Filter);
			if (!Target)
			{
				UE_LOG(LogGrimMagicDebug, Warning, TEXT("[%s] Place: 대상 없음 %s"), NetModeName(World), *Filter);
				return;
			}
			for (FConstPlayerControllerIterator It = World->GetPlayerControllerIterator(); It; ++It)
			{
				APlayerController* PC = It->Get();
				APawn* Pawn = PC ? PC->GetPawn() : nullptr;
				if (!Pawn)
				{
					continue;
				}
				if (PC->IsLocalController())
				{
					// 리슨 호스트의 폰은 사선 밖(옆 4m)으로 비켜 둔다 — 시작 지점에 서 있으면 원격 클라이언트의 마법을 몸으로 막는다.
					FVector Aside = Target->GetActorLocation() + FVector(-Distance * 0.5f, 400.f, 0.f);
					Aside.Z = Pawn->GetActorLocation().Z;
					Pawn->SetActorLocation(Aside, false, nullptr, ETeleportType::TeleportPhysics);
					continue;
				}
				const FVector TargetPoint = UGrimSpellAbility::GetTargetPointOf(Target);
				FVector NewLocation = Target->GetActorLocation() - FVector(Distance, 0.f, 0.f);
				NewLocation.Z = Pawn->GetActorLocation().Z;
				Pawn->SetActorLocation(NewLocation, false, nullptr, ETeleportType::TeleportPhysics);
				const FRotator Look = (TargetPoint - Pawn->GetPawnViewLocation()).Rotation();
				PC->SetControlRotation(Look);
				PC->ClientSetLocation(NewLocation, Look);
				UE_LOG(LogGrimMagicDebug, Display, TEXT("[%s] Place %s → %s 앞 %.0fcm"), NetModeName(World), *Pawn->GetName(), *Target->GetName(), Distance);
			}
		});
	}

	/**
	 * Grim.Magic.Bring <TargetClass> <DistanceCm> [Delay] — 서버: 대상(원점에 가장 가까운 그 클래스)을 첫 플레이어 앞 Distance 의
	 * 바닥 위로 옮긴다. 생물 소환은 하늘에서 아래로 바닥을 찾아 지붕 있는 방(L_FXShowcase)에서는 지붕 위에 놓이므로, 찍기 장면이 쓴다.
	 */
	void BringCommand(const TArray<FString>& Args)
	{
		if (Args.Num() < 2)
		{
			UE_LOG(LogGrimMagicDebug, Warning, TEXT("사용: Grim.Magic.Bring <대상 클래스 이름 일부> <거리cm> [지연초]"));
			return;
		}
		const FString Filter = Args[0];
		const float Distance = FCString::Atof(*Args[1]);
		RunInGameWorlds(ParseFloat(Args, 2, 0.f), [Filter, Distance](UWorld* World)
		{
			if (World->GetNetMode() == NM_Client)
			{
				return;
			}
			AActor* Target = FindTestTarget(World, Filter);
			const APlayerController* PC = World->GetFirstPlayerController();
			const APawn* Pawn = PC ? PC->GetPawn() : nullptr;
			if (!Target || !Pawn)
			{
				UE_LOG(LogGrimMagicDebug, Warning, TEXT("[%s] Bring: 대상 · 플레이어 없음 %s"), NetModeName(World), *Filter);
				return;
			}
			FVector Point = Pawn->GetActorLocation() + Pawn->GetActorForwardVector().GetSafeNormal2D() * Distance;
			// 플레이어 허리 높이에서 아래로 — 지붕을 건너뛰고 방 바닥을 찾는다
			FCollisionQueryParams Params(SCENE_QUERY_STAT(GrimMagicBring), false);
			Params.AddIgnoredActor(Pawn);
			Params.AddIgnoredActor(Target);
			FHitResult Hit;
			if (World->LineTraceSingleByChannel(Hit, Point + FVector(0.f, 0.f, 50.f), Point - FVector(0.f, 0.f, 1000.f), ECC_Visibility, Params))
			{
				Point.Z = Hit.ImpactPoint.Z;
			}
			const ACharacter* Character = Cast<ACharacter>(Target);
			Point.Z += (Character && Character->GetCapsuleComponent() ? Character->GetCapsuleComponent()->GetScaledCapsuleHalfHeight() : 0.f) + 2.f;
			Target->SetActorLocation(Point, false, nullptr, ETeleportType::TeleportPhysics);
			UE_LOG(LogGrimMagicDebug, Display, TEXT("[%s] Bring %s → %s"), NetModeName(World), *Target->GetName(), *Point.ToCompactString());
		});
	}

	/**
	 * Grim.Magic.Cast <Spell> [TargetClass] [HoldSeconds] [Delay] — 로컬 플레이어가 정의 이름에 Spell 이 든 마법을 시전한다.
	 * 대상(원점에 가장 가까운 그 클래스)을 보도록 돌린 뒤 0.5초 뒤에 누르고(서버가 새 시선을 받도록), HoldSeconds 뒤에 뗀다.
	 * 조준은 그 대상으로 고정된다(소프트 락온 대신).
	 */
	void CastCommand(const TArray<FString>& Args)
	{
		if (Args.Num() < 1)
		{
			UE_LOG(LogGrimMagicDebug, Warning, TEXT("사용: Grim.Magic.Cast <마법 이름 일부> [대상 클래스|None] [누르는 초] [지연초]"));
			return;
		}
		const FString SpellName = Args[0];
		const FString Filter = Args.IsValidIndex(1) ? Args[1] : FString();
		const float Hold = ParseFloat(Args, 2, 0.f);

		RunInGameWorlds(ParseFloat(Args, 3, 0.f), [SpellName, Filter, Hold](UWorld* World)
		{
			APlayerController* PC = World->GetFirstPlayerController();
			APawn* Pawn = PC ? PC->GetPawn() : nullptr;
			UAbilitySystemComponent* ASC = Pawn ? UAbilitySystemGlobals::GetAbilitySystemComponentFromActor(Pawn->GetPlayerState()) : nullptr;
			if (!ASC)
			{
				UE_LOG(LogGrimMagicDebug, Warning, TEXT("[%s] Cast: 로컬 폰 · ASC 없음"), NetModeName(World));
				return;
			}

			FGameplayAbilitySpecHandle Handle;
			for (const FGameplayAbilitySpec& Spec : ASC->GetActivatableAbilities())
			{
				if (const UGrimSpellDefinition* Definition = Cast<UGrimSpellDefinition>(Spec.SourceObject.Get()); Definition && Definition->GetName().Contains(SpellName))
				{
					Handle = Spec.Handle;
					break;
				}
			}
			if (!Handle.IsValid())
			{
				UE_LOG(LogGrimMagicDebug, Warning, TEXT("[%s] Cast: 마법 없음 %s"), NetModeName(World), *SpellName);
				return;
			}

			if (AActor* Target = FindTestTarget(World, Filter))
			{
				PC->SetControlRotation((UGrimSpellAbility::GetTargetPointOf(Target) - Pawn->GetPawnViewLocation()).Rotation());
				UGrimSpellAbility::SetDebugAimTarget(Pawn, Target);
			}

			TWeakObjectPtr<UAbilitySystemComponent> WeakASC = ASC;
			const FString WorldName = NetModeName(World);
			RunLater(0.5f, [WeakASC, Handle, Hold, SpellName, WorldName]()
			{
				UAbilitySystemComponent* ASC = WeakASC.Get();
				FGameplayAbilitySpec* Spec = ASC ? ASC->FindAbilitySpecFromHandle(Handle) : nullptr;
				if (!Spec)
				{
					return;
				}
				Spec->InputPressed = true;
				const bool bActivated = ASC->TryActivateAbility(Handle);
				UE_LOG(LogGrimMagicDebug, Display, TEXT("[%s] Cast %s 발동=%d 누름=%.1fs"), *WorldName, *SpellName, bActivated ? 1 : 0, Hold);

				RunLater(Hold, [WeakASC, Handle]()
				{
					UAbilitySystemComponent* ASC = WeakASC.Get();
					FGameplayAbilitySpec* Spec = ASC ? ASC->FindAbilitySpecFromHandle(Handle) : nullptr;
					if (!Spec)
					{
						return;
					}
					Spec->InputPressed = false;
					for (UGameplayAbility* Instance : Spec->GetAbilityInstances())
					{
						if (Instance && Instance->IsActive())
						{
							Instance->InputReleased(Handle, ASC->AbilityActorInfo.Get(), Instance->GetCurrentActivationInfo());
						}
					}
				});
			});
		});
	}

	/**
	 * Grim.Magic.DumpTargets <클래스 이름 일부> [지연초] — 이 프로세스에서 본 그 클래스의 ASC 가진 액터마다 HP · 저주 · 감전 · 젖음을 로그로
	 * (M6 갈래 C 2인 확인 — 서버와 클라이언트가 같은 피해 · 상태를 보는지, Scripts/Integration/net_check_delivery.ps1).
	 */
	void DumpTargetsCommand(const TArray<FString>& Args)
	{
		const FString Filter = Args.IsValidIndex(0) ? Args[0] : FString();
		RunInGameWorlds(ParseFloat(Args, 1, 0.f), [Filter](UWorld* World)
		{
			static const FGameplayTag Cursed = FGameplayTag::RequestGameplayTag(TEXT("Status.Cursed"));
			static const FGameplayTag Shocked = FGameplayTag::RequestGameplayTag(TEXT("Status.Shocked"));
			static const FGameplayTag Wet = FGameplayTag::RequestGameplayTag(TEXT("State.Wet"));
			const FGameplayAttribute Health = UGrimVitalAttributeSet::GetHealthAttribute();
			int32 Count = 0;
			for (TActorIterator<AActor> It(World); It; ++It)
			{
				if (It->IsA<AController>() || (!Filter.IsEmpty() && !It->GetClass()->GetName().Contains(Filter)))
				{
					continue;
				}
				const UAbilitySystemComponent* ASC = UGrimSpellAbility::FindTargetASC(*It);
				if (!ASC)
				{
					continue;
				}
				++Count;
				const float HP = ASC->HasAttributeSetForAttribute(Health) ? ASC->GetNumericAttribute(Health) : -1.f;
				UE_LOG(LogGrimMagicDebug, Display, TEXT("[%s] MagicTarget %s hp=%.1f cursed=%d shocked=%d wet=%.2f at=%s"), NetModeName(World), *It->GetClass()->GetName(), HP,
					ASC->HasMatchingGameplayTag(Cursed) ? 1 : 0, ASC->HasMatchingGameplayTag(Shocked) ? 1 : 0, UGrimElementalStatics::GetStateIntensity(*It, Wet),
					*It->GetActorLocation().ToCompactString());
			}
			UE_LOG(LogGrimMagicDebug, Display, TEXT("[%s] MagicTarget 수 %d (%s)"), NetModeName(World), Count, *Filter);
		});
	}

	FAutoConsoleCommand GDumpTargetsCommand(
		TEXT("Grim.Magic.DumpTargets"),
		TEXT("이 프로세스에서 본 대상(클래스 이름 일부)의 HP · 저주 · 감전 · 젖음을 로그로. <클래스 이름 일부> [지연초]"),
		FConsoleCommandWithArgsDelegate::CreateStatic(&DumpTargetsCommand));

	FAutoConsoleCommand GDumpWandsCommand(
		TEXT("Grim.Magic.DumpWands"),
		TEXT("이 프로세스에서 본 완드의 부착 부모 · 소켓 · 손에서 떨어진 거리를 로그로. [지연초]"),
		FConsoleCommandWithArgsDelegate::CreateStatic(&DumpWandsCommand));

	FAutoConsoleCommand GPlaceCommand(
		TEXT("Grim.Magic.Place"),
		TEXT("서버: 원격 클라이언트 폰을 대상 앞 거리만큼에 두고 대상을 보게. <대상 클래스> <거리cm> [지연초]"),
		FConsoleCommandWithArgsDelegate::CreateStatic(&PlaceCommand));

	FAutoConsoleCommand GBringCommand(
		TEXT("Grim.Magic.Bring"),
		TEXT("서버: 대상을 첫 플레이어 앞 거리만큼의 바닥 위로 옮김(찍기용). <대상 클래스> <거리cm> [지연초]"),
		FConsoleCommandWithArgsDelegate::CreateStatic(&BringCommand));

	FAutoConsoleCommand GCastCommand(
		TEXT("Grim.Magic.Cast"),
		TEXT("로컬 플레이어가 마법을 시전(대상 고정 조준). <마법 이름 일부> [대상 클래스|None] [누르는 초] [지연초]"),
		FConsoleCommandWithArgsDelegate::CreateStatic(&CastCommand));

	/**
	 * Grim.FX.Bolt <마법 정의 이름> <X> <Y> <Z> <요> [피치] [터질 거리cm] [당김초] — 시전 없이 그 자리에서 볼트 연출만 날린다(판정 없는 가짜
	 * 투사체 + 완드 끝 섬광, 거리를 주면 거기서 적중 연출). 당김초 > 0 이면 원격 시전자의 지연 당김처럼 그만큼 앞에서 나타나고 그 틈에
	 * 발사 빛줄기를 긋는다(Q110). 볼트는 75~90 m/s 라 좁은 방의 실제 시전은 비행이 몇 프레임뿐이다 — 이펙트를 찍을 때 쓴다(Scripts/MagicFX/capture_bolt.ps1).
	 * 예: Grim.FX.Bolt DA_Spell_Ember 30 -1000 150 0 0 1500 0.15 · Grim.FX.Bolt DA_Spell_Pactum@Element.Light …(정의를 복사해 속성만 바꿈)
	 */
	void FxBoltCommand(const TArray<FString>& Args, UWorld* World)
	{
		if (Args.Num() < 5 || !World)
		{
			UE_LOG(LogGrimMagicDebug, Warning, TEXT("사용: Grim.FX.Bolt <마법 정의 이름[#서클][@속성]> <X> <Y> <Z> <요> [피치] [터질 거리cm] [당김초]"));
			return;
		}
		// 「정의@속성 태그」면 정의를 복사해 속성만 바꾼다(그 속성 마법이 아직 없을 때 볼트 연출 묶음을 보려고 — Q192 빛 볼트).
		// 「정의#서클」이면 서클만 바꾼 복사본으로 쏜다 — 서클 사다리(Q298)를 같은 속성 1 · 3 · 5 서클로 나란히 보려고(연출만).
		FString NameArg = Args[0];
		int32 CircleOverride = 0;
		{
			FString Left, Right;
			if (NameArg.Split(TEXT("#"), &Left, &Right))
			{
				FString CircleText = Right, Rest;
				if (Right.Split(TEXT("@"), &CircleText, &Rest))
				{
					NameArg = Left + TEXT("@") + Rest;
				}
				else
				{
					NameArg = Left;
				}
				CircleOverride = FCString::Atoi(*CircleText);
			}
		}
		FString DefinitionName = NameArg;
		FString ElementOverride;
		NameArg.Split(TEXT("@"), &DefinitionName, &ElementOverride);
		if (DefinitionName.IsEmpty())
		{
			DefinitionName = NameArg;
		}
		const UGrimSpellDefinition* Definition = LoadObject<UGrimSpellDefinition>(nullptr, *FString::Printf(TEXT("/Game/Grimoire/Magic/Spells/%s.%s"), *DefinitionName, *DefinitionName));
		if (!Definition)
		{
			UE_LOG(LogGrimMagicDebug, Warning, TEXT("[Grim.FX.Bolt] 마법 정의 없음 %s"), *DefinitionName);
			return;
		}
		if (!ElementOverride.IsEmpty())
		{
			const FGameplayTag Element = FGameplayTag::RequestGameplayTag(FName(*ElementOverride), false);
			if (!Element.IsValid())
			{
				UE_LOG(LogGrimMagicDebug, Warning, TEXT("[Grim.FX.Bolt] 속성 태그 없음 %s"), *ElementOverride);
				return;
			}
			UGrimSpellDefinition* Copy = DuplicateObject<UGrimSpellDefinition>(Definition, GetTransientPackage());
			Copy->Element = Element;
			Copy->VisualSet = nullptr;
			Definition = Copy;
		}
		if (CircleOverride > 0)
		{
			UGrimSpellDefinition* Copy = DuplicateObject<UGrimSpellDefinition>(Definition, GetTransientPackage());
			Copy->Circle = CircleOverride;
			Definition = Copy;
		}
		const FVector Start(FCString::Atod(*Args[1]), FCString::Atod(*Args[2]), FCString::Atod(*Args[3]));
		const FRotator Rotation(Args.Num() >= 6 ? FCString::Atod(*Args[5]) : 0.0, FCString::Atod(*Args[4]), 0.0);
		const float ImpactDistance = Args.Num() >= 7 ? FCString::Atof(*Args[6]) : 0.f;
		const float AdvanceSeconds = Args.Num() >= 8 ? FCString::Atof(*Args[7]) : 0.f;
		const FTransform SpawnTransform(Rotation, Start);
		const TSubclassOf<AGrimSpellProjectile> ProjectileClass = Definition->ProjectileClass ? Definition->ProjectileClass : TSubclassOf<AGrimSpellProjectile>(AGrimSpellProjectile::StaticClass());
		AGrimSpellProjectile* Bolt = World->SpawnActorDeferred<AGrimSpellProjectile>(ProjectileClass, SpawnTransform, nullptr, nullptr, ESpawnActorCollisionHandlingMethod::AlwaysSpawn);
		if (!Bolt)
		{
			return;
		}
		Bolt->InitFake(Definition, nullptr);
		Bolt->FinishSpawning(SpawnTransform);
		// 원격 시전자의 지연 당김 흉내(Q110): 그만큼 앞에서 나타나고 그 틈에 발사 빛줄기를 긋는다. 0 이면 혼자 · 호스트처럼 긋지 않는다.
		Bolt->CatchUp(AdvanceSeconds);
		// 정의에 묶음이 없으면(파크툼 등) 속성 기본 묶음 — 투사체와 같은 고르기(Q113).
		const UGrimSpellVisualSet* VisualSet = Bolt->GetVisualSet();
		const UGrimMagicFXVisualSet* Extended = Cast<UGrimMagicFXVisualSet>(VisualSet);
		const float StopAfter = Extended ? Extended->OneShotStopSeconds : 0.6f;
		if (VisualSet)
		{
			// 연출 묶음의 섬광은 +Z 를 겨눈 방향으로 둔다(GrimSpellCueNotifies 와 같게).
			UGrimMagicFXStatics::SpawnFX(World, VisualSet->MuzzleFlash, Start, FRotationMatrix::MakeFromZ(Rotation.Vector()).Rotator(),
				(Extended ? Extended->MuzzleFlashScale : 1.f) * UGrimMagicFXSettings::GetCircleVisualScale(Definition), VisualSet->ElementColor, true, StopAfter);
		}
		UE_LOG(LogGrimMagicDebug, Display, TEXT("[Grim.FX.Bolt] %s %s → %s"), *Definition->GetName(), *Start.ToCompactString(), *Rotation.Vector().ToCompactString());
		if (ImpactDistance <= 0.f || !VisualSet)
		{
			return;
		}
		// 정한 거리를 지나면 그 자리에서 적중 연출(맞은 면은 날아온 쪽을 본다)을 띄우고 볼트를 지운다.
		TWeakObjectPtr<AGrimSpellProjectile> WeakBolt(Bolt);
		TWeakObjectPtr<UWorld> WeakWorld(World);
		const float CircleScale = UGrimMagicFXSettings::GetCircleVisualScale(Definition);   // 서클 사다리(Q298) — 큐 처리기와 같게
		FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateLambda([WeakBolt, WeakWorld, VisualSet, Extended, StopAfter, Start, ImpactDistance, CircleScale](float)
		{
			AGrimSpellProjectile* Alive = WeakBolt.Get();
			UWorld* AliveWorld = WeakWorld.Get();
			if (!Alive || !AliveWorld)
			{
				return false;
			}
			const FVector Location = Alive->GetActorLocation();
			if (FVector::Dist(Start, Location) < ImpactDistance)
			{
				return true;
			}
			const FVector Normal = -Alive->GetActorForwardVector();
			UGrimMagicFXStatics::SpawnFX(AliveWorld, VisualSet->Impact, Location, FRotationMatrix::MakeFromZ(Normal).Rotator(),
				(Extended ? Extended->ImpactScale : 1.f) * CircleScale, VisualSet->ElementColor, true, StopAfter);
			Alive->Destroy();
			return false;
		}));
	}

	FAutoConsoleCommandWithWorldAndArgs GFxBoltCommand(
		TEXT("Grim.FX.Bolt"),
		TEXT("시전 없이 볼트 연출만 날린다(판정 없음). <마법 정의 이름> <X> <Y> <Z> <요> [피치] [터질 거리cm] [당김초 — 원격 지연 흉내, 발사 빛줄기]"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateStatic(&FxBoltCommand));

	/**
	 * Grim.FX.Spawn <마법 정의 이름> <Muzzle|Trail|Impact|Launch> <X> <Y> <Z> <요> [피치] [초] [이름=값 ...] — 시전 없이 연출 묶음의
	 * Niagara 하나를 그 자리 · 방향(+Z = 요 · 피치)에 띄운다. 값은 Niagara 사용자 변수(수 또는 x,y,z). 초 > 0 이면 그만큼 뒤 멈춘다.
	 * 시전하면 조준 = 카메라라 Grim.Cam 옆 · 위 시점에서는 줄기 · 부채가 카메라 쪽으로만 나간다 — 연출을 옆에서 볼 때 쓴다(Q86).
	 * 예: Grim.FX.Spawn DA_Spell_WaterJet Trail 30 -1000 150 0 8 3 LaunchSpeed=1400 GravityZ=-980 ArcTime=0.2 EndSplash=1 EndPoint=270,-1000,170
	 */
	void FxSpawnCommand(const TArray<FString>& Args, UWorld* World)
	{
		if (Args.Num() < 6 || !World)
		{
			UE_LOG(LogGrimMagicDebug, Warning, TEXT("사용: Grim.FX.Spawn <마법 정의 이름> <Muzzle|Trail|Impact|Launch> <X> <Y> <Z> <요> [피치] [초] [이름=값 ...]"));
			return;
		}
		const UGrimSpellDefinition* Definition = LoadObject<UGrimSpellDefinition>(nullptr, *FString::Printf(TEXT("/Game/Grimoire/Magic/Spells/%s.%s"), *Args[0], *Args[0]));
		const bool bBolt = Definition && (Definition->Delivery == EGrimSpellDelivery::Bolt || Definition->Delivery == EGrimSpellDelivery::Lob);
		const UGrimSpellVisualSet* VisualSet = !Definition ? nullptr
			: Definition->VisualSet ? Definition->VisualSet.Get() : UGrimMagicFXStatics::FindDefaultVisualSet(Definition->Element, bBolt);
		if (!VisualSet)
		{
			UE_LOG(LogGrimMagicDebug, Warning, TEXT("[Grim.FX.Spawn] 연출 묶음 없음 %s"), *Args[0]);
			return;
		}
		const FString Slot = Args[1];
		UFXSystemAsset* Asset = Slot == TEXT("Muzzle") ? VisualSet->MuzzleFlash.Get() : Slot == TEXT("Trail") ? VisualSet->Trail.Get()
			: Slot == TEXT("Impact") ? VisualSet->Impact.Get() : Slot == TEXT("Launch") ? VisualSet->LaunchStreak.Get()
			: Slot == TEXT("Accent") ? VisualSet->TrailAccent.Get() : nullptr;
		const FVector Location(FCString::Atod(*Args[2]), FCString::Atod(*Args[3]), FCString::Atod(*Args[4]));
		const FRotator Aim(Args.Num() >= 7 ? FCString::Atod(*Args[6]) : 0.0, FCString::Atod(*Args[5]), 0.0);
		const float StopAfter = Args.Num() >= 8 ? FCString::Atof(*Args[7]) : 0.f;
		UFXSystemComponent* Component = UGrimMagicFXStatics::SpawnFX(World, Asset, Location, FRotationMatrix::MakeFromZ(Aim.Vector()).Rotator(), 1.f, VisualSet->ElementColor, true, StopAfter);
		if (UNiagaraComponent* Niagara = Cast<UNiagaraComponent>(Component))
		{
			for (int32 Index = 8; Index < Args.Num(); ++Index)
			{
				FString Name;
				FString Value;
				if (!Args[Index].Split(TEXT("="), &Name, &Value))
				{
					continue;
				}
				TArray<FString> Parts;
				Value.ParseIntoArray(Parts, TEXT(","));
				if (Parts.Num() == 3)
				{
					Niagara->SetVariableVec3(FName(*Name), FVector(FCString::Atod(*Parts[0]), FCString::Atod(*Parts[1]), FCString::Atod(*Parts[2])));
				}
				else
				{
					Niagara->SetVariableFloat(FName(*Name), FCString::Atof(*Value));
				}
			}
		}
		UE_LOG(LogGrimMagicDebug, Display, TEXT("[Grim.FX.Spawn] %s %s %s → %s"), *Args[0], *Slot, *GetNameSafe(Asset), *Location.ToCompactString());
	}

	FAutoConsoleCommandWithWorldAndArgs GFxSpawnCommand(
		TEXT("Grim.FX.Spawn"),
		TEXT("시전 없이 연출 묶음의 이펙트 하나를 띄운다. <마법 정의 이름> <Muzzle|Trail|Impact|Launch> <X> <Y> <Z> <요> [피치] [초] [이름=값 ...]"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateStatic(&FxSpawnCommand));
}

#endif
