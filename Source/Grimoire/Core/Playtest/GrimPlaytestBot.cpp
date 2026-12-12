// 자동 플레이테스트 — 실제 플레이어 캐릭터를 키 · 마우스 입력(APlayerController::InputKey — 실제 키보드 · 마우스가 지나는 길)으로
// 움직이고 주문을 쏘아 사냥꾼 · 보스와 싸우고, 판마다 결과를 잰다. docs/dev/playtest.
//   Grim.Bot.Run <판+판…> <실력+실력…> <판마다 몇 번> [결과 이름] [영상 초 0=없음] [끝나면 끄기 0|1]
//   Grim.Bot.Here <실력> <Hunters|Boss|Creatures> [반경 m] [시간 끝 초] [결과 이름]   — 지금 자리에서 한 판(신전 각본의 bot 줄)
//   Grim.Bot.Stop
// 값(마나 · 재사용 대기 · 피해 · 맞음)은 게임의 GAS · 서버 판정 그대로다. 치트로 값을 고정하지 않는다. 판 사이에만 HP · 마나 · 생존 값을 되돌린다.
// 사람이 보는 것만 본다: 보스의 공격 상태(복제) · 사냥꾼의 완드 빛(복제 CastRep — 반사로 읽는다, 사냥꾼 코드는 고치지 않음).
#include "Core/Playtest/GrimPlaytestBot.h"
#include "Core/Playtest/GrimPlaytestBotMath.h"
#include "Core/Playtest/GrimPlaytestSettings.h"
#include "Core/GrimCombatStateComponent.h"
#include "Core/GrimPlayerState.h"
#include "Core/GrimTargetingTypes.h"
#include "Base/GrimEquipmentComponent.h"
#include "Creatures/Boss/GrimBossCreature.h"
#include "Creatures/Boss/GrimBossMath.h"
#include "Creatures/Boss/GrimBossSettings.h"
#include "Creatures/Boss/GrimBossSubsystem.h"
#include "Factions/Hunters/GrimHunter.h"
#include "Creatures/GrimCreature.h"
#include "Creatures/GrimCreatureSettings.h"
#include "Creatures/GrimHabitatVolume.h"
#include "Magic/GrimMagicAttributeSet.h"
#include "Magic/GrimProgressionComponent.h"
#include "Magic/GrimSpellDefinition.h"
#include "Magic/GrimSkillbook.h"
#include "Magic/GrimSpellbookComponent.h"
#include "Magic/GrimWand.h"
#include "Magic/GrimSpellProjectile.h"
#include "Items/GrimItemPickup.h"
#include "Progression/GrimLevelComponent.h"
#include "Survival/GrimSurvivalComponent.h"
#include "Survival/GrimVitalAttributeSet.h"
#include "Environment/GrimTimeOfDaySubsystem.h"
#include "AbilitySystemComponent.h"
#include "GameplayEffectExtension.h"
#include "Components/CapsuleComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/CollisionProfile.h"
#include "Materials/MaterialInterface.h"
#include "Camera/PlayerCameraManager.h"
#include "Containers/Ticker.h"
#include "Engine/Engine.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Character.h"
#include "GameFramework/SpringArmComponent.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "GameplayEffectExtension.h"
#include "HAL/IConsoleManager.h"
#include "HAL/PlatformFileManager.h"
#include "InputKeyEventArgs.h"
#include "Misc/CommandLine.h"
#include "Misc/FileHelper.h"
#include "Misc/Parse.h"
#include "Misc/Paths.h"
#include "UnrealClient.h"

#if !UE_BUILD_SHIPPING

DEFINE_LOG_CATEGORY_STATIC(LogGrimBot, Log, All);

// 가장자리 막기(12-11 메인 결정): 기본은 Here 의 Creatures 갈래만 — Hunters · Boss 는 지금까지 잰 E1 · 수호자 표본과 같은 봇으로 둔다
static TAutoConsoleVariable<int32> CVarBotLedgeGuard(
	TEXT("Grim.Bot.LedgeGuard"), -1,
	TEXT("봇 가장자리 막기: -1 = Here Creatures 갈래만(기본), 0 = 끔, 1 = 모든 갈래"));

// 싸우는 생물 먼저(12-12 메인 결정): 사슬 63 물 섬 개 열 판에서 봇이 5 m 앞 D1 을 두고 13~22 m 밖 D2 · D3 을 먼저 쏴 셋을 2~5 초 안에 깨웠다.
// 사람은 무는 개를 두고 먼 개를 쏘지 않는다 — 싸우는 중인 생물이 있으면 그중 가장 가까운 것만, 없을 때만 가장 가까운 안 깬 생물을 노린다
static TAutoConsoleVariable<int32> CVarBotEngagedFirst(
	TEXT("Grim.Bot.EngagedFirst"), 1,
	TEXT("봇 생물 대상 고르기: 1 = 싸우는 중인 생물 먼저(기본), 0 = 사슬 63 고르기(보이는 것 먼저 · 가장 가까운 것)"));

// 서서 쏠 때 벽 떨어지기(12-12 메인 ③, 사슬 69 E1 — 벽 등지기는 움직일 때만 걸려 서서 쏘는 봇이 남쪽 벽에 붙어 붐 150 cm 아래 65 ~ 87 %):
// 뒤(카메라 쪽) 팔 길이 안에 카메라를 막는 것이 있고 대상이 거리 띠 안쪽 끝보다 멀면, 서 있을 때도 대상 쪽으로 걷는다. 결과가 이상하면 0 으로 끄고 한 판으로 가린다
static TAutoConsoleVariable<int32> CVarBotWallStep(
	TEXT("Grim.Bot.WallStep"), 1,
	TEXT("봇 서서 쏠 때 벽 떨어지기: 1 = 켬(기본), 0 = 끔(사슬 69 봇). Here 모드 사냥꾼 · 생물, 수호자 판은 그대로"));

// 2인 영상 판(QA-DGN-033 · 056, 12-12 메인): 그림 그리는 리슨 서버 호스트가 각본을 돌고, 헤드리스 참가자는 이것으로 따라다닌다(봇 행동은 안 바꿈)
static TAutoConsoleVariable<int32> CVarBotGuestFollow(
	TEXT("Grim.Bot.GuestFollow"), 0,
	TEXT("서버: 1 = 0.5 초마다 참가자(원격 플레이어)가 호스트에서 6 m(높이 3 m) 넘게 떨어져 있으면 호스트 등 뒤 3 m 로 옮긴다. 0 = 끔(기본)"));

namespace GrimBotGuest
{
	bool bTicking = false;
	int32 Moves = 0;

	bool Tick(float)
	{
		if (CVarBotGuestFollow.GetValueOnGameThread() <= 0 || !GEngine)
		{
			bTicking = false;
			return false;
		}
		for (const FWorldContext& Context : GEngine->GetWorldContexts())
		{
			UWorld* World = Context.World();
			if (!World || !World->IsGameWorld() || World->GetNetMode() == NM_Client)
			{
				continue;
			}
			APawn* Host = nullptr;
			TArray<APawn*> Guests;
			for (FConstPlayerControllerIterator It = World->GetPlayerControllerIterator(); It; ++It)
			{
				APlayerController* PC = It->Get();
				APawn* Pawn = PC ? PC->GetPawn() : nullptr;
				if (Pawn)
				{
					if (PC->IsLocalController()) { Host = Pawn; } else { Guests.Add(Pawn); }
				}
			}
			if (!Host)
			{
				continue;
			}
			const FVector At = Host->GetActorLocation();
			const FVector Back = -Host->GetActorForwardVector().GetSafeNormal2D();
			const FVector Side = FVector::CrossProduct(FVector::UpVector, Back);
			for (APawn* Guest : Guests)
			{
				const FVector D = Guest->GetActorLocation() - At;
				if (D.Size2D() <= 600.f && FMath::Abs(D.Z) <= 300.f)
				{
					continue;
				}
				// 등 뒤 → 오른쪽 → 왼쪽 → 머리 위(벽 속이면 TeleportTo 가 거절한다)
				const FVector Tries[] = { At + Back * 300.f + FVector(0, 0, 20.f), At + Side * 200.f + FVector(0, 0, 20.f), At - Side * 200.f + FVector(0, 0, 20.f), At + FVector(0, 0, 220.f) };
				bool bMoved = false;
				for (const FVector& Try : Tries)
				{
					if (Guest->TeleportTo(Try, Host->GetActorRotation(), false, false))
					{
						bMoved = true;
						break;
					}
				}
				++Moves;
				if (!bMoved || Moves <= 3 || Moves % 25 == 0)
				{
					UE_LOG(LogGrimBot, Display, TEXT("[Guest] %s 따라 옮김 %d 번째 %s (호스트와 %.0f cm)"), *Guest->GetName(), Moves, bMoved ? TEXT("됨") : TEXT("못 함 — 자리 없음"), D.Size());
				}
			}
		}
		return true;
	}

	struct FInit
	{
		FInit()
		{
			CVarBotGuestFollow.AsVariable()->SetOnChangedCallback(FConsoleVariableDelegate::CreateLambda([](IConsoleVariable* Var)
			{
				if (Var->GetInt() > 0 && !bTicking)
				{
					bTicking = true;
					FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateStatic(&Tick), 0.5f);
				}
			}));
		}
	} GInit;
}

namespace GrimBotLocal
{
	enum class EStage : uint8 { Setup, Prepare, Fight, Gap, Done };

	/** 적이 나를 노린 예고 하나 */
	struct FTelegraph
	{
		TWeakObjectPtr<AActor> Source;
		FName Kind;
		double Start = 0.0;
		double End = 0.0;
		bool bHit = false;
		bool bTried = false;
	};

	/** 피하기 — 언제부터 어디로 */
	struct FDodge
	{
		double Begin = 0.0;
		double Until = 0.0;
		FVector Goal = FVector::ZeroVector;
		FVector Dir = FVector::ZeroVector;
		bool bToGoal = false;
		bool bPlanned = false;
		FName Kind;
		TWeakObjectPtr<AActor> Source;
		int32 Side = 1;
	};

	struct FRunResult
	{
		FString Result;
		double Seconds = 0.0;
		float Damage = 0.f;
		float HealthLeft = 0.f;
		float ManaSpent = 0.f;
		int32 Telegraphs = 0;
		int32 Hits = 0;
		int32 Tried = 0;
		int32 EnemyLeft = 0;
		float EnemyHealthLeft = 0.f;
		int32 Casts[3] = { 0, 0, 0 };
		float HornBonus = 0.f;
		float InCombatShare = 0.f;
		TMap<FName, FIntPoint> ByKind; // X = 맞음, Y = 모두
	};

	struct FSpellInfo
	{
		TWeakObjectPtr<UGrimSpellDefinition> Def;
		FKey Key;
		float ManaCost = 0.f;
		float Range = 0.f;
		FGameplayTag CooldownTag;
	};

	struct FBot : public TSharedFromThis<FBot>
	{
		TWeakObjectPtr<UWorld> World;
		TArray<FName> ScenarioNames;
		TArray<FName> TierNames;
		int32 RunsEach = 1;
		FString OutName;
		float VideoSeconds = 0.f;
		bool bQuitAtEnd = false;
		/** 판마다 한 줄씩 바로 적는 표 — -PlaytestOut=<폴더> 가 있으면 그 폴더(저장소 밖), 없으면 Saved/Playtest */
		FString CsvPath;
		/** 이미 표에 있는 판 수(「판,실력」 → 수) — 끊긴 측정을 같은 이름으로 다시 부르면 그다음부터 */
		TMap<FString, int32> AlreadyDone;
		float HornBonusAtStart = 0.f;
		bool bStop = false;
		/** 「여기서 싸우기」(Grim.Bot.Here — 신전 각본이 싸움만 맡긴다): 바닥 · 순간이동 · 레벨 · 주문 배우기 · 적 부르기 없이 지금 자리에서,
		 *  지금 슬롯의 주문으로, 반경 안의 적만 세어 한 판 싸우고 멈춘다(끄지 않음) */
		bool bHere = false;
		/** 여기서 싸우기 · 생물(Grim.Bot.Here <실력> Creatures — 12-11 신전 물 섬 검은 개): 반경 안의 사나운 생물(타깃 종류 Enemy)과 싸운다.
		 *  생물 물기는 예고가 없어 「예고」 · 「맞음」 칸에 생물에게 맞은 횟수를 같이 적는다(ByKind Bite) */
		bool bHereCreatures = false;
		TArray<AGrimCreature*> CreaturesAlive;
		float HereRadiusCm = 2000.f;
		FGrimBotScenario HereScenario;

		int32 ScenarioIndex = 0;
		int32 TierIndex = 0;
		int32 RunIndex = 0;
		EStage Stage = EStage::Setup;
		double StageStart = -1.0;
		int32 StageStep = 0;
		FRandomStream Rng;

		FVector Origin = FVector::ZeroVector;
		float OriginYaw = 0.f;
		bool bOriginSet = false;
		bool bInDungeon = false;
		TWeakObjectPtr<AStaticMeshActor> FieldFloor;

		TArray<FSpellInfo> Spells; // 0 = 큰 주문(이그니스), 1 = 작은 주문(플라미스) — 슬롯 순
		FSpellInfo Basic;

		// 이번 판
		const FGrimBotScenario* Scenario = nullptr;
		const FGrimBotTier* Tier = nullptr;
		double FightStart = 0.0;
		FRunResult Run;
		TArray<FTelegraph> Telegraphs;
		TArray<FDodge> Dodges;
		TMap<TWeakObjectPtr<AGrimHunter>, uint8> SeenCastSerial;
		EGrimBossPhase LastBossPhase = EGrimBossPhase::Asleep;
		bool bBossAwakeSeen = false;
		TSet<FKey> Held;
		TArray<TPair<FKey, double>> PendingRelease;
		double NextCastTime = 0.0;
		double AimAccum = 0.0;
		double HoldStillUntil = 0.0;
		FVector AimOffset = FVector::ZeroVector;
		double NextStrafeFlip = 0.0;
		int32 StrafeSide = 1;
		double OutOfBandSince = -1.0;
		bool bHornThisTired = false;
		EGrimBossPhase HornDecidedFor = EGrimBossPhase::Asleep;
		double CombatSamples = 0.0;
		double CombatOn = 0.0;
		double NextCombatSample = 0.0;
		int32 MaxHunters = 0;
		// 무효 판 세기(12-07 — 표가 두 번 오염됐다: 밤 시각 · 시작 자리, 바닥 끝 낙하). docs/dev/playtest 「무효 판」
		bool bFell = false;
		float MaxFieldMeters = 0.f;
		int32 LeashBreaks = 0;
		int32 BoundHits = 0;
		bool bInBoundZone = false;
		int32 LedgeStops = 0;
		/** 마나가 가장 싼 주문 값 아래로 처음 내려간 때(싸움 시작에서 초, 없으면 -1) — 12-11 메인: 개 표본 마나 고갈 시각 */
		double LowManaAt = -1.0;
		/** 생물 갈래: 생물마다 처음 맞힌 · 봇에 닿은(처음 문) · 죽은 시각(싸움 시작에서 초, 없으면 -1), 마지막으로 문 때(Now) — 12-12 메인: 개가 차례로 붙는지 */
		struct FCreatureEngage
		{
			FString Name;
			FString Habitat;
			double FirstHit = -1.0;
			double FirstBite = -1.0;
			double Died = -1.0;
			double LastBite = -1.0;
		};
		TMap<TWeakObjectPtr<AGrimCreature>, FCreatureEngage> Engage;
		/** 동시에 싸운 생물 수의 최대 */
		int32 MaxEngaged = 0;
		/** 생물 갈래: 노린 생물이 가려 다가간 시간(초) — 판 끝에 남긴다 */
		double HiddenSeconds = 0.0;
		/** 가린 생물 쫓기: 다음 자리 기록 · 막힘 판정 시각, 막혔을 때 비켜 걷는 방향 · 끝 시각 */
		double NextHiddenLog = 0.0;
		double HiddenCheckAt = 0.0;
		FVector HiddenCheckFrom = FVector::ZeroVector;
		FVector HiddenSlip = FVector::ZeroVector;
		double HiddenSlipUntil = 0.0;
		FString HiddenBlocker;
		/** 생물 갈래: 눈엔 보이나 완드 끝 → 생물 선이 막혀 쏘지 않은 시간(초)과 막은 것 */
		double FireBlockedSeconds = 0.0;
		/** 쏘는 선이 막힌 채 이어진 시간 — 1.5 초 넘으면 옆걸음 쪽을 바꾼다 */
		double FireBlockedRun = 0.0;
		TMap<FString, int32> FireBlockers;
		bool bAtLedge = false;
		/** 생물 갈래 높이 띠(12-12 메인 ①, 사슬 66 L1): 시작 높이 ±2 m 안에서 1 초마다 남긴 발자취 — 띠를 벗어나면 거꾸로 밟아 돌아온다 */
		TArray<FVector> BandCrumbs;
		double NextCrumbAt = 0.0;
		int32 BandExits = 0;
		bool bOutOfBand = false;
		/** 생물 갈래(사슬 66 L4): 쏘는 선이 막힌 채 이어진 시간(옆걸음 바꿈과 따로) — 6 초 넘으면 선이 열리는 자리로 옮긴다 */
		double FireBlockedStreak = 0.0;
		FVector RelocateTo = FVector::ZeroVector;
		double RelocateUntil = 0.0;
		int32 Relocates = 0;
		/** 겨눔 로그(행동 안 바꿈, 12-12 메인): 대상 보이고 선 열렸는데 3° 밖이던 초 · 마나가 가장 싼 주문 값 + 예비 아래이던 초 */
		double OffAimSeconds = 0.0;
		double LowManaSeconds = 0.0;
		/** 벽 등지기(12-12 메인 ② — E1 영상 싸움 18 장 모두 캐릭터가 안 보임): 뒤 3 m 에 카메라를 막는 것이 있어 물러서지 않고 옆걸음한 초 · 붐 당겨진 번수 · 붐 150 cm 아래 초 */
		double WallBackSeconds = 0.0;
		/** 서서 쏘다 뒤 벽이 팔 길이 안이라 대상 쪽으로 걸은 초(Grim.Bot.WallStep, 12-12 메인 ③) */
		double WallStepSeconds = 0.0;
		/** 싸움 상대 모음(이김 판정, 12-12 메인 — 레인 Q C3 여섯째 판: 원 안 사냥꾼만 세서 원 밖에 산 대장 · 추적자가 남았는데 Win) */
		FGrimBotFoeTally Foes;
		int32 BoomPulls = 0;
		bool bBoomPulled = false;
		double BoomShortSeconds = 0.0;
		double BoomFightSeconds = 0.0;
		float StartHour = -1.f;
		TMap<TWeakObjectPtr<AGrimHunter>, EGrimHunterState> HunterStates;
		FDelegateHandle HealthHandle;
		FDelegateHandle ManaHandle;
		TWeakObjectPtr<UAbilitySystemComponent> BoundASC;
		int32 Frame = 0;
		FString FrameDir;
		bool bFirstHuntersSeen = false;

