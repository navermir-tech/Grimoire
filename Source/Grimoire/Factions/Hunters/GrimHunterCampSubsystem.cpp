#include "Factions/Hunters/GrimHunterCampSubsystem.h"
#include "Factions/Hunters/GrimHunter.h"
#include "Factions/Hunters/GrimHunterSettings.h"
#include "Factions/Hunters/GrimHunterTypes.h"
#include "Environment/GrimTimeOfDaySubsystem.h"
#include "Items/GrimItemSettings.h"
#include "Quest/GrimQuestComponent.h"
#include "Quest/GrimQuestSettings.h"
#include "Quest/GrimQuestTypes.h"
#include "Quest/GrimQuestWorldEvents.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/PlayerState.h"
#include "Kismet/GameplayStatics.h"
#include "Landscape.h"
#include "TimerManager.h"

// ───────────────────────── 실행 상태 ─────────────────────────

FName FGrimHunterCampRuntime::GetTag() const
{
	return FName(*(UGrimHunterSettings::Get()->CampTagPrefix + Def.Id.ToString()));
}

float FGrimHunterCampRuntime::GetUnfoldRadius() const
{
	return Def.Row.UnfoldRadius > 0.f ? Def.Row.UnfoldRadius : UGrimHunterSettings::Get()->CampUnfoldRadius;
}

float FGrimHunterCampRuntime::GetFoldRadius() const
{
	return Def.Row.FoldRadius > 0.f ? Def.Row.FoldRadius : UGrimHunterSettings::Get()->CampFoldRadius;
}

int32 FGrimHunterCampRuntime::CountAlive() const
{
	int32 Alive = 0;
	for (const TWeakObjectPtr<AGrimHunter>& Member : Members)
	{
		if (Member.IsValid() && !Member->IsDown())
		{
			++Alive;
		}
	}
	return Alive;
}

// ───────────────────────── 수명 ─────────────────────────

UGrimHunterCampSubsystem* UGrimHunterCampSubsystem::Get(const UWorld* World)
{
	return World ? World->GetSubsystem<UGrimHunterCampSubsystem>() : nullptr;
}

bool UGrimHunterCampSubsystem::DoesSupportWorldType(const EWorldType::Type WorldType) const
{
	return WorldType == EWorldType::Game || WorldType == EWorldType::PIE;
}

bool UGrimHunterCampSubsystem::IsServer() const
{
	const UWorld* World = GetWorld();
	return World && World->GetNetMode() != NM_Client;
}

void UGrimHunterCampSubsystem::OnWorldBeginPlay(UWorld& InWorld)
{
	Super::OnWorldBeginPlay(InWorld);
	LoadCamps(UGameplayStatics::GetCurrentLevelName(&InWorld, true));
	if (InWorld.GetNetMode() != NM_DedicatedServer)
	{
		// 꾸밈은 각 화면이 자기 사람 거리로(복제 안 함)
		InWorld.GetTimerManager().SetTimer(DressingTimer, FTimerDelegate::CreateUObject(this, &UGrimHunterCampSubsystem::UpdateDressing, false),
			FMath::Max(0.1f, UGrimHunterSettings::Get()->CampUpdateInterval), true);
	}
	if (!IsServer())
	{
		return;
	}
	HunterDownHandle = AGrimHunter::OnAnyHunterDown.AddUObject(this, &UGrimHunterCampSubsystem::HandleHunterDown);
	InWorld.GetTimerManager().SetTimer(UpdateTimer, this, &UGrimHunterCampSubsystem::UpdateNow, FMath::Max(0.1f, UGrimHunterSettings::Get()->CampUpdateInterval), true);
}

void UGrimHunterCampSubsystem::Deinitialize()
{
	AGrimHunter::OnAnyHunterDown.Remove(HunterDownHandle);
	if (UWorld* World = GetWorld())
	{
		World->GetTimerManager().ClearTimer(UpdateTimer);
		World->GetTimerManager().ClearTimer(DressingTimer);
	}
	for (FGrimHunterCampRuntime& Camp : Camps)
	{
		if (AGrimHunterCampDressing* Dressing = Camp.Dressing.Get())
		{
			Dressing->Destroy();
		}
	}
	Camps.Reset();
	Super::Deinitialize();
}

