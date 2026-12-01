# 전투 상태 — 「전투 중 / 전투 끝」을 한 곳에서

> **상태: 구현됨(2026-12-01)** — Q338 · Q339 「제안대로」. 출발점은 Q312 답(「전투가 끝났다는 정의를 프로젝트 전체 공용으로 쓸 수 있을까? 확인해봐.」) — 그때 맨드레이크만 쓰던 정의를 플레이어 · 생물 공용으로 묶었다. 스펙 쪽은 [생존 — 잠](../spec/survival#잠-·-밤-건너뛰기) · [생물 행동](../spec/creature-behaviors).

## 정의 (Q312)

**전투가 끝났다** = 아래 두 조건을 **함께** 채운다.

1. **조용함**: `QuietSeconds`(10초) 동안 맞지도 때리지도 않았다.
2. **둘레가 비었다**: `ClearRadius`(12 m) 안에 **위협**이 없다.

어느 하나라도 아니면 **전투 중**이다. 순수 판정은 `FGrimCombatMath::IsCombatOver`(`Source/Grimoire/Core/GrimCombatSettings.h`) — 예전 `GrimCreatureMath::IsCombatOver` 는 이것을 부른다.

- **싸움(전투를 시작 · 연장하는 일)** — 모두 서버:
  - **상대가 있는 피해**를 주고받음: 전투 상태가 자기 ASC 의 HP 감소를 보고, 효과의 주인(효과를 낸 것 → 없으면 원래 주인)을 「몸」(폰 · 생물)으로 바꿔 **양쪽에** 알린다(`UGrimCombatStateComponent::NotifyCombatBetween`). 주인이 없거나 자기인 피해(불 · 추위 · 배고픔 · 생존 틱)는 싸움이 아니다.
  - 생물이 공격을 냄(`AGrimCreature::TryAttack` — 빗나가도), 생물이 화남(`NoteAttacker` — 맞음 · 자극 · 길들이기), 맨드레이크가 땅에서 끌려 나옴(`WakeFromBurrow` — 깨운 것이 상대 없는 피해여도).
- **위협** — `FindNearestThreat`(생태계 생물 목록 · 플레이어 컨트롤러를 훑는다, 물리 겹침이 아님):
  - 생물에게: 나를 노린 상대(화나게 한 이) · 플레이어 · 적대 생물(야생 공격적 종 · 화난 생물) — Q301 · Q312 그대로.
  - 플레이어에게: 나를 노린 생물 · 야생 공격적 종 · 화난 생물. 겁 많은 종 · 길들인 생물 · 다른 플레이어(PvP 없음)는 위협이 아니다.

## 구현

`UGrimCombatStateComponent`(`Source/Grimoire/Core/GrimCombatStateComponent.h`) — 플레이어는 `AGrimPlayerState`, 생물은 `AGrimCreature` 가 기본 컴포넌트로 가진다(`GetCombatState()`). 찾기 `UGrimCombatStateComponent::FindFor(액터)` — 폰이면 그 PlayerState 의 것.

- **시작**: 싸움 알림(`NotifyCombatActivity`)이 오면 바로 전투 중 — 태그 `State.InCombat` 을 붙이고 `OnCombatStateChanged(true)`, 판정 타이머를 켠다.
- **끝**: 전투 중에만 `EvaluateInterval`(1초)마다 `IsCombatOverAt` 을 본다. 흔들림(경계에서 붙었다 떨어짐)을 막으려 **「끝」이 두 번 이어 나와야** 끝난다(`FGrimCombatMath::StepCombatState`) — 맞은 지 10초면 실제로는 11 ~ 12초에 끝난다. 끝나면 태그를 떼고 타이머를 끈다. 평소(싸운 적 없음 · 끝남)에는 아무것도 보지 않는다.
- **즉시 판정** `IsCombatOverAt(지금)` — 태그와 상관없이 조건만 본다(맨드레이크 다시 묻힘이 쓴다 — 싸운 적 없이 깨어나도 둘레 위협은 본다).
- 로그: `[Server] 전투 시작: <주인> — 상대 <몸>` · `[Server] 전투 끝: <주인>`(`LogGrimoire`).
- **세이브 없음**: 잠깐의 상태라 저장하지 않는다(다시 들어오면 전투 끝).

### 수치 — `[/Script/Grimoire.GrimCombatSettings]`

| 키 | 값 | 뜻 |
|---|---|---|
| `QuietSeconds` | 10 | 전투 끝 조건 ① |
| `ClearRadius` | 1200 cm | 전투 끝 조건 ② |
| `EvaluateInterval` | 1.0 초 | 전투 중 판정 간격 |
| `PostCombatRecoverySeconds` | 60 초 | 전투가 끝난 뒤 자연 회복이 빨라지는 시간(0 이하면 「전투 밖이면 늘」) |
| `PostCombatRecoveryScale` | 1.5 | 그동안 HP · 마나 자연 회복 배율 |

생물 종 데이터 `UGrimCreatureSpecies::CombatQuietSeconds` · `CombatClearRadius`(분류 Combat)가 0 보다 크면 그 종만 덮어쓴다(`SetTuningOverrides` — `ApplySpeciesServer`). 예전 맨드레이크 `Burrow` 의 같은 두 칸은 이 덮어쓰기로 옮겼다 — 맨드레이크는 공용 값(10 · 1200)과 같아 비워 둔다(0).

### 쓰는 곳

| 무엇 | 어떻게 | 확정 |
|---|---|---|
| 잠 · 밤 건너뛰기 | `StartSleeping` 이 전투 중이면 `EGrimSleepResult::InCombat` 으로 거부 — 모두가 자야 넘기는 밤 건너뛰기도 그래서 막힌다. 자다가 전투가 시작되면(맞음) 깬다. 까닭은 `DescribeCombat()` — 「가까이에 검은 개(9 m)」 또는 「방금 싸웠다 — 조용히 n초 더」 — 을 `ClientSleepResult(결과, 까닭)` 이 화면 알림(HUD `ShowToast`)으로 띄운다. 예전의 「반경 15 m 안 적이면 못 잠」(`HostileBlockRadius`)은 그대로 남는다(싸우지 않았어도 적이 곁에 있으면) | Q339 ① |
| HP · 마나 자연 회복 | 전투가 끝난 뒤 `PostCombatRecoverySeconds` 동안 ×`PostCombatRecoveryScale`(`GetRecoveryScale`). 생존 틱 입력 `FGrimSurvivalInputs::RecoveryScale` 이 HP 회복에 곱해지고, 마나는 기본 회복(Magic 의 회복 GE — `ManaRegenPerSecond`)의 넘는 몫을 생존 틱이 더한다(감기 · 열병 깎기와 합침). 전투 중엔 ×1 그대로 | Q339 ② |
| 탈것 부르기 | 막지 않는다(도망 수단) | Q339 ③ |
| 맨드레이크 다시 묻힘 | `AGrimCreatureAIController` 가 `GetCombatState()->IsCombatOverAt` 으로 「끝」을 보고 그 뒤 `Burrow.ReburyCalmSeconds`(30초) | Q301 · Q338 |
| 생물 「화남」 기억 | 그대로(`ProvokedMemorySeconds` 12초 — 「쫓기」 규칙). 화날 때 싸움을 알린다 | Q338 |
| 탈것 위 마법서 책 · 기본 공격 연타 · 조준 순서 | 그대로 — 전투 상태가 아니라 연출 · 리듬 · 시야 | Q338 |
| 전투 음악 · 동행 전투 행동 | 그 기능이 생길 때 이 태그를 본다 | Q339 ④ |

### 복제 비용

- **새 복제 속성 없음.** 플레이어 태그는 PlayerState ASC(Mixed)의 이미 있는 복제 루스 태그 묶음으로 간다(`EGameplayTagReplicationState::TagOnly`) — 상태가 **바뀔 때만**, 전투 한 번에 2번. 생물 태그는 `None`(서버 전용, 복제 0). 컴포넌트 자체는 복제하지 않는다.
- 그래서 `measure.ps1 -Only Net` 은 돌리지 않았다(복제 객체 · 채널 수가 바뀌지 않는다).
- 서버 CPU: 전투 중인 주인만 1초에 한 번 위협 찾기(생태계 목록 + 플레이어 목록). 평소 0.
- 생존 덤프는 `Fight=`(태그 — 양쪽) · `Rest=`(회복 배율 — 서버만, 클라이언트는 `-`) · `Mana=` 를 더 적는다.

## 조사 — 묶기 전에 따로 판단하던 곳 (2026-12-01)

| # | 어디 | 무엇을 보던가 | 지금 |
|---|---|---|---|
| 1 | 맨드레이크 다시 묻힘(Q301) | 생물이 적던 마지막 싸움 시각 + AI 의 둘레 위협 찾기 | 공용 상태로 옮김 |
| 2 | 생물 「화남」 기억 | `LastAttacker` · `ProvokedMemorySeconds` 12 | 그대로 + 싸움 알림 |
| 3 | 공격적 종의 경계 | `AggroRadius` 800 | 그대로(위협 판정이 이 종을 위협으로 센다) |
| 4 | 거점 방범(Q304) | 침입자 · 주인을 때린 상대, `GuardAlertCooldown` 30 | 그대로 |
| 5 | 잠 · 밤 건너뛰기 | `Sleep.HostileBlockRadius` 1500 안 Enemy | 전투 중 거부를 더함(반경 검사도 남음) |
| 6 | 탈것 위 마법서 책 | `MountedCombatHoldSeconds` 4(각 기계 연출) | 그대로 |
| 7 · 8 | 기본 공격 연타 · 조준 순서 | 리듬 · 그 순간 시야 | 그대로 |

전투 금지 구역(`Zone.NoCombat` — 탑 실내)은 장소 태그라 별개다. 그 안에서는 피해가 0 이라 HP 가 줄지 않아 싸움도 생기지 않는다.

## 확인

- 자동화: `Grimoire.Combat.Math`(판정 · 덮어쓰기 · 흔들림 막기 · 회복 배율 · 생존 틱 ×1.5 · 마나 덤과 감기 합침) · `Grimoire.Combat.Player`(싸움 → 태그 → 10.5초 첫 「끝」 → 11.5초 끝 → 20초 뒤 ×1.5 · 70초 뒤 ×1) · `Grimoire.Combat.Creature`(상대 있는 피해 → 양쪽, 상대 없는 피해 → 아님, 나를 노린 상대 5 m → 안 끝남, 35 m → 끝) · `Grimoire.Creatures.Behavior.Mandrake`(맞은 지 41초 다시 묻힘 그대로).
- 2인: `Scripts/Survival/net_check_combat.ps1`(L_M1_Sandbox) — 클라이언트 `grim.Survival.Fight` → 양쪽 `Fight=1` → 잠 거부(「방금 싸웠다」) → 끝 → `Rest=1.50` · 잠 됨, 한밤중 검은 개에게 물린 사람 → 「전투 시작 … 상대 GrimCreature」 → 잠 거부 「가까이에 검은 개(1 m)」. [QA — 생존](../qa/survival) QA-SUR-060 · 061.