		// ── 바탕 ──

		APlayerController* GetPC() const
		{
			UWorld* Live = World.Get();
			return Live ? Live->GetFirstPlayerController() : nullptr;
		}

		ACharacter* GetPawn() const
		{
			APlayerController* PC = GetPC();
			return PC ? Cast<ACharacter>(PC->GetPawn()) : nullptr;
		}

		AGrimPlayerState* GetPS() const
		{
			APlayerController* PC = GetPC();
			return PC ? PC->GetPlayerState<AGrimPlayerState>() : nullptr;
		}

		UAbilitySystemComponent* GetASC() const
		{
			AGrimPlayerState* PS = GetPS();
			return PS ? PS->GetAbilitySystemComponent() : nullptr;
		}

		FCreatureEngage& FindEngage(AGrimCreature* Creature)
		{
			FCreatureEngage* Rec = Engage.Find(TWeakObjectPtr<AGrimCreature>(Creature));
			if (!Rec)
			{
				Rec = &Engage.Add(TWeakObjectPtr<AGrimCreature>(Creature));
				Rec->Name = GetNameSafe(Creature);
				Rec->Habitat = Creature ? GetNameSafe(Creature->GetHabitat()) : FString();
			}
			return *Rec;
		}

		/** 싸우는 중: 봇을 노리고 있거나(싸움 상태) · 기억 시간 안에 봇에게 맞았거나 · 봇을 물었다 */
		bool IsEngaged(const AGrimCreature* Creature, const APawn* BotPawn) const
		{
			if (!Creature || Creature->IsDead())
			{
				return false;
			}
			if (Creature->GetAIState() == EGrimCreatureAIState::Fight || (BotPawn && Creature->GetProvoker() == BotPawn))
			{
				return true;
			}
			const FCreatureEngage* Rec = Engage.Find(TWeakObjectPtr<AGrimCreature>(const_cast<AGrimCreature*>(Creature)));
			return Rec && Rec->LastBite >= 0.0 && Now() - Rec->LastBite <= UGrimCreatureSettings::Get()->AI.ProvokedMemorySeconds;
		}

		double Now() const
		{
			const UWorld* Live = World.Get();
			return Live ? Live->GetTimeSeconds() : 0.0;
		}

		void Exec(const FString& Command) const
		{
			if (UWorld* Live = World.Get(); Live && GEngine)
			{
				UE_LOG(LogGrimBot, Display, TEXT("[Bot] 명령 %s"), *Command);
				GEngine->Exec(Live, *Command);
			}
		}

		static void Send(APlayerController* PC, const FKey& Key, EInputEvent Event, float Amount)
		{
			PC->InputKey(FInputKeyEventArgs::CreateSimulated(Key, Event, Amount, Event == IE_Axis ? 1 : -1));
		}

		void SetHeld(APlayerController* PC, const TSet<FKey>& Want)
		{
			for (auto It = Held.CreateIterator(); It; ++It)
			{
				if (!Want.Contains(*It))
				{
					Send(PC, *It, IE_Released, 0.f);
					It.RemoveCurrent();
				}
			}
			for (const FKey& Key : Want)
			{
				if (!Held.Contains(Key))
				{
					Send(PC, Key, IE_Pressed, 1.f);
					Held.Add(Key);
				}
			}
		}

		void ReleaseAll()
		{
			if (APlayerController* PC = GetPC())
			{
				SetHeld(PC, TSet<FKey>());
				for (const TPair<FKey, double>& Pending : PendingRelease)
				{
					Send(PC, Pending.Key, IE_Released, 0.f);
				}
			}
			PendingRelease.Reset();
		}

		void Tap(APlayerController* PC, const FKey& Key)
		{
			Send(PC, Key, IE_Pressed, 1.f);
			PendingRelease.Add(TPair<FKey, double>(Key, Now() + 0.08));
		}

		/** 마우스로 그쪽을 본다(사람처럼 한 틱에 조금씩). 다 봤으면 true */
		// 겨눔은 초당 30 걸음(FGrimBotMath::AimTick) — 프레임 수와 무관. 12-12 앞에는 프레임마다 걸어 실시간 판이 쉽게 나왔다
		static bool Look(APlayerController* PC, float Yaw, float Pitch, float DeltaSeconds, double& AimAccum)
		{
			const FRotator NowRot = PC->GetControlRotation();
			const float DYaw = FMath::FindDeltaAngleDegrees(NowRot.Yaw, Yaw);
			const float DPitch = FMath::FindDeltaAngleDegrees(NowRot.Pitch, Pitch);
			if (FGrimBotMath::AimTick(AimAccum, DeltaSeconds))
			{
				if (FMath::Abs(DYaw) > 0.6f)
				{
					Send(PC, EKeys::MouseX, IE_Axis, FGrimBotMath::AimStepAmount(DYaw));
				}
				if (FMath::Abs(DPitch) > 0.6f)
				{
					Send(PC, EKeys::MouseY, IE_Axis, FGrimBotMath::AimStepAmount(DPitch));
				}
			}
			return FMath::Abs(DYaw) <= 3.f && FMath::Abs(DPitch) <= 3.f;
		}

		// ── 준비 ──

		// 플레이테스트 동안만 넓은 평평한 바닥을 깐다(FieldFloorMeters) — 시작 자리 밑 바닥보다 2 cm 낮게, 같은 재질로.
		// 사냥꾼은 내비 없이 곧장 걸으므로(AddMovementInput) 실행 중에 깐 바닥에서도 길을 찾는다. 맵(.umap)은 고치지 않는다
		void SpawnFieldFloor(ACharacter* Pawn)
		{
			const UGrimPlaytestSettings* Settings = UGrimPlaytestSettings::Get();
			UWorld* FloorWorld = Pawn ? Pawn->GetWorld() : nullptr;
			if (!FloorWorld || Settings->FieldFloorMeters <= 0.f || FieldFloor.IsValid())
			{
				return;
			}
			const float HalfHeight = Pawn->GetCapsuleComponent() ? Pawn->GetCapsuleComponent()->GetScaledCapsuleHalfHeight() : 90.f;
			FHitResult Hit;
			FCollisionQueryParams Query(SCENE_QUERY_STAT(GrimBotFieldFloor), false, Pawn);
			if (!FloorWorld->LineTraceSingleByChannel(Hit, Origin + FVector(0.f, 0.f, 50.f), Origin - FVector(0.f, 0.f, HalfHeight + 2000.f), ECC_WorldStatic, Query))
			{
				UE_LOG(LogGrimBot, Warning, TEXT("[Bot] 넓은 바닥: 시작 자리 밑에 바닥이 없다 — 깔지 않는다"));
				return;
			}
			UStaticMesh* Cube = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cube.Cube"));
			if (!Cube)
			{
				UE_LOG(LogGrimBot, Warning, TEXT("[Bot] 넓은 바닥: 엔진 상자 메시가 없다 — 깔지 않는다"));
				return;
			}
			// 엔진 상자는 100 cm, 가운데가 기준 — 윗면 = 바닥 − 2 cm
			const float Top = Hit.ImpactPoint.Z - 2.f;
			FActorSpawnParameters Params;
			Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
			AStaticMeshActor* Floor = FloorWorld->SpawnActor<AStaticMeshActor>(FVector(Origin.X, Origin.Y, Top - 50.f), FRotator::ZeroRotator, Params);
			if (!Floor)
			{
				return;
			}
			UStaticMeshComponent* Mesh = Floor->GetStaticMeshComponent();
			Mesh->SetMobility(EComponentMobility::Movable);
			Mesh->SetStaticMesh(Cube);
			const float Side = Settings->FieldFloorMeters * 2.f;
			Floor->SetActorScale3D(FVector(Side, Side, 1.f));
			Mesh->SetCollisionProfileName(UCollisionProfile::BlockAll_ProfileName);
			if (const UPrimitiveComponent* Ground = Hit.GetComponent())
			{
				if (UMaterialInterface* GroundMaterial = Ground->GetMaterial(0))
				{
					Mesh->SetMaterial(0, GroundMaterial);
				}
			}
			FieldFloor = Floor;
			UE_LOG(LogGrimBot, Display, TEXT("[Bot] 넓은 바닥 ±%.0f m (윗면 Z %.0f, 아래 바닥 %s)"), Settings->FieldFloorMeters, Top,
				Hit.GetActor() ? *Hit.GetActor()->GetName() : TEXT("-"));
		}


		bool SetupOnce()
		{
			const UGrimPlaytestSettings* Settings = UGrimPlaytestSettings::Get();
			AGrimPlayerState* PS = GetPS();
			ACharacter* Pawn = GetPawn();
			UAbilitySystemComponent* ASC = GetASC();
			if (!PS || !Pawn || !ASC)
			{
				return false;
			}
			const double T = Now() - StageStart;
			if (bHere)
			{
				return SetupHere(PS, Pawn);
			}
			if (StageStep == 0)
			{
				Origin = Pawn->GetActorLocation();
				OriginYaw = Pawn->GetActorRotation().Yaw;
				if (Settings->bFixedStart)
				{
					Origin.X = Settings->FixedStartX;
					Origin.Y = Settings->FixedStartY;
					OriginYaw = Settings->FixedStartYaw;
					Pawn->TeleportTo(Origin, FRotator(0.f, OriginYaw, 0.f));
					if (APlayerController* StartPC = Cast<APlayerController>(Pawn->GetController()))
					{
						StartPC->SetControlRotation(FRotator(-10.f, OriginYaw, 0.f));
					}
				}
				bOriginSet = true;
				SpawnFieldFloor(Pawn);
				Exec(FString::Printf(TEXT("Grim.Level.Set %d"), Settings->StandardLevel));
				StageStep = 1;
			}
			else if (StageStep == 1 && T > 0.5)
			{
				// 서클은 하나씩(승급 차례 그대로, 숙련도 자격만 건너뜀)
				const float Circle = ASC->GetNumericAttribute(UGrimMagicAttributeSet::GetCircleAttribute());
				if (Circle + 0.5f < Settings->StandardCircle)
				{
					if (UGrimProgressionComponent* Progression = PS->GetProgression())
					{
						Progression->RequestCircleUp(true);
					}
					StageStart = Now();
					return false;
				}
				StageStep = 2;
			}
			else if (StageStep == 2)
			{
				UGrimSpellbookComponent* Book = PS->GetSpellbook();
				if (!Book)
				{
					return false;
				}
				Spells.Reset();
				for (const FGrimBotSpell& Entry : Settings->StandardSpells)
				{
					UGrimSpellDefinition* Def = Cast<UGrimSpellDefinition>(Entry.Spell.TryLoad());
					if (!Def)
					{
						UE_LOG(LogGrimBot, Warning, TEXT("[Bot] 주문을 못 실음 %s"), *Entry.Spell.ToString());
						continue;
					}
					if (!Book->KnowsSpell(Def))
					{
						Book->LearnSpell(Def);
					}
					const float Need = Entry.ProficiencyXP - Book->GetProficiencyXP(Def);
					if (Need > 0.f)
					{
						Book->AddProficiencyXP(Def, Need);
					}
					FSpellInfo Info;
					Info.Def = Def;
					Info.ManaCost = Def->ManaCost;
					Info.Range = Def->Range;
					Info.CooldownTag = Def->CooldownTag;
					if (Entry.Slot >= 1 && Entry.Slot <= 4)
					{
						Book->AssignSlot(Entry.Slot - 1, Def);
						static const FKey SlotKeys[4] = { EKeys::One, EKeys::Two, EKeys::Three, EKeys::Four };
						Info.Key = SlotKeys[Entry.Slot - 1];
						if (Entry.Slot <= 2)
						{
							Spells.Add(Info);
						}
					}
					else
					{
						Info.Key = EKeys::LeftMouseButton;
						Basic = Info;
					}
				}
				StageStep = 3;
				StageStart = Now();
			}
			else if (StageStep == 3 && T > 0.5)
			{
				// 숙련도 경험치가 캐릭터 경험치로도 들어가 레벨이 오른다 — 표준 레벨로 되돌린다(표준 HP · 마나)
				Exec(FString::Printf(TEXT("Grim.Level.Set %d"), Settings->StandardLevel));
				StageStep = 4;
				StageStart = Now();
			}
			else if (StageStep == 4 && T > 1.0)
			{
				const float MaxHealth = ASC->GetNumericAttribute(UGrimVitalAttributeSet::GetMaxHealthAttribute());
				const float MaxMana = ASC->GetNumericAttribute(UGrimMagicAttributeSet::GetMaxManaAttribute());
				const float Circle = ASC->GetNumericAttribute(UGrimMagicAttributeSet::GetCircleAttribute());
				FString Known;
				if (UGrimSpellbookComponent* Book = PS->GetSpellbook())
				{
					for (const UGrimSpellDefinition* Def : Book->GetSlotSpells())
					{
						Known += Def ? Def->GetName() + TEXT(" ") : TEXT("- ");
					}
				}
				const UGrimLevelComponent* LevelComp = PS->GetCharacterLevel();
				UE_LOG(LogGrimBot, Display, TEXT("[Bot] 표준 — 레벨 %d(표 %d) · 서클 %.0f · HP %.0f · 마나 %.0f · 슬롯 %s · 시작 자리 %s 요 %.0f · 판마다 시각 %.1f시"),
					LevelComp ? LevelComp->GetLevel() : -1, Settings->StandardLevel, Circle, MaxHealth, MaxMana, *Known, *Origin.ToCompactString(), OriginYaw, Settings->ResetHour);
				return true;
			}
			return false;
		}