void UGrimHunterCampSubsystem::LoadCamps(const FString& MapName)
{
	UWorld* World = GetWorld();
	const UGrimHunterSettings* Settings = UGrimHunterSettings::Get();
	FString CSV;
	if (!World || !UGrimItemSettings::LoadContentFile(Settings->CampsCSV, CSV))
	{
		return;
	}
	TArray<FGrimHunterCampDef> Defs;
	TArray<FString> Problems;
	GrimHunterCampMath::LoadFromCSV(CSV, Defs, Problems);
	GrimHunterCampMath::Validate(Defs, [](FName Kind) { return UGrimHunterSettings::GetCatalog().FindHunter(Kind) != nullptr; },
		Settings->CampUnfoldRadius, Settings->CampFoldRadius, Problems);
	for (const FString& Problem : Problems)
	{
		UE_LOG(LogGrimHunters, Warning, TEXT("야영지 표 %s: %s"), *Settings->CampsCSV, *Problem);
	}
	SetCamps(Defs, MapName);
	LoadDressing();
}

void UGrimHunterCampSubsystem::LoadDressing()
{
	const UGrimHunterSettings* Settings = UGrimHunterSettings::Get();
	DressingRows.Reset();
	FString CSV;
	if (Settings->CampDressingCSV.IsEmpty() || !UGrimItemSettings::LoadContentFile(Settings->CampDressingCSV, CSV))
	{
		return;
	}
	TArray<FString> Problems;
	GrimHunterCampDressingMath::LoadFromCSV(CSV, DressingRows, Problems);
	for (const FString& Problem : Problems)
	{
		UE_LOG(LogGrimHunters, Warning, TEXT("야영지 꾸밈 표 %s: %s"), *Settings->CampDressingCSV, *Problem);
	}
}

void UGrimHunterCampSubsystem::UpdateDressing(bool bForceShow)
{
	UWorld* World = GetWorld();
	if (!World || World->GetNetMode() == NM_DedicatedServer || DressingRows.Num() == 0)
	{
		return;
	}
	const UGrimHunterSettings* Settings = UGrimHunterSettings::Get();
	TArray<FVector, TInlineAllocator<4>> Locals;
	for (FConstPlayerControllerIterator It = World->GetPlayerControllerIterator(); It; ++It)
	{
		const APlayerController* PC = It->Get();
		if (const APawn* Pawn = (PC && PC->IsLocalController()) ? PC->GetPawn() : nullptr)
		{
			Locals.Add(Pawn->GetActorLocation());
		}
	}
	for (FGrimHunterCampRuntime& Camp : Camps)
	{
		const FVector Center = Camp.bGrounded ? Camp.Ground : Camp.Def.Row.Center;
		Camp.NearestLocal = TNumericLimits<float>::Max();
		for (const FVector& Player : Locals)
		{
			// 던전(땅 아래 2 km)에 있는 사람은 멂 — 서버 살핌과 같은 규칙
			if (FMath::Abs(Player.Z - Center.Z) <= 50000.f)
			{
				Camp.NearestLocal = FMath::Min(Camp.NearestLocal, static_cast<float>(FVector::Dist2D(Player, Center)));
			}
		}
		AGrimHunterCampDressing* Dressing = Camp.Dressing.Get();
		if (!Dressing && (bForceShow || Camp.NearestLocal <= Settings->CampDressingShowRadius))
		{
			if (!Camp.bGrounded && !GroundCamp(Camp))
			{
				continue; // 땅이 아직 안 읽혔다 — 다음에
			}
			Dressing = AGrimHunterCampDressing::SpawnLocal(World, Camp.Def.Id, Camp.Def.Row.Size, Camp.Ground, Camp.Def.Row.Yaw, DressingRows,
				[this](const FVector& Around, FVector& Out) { return FindCampGround(Around, Out); });
			Camp.Dressing = Dressing;
			UE_LOG(LogGrimHunters, Display, TEXT("[%s] 야영지 %s 꾸밈 띄움 — 조각 %d, 가장 가까운 사람 %.0f m"), World->GetNetMode() == NM_Client ? TEXT("Client") : TEXT("Server"),
				*Camp.Def.Id.ToString(), Dressing ? Dressing->CountPieces() : 0, Camp.NearestLocal >= TNumericLimits<float>::Max() ? -1.f : Camp.NearestLocal / 100.f);
		}
		else if (Dressing && !bForceShow && Camp.NearestLocal > Settings->CampDressingHideRadius)
		{
			Dressing->Destroy();
			Camp.Dressing.Reset();
			UE_LOG(LogGrimHunters, Display, TEXT("[%s] 야영지 %s 꾸밈 걷음"), World->GetNetMode() == NM_Client ? TEXT("Client") : TEXT("Server"), *Camp.Def.Id.ToString());
		}
	}
}