		/** 여기서 싸우기 준비 — 지금 슬롯에서 표준 주문(큰 · 작은)과 기본 공격의 키를 찾는다. 슬롯은 바꾸지 않는다(각본이 이어 쓴다) */
		bool SetupHere(AGrimPlayerState* PS, ACharacter* Pawn)
		{
			UGrimSpellbookComponent* Book = PS->GetSpellbook();
			if (!Book)
			{
				return false;
			}
			Origin = Pawn->GetActorLocation();
			OriginYaw = Pawn->GetActorRotation().Yaw;
			bOriginSet = true;
			Spells.Reset();
			Basic = FSpellInfo();
			static const FKey SlotKeys[4] = { EKeys::One, EKeys::Two, EKeys::Three, EKeys::Four };
			const TArray<TObjectPtr<UGrimSpellDefinition>>& Slots = Book->GetSlotSpells();
			FString Found;
			for (const FGrimBotSpell& Entry : UGrimPlaytestSettings::Get()->StandardSpells)
			{
				UGrimSpellDefinition* Def = Cast<UGrimSpellDefinition>(Entry.Spell.TryLoad());
				if (!Def)
				{
					continue;
				}
				FSpellInfo Info;
				Info.Def = Def;
				Info.ManaCost = Def->ManaCost;
				Info.Range = Def->Range;
				Info.CooldownTag = Def->CooldownTag;
				if (Entry.Slot >= 1 && Entry.Slot <= 2)
				{
					const int32 Index = Slots.IndexOfByKey(Def);
					if (Index != INDEX_NONE && Index < 4)
					{
						Info.Key = SlotKeys[Index];
						Spells.Add(Info);
						Found += FString::Printf(TEXT("%s=%d "), *Def->GetName(), Index + 1);
					}
				}
				else if (Entry.Slot == 0)
				{
					// 기본 공격만은 예외로 배운다(12-12 메인): 튜토리얼을 마친 캐릭터는 늘 갖고 있다. 튜토리얼 넘기기 · 시작 주문만 준 판은 없어서
					// 왼쪽 단추가 주먹질이 됐다(사슬 63 · 64, 갈래 Q 컨펌 촬영). 다른 주문은 「지금 마법서 그대로」
					if (!Book->KnowsSpell(Def))
					{
						Book->LearnSpell(Def);
						UE_LOG(LogGrimBot, Display, TEXT("[Bot] 기본 공격 없음 → 배움 %s"), *Def->GetName());
					}
					Info.Key = EKeys::LeftMouseButton;
					Basic = Info;
				}
			}
			UE_LOG(LogGrimBot, Display, TEXT("[Bot] 여기서 싸우기 — 자리 %s · 반경 %.0f m · 슬롯 %s"), *Origin.ToCompactString(), HereRadiusCm / 100.f, *Found);
			// 기본 공격은 튜토리얼 스킬북으로 배운다 — 안 배웠으면 왼쪽 단추가 주먹질이다(12-12: 사슬 63 · 64 가 이렇게 재졌다). 판 로그 첫머리에 남긴다
			const bool bBasicKnown = Basic.Def.IsValid() && Book->KnowsSpell(Basic.Def.Get());
			FString SlotText;
			for (int32 Index = 0; Index < Slots.Num() && Index < 4; ++Index)
			{
				SlotText += FString::Printf(TEXT("%d=%s "), Index + 1, *GetNameSafe(Slots[Index]));
			}
			UE_LOG(LogGrimBot, Display, TEXT("[Bot] 기본 공격 배움: %s · 슬롯 %s"), bBasicKnown ? TEXT("예") : TEXT("아니오"), *SlotText);
			return true;
		}

		void ResetPlayer()
		{
			const UGrimPlaytestSettings* Settings = UGrimPlaytestSettings::Get();
			AGrimPlayerState* PS = GetPS();
			UAbilitySystemComponent* ASC = GetASC();
			if (!PS || !ASC)
			{
				return;
			}
			if (UGrimSurvivalComponent* Survival = PS->GetSurvival(); Survival && Survival->IsDowned())
			{
				Survival->Revive();
			}
			ASC->SetNumericAttributeBase(UGrimVitalAttributeSet::GetHealthAttribute(), ASC->GetNumericAttribute(UGrimVitalAttributeSet::GetMaxHealthAttribute()));
			ASC->SetNumericAttributeBase(UGrimMagicAttributeSet::GetManaAttribute(), ASC->GetNumericAttribute(UGrimMagicAttributeSet::GetMaxManaAttribute()));
			ASC->SetNumericAttributeBase(UGrimVitalAttributeSet::GetHungerAttribute(), Settings->ResetHunger);
			ASC->SetNumericAttributeBase(UGrimVitalAttributeSet::GetBodyTemperatureAttribute(), Settings->ResetBodyTemperature);
			ASC->SetNumericAttributeBase(UGrimVitalAttributeSet::GetFatigueAttribute(), Settings->ResetFatigue);
			if (Settings->ResetHour >= 0.f)
			{
				if (UGrimTimeOfDaySubsystem* TimeOfDay = World.IsValid() ? World->GetSubsystem<UGrimTimeOfDaySubsystem>() : nullptr)
				{
					TimeOfDay->SetTimeOfDay(FMath::Clamp(Settings->ResetHour, 0.f, 24.f) / 24.f);
				}
			}
			FGameplayTagContainer Cooldowns;
			Cooldowns.AddTag(FGameplayTag::RequestGameplayTag(TEXT("Cooldown")));
			ASC->RemoveActiveEffectsWithGrantedTags(Cooldowns);
			// 완드 내구도도 새것으로(200 · 한 번 쓸 때 1 — 판이 길면 판 안에서 부러질 수 있다. 판마다 남은 내구도를 적는다)
			if (UGrimEquipmentComponent* Equipment = UGrimEquipmentComponent::FindForActor(PS))
			{
				FGrimItemInstance Wand = Equipment->GetSlot(EGrimEquipSlot::Wand);
				if (!Wand.ItemId.IsNone())
				{
					Wand.Durability = -1.f;
					Wand.RepairCount = 0;
					Equipment->SetSlotItem(EGrimEquipSlot::Wand, Wand);
				}
			}
		}

		float WandLeft() const
		{
			const UGrimEquipmentComponent* Equipment = UGrimEquipmentComponent::FindForActor(GetPS());
			if (!Equipment)
			{
				return -1.f;
			}
			const FGrimItemInstance& Wand = Equipment->GetSlot(EGrimEquipSlot::Wand);
			const float Left = UGrimEquipmentComponent::GetDurability(Wand);
			return Left < 0.f ? UGrimEquipmentComponent::GetMaxDurability(Wand) : Left;
		}

		/** 판 준비 — 끝나면 true */
		bool Prepare()
		{
			ACharacter* Pawn = GetPawn();
			APlayerController* PC = GetPC();
			if (!Pawn || !PC)
			{
				return false;
			}
			const double T = Now() - StageStart;
			const bool bBoss = Scenario->Hunters.IsEmpty();
			if (StageStep == 0)
			{
				ReleaseAll();
				Exec(TEXT("Grim.Hunters.Clear"));
				ResetPlayer();
				if (!bBoss)
				{
					Pawn->TeleportTo(Origin, FRotator(0.f, OriginYaw, 0.f));
					PC->SetControlRotation(FRotator(-10.f, OriginYaw, 0.f));
					StageStep = 1;
				}
				else
				{
					if (!bInDungeon)
					{
						Exec(TEXT("Grim.Dungeon.Enter"));
						bInDungeon = true;
						StageStep = 10;
					}
					else
					{
						StageStep = 11;
					}
				}
				StageStart = Now();
				return false;
			}
			// 사냥꾼
			if (StageStep == 1 && T > 0.6)
			{
				TArray<FString> Groups;
				Scenario->Hunters.ParseIntoArray(Groups, TEXT("|"));
				for (const FString& Group : Groups)
				{
					TArray<FString> Parts;
					Group.ParseIntoArray(Parts, TEXT(":"));
					if (Parts.Num() >= 1)
					{
						const FString Count = Parts.IsValidIndex(1) ? Parts[1] : TEXT("1");
						const float Meters = Parts.IsValidIndex(2) ? FCString::Atof(*Parts[2]) : Scenario->SpawnMeters;
						Exec(FString::Printf(TEXT("Grim.Hunters.Spawn %s %.1f %s"), *Parts[0], Meters, *Count));
					}
				}
				StageStep = 2;
				StageStart = Now();
				return false;
			}
			if (StageStep == 2 && T > 0.5)
			{
				Exec(TEXT("Grim.Hunters.Engage"));
				return true;
			}
			// 보스
			if (StageStep == 10 && T > 9.0)
			{
				StageStep = 11;
				StageStart = Now();
				return false;
			}
			if (StageStep == 11)
			{
				AGrimBossCreature* Boss = UGrimBossSubsystem::FindBoss(World.Get());
				if (!Boss || Boss->IsDead() || Boss->GetPhase() != EGrimBossPhase::Asleep)
				{
					Exec(TEXT("Grim.Boss.Respawn"));
				}
				StageStep = 12;
				StageStart = Now();
				return false;
			}
			if (StageStep == 12 && T > 1.0)
			{
				Exec(TEXT("Grim.Boss.Go"));
				StageStep = 13;
				StageStart = Now();
				return false;
			}
			if (StageStep == 13 && T > 1.0)
			{
				ResetPlayer();
				return true;
			}
			return false;
		}

		// ── 판 ──

		void BeginFight()
		{
			Run = FRunResult();
			Telegraphs.Reset();
			Dodges.Reset();
			SeenCastSerial.Reset();
			LastBossPhase = EGrimBossPhase::Asleep;
			bBossAwakeSeen = false;
			FightStart = Now();
			NextCastTime = FightStart + 0.5;
			HoldStillUntil = 0.0;
			NextStrafeFlip = FightStart;
			OutOfBandSince = -1.0;
			CombatSamples = CombatOn = 0.0;
			NextCombatSample = FightStart + 1.0;
			MaxHunters = 0;
			bFell = false;
			MaxFieldMeters = 0.f;
			LeashBreaks = 0;
			BoundHits = 0;
			bInBoundZone = false;
			LedgeStops = 0;
			LowManaAt = -1.0;
			Engage.Reset();
			MaxEngaged = 0;
			HiddenSeconds = 0.0;
			NextHiddenLog = 0.0;
			HiddenCheckAt = 0.0;
			HiddenSlipUntil = 0.0;
			FireBlockedSeconds = 0.0;
			FireBlockedRun = 0.0;
			FireBlockers.Reset();
			bAtLedge = false;
			BandCrumbs.Reset();
			NextCrumbAt = 0.0;
			BandExits = 0;
			bOutOfBand = false;
			FireBlockedStreak = 0.0;
			RelocateUntil = 0.0;
			Relocates = 0;
			OffAimSeconds = 0.0;
			LowManaSeconds = 0.0;
			WallBackSeconds = 0.0;
			WallStepSeconds = 0.0;
			Foes.Reset();
			BoomPulls = 0;
			bBoomPulled = false;
			BoomShortSeconds = 0.0;
			BoomFightSeconds = 0.0;
			HunterStates.Reset();
			StartHour = -1.f;
			if (const UGrimTimeOfDaySubsystem* TimeOfDay = World.IsValid() ? World->GetSubsystem<UGrimTimeOfDaySubsystem>() : nullptr)
			{
				StartHour = TimeOfDay->GetHours();
			}
			bFirstHuntersSeen = false;
			HornDecidedFor = EGrimBossPhase::Asleep;
			if (UAbilitySystemComponent* ASC = GetASC())
			{
				BoundASC = ASC;
				HealthHandle = ASC->GetGameplayAttributeValueChangeDelegate(UGrimVitalAttributeSet::GetHealthAttribute()).AddSP(this, &FBot::OnHealth);
				ManaHandle = ASC->GetGameplayAttributeValueChangeDelegate(UGrimMagicAttributeSet::GetManaAttribute()).AddSP(this, &FBot::OnMana);
			}
			Frame = 0;
			FrameDir.Reset();
			if (VideoSeconds > 0.f && RunIndex == 0)
			{
				FrameDir = FPaths::ConvertRelativePathToFull(FPaths::ProjectSavedDir() / TEXT("Playtest") / OutName / TEXT("frames") / FString::Printf(TEXT("%s_%s"), *Scenario->Name.ToString(), *Tier->Name.ToString()));
				IFileManager::Get().DeleteDirectory(*FrameDir, false, true);
				IFileManager::Get().MakeDirectory(*FrameDir, true);
			}
			// 보스의 뿔 보너스 합은 보스가 사는 동안 쌓인다(쓰러진 뒤 잠들어도 같은 보스) — 판마다 시작 값을 빼서 적는다
			const AGrimBossCreature* StartBoss = Scenario->Hunters.IsEmpty() ? UGrimBossSubsystem::FindBoss(World.Get()) : nullptr;
			HornBonusAtStart = StartBoss ? StartBoss->GetTotalBonus() : 0.f;
			UE_LOG(LogGrimBot, Display, TEXT("[Bot] 판 시작 %s · %s · %d/%d · 지팡이 %.0f"), *Scenario->Name.ToString(), *Tier->Name.ToString(), RunIndex + 1, RunsEach, WandLeft());
		}

		void Unbind()
		{
			if (UAbilitySystemComponent* ASC = BoundASC.Get())
			{
				ASC->GetGameplayAttributeValueChangeDelegate(UGrimVitalAttributeSet::GetHealthAttribute()).Remove(HealthHandle);
				ASC->GetGameplayAttributeValueChangeDelegate(UGrimMagicAttributeSet::GetManaAttribute()).Remove(ManaHandle);
			}
			BoundASC.Reset();
		}

		void OnHealth(const FOnAttributeChangeData& Data)
		{
			if (Stage != EStage::Fight || Data.NewValue >= Data.OldValue)
			{
				return;
			}
			Run.Damage += Data.OldValue - Data.NewValue;
			AActor* Source = nullptr;
			if (Data.GEModData)
			{
				const FGameplayEffectContextHandle& Context = Data.GEModData->EffectSpec.GetEffectContext();
				if (const UAbilitySystemComponent* SourceASC = Context.GetInstigatorAbilitySystemComponent())
				{
					Source = SourceASC->GetAvatarActor();
				}
				if (!Source)
				{
					Source = Context.GetInstigator();
				}
			}
			// 생물 물기는 예고가 없다 — 맞을 때마다 예고 · 맞음 하나씩(ByKind Bite)
			if (AGrimCreature* Biter = bHereCreatures ? Cast<AGrimCreature>(Source) : nullptr)
			{
				FCreatureEngage& Rec = FindEngage(Biter);
				if (Rec.FirstBite < 0.0)
				{
					Rec.FirstBite = Now() - FightStart;
				}
				Rec.LastBite = Now();
				++Run.Telegraphs;
				++Run.Hits;
				FIntPoint& Bite = Run.ByKind.FindOrAdd(TEXT("Bite"));
				++Bite.X;
				++Bite.Y;
				return;
			}
			// 가장 이른 열린 예고(같은 출처)에 맞음 표시
			const double T = Now();
			for (FTelegraph& Telegraph : Telegraphs)
			{
				if (!Telegraph.bHit && T >= Telegraph.Start && T <= Telegraph.End && (!Source || Telegraph.Source.Get() == Source))
				{
					Telegraph.bHit = true;
					break;
				}
			}
		}

		void OnMana(const FOnAttributeChangeData& Data)
		{
			if (Stage == EStage::Fight && Data.NewValue < Data.OldValue)
			{
				Run.ManaSpent += Data.OldValue - Data.NewValue;
				float Cheapest = TNumericLimits<float>::Max();
				for (const FSpellInfo& Info : Spells)
				{
					if (Info.Def.IsValid() && Info.ManaCost > 0.f)
					{
						Cheapest = FMath::Min(Cheapest, Info.ManaCost);
					}
				}
				if (LowManaAt < 0.0 && Cheapest < TNumericLimits<float>::Max() && Data.NewValue < Cheapest)
				{
					LowManaAt = Now() - FightStart;
				}
			}
		}

		static bool ReadCast(const AGrimHunter* Hunter, uint8& OutSerial, bool& bOutCasting, float& OutWindup)
		{
			static FStructProperty* CastProp = FindFProperty<FStructProperty>(AGrimHunter::StaticClass(), TEXT("CastRep"));
			if (!CastProp)
			{
				return false;
			}
			const void* Value = CastProp->ContainerPtrToValuePtr<void>(Hunter);
			const FByteProperty* SerialProp = FindFProperty<FByteProperty>(CastProp->Struct, TEXT("Serial"));
			const FBoolProperty* CastingProp = FindFProperty<FBoolProperty>(CastProp->Struct, TEXT("bCasting"));
			const FFloatProperty* WindupProp = FindFProperty<FFloatProperty>(CastProp->Struct, TEXT("Windup"));
			if (!SerialProp || !CastingProp || !WindupProp)
			{
				return false;
			}
			OutSerial = SerialProp->GetPropertyValue_InContainer(Value);
			bOutCasting = CastingProp->GetPropertyValue_InContainer(Value);
			OutWindup = WindupProp->GetPropertyValue_InContainer(Value);
			return true;
		}

		float ReactionDelay()
		{
			return FMath::Max(0.08f, Tier->ReactionSeconds + Rng.FRandRange(-Tier->ReactionJitter, Tier->ReactionJitter));
		}

		void AddTelegraph(AActor* Source, FName Kind, double End)
		{
			FTelegraph& Telegraph = Telegraphs.AddDefaulted_GetRef();
			Telegraph.Source = Source;
			Telegraph.Kind = Kind;
			Telegraph.Start = Now();
			Telegraph.End = End;
			const bool bDodge = Rng.FRand() < Tier->DodgeChance;
			Telegraph.bTried = bDodge;
			if (bDodge)
			{
				FDodge& Dodge = Dodges.AddDefaulted_GetRef();
				Dodge.Begin = Now() + ReactionDelay();
				Dodge.Kind = Kind;
				Dodge.Source = Source;
				Dodge.Side = Rng.FRand() < 0.5f ? -1 : 1;
				Dodge.Until = End;
			}
		}