bool UGrimHunterCampSubsystem::TryMoveCamp(FName CampId, const FVector2D& Center)
{
	FGrimHunterCampRuntime* Camp = FindCampMutable(CampId);
	if (!Camp)
	{
		return false;
	}
	if (IsServer() && Camp->State.bUnfolded)
	{
		Fold(*Camp);
	}
	Camp->Def.Row.Center = FVector(Center, Camp->Def.Row.Center.Z);
	Camp->Ground = Camp->Def.Row.Center;
	Camp->bGrounded = false;
	if (AGrimHunterCampDressing* Dressing = Camp->Dressing.Get())
	{
		Dressing->Destroy();
	}
	Camp->Dressing.Reset();
	GroundCamp(*Camp);
	UpdateDressing(true);
	return true;
}

bool UGrimHunterCampSubsystem::GroundCamp(FGrimHunterCampRuntime& Camp)
{
	FVector Ground;
	if (!FindCampGround(Camp.Def.Row.Center, Ground))
	{
		return false;
	}
	Camp.Ground = Ground;
	Camp.bGrounded = true;
	if (AGrimQuestAnchor* Anchor = Camp.Anchor.Get())
	{
		Anchor->SetActorLocation(Ground + FVector(0.f, 0.f, 100.f));
		Anchor->bGrounded = true;
	}
	// 기울기: 반지름 고리 여덟 점(땅을 못 찾은 점은 뺌)
	const float Radius = FMath::Max(Camp.Def.Row.Radius, 100.f);
	float Max = 0.f, Sum = 0.f;
	int32 Count = 0;
	for (int32 Index = 0; Index < 8; ++Index)
	{
		const float Angle = Index * PI / 4.f;
		FVector Point;
		if (FindCampGround(Ground + FVector(FMath::Cos(Angle) * Radius, FMath::Sin(Angle) * Radius, 0.f), Point))
		{
			const float Deg = FMath::RadiansToDegrees(FMath::Atan2(FMath::Abs(Point.Z - Ground.Z), Radius));
			Max = FMath::Max(Max, Deg);
			Sum += Deg;
			++Count;
		}
	}
	Camp.MaxSlopeDeg = Count > 0 ? Max : -1.f;
	Camp.MeanSlopeDeg = Count > 0 ? Sum / Count : -1.f;
	return true;
}