		TArray<FVector> ArenaPillars(const AGrimBossCreature* Boss, float& OutRadius) const
		{
			TArray<FVector> Pillars;
			OutRadius = 0.f;
			if (const FGrimBossRow* Row = Boss ? Boss->GetRow() : nullptr; Row && Row->bTempArena)
			{
				OutRadius = Row->PillarRadius;
				for (int32 Index = 0; Index < Row->PillarCount; ++Index)
				{
					const float Yaw = Row->HomeYaw + 360.f * (Index + 0.5f) / Row->PillarCount;
					Pillars.Add(Boss->GetHome() + FRotator(0.f, Yaw, 0.f).Vector() * Row->PillarRing);
				}
			}
			return Pillars;
		}

		float SprintSpeed() const
		{
			const ACharacter* Pawn = GetPawn();
			const UCharacterMovementComponent* Move = Pawn ? Pawn->GetCharacterMovement() : nullptr;
			return Move ? Move->MaxWalkSpeed * 1.5f : 750.f;
		}

		/** 피하기 길을 정한다(반응 시간이 지난 첫 틱) */
		void PlanDodge(FDodge& Dodge, const FVector& Player, AGrimBossCreature* Boss)
		{
			Dodge.bPlanned = true;
			AActor* Source = Dodge.Source.Get();
			if (!Source)
			{
				Dodge.Until = 0.0;
				return;
			}
			const FVector From = Source->GetActorLocation();
			const FVector Away = (Player - From).GetSafeNormal2D();
			const FVector Side = FVector::CrossProduct(FVector::UpVector, Away) * Dodge.Side;
			if (Boss && Source == Boss)
			{
				const FGrimBossAttack* Attack = Boss->GetAttack();
				if (!Attack)
				{
					Dodge.Until = 0.0;
					return;
				}
				switch (Attack->Kind)
				{
				case EGrimBossAttackKind::Charge:
				{
					// 달릴 줄에서 옆으로 — 이미 선 쪽으로
					const FVector ChargeDir = (FVector(Boss->GetAttackPoint()) - From).GetSafeNormal2D();
					const FVector Lateral = FVector::CrossProduct(FVector::UpVector, ChargeDir);
					const float Offset = FVector::DotProduct(Player - From, Lateral);
					Dodge.Dir = Lateral * (FMath::Abs(Offset) > 30.f ? FMath::Sign(Offset) : Dodge.Side);
					Dodge.Until = Now() + FMath::Max(0.6, Attack->WindupSeconds - Boss->GetPhaseElapsed() + 0.5);
					break;
				}
				case EGrimBossAttackKind::Stomp:
				{
					const FVector Center = Boss->GetAttackPoint();
					FVector Out = (Player - Center).GetSafeNormal2D();
					if (Out.IsNearlyZero())
					{
						Out = Side;
					}
					Dodge.Dir = Out;
					Dodge.Until = Now() + FMath::Max(0.4, Attack->WindupSeconds - Boss->GetPhaseElapsed() + 0.2);
					break;
				}
				case EGrimBossAttackKind::Beam:
				{
					Dodge.Until = Now() + FMath::Max(0.3, Attack->WindupSeconds + Attack->ActiveSeconds - Boss->GetPhaseElapsed());
					if (Tier->bSmartEscape)
					{
						float PillarRadius = 0.f;
						const TArray<FVector> Pillars = ArenaPillars(Boss, PillarRadius);
						bool bSafe = false;
						Dodge.Goal = FGrimBotMath::PlanBeamEscape(*Attack, Boss->GetPhaseElapsed(), Boss->GetHornLocation(), Boss->GetActorRotation().Yaw, Player,
							SprintSpeed(), Pillars, PillarRadius, bSafe);
						Dodge.bToGoal = true;
						UE_LOG(LogGrimBot, Verbose, TEXT("[Bot] 빛줄기 피할 곳 %s 안전=%d"), *Dodge.Goal.ToCompactString(), bSafe ? 1 : 0);
					}
					else
					{
						Dodge.Dir = Side;
					}
					break;
				}
				}
				return;
			}
			// 사냥꾼 볼트: 옆으로 달린다. 도살자처럼 가까우면 물러나며 옆으로
			Dodge.Dir = FVector::Distance(Player, From) < 600.f ? (Side + Away).GetSafeNormal2D() : Side;
		}

		/** 지금 피하는 중이면 방향을 돌려준다 */
		bool ActiveDodge(const FVector& Player, AGrimBossCreature* Boss, FVector& OutDir)
		{
			const double T = Now();
			Dodges.RemoveAll([T](const FDodge& Dodge) { return Dodge.bPlanned && T >= Dodge.Until; });
			for (FDodge& Dodge : Dodges)
			{
				if (T < Dodge.Begin)
				{
					continue;
				}
				if (!Dodge.bPlanned)
				{
					PlanDodge(Dodge, Player, Boss);
					if (T >= Dodge.Until)
					{
						continue;
					}
				}
				if (Dodge.bToGoal)
				{
					const FVector To = Dodge.Goal - Player;
					if (To.Size2D() < 60.f)
					{
						OutDir = FVector::ZeroVector;
						return true;
					}
					OutDir = To.GetSafeNormal2D();
					return true;
				}
				OutDir = Dodge.Dir;
				return true;
			}
			return false;
		}