void UGrimHunterCampSubsystem::SetCamps(const TArray<FGrimHunterCampDef>& Defs, const FString& MapName)
{
	UWorld* World = GetWorld();
	const UGrimHunterSettings* Settings = UGrimHunterSettings::Get();
	if (!World)
	{
		return;
	}
	// 다시 읽을 때 지금 상태를 잇는다
	TMap<FName, FGrimHunterCampRuntime> Old;
	for (FGrimHunterCampRuntime& Camp : Camps)
	{
		Old.Add(Camp.Def.Id, MoveTemp(Camp));
	}
	Camps.Reset();
	for (const FGrimHunterCampDef& Def : Defs)
	{
		if (!Def.Row.Map.Equals(MapName, ESearchCase::IgnoreCase) || Def.Members.Num() == 0)
		{
			continue;
		}
		FGrimHunterCampRuntime& Camp = Camps.AddDefaulted_GetRef();
		if (FGrimHunterCampRuntime* Previous = Old.Find(Def.Id))
		{
			Camp = MoveTemp(*Previous);
		}
		else
		{
			Camp.Ground = Def.Row.Center;
		}
		Camp.Def = Def;
		if (const double* Cleared = PendingCleared.Find(Def.Id))
		{
			Camp.State.ClearedAtDays = *Cleared;
			PendingCleared.Remove(Def.Id);
		}
		if (!Camp.Anchor.IsValid())
		{
			Camp.Anchor = AGrimQuestAnchor::SpawnLocal(World, Camp.GetTag(), Def.Row.Center);
		}
		// 이 야영지가 내는 이벤트(다 잡힘 · 사냥꾼 종류별 쓰러짐)를 기다리는 목표도 지도에서 이 표지를 가리킨다
		if (AGrimQuestAnchor* Anchor = Camp.Anchor.Get())
		{
			Anchor->Tags.AddUnique(GrimHunterCampMath::MakeEventName(Settings->CampClearedEventPrefix, Def.Id));
			for (const FGrimHunterCampMember& Member : Def.Members)
			{
				Anchor->Tags.AddUnique(GrimHunterCampMath::MakeEventName(Settings->DefeatedEventPrefix, Member.Kind));
			}
		}
	}
	// 표에서 빠진 야영지의 꾸밈은 걷는다
	for (TPair<FName, FGrimHunterCampRuntime>& Pair : Old)
	{
		if (!FindCamp(Pair.Key))
		{
			if (AGrimHunterCampDressing* Dressing = Pair.Value.Dressing.Get())
			{
				Dressing->Destroy();
			}
		}
	}
	UE_LOG(LogGrimHunters, Display, TEXT("[%s] 야영지 %d 곳(%s)"), IsServer() ? TEXT("Server") : TEXT("Client"), Camps.Num(), *MapName);
}

// ───────────────────────── 갱신 ─────────────────────────

double UGrimHunterCampSubsystem::GetNowDays() const
{
	if (NowDaysOverride >= 0.0)
	{
		return NowDaysOverride;
	}
	const UWorld* World = GetWorld();
	if (const UGrimTimeOfDaySubsystem* Time = World ? World->GetSubsystem<UGrimTimeOfDaySubsystem>() : nullptr)
	{
		return Time->GetTotalDays();
	}
	return World ? World->GetTimeSeconds() / 1200.0 : 0.0;
}

void UGrimHunterCampSubsystem::UpdateNow()
{
	UWorld* World = GetWorld();
	if (!World || !IsServer() || Camps.Num() == 0)
	{
		return;
	}
	PlayerLocations.Reset();
	for (FConstPlayerControllerIterator It = World->GetPlayerControllerIterator(); It; ++It)
	{
		if (const APawn* Pawn = It->Get() ? It->Get()->GetPawn() : nullptr)
		{
			PlayerLocations.Add(Pawn->GetActorLocation());
		}
	}
	const double Now = GetNowDays();
	for (FGrimHunterCampRuntime& Camp : Camps)
	{
		Camp.NearestPlayer = TNumericLimits<float>::Max();
		for (const FVector& Player : PlayerLocations)
		{
			// 높이는 보지 않는다(언덕 위 · 아래도 가까움) — 던전(땅 아래 2 km)에 있는 사람은 멀다
			const float Flat = FVector::Dist2D(Player, Camp.Ground);
			const float Height = FMath::Abs(Player.Z - Camp.Ground.Z);
			Camp.NearestPlayer = FMath::Min(Camp.NearestPlayer, Height > 50000.f ? TNumericLimits<float>::Max() : Flat);
		}
		if (Camp.State.bUnfolded)
		{
			AdoptMinions(Camp);
		}
		else if (!Camp.bGrounded && Camp.NearestPlayer <= Camp.GetUnfoldRadius())
		{
			// 다 잡혀 펴지 않아도 퀘스트 표지(위치 목표 · 3D 거리)는 땅 위로
			GroundCamp(Camp);
		}
		const bool bQuestWants = Camp.State.IsCleared() && UGrimHunterSettings::Get()->bCampRespawnForQuest && IsQuestWaiting(Camp);
		switch (GrimHunterCampMath::Decide(Camp.State, Now, Camp.Def.Row.RespawnDays, Camp.NearestPlayer, Camp.GetUnfoldRadius(), Camp.GetFoldRadius(), bQuestWants))
		{
		case EGrimHunterCampAction::Respawn:
			UE_LOG(LogGrimHunters, Display, TEXT("[Server] 야영지 %s 다시 나옴(%s)"), *Camp.Def.Id.ToString(), bQuestWants ? TEXT("퀘스트를 기다리는 사람") : TEXT("시간"));
			Camp.State.ClearedAtDays = -1.0;
			break;
		case EGrimHunterCampAction::Unfold:
			Unfold(Camp);
			break;
		case EGrimHunterCampAction::Fold:
			if (!HeldUnfolded.Contains(Camp.Def.Id))
			{
				Fold(Camp);
			}
			break;
		default:
			break;
		}
	}
}