		void TickFight(float DeltaSeconds)
		{
			UWorld* Live = World.Get();
			APlayerController* PC = GetPC();
			ACharacter* Pawn = GetPawn();
			AGrimPlayerState* PS = GetPS();
			UAbilitySystemComponent* ASC = GetASC();
			if (!Live || !PC || !Pawn || !PS || !ASC)
			{
				return;
			}
			const UGrimPlaytestSettings* Settings = UGrimPlaytestSettings::Get();
			const double T = Now();
			const double Elapsed = T - FightStart;
			const FVector Player = Pawn->GetActorLocation();
			const bool bBossFight = Scenario->Hunters.IsEmpty();

			// 영상 — 첫 판만, 개발 글자 없이 HUD 포함
			if (!FrameDir.IsEmpty() && Elapsed <= VideoSeconds)
			{
				FScreenshotRequest::RequestScreenshot(FrameDir / FString::Printf(TEXT("%05d.png"), Frame++), true, false);
			}

			// 끝났나
			UGrimSurvivalComponent* Survival = PS->GetSurvival();
			const bool bDown = Survival && Survival->IsDowned();
			AGrimBossCreature* Boss = bBossFight ? UGrimBossSubsystem::FindBoss(Live) : nullptr;
			TArray<AGrimHunter*> Alive;
			if (!bBossFight)
			{
				Foes.BeginTick();
				for (TActorIterator<AGrimHunter> It(Live); It; ++It)
				{
					// 여기서 싸우기: 다른 섬 · 방의 사냥꾼은 세지 않는다(반경 · 높이 10 m 안만)
					const bool bInCircle = !bHere || (FVector::Dist2D(It->GetActorLocation(), Origin) <= HereRadiusCm && FMath::Abs(It->GetActorLocation().Z - Origin.Z) < 1000.f);
					// 싸움 상대 모음: 원 안에서 한 번이라도 산 것(나중에 불려 온 부하 포함) — 원 밖으로 나가도 빠지지 않는다
					Foes.Observe(It->GetUniqueID(), bInCircle, It->IsDown());
					if (!It->IsDown() && bInCircle)
					{
						Alive.Add(*It);
					}
				}
				CreaturesAlive.Reset();
				if (bHereCreatures)
				{
					for (TActorIterator<AGrimCreature> It(Live); It; ++It)
					{
						AGrimCreature* Creature = *It;
						if (Creature->GetTargetKind() == EGrimTargetKind::Enemy)
						{
							Foes.Observe(Creature->GetUniqueID(), Creature->CanBeTargetedBy(Pawn) && FVector::Dist2D(Creature->GetActorLocation(), Origin) <= HereRadiusCm && FMath::Abs(Creature->GetActorLocation().Z - Origin.Z) < 1000.f, Creature->IsDead());
						}
						if (!Creature->IsDead() && Creature->GetTargetKind() == EGrimTargetKind::Enemy && Creature->CanBeTargetedBy(Pawn)
							&& FVector::Dist2D(Creature->GetActorLocation(), Origin) <= HereRadiusCm && FMath::Abs(Creature->GetActorLocation().Z - Origin.Z) < 1000.f)
						{
							CreaturesAlive.Add(Creature);
						}
					}
					int32 EngagedNow = 0;
					for (AGrimCreature* Creature : CreaturesAlive)
					{
						if (Creature->GetProvoker() == Pawn)
						{
							FCreatureEngage& Rec = FindEngage(Creature);
							if (Rec.FirstHit < 0.0)
							{
								Rec.FirstHit = Now() - FightStart;
							}
						}
						EngagedNow += IsEngaged(Creature, Pawn) ? 1 : 0;
					}
					MaxEngaged = FMath::Max(MaxEngaged, EngagedNow);
					for (TPair<TWeakObjectPtr<AGrimCreature>, FCreatureEngage>& Pair : Engage)
					{
						const AGrimCreature* Creature = Pair.Key.Get();
						if (Pair.Value.Died < 0.0 && (!Creature || Creature->IsDead()))
						{
							Pair.Value.Died = Now() - FightStart;
						}
					}
				}
				Foes.EndTick();
				MaxHunters = FMath::Max(MaxHunters, Alive.Num() + CreaturesAlive.Num());
				bFirstHuntersSeen |= Alive.Num() + CreaturesAlive.Num() > 0;
				// 싸우던 사냥꾼이 리쉬로 돌아감(싸움이 끊김)
				for (AGrimHunter* Hunter : Alive)
				{
					const EGrimHunterState State = Hunter->GetState();
					EGrimHunterState& Last = HunterStates.FindOrAdd(Hunter, State);
					if (State == EGrimHunterState::Return && Last != EGrimHunterState::Return)
					{
						++LeashBreaks;
					}
					Last = State;
				}
				// 바닥 아래로 떨어짐 · 싸움터 반경 밖
				if (bOriginSet)
				{
					bFell |= Player.Z < Origin.Z - 1000.f;
					MaxFieldMeters = FMath::Max(MaxFieldMeters, static_cast<float>(FVector::Dist2D(Player, Origin) / 100.0));
				}
			}
			bool bWin = false;
			if (bBossFight)
			{
				bWin = Boss && (Boss->IsDead() || Boss->GetPhase() == EGrimBossPhase::Dead);
			}
			else
			{
				// 원 안 · 지금만 세면 원 밖에 산 상대가 남아도 이겼다(12-12 레인 Q C3 여섯째 판 — 다섯 중 셋) — 상대 모음이 다 쓰러져야 이김
				bWin = bFirstHuntersSeen && Foes.AllDown() && Alive.Num() == 0 && CreaturesAlive.Num() == 0;
			}
			if (bDown || bWin || Elapsed > Scenario->TimeoutSeconds)
			{
				FinishRun(bWin ? TEXT("Win") : bDown ? TEXT("Down") : TEXT("Timeout"), Boss, Alive);
				return;
			}

			// 전투 상태 표본(1초마다)
			if (T >= NextCombatSample)
			{
				NextCombatSample = T + 1.0;
				CombatSamples += 1.0;
				// 플레이어의 전투 상태는 몸이 아니라 PlayerState 에 붙는다
				const AGrimPlayerState* GrimPS = Pawn->GetPlayerState<AGrimPlayerState>();
				if (const UGrimCombatStateComponent* Combat = GrimPS ? GrimPS->GetCombatState() : nullptr; Combat && Combat->IsInCombat())
				{
					CombatOn += 1.0;
				}
			}

			// 예고 보기
			if (Boss)
			{
				const EGrimBossPhase Phase = Boss->GetPhase();
				if (Phase != EGrimBossPhase::Asleep)
				{
					bBossAwakeSeen = true;
				}
				else if (bBossAwakeSeen && LastBossPhase != EGrimBossPhase::Asleep)
				{
					// 깨어 있던 수호자가 다시 잠듦 = 방을 벗어나 되돌아감(싸움이 끊김)
					++LeashBreaks;
				}
				if (Phase == EGrimBossPhase::Attack && LastBossPhase != EGrimBossPhase::Attack)
				{
					if (const FGrimBossAttack* Attack = Boss->GetAttack())
					{
						AddTelegraph(Boss, Attack->Name, T - Boss->GetPhaseElapsed() + Attack->TotalSeconds + 0.3);
					}
				}
				LastBossPhase = Phase;
			}
			for (AGrimHunter* Hunter : Alive)
			{
				uint8 Serial = 0;
				bool bCasting = false;
				float Windup = 0.f;
				if (!ReadCast(Hunter, Serial, bCasting, Windup))
				{
					continue;
				}
				uint8& Seen = SeenCastSerial.FindOrAdd(Hunter, 0);
				if (bCasting && Serial != Seen)
				{
					Seen = Serial;
					if (Hunter->GetTarget() == Pawn)
					{
						const float Flight = FVector::Dist(Hunter->GetActorLocation(), Player) / 2200.f;
						AddTelegraph(Hunter, Hunter->GetKind(), T + Windup + Flight + 0.4);
					}
				}
			}

			// 노릴 것
			AActor* Target = nullptr;
			FVector AimPoint = FVector::ZeroVector;
			float Distance = 0.f;
			bool bTargetIsButcher = false;
			bool bTargetHidden = false;
			bool bFireBlocked = false;
			if (Boss)
			{
				Target = Boss;
				const bool bTired = Boss->GetPhase() == EGrimBossPhase::Tired;
				if (bTired && HornDecidedFor != EGrimBossPhase::Tired)
				{
					bHornThisTired = Rng.FRand() < Tier->HornChance;
				}
				HornDecidedFor = Boss->GetPhase();
				AimPoint = (bTired && bHornThisTired) ? Boss->GetHornLocation() : Boss->GetTargetPoint();
				Distance = FVector::Dist2D(Player, Boss->GetActorLocation());
			}
			else if (Alive.Num() > 0)
			{
				// 가장 가까운 것 — 도살자가 물러설 거리 안이면 그것부터
				float Best = TNumericLimits<float>::Max();
				for (AGrimHunter* Hunter : Alive)
				{
					float D = FVector::Dist2D(Player, Hunter->GetActorLocation());
					if (Hunter->GetKind() == TEXT("Butcher") && D < Settings->ButcherFleeMeters * 100.f)
					{
						D *= 0.5f;
					}
					if (D < Best)
					{
						Best = D;
						Target = Hunter;
					}
				}
				if (AGrimHunter* Hunter = Cast<AGrimHunter>(Target))
				{
					AimPoint = Hunter->GetTargetPoint();
					Distance = FVector::Dist2D(Player, Hunter->GetActorLocation());
					bTargetIsButcher = Hunter->GetKind() == TEXT("Butcher");
				}
			}
			else if (CreaturesAlive.Num() > 0)
			{
				// 생물: 보이는 것 중 가장 가까운 것, 보이는 게 없으면 가장 가까운 것. 물기(근접)라 사냥꾼과 같은 원거리 거리 띠로 물러서며 쏜다.
				// 가려진 생물에겐 쏘지 않고 다가간다(12-11 물 섬 개 표본 열 판: 첫 개를 잡은 뒤 남은 둘이 웅덩이 난간 모서리 · 섬 끝 너머에
				// 가려 깨지도 않았고, 봇은 거리 띠에 서서 난간만 150 초 쐈다 — 사람은 남은 개에게 걸어간다)
				const FVector Eye = PC->PlayerCameraManager ? PC->PlayerCameraManager->GetCameraLocation() : Player;
				UWorld* SightWorld = Pawn->GetWorld();
				float Best = TNumericLimits<float>::Max();
				bool bBestSeen = false;
				// 싸우는 생물 먼저: 싸우는 게 있으면 그것들만(가려도 — 다가간다), 없으면 가장 가까운 안 깬 생물. 막힌 쏘는 선은 아래 물러섬 · 옆걸음이 푼다
				const bool bEngagedFirst = CVarBotEngagedFirst.GetValueOnGameThread() != 0;
				bool bAnyEngaged = false;
				if (bEngagedFirst)
				{
					for (const AGrimCreature* Creature : CreaturesAlive)
					{
						if (IsEngaged(Creature, Pawn))
						{
							bAnyEngaged = true;
							break;
						}
					}
				}
				for (AGrimCreature* Creature : CreaturesAlive)
				{
					if (bAnyEngaged && !IsEngaged(Creature, Pawn))
					{
						continue;
					}
					FCollisionQueryParams SightQuery(SCENE_QUERY_STAT(GrimBotSight), false, Pawn);
					SightQuery.AddIgnoredActor(Creature);
					FHitResult SightHit;
					const bool bSeen = !SightWorld->LineTraceSingleByChannel(SightHit, Eye, Creature->GetTargetPoint(), ECC_Visibility, SightQuery);
					const float D = FVector::Dist2D(Player, Creature->GetActorLocation());
					if (bEngagedFirst ? D < Best : ((bSeen && !bBestSeen) || (bSeen == bBestSeen && D < Best)))
					{
						Best = D;
						bBestSeen = bSeen;
						Target = Creature;
						HiddenBlocker = bSeen ? FString() : GetNameSafe(SightHit.GetActor());
					}
				}
				if (const AGrimCreature* Creature = Cast<AGrimCreature>(Target))
				{
					AimPoint = Creature->GetTargetPoint();
					Distance = Best;
					bTargetHidden = !bBestSeen;
					// 쏘는 선: 마법은 완드 끝에서 나간다(GrimSpellAbility::ComputeLaunch). 눈(카메라)엔 보여도 완드 끝이 낮아 난간 · 연석 · 흉벽에 맞는다 —
					// 12-11 사슬 53 Mid 1: 개를 노린 시전 40 번 중 6 번만 개에, 31 번은 연석 · 웅덩이 난간 · 흉벽에. 사람은 헛맞는 걸 보고 한 걸음 옮겨 쏜다
					const AGrimPlayerState* BotState = PC->GetPlayerState<AGrimPlayerState>();
					const UGrimSpellbookComponent* BotBook = BotState ? BotState->GetSpellbook() : nullptr;
					const AGrimWand* BotWand = BotBook ? BotBook->GetWand() : nullptr;
					if (!bTargetHidden && BotWand)
					{
						FCollisionQueryParams FireQuery(SCENE_QUERY_STAT(GrimBotFireLine), false, Pawn);
						FireQuery.AddIgnoredActor(Creature);
						FireQuery.AddIgnoredActor(BotWand);
						// 투사체처럼: 구(작은 주문 Radius, 없으면 10 cm — GrimSpellProjectile 기본)를 투사체 채널(WorldDynamic)로 쓸어 막는 것만 본다.
						// 선(Visibility)은 기운 웅덩이 난간 갓(DgnPoolRailCap)을 놓쳤고(사슬 57), 물체 종류로 쓸면 겹침 상자(DgnRespawnD)까지 막힘으로 셌다(사슬 58).
						// 시작부터 겹친 것(완드 끝 곁 벽)은 투사체도 지나가므로 뺀다
						float BoltRadius = 0.f;
						for (const FSpellInfo& Info : Spells)
						{
							if (Info.Def.IsValid() && Info.Def->Radius > 0.f)
							{
								BoltRadius = BoltRadius > 0.f ? FMath::Min(BoltRadius, Info.Def->Radius) : Info.Def->Radius;
							}
						}
						BoltRadius = BoltRadius > 0.f ? BoltRadius : 10.f;
						// 움직이는 것(다른 생물 · 날아가는 투사체 · 떨어진 전리품)은 막음이 아니다 — 맞히거나 곧 비켜난다(사슬 59: 이 셋을 막힘으로 세 쓰러짐).
						// 그런 것에 막히면 빼고 다시 쓴다(최대 6 번)
						FHitResult FireHit;
						const FVector Muzzle = BotWand->GetMuzzleTransform().GetLocation();
						for (int32 Pass = 0; Pass < 6; ++Pass)
						{
							bFireBlocked = SightWorld->SweepSingleByChannel(FireHit, Muzzle, AimPoint, FQuat::Identity, ECC_WorldDynamic, FCollisionShape::MakeSphere(BoltRadius), FireQuery)
								&& !FireHit.bStartPenetrating;
							AActor* HitActor = FireHit.GetActor();
							if (!bFireBlocked || !HitActor || !(HitActor->IsA<APawn>() || HitActor->IsA<AGrimSpellProjectile>() || HitActor->IsA<AGrimItemPickup>()))
							{
								break;
							}
							FireQuery.AddIgnoredActor(HitActor);
							bFireBlocked = false;
						}
						if (bFireBlocked)
						{
							FString Blocker = GetNameSafe(FireHit.GetActor());
							int32 Cut = INDEX_NONE;
							if (Blocker.FindLastChar(TEXT('_'), Cut))
							{
								Blocker.LeftInline(Cut);
							}
							++FireBlockers.FindOrAdd(Blocker);
						}
					}
				}
			}

			// 움직임
			FVector MoveDir = FVector::ZeroVector;
			bool bSprint = false;
			const bool bDodging = ActiveDodge(Player, Boss, MoveDir);
			if (bDodging)
			{
				bSprint = true;
			}
			else if (Target && T >= HoldStillUntil)
			{
				const FVector Toward = (Target->GetActorLocation() - Player).GetSafeNormal2D();
				FVector2D Band = Scenario->KeepMeters.Y > 0.0 ? Scenario->KeepMeters : Boss ? Settings->KeepMetersBoss : Settings->KeepMetersRanged;
				Band *= 100.0;
				if (bTargetIsButcher)
				{
					Band = FVector2D(Settings->ButcherFleeMeters * 100.f, Settings->KeepMetersRanged.Y * 100.f);
				}
				if (T >= NextStrafeFlip)
				{
					StrafeSide = Rng.FRand() < 0.5f ? -1 : 1;
					NextStrafeFlip = T + Rng.FRandRange(1.5f, 3.5f);
				}
				const FVector Strafe = FVector::CrossProduct(FVector::UpVector, Toward) * StrafeSide;
				const bool bOut = Distance < Band.X || Distance > Band.Y;
				if (bOut && OutOfBandSince < 0.0)
				{
					OutOfBandSince = T;
				}
				else if (!bOut)
				{
					OutOfBandSince = -1.0;
				}
				if (bOut && T - OutOfBandSince >= Tier->RepositionDelay)
				{
					MoveDir = Distance < Band.X ? (-Toward + Strafe * 0.4f) : (Toward + Strafe * 0.3f);
					bSprint = Distance < Band.X * 0.7f;
				}
				else
				{
					MoveDir = Strafe;
				}
				// 가려진 생물: 거리 띠를 버리고 옆걸음 섞어 다가간다(난간에 정면으로 막히면 옆걸음이 모서리를 돌게 한다)
				if (bTargetHidden)
				{
					MoveDir = (Toward + Strafe * 0.5f).GetSafeNormal2D();
					bSprint = false;
					HiddenSeconds += DeltaSeconds;
					// 2 초에 50 cm 도 못 갔으면 막힌 것 — 1 초 동안 옆 · 뒤 아무 쪽으로 비켜 걷는다
					if (T >= HiddenCheckAt)
					{
						if (HiddenCheckAt > 0.0 && FVector::Dist2D(Player, HiddenCheckFrom) < 50.f)
						{
							HiddenSlip = Toward.RotateAngleAxis(Rng.FRandRange(100.f, 260.f), FVector::UpVector);
							HiddenSlipUntil = T + 1.0;
						}
						HiddenCheckAt = T + 2.0;
						HiddenCheckFrom = Player;
					}
					if (T < HiddenSlipUntil)
					{
						MoveDir = HiddenSlip;
					}
					if (T >= NextHiddenLog)
					{
						NextHiddenLog = T + 5.0;
						UE_LOG(LogGrimBot, Display, TEXT("[Bot] 가린 생물 쫓기 — 나 %s · %s %s · 거리 %.0f cm · 가린 것 %s"),
							*Player.ToCompactString(), *GetNameSafe(Target), *Target->GetActorLocation().ToCompactString(), Distance, *HiddenBlocker);
					}
				}
				else
				{
					HiddenCheckAt = 0.0;
				}
				// 쏘는 선이 막힘: 쏘지 않고 옆걸음으로 선을 연다 — 멀면 반 걸음 앞으로, 거리 띠 안쪽(물리는 거리)이면 뛰어 물러서며.
				// 12-11 사슬 55 Mid 쓰러짐 둘: 웅덩이 난간에 등을 대고 붙은 개 쪽으로 옆걸음하다 쏘지도 못하고 물렸다. 1.5 초 넘게 막히면 옆걸음 쪽을 바꾼다
				if (!bTargetHidden && bFireBlocked)
				{
					const bool bClose = Distance < Band.X;
					MoveDir = (Strafe + Toward * (bClose ? -0.6f : 0.5f)).GetSafeNormal2D();
					bSprint = bClose;
					FireBlockedSeconds += DeltaSeconds;
					FireBlockedRun += DeltaSeconds;
					if (FireBlockedRun > 1.5)
					{
						StrafeSide = -StrafeSide;
						NextStrafeFlip = T + 2.0;
						FireBlockedRun = 0.0;
					}
				}
				else
				{
					FireBlockedRun = 0.0;
				}
				// 생물 갈래(12-12 메인 ①, 사슬 66 L4 — 약해진 개가 조각상 건너편에 서 55 초 선이 막힘): 쏘는 선이 6 초 넘게 이어 막히면
				// 대상 둘레(지금 거리를 거리 띠 안으로)에서 바닥이 있고 · 선이 열리고 · 지금 자리에서 곧게 닿는 곳을 골라 4 초 동안 그리로 걷는다(사람은 기둥을 돌아 선다)
				if (bHereCreatures)
				{
					FireBlockedStreak = (!bTargetHidden && bFireBlocked) ? FireBlockedStreak + DeltaSeconds : 0.0;
					if (FireBlockedStreak > 6.0 && T >= RelocateUntil)
					{
						FireBlockedStreak = 0.0;
						UWorld* SpotWorld = Pawn->GetWorld();
						FCollisionQueryParams SpotQuery(SCENE_QUERY_STAT(GrimBotSpot), false, Pawn);
						SpotQuery.AddIgnoredActor(Target);
						const FVector Center = Target->GetActorLocation();
						const FVector From = (Player - Center).GetSafeNormal2D();
						const float Radius = FMath::Clamp(static_cast<float>(Distance), static_cast<float>(Band.X) + 100.f, FMath::Max(static_cast<float>(Band.X) + 100.f, static_cast<float>(Band.Y) - 100.f));
						bool bPicked = false;
						for (const float Angle : { 50.f, -50.f, 90.f, -90.f, 130.f, -130.f })
						{
							const FVector Spot = FVector(Center.X, Center.Y, Player.Z) + From.RotateAngleAxis(Angle, FVector::UpVector) * Radius;
							FHitResult SpotHit;
							const bool bFloor = SpotWorld->LineTraceSingleByChannel(SpotHit, Spot + FVector(0, 0, 50.f), Spot - FVector(0, 0, 250.f), ECC_Visibility, SpotQuery);
							const bool bOpen = !SpotWorld->LineTraceSingleByChannel(SpotHit, Spot + FVector(0, 0, 60.f), Center + FVector(0, 0, 40.f), ECC_WorldDynamic, SpotQuery);
							const bool bReach = !SpotWorld->LineTraceSingleByChannel(SpotHit, Player, Spot, ECC_Visibility, SpotQuery);
							if (bFloor && bOpen && bReach)
							{
								RelocateTo = Spot;
								RelocateUntil = T + 4.0;
								++Relocates;
								bPicked = true;
								UE_LOG(LogGrimBot, Display, TEXT("[Bot] 선 막힘 6 초 → 자리 옮김 %d 번째 %s (대상 둘레 %.0f°, %.0f cm)"), Relocates, *Spot.ToCompactString(), Angle, Radius);
								break;
							}
						}
						if (!bPicked)
						{
							UE_LOG(LogGrimBot, Display, TEXT("[Bot] 선 막힘 6 초 → 옮길 자리 없음(둘레 여섯 곳 모두 바닥 · 선 · 길 중 하나가 막힘)"));
						}
					}
					if (T < RelocateUntil)
					{
						if (FVector::Dist2D(Player, RelocateTo) < 80.f || (!bFireBlocked && !bTargetHidden))
						{
							RelocateUntil = 0.0;
						}
						else
						{
							MoveDir = (RelocateTo - Player).GetSafeNormal2D();
							bSprint = false;
						}
					}
				}
				// 보스 방 밖으로 나가지 않게
				if (Boss)
				{
					if (const FGrimBossRow* Row = Boss->GetRow())
					{
						const FVector FromHome = Player - Boss->GetHome();
						if (FromHome.Size2D() > Row->ArenaRadius - 350.f)
						{
							MoveDir = (MoveDir.GetSafeNormal2D() - FromHome.GetSafeNormal2D() * 1.2f).GetSafeNormal2D();
						}
					}
				}
			}

			// 바깥 싸움: 시작 자리에서 FieldRadiusMeters 밖으로 나가지 않게(피하기 포함). 바닥 끝에서 떨어졌다(12-07)
			if (!Boss && bOriginSet && Settings->FieldRadiusMeters > 0.f && !MoveDir.IsNearlyZero())
			{
				const FVector FromOrigin = Player - Origin;
				const bool bInZone = FromOrigin.Size2D() > Settings->FieldRadiusMeters * 100.f - 350.f;
				if (bInZone)
				{
					MoveDir = (MoveDir.GetSafeNormal2D() - FromOrigin.GetSafeNormal2D() * 1.2f).GetSafeNormal2D();
				}
				// 묶음에 걸린 횟수(들어갈 때마다 하나) — 많으면 봇이 벽에 몰려 사람과 다르게 싸운다
				BoundHits += (bInZone && !bInBoundZone) ? 1 : 0;
				bInBoundZone = bInZone;
			}

			// 벽 등지기(12-12 메인 ②, Here 모드 사냥꾼 · 생물 — 수호자 판은 그대로): 사람은 화면이 벽으로 차면 벽에서 떨어져 선다.
			// 대상 반대쪽(카메라가 있는 쪽) 가슴 높이로 3 m 선을 카메라 채널로 긋고, 막히면 뒤로 가지 않고 선이 열린 쪽 옆걸음(벽을 따라).
			// 이미 벽 3 m 안이면 대상과 거리 띠 안쪽 끝보다 멀 때만 벽에서 떨어지는 쪽(벽 겉면 방향)을 섞는다. 아래 높이 띠 · 가장자리 막기가 이것보다 먼저다
			if (bHere && !Boss && Target && !bDodging && !bTargetHidden && !MoveDir.IsNearlyZero())
			{
				const FVector Toward = (Target->GetActorLocation() - Player).GetSafeNormal2D();
				const FVector Chest = Player + FVector(0.f, 0.f, 40.f);
				FCollisionQueryParams WallQuery(SCENE_QUERY_STAT(GrimBotWallBack), false, Pawn);
				WallQuery.AddIgnoredActor(Target);
				FHitResult WallHit;
				if (Pawn->GetWorld()->LineTraceSingleByChannel(WallHit, Chest, Chest - Toward * 300.f, ECC_Camera, WallQuery))
				{
					const FVector Side = FVector::CrossProduct(FVector::UpVector, Toward);
					auto Open = [&](const FVector& Dir)
					{
						FHitResult SideHit;
						return !Pawn->GetWorld()->LineTraceSingleByChannel(SideHit, Chest, Chest + Dir * 300.f, ECC_Camera, WallQuery);
					};
					const FVector Mine = Side * StrafeSide;
					FVector Along = Open(Mine) ? Mine : Open(-Mine) ? -Mine : Mine;
					const FVector2D WallBand = Scenario->KeepMeters.Y > 0.0 ? Scenario->KeepMeters : Settings->KeepMetersRanged;
					const FVector Away = FVector(WallHit.ImpactNormal.X, WallHit.ImpactNormal.Y, 0.f).GetSafeNormal();
					MoveDir = (Distance > WallBand.X * 100.0 ? (Along + Away * 0.6f) : Along).GetSafeNormal2D();
					WallBackSeconds += DeltaSeconds;
				}
			}
			// 서서 쏠 때 벽 떨어지기(12-12 메인 ③): 위 옆걸음은 움직일 때만 — 거리 띠 안에서 서 있으면 벽에 붙은 채였다(사슬 69 E1).
			// 뒤 팔 길이(스프링 암 TargetArmLength, 없으면 270) 안에 카메라를 막는 것이 있고 대상이 띠 안쪽 끝 + 0.5 m 보다 멀면 대상 쪽으로 걷는다
			else if (bHere && !Boss && Target && !bDodging && !bTargetHidden && MoveDir.IsNearlyZero() && CVarBotWallStep.GetValueOnGameThread() != 0)
			{
				const FVector2D StepBand = Scenario->KeepMeters.Y > 0.0 ? Scenario->KeepMeters : Settings->KeepMetersRanged;
				if (Distance > StepBand.X * 100.0 + 50.0)
				{
					const USpringArmComponent* StepArm = Pawn->FindComponentByClass<USpringArmComponent>();
					const float ArmLength = StepArm ? StepArm->TargetArmLength : 270.f;
					const FVector Toward = (Target->GetActorLocation() - Player).GetSafeNormal2D();
					const FVector Chest = Player + FVector(0.f, 0.f, 40.f);
					FCollisionQueryParams StepQuery(SCENE_QUERY_STAT(GrimBotWallStep), false, Pawn);
					StepQuery.AddIgnoredActor(Target);
					FHitResult StepHit;
					if (Pawn->GetWorld()->LineTraceSingleByChannel(StepHit, Chest, Chest - Toward * ArmLength, ECC_Camera, StepQuery))
					{
						MoveDir = Toward;
						WallStepSeconds += DeltaSeconds;
					}
				}
			}

			// 생물 갈래 높이 띠(12-12 메인 ①, 사슬 66 L1 — 가린 D2 를 쫓다 비탈로 6.5 m 윗단에 올라 흉벽 뒤 126 초): 시작 높이 ±2 m 안에서만 쫓는다.
			// 벗어나면 띠 안 발자취를 거꾸로 밟아 돌아온다(곧게 시작 자리로 가면 흉벽에 다시 막힌다). 피하기는 그대로
			if (bHere && bHereCreatures && bOriginSet && !bDodging)
			{
				const bool bInBand = FMath::Abs(Player.Z - Origin.Z) <= 200.f;
				if (bInBand)
				{
					if (T >= NextCrumbAt)
					{
						NextCrumbAt = T + 1.0;
						if (BandCrumbs.Num() == 0 || FVector::Dist2D(BandCrumbs.Last(), Player) > 100.f)
						{
							BandCrumbs.Add(Player);
							if (BandCrumbs.Num() > 40)
							{
								BandCrumbs.RemoveAt(0);
							}
						}
					}
				}
				else
				{
					if (!bOutOfBand)
					{
						++BandExits;
						UE_LOG(LogGrimBot, Display, TEXT("[Bot] 높이 띠 벗어남 %d 번째 — 나 %s · 시작보다 %.0f cm → 발자취 %d 개 거꾸로"), BandExits, *Player.ToCompactString(), Player.Z - Origin.Z, BandCrumbs.Num());
					}
					while (BandCrumbs.Num() > 1 && FVector::Dist2D(BandCrumbs.Last(), Player) < 80.f)
					{
						BandCrumbs.Pop();
					}
					const FVector Back = BandCrumbs.Num() ? BandCrumbs.Last() : Origin;
					MoveDir = (Back - Player).GetSafeNormal2D();
					bSprint = false;
				}
				bOutOfBand = !bInBand;
			}

			// 가장자리 막기(12-11): 물 섬 개 표본 Low 다섯 판이 모두 섬 북쪽 끝(난간 없음)에서 개에게서 곧게 물러서다 구름 바다로 떨어졌다.
			// 사람은 발밑을 보고 둑을 따라 돈다 — 가려는 쪽 1.5 m 앞 아래 4 m 안에 바닥이 없으면 그쪽을 버리고 옆(좌 · 우 중 바닥 있는 쪽)으로, 둘 다 없으면 멈춘다
			const int32 LedgeMode = CVarBotLedgeGuard.GetValueOnGameThread();
			const bool bLedgeGuard = LedgeMode > 0 || (LedgeMode < 0 && bHere && bHereCreatures);
			bool bLedgeNow = false;
			if (bLedgeGuard && !MoveDir.IsNearlyZero())
			{
				UWorld* LedgeWorld = Pawn->GetWorld();
				FCollisionQueryParams Query(SCENE_QUERY_STAT(GrimBotLedge), false, Pawn);
				auto HasFloor = [&](const FVector& Dir)
				{
					// 12-12 사슬 66 M2: 발보다 1.2 m 넘게 아래 바닥(턱 · 섬 밑 바위)은 바닥으로 치지 않는다 — 4 m 안이면 받아 주다 섬 남쪽 끝(난간 없음)에서 떨어졌다
					// 12-12 사슬 68 Low4 · Mid2(메인 ③): 같은 끝에서 또 떨어짐 — 1.5 m 한 점만 보고, 발 기준이라 한 단씩 내려가면 매번 받아 줬다.
					// 0.5 · 1.0 · 1.5 m 세 점이 모두 바닥이어야 하고, 바닥이 시작 자리 발보다 2 m 넘게 아래면(높이 띠와 같은 값) 바닥으로 치지 않는다. 맵 좌표는 쓰지 않는다
					const float HalfHeight = Pawn->GetSimpleCollisionHalfHeight();
					for (const float Step : { 50.f, 100.f, 150.f })
					{
						const FVector Ahead = Player + Dir.GetSafeNormal2D() * Step;
						FHitResult Hit;
						if (!LedgeWorld->LineTraceSingleByChannel(Hit, Ahead + FVector(0, 0, 50.f), Ahead - FVector(0, 0, 400.f), ECC_Visibility, Query)
							|| Hit.ImpactPoint.Z < Player.Z - HalfHeight - 120.f
							|| (bOriginSet && Hit.ImpactPoint.Z < Origin.Z - HalfHeight - 200.f))
						{
							return false;
						}
					}
					return true;
				};
				if (!HasFloor(MoveDir))
				{
					const FVector Side = FVector::CrossProduct(FVector::UpVector, MoveDir.GetSafeNormal2D());
					const FVector Pick = HasFloor(Side) ? Side : HasFloor(-Side) ? -Side : FVector::ZeroVector;
					bLedgeNow = true;
					MoveDir = Pick;
				}
			}
			// 막은 횟수 = 가장자리에 새로 닿은 번수(틱마다 세지 않는다)
			LedgeStops += (bLedgeNow && !bAtLedge) ? 1 : 0;
			bAtLedge = bLedgeNow;

			// 보스 방에서 아직 깨어나지 않았으면 가운데로 걸어 들어간다
			if (Boss && Boss->GetPhase() == EGrimBossPhase::Asleep)
			{
				MoveDir = (Boss->GetHome() - Player).GetSafeNormal2D();
				bSprint = false;
			}

			// 보기 · 겨누기
			const FVector Camera = PC->PlayerCameraManager ? PC->PlayerCameraManager->GetCameraLocation() : Player;
			bool bAimed = false;
			if (Target)
			{
				const FRotator Want = ((AimPoint + AimOffset) - Camera).Rotation();
				const UWorld* AimWorld = World.Get();
				bAimed = Look(PC, Want.Yaw, FMath::Clamp(Want.Pitch, -60.f, 60.f), AimWorld ? AimWorld->GetDeltaSeconds() : FGrimBotMath::AimStepInterval, AimAccum);
			}

			// 겨눔 로그(12-12 메인 승인 — 행동 안 바꿈): 대상이 보이고 쏘는 선도 열렸는데 3° 밖이던 초 · 마나가 가장 싼 주문 값 + 예비 아래이던 초
			if (Target && !bTargetHidden && !bFireBlocked && !bAimed && !(Boss && Boss->GetPhase() == EGrimBossPhase::Asleep))
			{
				OffAimSeconds += DeltaSeconds;
			}
			{
				float Cheapest = -1.f;
				for (const FSpellInfo& Info : Spells)
				{
					if (Info.Def.IsValid())
					{
						Cheapest = Cheapest < 0.f ? Info.ManaCost : FMath::Min(Cheapest, static_cast<float>(Info.ManaCost));
					}
				}
				if (Cheapest >= 0.f && ASC->GetNumericAttribute(UGrimMagicAttributeSet::GetManaAttribute()) < Cheapest + Settings->ManaReserve)
				{
					LowManaSeconds += DeltaSeconds;
				}
			}

			// 붐 길이(12-12 메인 ② 재는 값 — 행동 안 바꿈): 싸우는 동안 붐이 목표 길이 60 % 아래로 당겨진 번수 · 150 cm 아래이던 초
			if (Target)
			{
				if (const USpringArmComponent* Arm = Pawn->FindComponentByClass<USpringArmComponent>())
				{
					const float ArmNow = FVector::Dist(Arm->GetSocketLocation(USpringArmComponent::SocketName), Arm->GetComponentLocation());
					const bool bPulled = ArmNow < Arm->TargetArmLength * 0.6f;
					BoomPulls += (bPulled && !bBoomPulled) ? 1 : 0;
					bBoomPulled = bPulled;
					BoomShortSeconds += ArmNow < 150.f ? DeltaSeconds : 0.0;
					BoomFightSeconds += DeltaSeconds;
				}
			}

			// 이동 키
			TSet<FKey> Want;
			bool bW, bS, bA, bD;
			FGrimBotMath::MoveKeys(MoveDir, PC->GetControlRotation().Yaw, bW, bS, bA, bD);
			if (bW) Want.Add(EKeys::W);
			if (bS) Want.Add(EKeys::S);
			if (bA) Want.Add(EKeys::A);
			if (bD) Want.Add(EKeys::D);
			if (bSprint && !MoveDir.IsNearlyZero()) Want.Add(EKeys::LeftShift);
			SetHeld(PC, Want);

			// 주문
			const bool bAsleep = Boss && Boss->GetPhase() == EGrimBossPhase::Asleep;
			if (Target && bAimed && !bAsleep && !bTargetHidden && !bFireBlocked && T >= NextCastTime && (!bDodging || Tier->bCastWhileDodging))
			{
				const float Mana = ASC->GetNumericAttribute(UGrimMagicAttributeSet::GetManaAttribute());
				int32 Pick = INDEX_NONE;
				for (int32 Index = 0; Index < Spells.Num(); ++Index)
				{
					const FSpellInfo& Info = Spells[Index];
					if (Info.Def.IsValid() && Mana >= Info.ManaCost + Settings->ManaReserve && Distance <= Info.Range * 0.95f
						&& !(Info.CooldownTag.IsValid() && ASC->HasMatchingGameplayTag(Info.CooldownTag)))
					{
						Pick = Index;
						break;
					}
				}
				const FKey Key = Pick != INDEX_NONE ? Spells[Pick].Key : Basic.Key;
				// 기본 공격도 사거리 안에서만(사람도 닿지 않는 적에게 헛치지 않는다 — 한 번에 완드 내구도 1)
				const bool bBasicInRange = Basic.Def.IsValid() && (Basic.Range <= 0.f || Distance <= Basic.Range * 0.95f);
				if (Pick != INDEX_NONE || bBasicInRange)
				{
					Tap(PC, Key);
					++Run.Casts[Pick == INDEX_NONE ? 2 : Pick];
					NextCastTime = T + (Pick == INDEX_NONE ? 0.35 : 0.3);
					const float Error = Tier->AimErrorCm;
					AimOffset = FVector(Rng.FRandRange(-Error, Error), Rng.FRandRange(-Error, Error), Rng.FRandRange(-Error, Error) * 0.5f);
					if (!Tier->bCastWhileDodging)
					{
						HoldStillUntil = T + 0.3;
					}
				}
			}
			for (int32 Index = PendingRelease.Num() - 1; Index >= 0; --Index)
			{
				if (T >= PendingRelease[Index].Value)
				{
					Send(PC, PendingRelease[Index].Key, IE_Released, 0.f);
					PendingRelease.RemoveAt(Index);
				}
			}
		}

		void FinishRun(const TCHAR* Result, AGrimBossCreature* Boss, const TArray<AGrimHunter*>& Alive)
		{
			ReleaseAll();
			UAbilitySystemComponent* ASC = GetASC();
			Run.Result = Result;
			Run.Seconds = Now() - FightStart;
			Run.HealthLeft = ASC ? ASC->GetNumericAttribute(UGrimVitalAttributeSet::GetHealthAttribute()) : 0.f;
			for (const FTelegraph& Telegraph : Telegraphs)
			{
				++Run.Telegraphs;
				Run.Hits += Telegraph.bHit ? 1 : 0;
				Run.Tried += Telegraph.bTried ? 1 : 0;
				FIntPoint& Kind = Run.ByKind.FindOrAdd(Telegraph.Kind);
				Kind.X += Telegraph.bHit ? 1 : 0;
				++Kind.Y;
			}
			if (Boss)
			{
				Run.EnemyLeft = Boss->IsDead() ? 0 : 1;
				Run.EnemyHealthLeft = Boss->GetMaxHealth() > 0.f ? FMath::Max(0.f, Boss->GetHealth()) / Boss->GetMaxHealth() : 0.f;
				Run.HornBonus = Boss->GetTotalBonus() - HornBonusAtStart;
			}
			else
			{
				float Left = 0.f;
				float Max = 0.f;
				for (const AGrimHunter* Hunter : Alive)
				{
					Left += Hunter->GetHealth();
					Max += Hunter->GetMaxHealth();
				}
				for (const AGrimCreature* Creature : CreaturesAlive)
				{
					// 생물은 남은 비율만 알면 되니 한 마리 = 1 로 센다
					Left += Creature->GetHealthRatio();
					Max += 1.f;
				}
				Run.EnemyLeft = FMath::Max(Alive.Num() + CreaturesAlive.Num(), Foes.Alive());
				Run.EnemyHealthLeft = Max > 0.f ? Left / Max : 0.f;
			}
			Run.InCombatShare = CombatSamples > 0.0 ? static_cast<float>(CombatOn / CombatSamples) : 0.f;
			Unbind();

			FString ByKind;
			for (const TPair<FName, FIntPoint>& Pair : Run.ByKind)
			{
				ByKind += FString::Printf(TEXT("%s%s:%d/%d"), ByKind.IsEmpty() ? TEXT("") : TEXT(";"), *Pair.Key.ToString(), Pair.Value.X, Pair.Value.Y);
			}
			// 무효 까닭(없으면 -): 떨어짐 · 싸움터 밖 · 전투 상태가 한 번도 안 켜짐 · 적이 되돌아가 싸움이 끊김 · 시작 시각이 표준이 아님
			const UGrimPlaytestSettings* Settings = UGrimPlaytestSettings::Get();
			TArray<FString> Invalid;
			if (bFell)
			{
				Invalid.Add(TEXT("Fell"));
			}
			if (!bHere && !Boss && Settings->FieldRadiusMeters > 0.f && MaxFieldMeters > Settings->FieldRadiusMeters + 3.f)
			{
				Invalid.Add(TEXT("OutOfField"));
			}
			if (CombatOn <= 0.0)
			{
				Invalid.Add(TEXT("NoCombat"));
			}
			// 되돌아감은 판이 시간 끝으로 끝났을 때만 무효 — 이김 · 쓰러짐으로 끝난 판은 싸움이 끝까지 갔다(12-07 m7: 되돌아간 판의 2/3 가 쓰러짐이라 빼면 표가 이김 쪽으로 치우쳤다)
			if (LeashBreaks > 0 && FCString::Strcmp(Result, TEXT("Timeout")) == 0)
			{
				Invalid.Add(TEXT("Leash"));
			}
			if (!bHere && Settings->ResetHour >= 0.f && (StartHour < 0.f || FMath::Abs(StartHour - Settings->ResetHour) > 0.25f))
			{
				Invalid.Add(TEXT("Hour"));
			}
			const FString InvalidText = Invalid.IsEmpty() ? FString(TEXT("-")) : FString::Join(Invalid, TEXT(";"));
			const FString Line = FString::Printf(TEXT("%s,%s,%d,%s,%.1f,%.0f,%.0f,%.0f,%d,%d,%d,%d,%.2f,%d,%d,%d,%.0f,%.2f,%d,%s,%.0f,%d,%.1f,%d,%d,%.2f,%s"),
				*Scenario->Name.ToString(), *Tier->Name.ToString(), RunIndex + 1, *Run.Result, Run.Seconds, Run.Damage, Run.HealthLeft, Run.ManaSpent,
				Run.Telegraphs, Run.Hits, Run.Tried, Run.EnemyLeft, Run.EnemyHealthLeft, Run.Casts[0], Run.Casts[1], Run.Casts[2], Run.HornBonus,
				Run.InCombatShare, MaxHunters, *ByKind, WandLeft(), bFell ? 1 : 0, MaxFieldMeters, LeashBreaks, BoundHits, StartHour, *InvalidText);
			UE_LOG(LogGrimBot, Display, TEXT("[Bot] RESULT %s"), *Line);
			if (!Boss)
			{
				UE_LOG(LogGrimBot, Display, TEXT("[Bot] 상대 %d 중 쓰러뜨림 %d · 원 밖에 산 상대 %d"), Foes.Total(), Foes.Downed(), FMath::Max(0, Foes.Alive() - Alive.Num() - CreaturesAlive.Num()));
			}
			UE_LOG(LogGrimBot, Display, TEXT("[Bot] 가장자리 막음 %d 번%s"), LedgeStops, bFell ? TEXT(" · 떨어짐 있음 → 무효") : TEXT(""));
			UE_LOG(LogGrimBot, Display, TEXT("[Bot] 겨눔 — 대상 보이고 선 열림인데 3° 밖 %.1f 초 · 마나 가장 싼 주문 값 + 예비 아래 %.1f 초"), OffAimSeconds, LowManaSeconds);
			UE_LOG(LogGrimBot, Display, TEXT("[Bot] 카메라 붐 — 당겨짐(60 %% 아래로) %d 번 · 150 cm 아래 %.1f 초 / 대상 있던 %.1f 초 · 벽 등져 옆걸음 %.1f 초 · 서서 벽 떨어지기 %.1f 초"), BoomPulls, BoomShortSeconds, BoomFightSeconds, WallBackSeconds, WallStepSeconds);
			if (bHereCreatures)
			{
				UE_LOG(LogGrimBot, Display, TEXT("[Bot] 높이 띠 벗어남 %d 번 · 선 막혀 자리 옮김 %d 번"), BandExits, Relocates);
			}
			if (bHereCreatures)
			{
				UE_LOG(LogGrimBot, Display, TEXT("[Bot] 가린 생물에게 다가감 %.1f 초"), HiddenSeconds);
				UE_LOG(LogGrimBot, Display, TEXT("[Bot] 마나 가장 싼 주문 값 아래 처음 %s"), LowManaAt < 0.0 ? TEXT("없음") : *FString::Printf(TEXT("%.1f 초"), LowManaAt));
				{
					auto Sec = [](double T) { return T < 0.0 ? FString(TEXT("-")) : FString::Printf(TEXT("%.1f"), T); };
					double FirstFight = -1.0;
					double LastDeath = -1.0;
					bool bAllDead = Engage.Num() > 0;
					for (const TPair<TWeakObjectPtr<AGrimCreature>, FCreatureEngage>& Pair : Engage)
					{
						const FCreatureEngage& Rec = Pair.Value;
						UE_LOG(LogGrimBot, Display, TEXT("[Bot] 생물 차례 %s(%s) 처음 맞힘 %s · 봇에 닿음 %s · 죽음 %s"), *Rec.Name, *Rec.Habitat, *Sec(Rec.FirstHit), *Sec(Rec.FirstBite), *Sec(Rec.Died));
						for (const double T : { Rec.FirstHit, Rec.FirstBite })
						{
							if (T >= 0.0 && (FirstFight < 0.0 || T < FirstFight))
							{
								FirstFight = T;
							}
						}
						bAllDead &= Rec.Died >= 0.0;
						LastDeath = FMath::Max(LastDeath, Rec.Died);
					}
					UE_LOG(LogGrimBot, Display, TEXT("[Bot] 동시에 싸운 생물 최대 %d · 첫 싸움부터 마지막 죽음까지 %s 초 · 고르기 %s"), MaxEngaged,
						bAllDead && FirstFight >= 0.0 ? *FString::Printf(TEXT("%.1f"), LastDeath - FirstFight) : TEXT("-"),
						CVarBotEngagedFirst.GetValueOnGameThread() != 0 ? TEXT("싸우는 것 먼저") : TEXT("보이는 것 먼저"));
				}
				FString BlockText;
				for (const TPair<FString, int32>& Pair : FireBlockers)
				{
					BlockText += FString::Printf(TEXT(" %s:%d"), *Pair.Key, Pair.Value);
				}
				UE_LOG(LogGrimBot, Display, TEXT("[Bot] 쏘는 선 막혀 기다림 %.1f 초 —%s"), FireBlockedSeconds, BlockText.IsEmpty() ? TEXT(" 없음") : *BlockText);
			}
			const FString& Csv = CsvPath;
			if (!IFileManager::Get().FileExists(*Csv))
			{
				FFileHelper::SaveStringToFile(TEXT("Scenario,Tier,Run,Result,Seconds,DamageTaken,HealthLeft,ManaSpent,Telegraphs,Hits,DodgeTried,EnemyLeft,EnemyHealthLeft,BigCasts,SmallCasts,BasicCasts,HornBonus,InCombatShare,MaxHunters,ByKind,WandLeft,Fell,MaxFieldMeters,LeashBreaks,BoundHits,StartHour,Invalid\n"),
					*Csv, FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
			}
			FFileHelper::SaveStringToFile(Line + TEXT("\n"), *Csv, FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM, &IFileManager::Get(), FILEWRITE_Append);
			if (!FrameDir.IsEmpty())
			{
				UE_LOG(LogGrimBot, Display, TEXT("[Bot] FRAMES %s %d"), *FrameDir, Frame);
			}
			Stage = bHere ? EStage::Done : EStage::Gap;
			StageStart = Now();
		}

		/** 다음 판으로. 다 했으면 false */
		bool Advance()
		{
			++RunIndex;
			if (RunIndex >= RunsEach)
			{
				RunIndex = 0;
				++TierIndex;
				if (TierIndex >= TierNames.Num())
				{
					TierIndex = 0;
					++ScenarioIndex;
				}
			}
			return ScenarioIndex < ScenarioNames.Num();
		}

		/** 다음에 돌 판을 고른다 — 표에 이미 있는 판은 건너뛴다(이어 돌리기). bFirst 면 지금 자리부터 */
		bool SelectNext(bool bFirst)
		{
			if (!bFirst && !Advance())
			{
				return false;
			}
			while (true)
			{
				if (!Select())
				{
					return false;
				}
				const int32 Done = AlreadyDone.FindRef(Scenario->Name.ToString() + TEXT(",") + Tier->Name.ToString());
				if (RunIndex >= Done)
				{
					return true;
				}
				if (!Advance())
				{
					return false;
				}
			}
		}

		bool Select()
		{
			const UGrimPlaytestSettings* Settings = UGrimPlaytestSettings::Get();
			Scenario = Settings->FindScenario(ScenarioNames[ScenarioIndex]);
			Tier = Settings->FindTier(TierNames[TierIndex]);
			if (!Scenario || !Tier)
			{
				UE_LOG(LogGrimBot, Warning, TEXT("[Bot] 판 %s · 실력 %s 이 설정에 없다"), *ScenarioNames[ScenarioIndex].ToString(), *TierNames[TierIndex].ToString());
				return false;
			}
			return true;
		}

		bool Tick(float DeltaSeconds)
		{
			UWorld* Live = World.Get();
			if (!Live || bStop)
			{
				ReleaseAll();
				Unbind();
				UE_LOG(LogGrimBot, Display, TEXT("[Bot] 멈춤"));
				return false;
			}
			if (StageStart < 0.0)
			{
				StageStart = Now();
			}
			switch (Stage)
			{
			case EStage::Setup:
				if (SetupOnce())
				{
					if (bHere)
					{
						Stage = EStage::Fight;
						BeginFight();
						break;
					}
					if (!SelectNext(true))
					{
						Stage = EStage::Done;
						break;
					}
					Stage = EStage::Prepare;
					StageStep = 0;
					StageStart = Now();
				}
				break;
			case EStage::Prepare:
				if (Prepare())
				{
					Stage = EStage::Fight;
					BeginFight();
				}
				break;
			case EStage::Fight:
				TickFight(DeltaSeconds);
				break;
			case EStage::Gap:
				if (Now() - StageStart > UGrimPlaytestSettings::Get()->GapSeconds)
				{
					Exec(TEXT("Grim.Hunters.Clear"));
					if (!SelectNext(false))
					{
						Stage = EStage::Done;
						break;
					}
					Stage = EStage::Prepare;
					StageStep = 0;
					StageStart = Now();
				}
				break;
			case EStage::Done:
				UE_LOG(LogGrimBot, Display, TEXT("[Bot] DONE %s"), *OutName);
				if (bQuitAtEnd)
				{
					Exec(TEXT("quit"));
				}
				return false;
			}
			return true;
		}
	};