bool UGrimHunterCampSubsystem::FindCampGround(const FVector& Around, FVector& OutGround) const
{
	UWorld* World = GetWorld();
	if (!World)
	{
		return false;
	}
	// 땅(랜드스케이프)을 먼저 — 나무 · 바위 꼭대기에 세우지 않는다. 막는 것을 빼며 여섯 번까지
	FCollisionQueryParams Params(SCENE_QUERY_STAT(GrimHunterCampGround), false);
	FCollisionObjectQueryParams Objects;
	Objects.AddObjectTypesToQuery(ECC_WorldStatic);
	const FVector Start = Around + FVector(0.f, 0.f, 20000.f);
	const FVector End = Around - FVector(0.f, 0.f, 30000.f);
	FHitResult First;
	for (int32 Try = 0; Try < 6; ++Try)
	{
		FHitResult Hit;
		if (!World->LineTraceSingleByObjectType(Hit, Start, End, Objects, Params))
		{
			break;
		}
		if (Try == 0)
		{
			First = Hit;
		}
		if (Cast<ALandscapeProxy>(Hit.GetActor()))
		{
			OutGround = Hit.ImpactPoint;
			return true;
		}
		Params.AddIgnoredActor(Hit.GetActor());
	}
	if (First.bBlockingHit)
	{
		OutGround = First.ImpactPoint;
		return true;
	}
	return false;
}

void UGrimHunterCampSubsystem::Unfold(FGrimHunterCampRuntime& Camp)
{
	UWorld* World = GetWorld();
	const FGrimHunterCampRow& Row = Camp.Def.Row;
	if (!GroundCamp(Camp))
	{
		// 땅이 아직 안 읽혔다(월드 파티션) — 다음에
		UE_LOG(LogGrimHunters, Verbose, TEXT("[Server] 야영지 %s 땅을 못 찾음 — 다음에 편다"), *Camp.Def.Id.ToString());
		return;
	}
	const FVector Center = Camp.Ground;
	FRandomStream Rng(Row.Seed * 7919 + (++Camp.Generation));
	const TArray<FName> Kinds = GrimHunterCampMath::RollMembers(Camp.Def.Members, Rng);
	const FName Tag = Camp.GetTag();
	static const FName CampTag(TEXT("HunterCamp"));
	Camp.Members.Reset();
	for (int32 Index = 0; Index < Kinds.Num(); ++Index)
	{
		const FVector2D Offset = GrimHunterCampMath::SpotOffset(Index, Kinds.Num(), Row.Radius, Rng);
		FVector Feet;
		if (!FindCampGround(Center + FVector(Offset, 0.f), Feet))
		{
			Feet = Center + FVector(Offset, 0.f);
		}
		// 바깥을 본다(가운데에서 자기 자리 쪽) — 표의 Yaw 만큼 더
		const float Yaw = (Offset.IsNearlyZero() ? Row.Yaw : FMath::RadiansToDegrees(FMath::Atan2(Offset.Y, Offset.X))) + (Offset.IsNearlyZero() ? 0.f : Row.Yaw);
		if (AGrimHunter* Hunter = AGrimHunter::SpawnHunter(World, Kinds[Index], Feet, Yaw, Center))
		{
			Hunter->Tags.AddUnique(CampTag);
			Hunter->Tags.AddUnique(Tag);
			Camp.Members.Add(Hunter);
		}
	}
	Camp.State.bUnfolded = Camp.Members.Num() > 0;
	UE_LOG(LogGrimHunters, Display, TEXT("[Server] 야영지 %s 폄 — 사냥꾼 %d(%s) 가장 가까운 사람 %.0f m"), *Camp.Def.Id.ToString(), Camp.Members.Num(),
		*FString::JoinBy(Kinds, TEXT(" "), [](const FName& K) { return K.ToString(); }), Camp.NearestPlayer / 100.f);
}