	TWeakPtr<FBot> GActive;

	void RunCommand(const TArray<FString>& Args, UWorld* World)
	{
		if (Args.Num() < 3 || !World)
		{
			UE_LOG(LogGrimBot, Warning, TEXT("사용: Grim.Bot.Run <판+판…> <실력+실력…> <판마다 몇 번> [결과 이름] [영상 초] [끝나면 끄기 0|1]"));
			return;
		}
		if (TSharedPtr<FBot> Old = GActive.Pin())
		{
			Old->bStop = true;
		}
		TSharedRef<FBot> Bot = MakeShared<FBot>();
		Bot->World = World;
		// 목록은 + 로 잇는다(-ExecCmds 가 쉼표로 명령을 나누므로). 콘솔에서는 쉼표도 된다
		TArray<FString> Parts;
		Args[0].Replace(TEXT("+"), TEXT(",")).ParseIntoArray(Parts, TEXT(","));
		for (const FString& Part : Parts)
		{
			Bot->ScenarioNames.Add(FName(*Part));
		}
		Args[1].Replace(TEXT("+"), TEXT(",")).ParseIntoArray(Parts, TEXT(","));
		for (const FString& Part : Parts)
		{
			Bot->TierNames.Add(FName(*Part));
		}
		Bot->RunsEach = FMath::Max(1, FCString::Atoi(*Args[2]));
		Bot->OutName = Args.IsValidIndex(3) ? Args[3] : FDateTime::Now().ToString(TEXT("bot_%Y%m%d_%H%M%S"));
		Bot->VideoSeconds = Args.IsValidIndex(4) ? FCString::Atof(*Args[4]) : 0.f;
		Bot->bQuitAtEnd = Args.IsValidIndex(5) && FCString::Atoi(*Args[5]) != 0;
		Bot->Rng.Initialize(FCrc::StrCrc32(*Bot->OutName));
		FString OutDir;
		if (!FParse::Value(FCommandLine::Get(), TEXT("PlaytestOut="), OutDir))
		{
			OutDir = FPaths::ProjectSavedDir() / TEXT("Playtest");
		}
		IFileManager::Get().MakeDirectory(*OutDir, true);
		Bot->CsvPath = FPaths::ConvertRelativePathToFull(OutDir / (Bot->OutName + TEXT(".csv")));
		TArray<FString> Lines;
		if (FFileHelper::LoadFileToStringArray(Lines, *Bot->CsvPath))
		{
			for (int32 Index = 1; Index < Lines.Num(); ++Index)
			{
				TArray<FString> Cells;
				Lines[Index].ParseIntoArray(Cells, TEXT(","), false);
				// 무효 판(마지막 칸 Invalid 가 - 가 아님)은 세지 않는다 — 같은 이름으로 다시 부르면 그만큼 더 돌려 채운다
				const bool bInvalid = Cells.Num() >= 27 && !Cells.Last().TrimStartAndEnd().Equals(TEXT("-"));
				if (Cells.Num() > 2 && !bInvalid)
				{
					++Bot->AlreadyDone.FindOrAdd(Cells[0] + TEXT(",") + Cells[1]);
				}
			}
			UE_LOG(LogGrimBot, Display, TEXT("[Bot] 이어 돌림 — 표에 이미 %d 판(%s)"), Lines.Num() - 1, *Bot->CsvPath);
		}
		GActive = Bot;
		UE_LOG(LogGrimBot, Display, TEXT("[Bot] 시작 %s — 판 %d · 실력 %d · %d 번씩"), *Bot->OutName, Bot->ScenarioNames.Num(), Bot->TierNames.Num(), Bot->RunsEach);
		FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateLambda([Bot](float DeltaSeconds) { return Bot->Tick(DeltaSeconds); }));
	}

	FAutoConsoleCommandWithWorldAndArgs GRunCommand(
		TEXT("Grim.Bot.Run"),
		TEXT("자동 플레이어로 싸워 잰다: <판+판…> <실력+실력…> <판마다 몇 번> [결과 이름] [영상 초 0=없음] [끝나면 끄기 0|1] — docs/dev/playtest"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateStatic(&RunCommand));

	/** Grim.Bot.Here <실력> <Hunters|Boss|Creatures> [반경 m=20] [시간 끝 초=300] [결과 이름] — 지금 자리에서 한 판(신전 각본의 bot 줄) */
	void HereCommand(const TArray<FString>& Args, UWorld* World)
	{
		const UGrimPlaytestSettings* Settings = UGrimPlaytestSettings::Get();
		const FGrimBotTier* Tier = Args.Num() >= 2 ? Settings->FindTier(FName(*Args[0])) : nullptr;
		if (!World || !Tier)
		{
			UE_LOG(LogGrimBot, Warning, TEXT("사용: Grim.Bot.Here <실력> <Hunters|Boss|Creatures> [반경 m] [시간 끝 초] [결과 이름]"));
			return;
		}
		if (TSharedPtr<FBot> Old = GActive.Pin())
		{
			Old->bStop = true;
		}
		TSharedRef<FBot> Bot = MakeShared<FBot>();
		Bot->World = World;
		Bot->bHere = true;
		const bool bBoss = Args[1].Equals(TEXT("Boss"), ESearchCase::IgnoreCase);
		Bot->bHereCreatures = Args[1].Equals(TEXT("Creatures"), ESearchCase::IgnoreCase);
		Bot->HereRadiusCm = (Args.IsValidIndex(2) ? FCString::Atof(*Args[2]) : 20.f) * 100.f;
		Bot->HereScenario.Name = FName(bBoss ? TEXT("HereBoss") : Bot->bHereCreatures ? TEXT("HereCreatures") : TEXT("HereHunters"));
		Bot->HereScenario.Hunters = bBoss ? FString() : FString(TEXT("here"));
		Bot->HereScenario.TimeoutSeconds = Args.IsValidIndex(3) ? FCString::Atof(*Args[3]) : 300.f;
		Bot->Scenario = &Bot->HereScenario;
		Bot->Tier = Tier;
		Bot->TierNames.Add(Tier->Name);
		Bot->OutName = Args.IsValidIndex(4) ? Args[4] : TEXT("here");
		Bot->Rng.Initialize(FCrc::StrCrc32(*Bot->OutName));
		const FString OutDir = FPaths::ProjectSavedDir() / TEXT("Playtest");
		IFileManager::Get().MakeDirectory(*OutDir, true);
		Bot->CsvPath = FPaths::ConvertRelativePathToFull(OutDir / (Bot->OutName + TEXT(".csv")));
		GActive = Bot;
		UE_LOG(LogGrimBot, Display, TEXT("[Bot] 여기서 시작 %s — 실력 %s · %s"), *Bot->OutName, *Tier->Name.ToString(), bBoss ? TEXT("보스") : Bot->bHereCreatures ? TEXT("생물") : TEXT("사냥꾼"));
		FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateLambda([Bot](float DeltaSeconds) { return Bot->Tick(DeltaSeconds); }));
	}