void UGrimHunterCampSubsystem::Fold(FGrimHunterCampRuntime& Camp)
{
	int32 Removed = 0;
	for (const TWeakObjectPtr<AGrimHunter>& Member : Camp.Members)
	{
		if (AGrimHunter* Hunter = Member.Get())
		{
			if (!Hunter->IsDown())
			{
				Hunter->Destroy();
				++Removed;
			}
		}
	}
	Camp.Members.Reset();
	Camp.State.bUnfolded = false;
	UE_LOG(LogGrimHunters, Display, TEXT("[Server] 야영지 %s 접음 — 지운 사냥꾼 %d, 가장 가까운 사람 %.0f m"), *Camp.Def.Id.ToString(), Removed,
		Camp.NearestPlayer >= TNumericLimits<float>::Max() ? -1.f : Camp.NearestPlayer / 100.f);
}

void UGrimHunterCampSubsystem::AdoptMinions(FGrimHunterCampRuntime& Camp)
{
	UWorld* World = GetWorld();
	const FName Tag = Camp.GetTag();
	const float AdoptRadiusSq = FMath::Square(Camp.Def.Row.Radius + 500.f);
	for (TActorIterator<AGrimHunter> It(World); It; ++It)
	{
		AGrimHunter* Hunter = *It;
		if (Hunter->IsDown() || Hunter->ActorHasTag(Tag) || FVector::DistSquared2D(Hunter->GetHome(), Camp.Ground) > AdoptRadiusSq)
		{
			continue;
		}
		// 야영지 사람(대장)이 부른 부하 — 집이 대장의 집이라 야영지 안
		bool bOtherCamp = false;
		for (const FName& Existing : Hunter->Tags)
		{
			bOtherCamp |= Existing.ToString().StartsWith(UGrimHunterSettings::Get()->CampTagPrefix);
		}
		if (bOtherCamp)
		{
			continue;
		}
		Hunter->Tags.AddUnique(TEXT("HunterCamp"));
		Hunter->Tags.AddUnique(Tag);
		Camp.Members.Add(Hunter);
		UE_LOG(LogGrimHunters, Display, TEXT("[Server] 야영지 %s 가 부하 %s(%s) 를 셈"), *Camp.Def.Id.ToString(), *Hunter->GetName(), *Hunter->GetKind().ToString());
	}
}

void UGrimHunterCampSubsystem::HandleHunterDown(AGrimHunter* Hunter, AActor* Killer)
{
	if (!Hunter || Hunter->GetWorld() != GetWorld())
	{
		return;
	}
	for (FGrimHunterCampRuntime& Camp : Camps)
	{
		if (!Camp.State.bUnfolded || !Hunter->ActorHasTag(Camp.GetTag()))
		{
			continue;
		}
		AdoptMinions(Camp);
		if (Camp.CountAlive() == 0)
		{
			const APlayerState* LastDamager = Hunter->GetLastPlayerDamager();
			MarkCleared(Camp, Killer ? Killer : (LastDamager ? LastDamager->GetPawn() : nullptr));
		}
		return;
	}
}

void UGrimHunterCampSubsystem::MarkCleared(FGrimHunterCampRuntime& Camp, AActor* Killer)
{
	Camp.State.ClearedAtDays = GetNowDays();
	Camp.State.bUnfolded = false;
	Camp.Members.Reset();
	const UGrimHunterSettings* Settings = UGrimHunterSettings::Get();
	const FName EventId = GrimHunterCampMath::MakeEventName(Settings->CampClearedEventPrefix, Camp.Def.Id);
	UE_LOG(LogGrimHunters, Display, TEXT("[Server] 야영지 %s 다 잡힘(게임 날 %.2f) — %.1f 날 뒤 다시"), *Camp.Def.Id.ToString(), Camp.State.ClearedAtDays, Camp.Def.Row.RespawnDays);
	UGrimQuestWorldEvents::NotifyPlayersNear(GetWorld(), Camp.Ground, FMath::Max(Settings->QuestShareRadius, Camp.GetFoldRadius()), EventId, Killer);
}

bool UGrimHunterCampSubsystem::IsQuestWaiting(const FGrimHunterCampRuntime& Camp) const
{
	const UWorld* World = GetWorld();
	const UGrimHunterSettings* Settings = UGrimHunterSettings::Get();
	TSet<FName> Events;
	Events.Add(GrimHunterCampMath::MakeEventName(Settings->CampClearedEventPrefix, Camp.Def.Id));
	for (const FGrimHunterCampMember& Member : Camp.Def.Members)
	{
		Events.Add(GrimHunterCampMath::MakeEventName(Settings->DefeatedEventPrefix, Member.Kind));
	}
	const FGrimQuestDatabase& Database = UGrimQuestSettings::GetQuestDatabase();
	for (FConstPlayerControllerIterator It = World->GetPlayerControllerIterator(); It; ++It)
	{
		const APlayerController* Player = It->Get();
		const APawn* Pawn = Player ? Player->GetPawn() : nullptr;
		const UGrimQuestComponent* Quest = UGrimQuestComponent::FindForController(Player);
		if (!Pawn || !Quest || FVector::Dist2D(Pawn->GetActorLocation(), Camp.Ground) > Camp.GetUnfoldRadius())
		{
			continue;
		}
		for (const FGrimQuestProgress& Progress : Quest->GetLog().Active)
		{
			const FGrimQuestDef* Def = Database.Find(Progress.QuestId);
			if (!Def || !Def->Steps.IsValidIndex(Progress.Step))
			{
				continue;
			}
			const TArray<FGrimQuestObjectiveDef>& Objectives = Def->Steps[Progress.Step].Objectives;
			for (int32 Index = 0; Index < Objectives.Num(); ++Index)
			{
				const FGrimQuestObjectiveDef& Objective = Objectives[Index];
				const int32 Count = Progress.Counts.IsValidIndex(Index) ? Progress.Counts[Index] : 0;
				if (Objective.Type == EGrimQuestObjectiveType::Event && Events.Contains(Objective.Target) && !FGrimQuestModel::IsObjectiveMet(Objective, Count))
				{
					return true;
				}
			}
		}
	}
	return false;
}

// ───────────────────────── 시험 · 덤프 ─────────────────────────

FGrimHunterCampRuntime* UGrimHunterCampSubsystem::FindCampMutable(FName CampId)
{
	return Camps.FindByPredicate([CampId](const FGrimHunterCampRuntime& Camp) { return Camp.Def.Id == CampId; });
}

const FGrimHunterCampRuntime* UGrimHunterCampSubsystem::FindCamp(FName CampId) const
{
	return Camps.FindByPredicate([CampId](const FGrimHunterCampRuntime& Camp) { return Camp.Def.Id == CampId; });
}

bool UGrimHunterCampSubsystem::ForceUnfold(FName CampId)
{
	FGrimHunterCampRuntime* Camp = FindCampMutable(CampId);
	if (!Camp || !IsServer())
	{
		return false;
	}
	if (Camp->State.bUnfolded)
	{
		Fold(*Camp);
	}
	Camp->State.ClearedAtDays = -1.0;
	Unfold(*Camp);
	return Camp->State.bUnfolded;
}