	FAutoConsoleCommandWithWorldAndArgs GHereCommand(
		TEXT("Grim.Bot.Here"),
		TEXT("자동 플레이어가 지금 자리에서 한 판 싸운다(바닥 · 레벨 · 주문 · 적 부르기 없이, 반경 안 적만): <실력> <Hunters|Boss|Creatures> [반경 m=20] [시간 끝 초=300] [결과 이름]"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateStatic(&HereCommand));

	FAutoConsoleCommand GStopCommand(
		TEXT("Grim.Bot.Stop"),
		TEXT("자동 플레이어를 멈춘다"),
		FConsoleCommandDelegate::CreateLambda([]()
		{
			if (TSharedPtr<FBot> Bot = GActive.Pin())
			{
				Bot->bStop = true;
			}
		}));

	// ── 2인 영상 판의 참가자(12-12 메인: 참가자도 3서클 준비하고 싸움 구간에서 봇으로 싸운다) ──

	/** 서버: 원격 플레이어(참가자)에게 호스트 준비와 같은 것을 서버에서 해 준다 — Grim.Magic.* 준비 명령은 로컬 플레이어만 */
	void GuestPrepCommand(const TArray<FString>& Args, UWorld* World)
	{
		if (!World || World->GetNetMode() == NM_Client || Args.Num() < 1)
		{
			UE_LOG(LogGrimBot, Warning, TEXT("사용(서버): Grim.Bot.GuestPrep <read | circle | xp <마법 이름 일부> <양> | wear <양>>"));
			return;
		}
		const FString Step = Args[0];
		for (FConstPlayerControllerIterator It = World->GetPlayerControllerIterator(); It; ++It)
		{
			APlayerController* PC = It->Get();
			AGrimPlayerState* PlayerState = PC ? PC->GetPlayerState<AGrimPlayerState>() : nullptr;
			if (!PlayerState || PC->IsLocalController())
			{
				continue;
			}
			if (Step == TEXT("read"))
			{
				AGrimSkillbook* Book = AGrimSkillbook::FindNearestReadable(PlayerState->GetPawn());
				if (Book && PlayerState->GetSpellbook())
				{
					PlayerState->GetSpellbook()->RequestPickUpSkillbook(Book);
				}
				UE_LOG(LogGrimBot, Display, TEXT("[Guest] 준비 %s — 스킬북 %s"), *GetNameSafe(PlayerState), *GetNameSafe(Book));
			}
			else if (Step == TEXT("circle"))
			{
				if (UGrimProgressionComponent* Progression = PlayerState->GetProgression())
				{
					Progression->RequestCircleUp(true);
				}
				UE_LOG(LogGrimBot, Display, TEXT("[Guest] 준비 %s — 승급"), *GetNameSafe(PlayerState));
			}
			else if (Step == TEXT("xp") && Args.Num() >= 3)
			{
				UGrimSpellbookComponent* Spellbook = PlayerState->GetSpellbook();
				const UGrimSpellDefinition* Found = nullptr;
				for (const TObjectPtr<UGrimSpellDefinition>& Spell : Spellbook ? Spellbook->GetKnownSpells() : TArray<TObjectPtr<UGrimSpellDefinition>>())
				{
					if (Spell && Spell->GetName().Contains(Args[1]))
					{
						Found = Spell;
						break;
					}
				}
				if (Found)
				{
					Spellbook->AddProficiencyXP(Found, FCString::Atof(*Args[2]));
				}
				UE_LOG(LogGrimBot, Display, TEXT("[Guest] 준비 %s — 숙련도 %s +%s"), *GetNameSafe(PlayerState), *GetNameSafe(Found), *Args[2]);
			}
			else if (Step == TEXT("wear") && Args.Num() >= 2)
			{
				// 한 바퀴 끝에 닿았을 때처럼 지팡이를 닳게 한다(사슬 79 — 수호자 앞에서 시작하는 2인 판)
				UGrimEquipmentComponent* Equipment = UGrimEquipmentComponent::FindForActor(PlayerState);
				if (Equipment)
				{
					Equipment->Wear(EGrimEquipSlot::Wand, FCString::Atof(*Args[1]));
				}
				UE_LOG(LogGrimBot, Display, TEXT("[Guest] 준비 %s — 지팡이 −%s → %.0f"), *GetNameSafe(PlayerState), *Args[1],
					Equipment ? UGrimEquipmentComponent::GetDurability(Equipment->GetSlot(EGrimEquipSlot::Wand)) : -1.f);
			}
		}
	}

	/** 찍는 판 그림 쌓기 켜고 끄기(12-12 갈래 R): -dumpmovie 는 처음부터 끝까지 쌓아, 높은 고정 걸음(-fps=180, 안 찍는 판 ~194 fps 와 봇 반응을 맞춤)에서는
	 *  판 전체가 수십 GB 가 된다 — 시작에 끄고 싸움 앞에서 켠다. 명령 줄에 -dumpmovie 가 있어야 창 그리기 방식이 맞는다(GameEngine) */
	struct FDumpEvery
	{
		int32 Every = 1;
		int64 Frame = 0;
		bool bTicking = false;
	};
	FDumpEvery GDumpEvery;

	/** 프레임마다: N 장에 한 장만 쌓는다(GIsDumpingMovie > 0 은 「그만큼 더 쌓고 꺼짐」 — UnrealClient) */
	bool DumpEveryTick(float)
	{
		if (GDumpEvery.Every <= 1)
		{
			GDumpEvery.bTicking = false;
			return false;
		}
		GIsDumpingMovie = (GDumpEvery.Frame++ % GDumpEvery.Every) == 0 ? 1 : 0;
		return true;
	}

	FAutoConsoleCommand GDumpMovieCommand(
		TEXT("Grim.Bot.DumpMovie"),
		TEXT("찍는 판(-dumpmovie): <1|0> [N=1] — 1 = 그림 쌓기 켬(N 장마다 한 장), 0 = 끔. 높은 고정 걸음에서 싸움 구간만 쌓는다"),
		FConsoleCommandWithArgsDelegate::CreateLambda([](const TArray<FString>& Args)
		{
			const bool bOn = Args.Num() > 0 && FCString::Atoi(*Args[0]) > 0;
			GDumpEvery.Every = bOn && Args.IsValidIndex(1) ? FMath::Max(1, FCString::Atoi(*Args[1])) : 1;
			GDumpEvery.Frame = 0;
			GIsDumpingMovie = bOn ? (GDumpEvery.Every > 1 ? 1 : -1) : 0;
			if (GDumpEvery.Every > 1 && !GDumpEvery.bTicking)
			{
				GDumpEvery.bTicking = true;
				FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateStatic(&DumpEveryTick), 0.f);
			}
			UE_LOG(LogGrimBot, Display, TEXT("[Bot] 그림 쌓기 %s"), bOn ? *FString::Printf(TEXT("켬(%d 장마다 한 장)"), GDumpEvery.Every) : TEXT("끔"));
		}));

	/** 수호자 최대 체력 덮어쓰기(사슬 83 — 「일으키기 없이 2인 배율만 낮추면」을 재려고, 표 · 코드 값은 그대로): 서버에서 보스가 깨어날 때마다 최대 체력을 이 값으로 */
	struct FBossMaxOverride
	{
		float MaxHealth = 0.f;
		bool bApplied = false;
		bool bTicking = false;
		// 누가 보스에게 피해를 얼마나 줬나(2인 판 참가자 몫) — 5 초마다 바뀌었으면 한 줄
		TWeakObjectPtr<AGrimBossCreature> Bound;
		FDelegateHandle Handle;
		TMap<FString, float> By;
		bool bChanged = false;
		double NextLog = 0.0;
	};
	FBossMaxOverride GBossMax;

	bool BossMaxTick(float)
	{
		if (GBossMax.MaxHealth < 0.f || !GEngine)
		{
			GBossMax.bTicking = false;
			return false;
		}
		for (const FWorldContext& Context : GEngine->GetWorldContexts())
		{
			UWorld* World = Context.World();
			if (!World || !World->IsGameWorld() || World->GetNetMode() == NM_Client)
			{
				continue;
			}
			AGrimBossCreature* Boss = UGrimBossSubsystem::FindBoss(World);
			if (!Boss)
			{
				continue;
			}
			if (GBossMax.Bound.Get() != Boss)
			{
				if (UAbilitySystemComponent* BossASC = Boss->GetAbilitySystemComponent())
				{
					GBossMax.Bound = Boss;
					GBossMax.By.Reset();
					GBossMax.Handle = BossASC->GetGameplayAttributeValueChangeDelegate(UGrimVitalAttributeSet::GetHealthAttribute()).AddLambda([](const FOnAttributeChangeData& Data)
					{
						if (Data.GEModData && Data.NewValue < Data.OldValue)
						{
							const UAbilitySystemComponent* From = Data.GEModData->EffectSpec.GetEffectContext().GetInstigatorAbilitySystemComponent();
							GBossMax.By.FindOrAdd(From ? GetNameSafe(From->GetOwner()) : FString(TEXT("기타"))) += Data.OldValue - Data.NewValue;
							GBossMax.bChanged = true;
						}
					});
				}
			}
			if (GBossMax.bChanged && FPlatformTime::Seconds() >= GBossMax.NextLog)
			{
				GBossMax.bChanged = false;
				GBossMax.NextLog = FPlatformTime::Seconds() + 5.0;
				FString Parts;
				for (const TPair<FString, float>& Pair : GBossMax.By)
				{
					Parts += FString::Printf(TEXT("%s%s %.0f"), Parts.IsEmpty() ? TEXT("") : TEXT(" · "), *Pair.Key, Pair.Value);
				}
				UE_LOG(LogGrimBot, Display, TEXT("[Bot] 보스가 받은 피해 합 — %s"), *Parts);
			}
			const EGrimBossPhase Phase = Boss->GetPhase();
			if (Phase == EGrimBossPhase::Asleep || Phase == EGrimBossPhase::Dead)
			{
				GBossMax.bApplied = false;
				continue;
			}
			if (!GBossMax.bApplied && GBossMax.MaxHealth > 1.f)
			{
				const UAbilitySystemComponent* ASC = Boss->GetAbilitySystemComponent();
				const float Before = ASC ? ASC->GetNumericAttribute(UGrimVitalAttributeSet::GetMaxHealthAttribute()) : -1.f;
				Boss->SetBossMaxHealth(GBossMax.MaxHealth);
				GBossMax.bApplied = true;
				UE_LOG(LogGrimBot, Display, TEXT("[Bot] 보스 최대 체력 덮어씀 %.0f → %.0f (깨어남 뒤, 개발 판만)"), Before, GBossMax.MaxHealth);
			}
		}
		return true;
	}

	FAutoConsoleCommand GBossMaxCommand(
		TEXT("Grim.Bot.BossMaxHealth"),
		TEXT("서버 · 개발 판: <체력|1|-1> — 보스가 깨어날 때마다 최대 체력을 이 값으로 덮어쓴다(사람 수 배율 대신, 표 값은 그대로). 1 = 덮어쓰지 않고 누가 준 피해만 5 초마다 적음, -1 = 끔"),
		FConsoleCommandWithArgsDelegate::CreateLambda([](const TArray<FString>& Args)
		{
			GBossMax.MaxHealth = Args.Num() > 0 ? FCString::Atof(*Args[0]) : -1.f;
			GBossMax.bApplied = false;
			if (GBossMax.MaxHealth >= 0.f && !GBossMax.bTicking)
			{
				GBossMax.bTicking = true;
				FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateStatic(&BossMaxTick), 0.f);
			}
			UE_LOG(LogGrimBot, Display, TEXT("[Bot] 보스 최대 체력 덮어쓰기 %s"), GBossMax.MaxHealth > 1.f ? *FString::Printf(TEXT("%.0f · 받은 피해 적음"), GBossMax.MaxHealth) : GBossMax.MaxHealth >= 0.f ? TEXT("안 함 · 받은 피해만 적음") : TEXT("끔"));
		}));

	FAutoConsoleCommandWithWorldAndArgs GGuestPrepCommand(
		TEXT("Grim.Bot.GuestPrep"),
		TEXT("서버: 원격 플레이어(2인 판 참가자)에게 준비 한 단계 — read(곁 스킬북 읽기) · circle(강제 승급) · xp <마법 이름 일부> <양> · wear <양>(지팡이 닳게)"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateStatic(&GuestPrepCommand));

	/** 참가자 스스로 켜기: 「깨어 싸우는」 적이 곁에 있고 봇이 안 돌면 그 갈래로 Grim.Bot.Here 를 켠다(잠든 적은 건드리지 않음 — 호스트가 먼저 깨운 싸움에만 붙는다) */
	struct FGuestAuto
	{
		FName Tier;
		float RadiusCm = 2000.f;
		bool bTicking = false;
		int32 Starts = 0;
		double QuietUntil = 0.0;
		double NextSeenLog = 0.0;
	};
	FGuestAuto GGuestAuto;

	/** 참가자가 붙을 「깨어 싸우는」 생물 상태 — Fight · Hunt 에 더해 Wary(거리 두고 지켜봄 — 검은 개는 맞으면 먼저 이렇게) · Flee(맞고 달아남).
	 *  사슬 74: 호스트가 첫 개와 싸우는 동안 참가자 쪽에서 그 개는 Sleep → Wary → Flee 로만 보여 둘째 개가 깰 때까지 16 초 늦게 켜졌다 */
	bool GuestAutoAwake(EGrimCreatureAIState State)
	{
		return State == EGrimCreatureAIState::Fight || State == EGrimCreatureAIState::Hunt || State == EGrimCreatureAIState::Wary || State == EGrimCreatureAIState::Flee;
	}

	bool GuestAutoTick(float)
	{
		if (GGuestAuto.Tier.IsNone() || !GEngine)
		{
			GGuestAuto.bTicking = false;
			return false;
		}
		if (GActive.IsValid())
		{
			GGuestAuto.QuietUntil = FPlatformTime::Seconds() + 3.0;   // 봇이 끝난 뒤 3 초는 다시 켜지 않는다
			return true;
		}
		if (FPlatformTime::Seconds() < GGuestAuto.QuietUntil)
		{
			return true;
		}
		for (const FWorldContext& Context : GEngine->GetWorldContexts())
		{
			UWorld* World = Context.World();
			APlayerController* PC = World && World->IsGameWorld() ? World->GetFirstPlayerController() : nullptr;
			const APawn* Me = PC && PC->IsLocalController() ? PC->GetPawn() : nullptr;
			if (!Me)
			{
				continue;
			}
			// 쓰러진 동안은 켜지 않는다(사슬 77: 수호자에게 쓰러진 참가자가 0.5 초마다 0 초짜리 Down 판을 70 번 켬)
			const AGrimPlayerState* MyPS = PC->GetPlayerState<AGrimPlayerState>();
			const UGrimSurvivalComponent* MySurvival = MyPS ? MyPS->GetSurvival() : nullptr;
			if (MySurvival && MySurvival->IsDowned())
			{
				continue;
			}
			const FVector At = Me->GetActorLocation();
			const float R2 = FMath::Square(GGuestAuto.RadiusCm);
			const TCHAR* Kind = nullptr;
			for (TActorIterator<AGrimBossCreature> It(World); It && !Kind; ++It)
			{
				const EGrimBossPhase Phase = It->GetPhase();
				if (Phase != EGrimBossPhase::Asleep && Phase != EGrimBossPhase::Dead && FVector::DistSquared(It->GetActorLocation(), At) <= R2 * 4.f)
				{
					Kind = TEXT("Boss");
				}
			}
			for (TActorIterator<AGrimCreature> It(World); It && !Kind; ++It)
			{
				const EGrimCreatureAIState State = It->GetAIState();
				if (!It->IsA<AGrimBossCreature>() && GuestAutoAwake(State) && FVector::DistSquared(It->GetActorLocation(), At) <= R2)
				{
					Kind = TEXT("Creatures");
				}
			}
			for (TActorIterator<AGrimHunter> It(World); It && !Kind; ++It)
			{
				const EGrimHunterState State = It->GetState();
				if (!It->IsDown() && (State == EGrimHunterState::Alert || State == EGrimHunterState::Fight) && FVector::DistSquared(It->GetActorLocation(), At) <= R2)
				{
					Kind = TEXT("Hunters");
				}
			}
			if (!Kind && FPlatformTime::Seconds() >= GGuestAuto.NextSeenLog)
			{
				// 참가자 봇이 늦게 켜지는 까닭 보기(12-12 갈래 R): 참가자 화면에서 본 가장 가까운 생물 · 사냥꾼의 거리 · 상태
				GGuestAuto.NextSeenLog = FPlatformTime::Seconds() + 2.0;
				const AGrimCreature* NearC = nullptr;
				for (TActorIterator<AGrimCreature> It(World); It; ++It)
				{
					if (!It->IsA<AGrimBossCreature>() && It->GetAIState() != EGrimCreatureAIState::Dead
						&& (!NearC || FVector::DistSquared(It->GetActorLocation(), At) < FVector::DistSquared(NearC->GetActorLocation(), At)))
					{
						NearC = *It;
					}
				}
				const AGrimHunter* NearH = nullptr;
				for (TActorIterator<AGrimHunter> It(World); It; ++It)
				{
					if (!It->IsDown() && (!NearH || FVector::DistSquared(It->GetActorLocation(), At) < FVector::DistSquared(NearH->GetActorLocation(), At)))
					{
						NearH = *It;
					}
				}
				UE_LOG(LogGrimBot, Display, TEXT("[Guest] 곁 보기 — 나 %s · 생물 %s %.0f cm %s · 사냥꾼 %s %.0f cm %s"), *At.ToCompactString(),
					*GetNameSafe(NearC), NearC ? FVector::Dist(NearC->GetActorLocation(), At) : -1.f, NearC ? *UEnum::GetValueAsString(NearC->GetAIState()) : TEXT("-"),
					*GetNameSafe(NearH), NearH ? FVector::Dist(NearH->GetActorLocation(), At) : -1.f, NearH ? *UEnum::GetValueAsString(NearH->GetState()) : TEXT("-"));
			}
			if (Kind)
			{
				++GGuestAuto.Starts;
				const FString Name = FString::Printf(TEXT("guest_%s_%d"), Kind, GGuestAuto.Starts);
				UE_LOG(LogGrimBot, Display, TEXT("[Guest] 깨어 싸우는 적 곁 → 봇 켬 %s (%s)"), *Name, Kind);
				const FString Radius = FString::Printf(TEXT("%.0f"), GGuestAuto.RadiusCm / 100.f);
				HereCommand({ GGuestAuto.Tier.ToString(), Kind, Radius, TEXT("300"), Name }, World);
				return true;
			}
		}
		return true;
	}

	FAutoConsoleCommand GGuestAutoCommand(
		TEXT("Grim.Bot.GuestAuto"),
		TEXT("2인 판 참가자: <실력|off> [반경 m=20] — 0.5 초마다 깨어 싸우는 적(생물 Fight · Hunt · Wary · Flee, 사냥꾼 Alert · Fight, 깬 수호자는 반경 ×2)이 곁에 있고 봇이 안 돌면 그 갈래로 Grim.Bot.Here 를 켠다"),
		FConsoleCommandWithArgsDelegate::CreateLambda([](const TArray<FString>& Args)
		{
			if (Args.Num() < 1 || Args[0].Equals(TEXT("off"), ESearchCase::IgnoreCase))
			{
				GGuestAuto.Tier = NAME_None;
				UE_LOG(LogGrimBot, Display, TEXT("[Guest] 스스로 켜기 끔"));
				return;
			}
			GGuestAuto.Tier = FName(*Args[0]);
			GGuestAuto.RadiusCm = (Args.IsValidIndex(1) ? FCString::Atof(*Args[1]) : 20.f) * 100.f;
			UE_LOG(LogGrimBot, Display, TEXT("[Guest] 스스로 켜기 — 실력 %s · 반경 %.0f m"), *Args[0], GGuestAuto.RadiusCm / 100.f);
			if (!GGuestAuto.bTicking)
			{
				GGuestAuto.bTicking = true;
				FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateStatic(&GuestAutoTick), 0.5f);
			}
		}));
}

bool GrimPlaytestBot::IsRunning()
{
	return GrimBotLocal::GActive.IsValid();
}

#else

bool GrimPlaytestBot::IsRunning()
{
	return false;
}

#endif