bool UGrimHunterCampSubsystem::ForceFold(FName CampId)
{
	FGrimHunterCampRuntime* Camp = FindCampMutable(CampId);
	if (!Camp || !IsServer() || !Camp->State.bUnfolded)
	{
		return false;
	}
	Fold(*Camp);
	return true;
}

void UGrimHunterCampSubsystem::ResetCleared(FName CampId)
{
	for (FGrimHunterCampRuntime& Camp : Camps)
	{
		if (CampId.IsNone() || Camp.Def.Id == CampId)
		{
			Camp.State.ClearedAtDays = -1.0;
		}
	}
}

TArray<FString> UGrimHunterCampSubsystem::Describe() const
{
	TArray<FString> Lines;
	const double Now = GetNowDays();
	int32 Alive = 0;
	for (const FGrimHunterCampRuntime& Camp : Camps)
	{
		Alive += Camp.CountAlive();
		const AGrimHunterCampDressing* Dressing = Camp.Dressing.Get();
		Lines.Add(FString::Printf(TEXT("[CampDump] %s size=%s unfolded=%d cleared=%d alive=%d members=%d nearest=%.0fm respawnIn=%.2fd at=(%.0f,%.0f,%.0f) slope=%.1f/%.1fdeg dressing=%d local=%.0fm"),
			*Camp.Def.Id.ToString(), *Camp.Def.Row.Size.ToString(), Camp.State.bUnfolded ? 1 : 0, Camp.State.IsCleared() ? 1 : 0, Camp.CountAlive(), Camp.Members.Num(),
			Camp.NearestPlayer >= TNumericLimits<float>::Max() ? -1.f : Camp.NearestPlayer / 100.f,
			Camp.State.IsCleared() ? FMath::Max(0.0, Camp.State.ClearedAtDays + Camp.Def.Row.RespawnDays - Now) : 0.0,
			Camp.Ground.X, Camp.Ground.Y, Camp.Ground.Z, Camp.MaxSlopeDeg, Camp.MeanSlopeDeg, Dressing ? Dressing->CountPieces() : 0,
			Camp.NearestLocal >= TNumericLimits<float>::Max() ? -1.f : Camp.NearestLocal / 100.f));
	}
	int32 HuntersInWorld = 0;
	if (const UWorld* World = GetWorld())
	{
		for (TActorIterator<AGrimHunter> It(World); It; ++It)
		{
			HuntersInWorld += It->IsDown() ? 0 : 1;
		}
	}
	Lines.Add(FString::Printf(TEXT("[CampDump] camps=%d campAlive=%d huntersInWorld=%d day=%.3f"), Camps.Num(), Alive, HuntersInWorld, Now));
	return Lines;
}

// ───────────────────────── 세이브 ─────────────────────────

void UGrimHunterCampSubsystem::WriteSaveData(FArchive& Ar)
{
	TMap<FName, double> Cleared = PendingCleared;
	for (const FGrimHunterCampRuntime& Camp : Camps)
	{
		if (Camp.State.IsCleared())
		{
			Cleared.Add(Camp.Def.Id, Camp.State.ClearedAtDays);
		}
	}
	Ar << Cleared;
}

void UGrimHunterCampSubsystem::ReadSaveData(FArchive& Ar, int32 Version)
{
	TMap<FName, double> Cleared;
	Ar << Cleared;
	PendingCleared.Reset();
	for (FGrimHunterCampRuntime& Camp : Camps)
	{
		if (Camp.State.bUnfolded)
		{
			Fold(Camp);
		}
		Camp.State.ClearedAtDays = -1.0;
	}
	for (const TPair<FName, double>& Pair : Cleared)
	{
		if (FGrimHunterCampRuntime* Camp = FindCampMutable(Pair.Key))
		{
			Camp->State.ClearedAtDays = Pair.Value;
		}
		else
		{
			PendingCleared.Add(Pair.Key, Pair.Value);
		}
	}
	UE_LOG(LogGrimHunters, Display, TEXT("야영지 세이브 읽음 — 다 잡힘 기록 %d"), Cleared.Num());
}
