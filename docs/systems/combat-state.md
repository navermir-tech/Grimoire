# 전투 상태 — 「전투 중 / 전투 끝」을 한 곳에서 (제안)

> **상태: 제안 — 아직 구현하지 않았다.** 사용자 확인([Q338](../spec/decisions#미결-질문) · [Q339](../spec/decisions#미결-질문)) 뒤에 만든다.
> 출발점은 Q312 답(2026-12-01): 「제안대로. 전투가 끝났다는 정의를 프로젝트 전체 공용으로 쓸 수 있을까? 확인해봐.」 지금 이 정의는 맨드레이크만 쓴다 — [생물 행동](../spec/creature-behaviors).

## 정의 (Q312 — 맨드레이크에서 가져옴)

**전투가 끝났다** = 아래 두 조건을 **함께** 채운다.

1. **조용함**: `QuietSeconds`(10초) 동안 맞지도 때리지도 않았다.
2. **둘레가 비었다**: `ClearRadius`(12 m) 안에 **위협**이 없다. 위협 = 나를 노린 상대(화나게 한 이) · 플레이어 · 적대 생물(공격적 종 · 화난 생물).

어느 하나라도 아니면 **전투 중**이다. 지켜보기만 하는 플레이어가 12 m 안에 있어도 전투가 끝나지 않는다. 지금 코드에서 이 판단은 순수 함수 `GrimCreatureMath::IsCombatOver`(`Source/Grimoire/Creatures/GrimCreatureMath.h`)이고, 수치는 종 데이터 `Burrow.CombatQuietSeconds` · `CombatClearRadius`다.

## 지금 「전투」를 따로 판단하는 곳 (2026-12-01 조사)

| # | 어디 | 무엇을 보나 | 수치 · 위치 | 누가 · 복제 |
|---|---|---|---|---|
| 1 | 맨드레이크 다시 묻힘(Q301) | 위 정의 그대로 — 마지막으로 맞거나 때린 때(`AGrimCreature::LastCombatTime`) + 12 m 안 위협(`AGrimCreatureAIController::FindNearestThreatDistance` — 플레이어 컨트롤러 · 생태계 생물 목록을 훑음) | 종 `Burrow.CombatQuietSeconds` 10 · `CombatClearRadius` 1200 | 서버 · 복제 없음 |
| 2 | 생물 「화남」 기억 | 마지막으로 때린 상대 · 때(`LastAttacker` · `LastAttackedTime`) — 이 시간 안이면 그 상대를 쫓는다(`GetProvoker`) | `[/Script/Grimoire.GrimCreatureSettings] AI.ProvokedMemorySeconds` 12 | 서버 |
| 3 | 공격적 종의 경계 | 가장 가까운 플레이어가 반경 안이면 공격(시간 조건 없음) | 종 `AggroRadius` 800 | 서버 |
| 4 | 거점 방범(Q304) | 집 둘레 침입자 · 주인을 때린 상대, 알림 쿨다운 | 종 `Watch.GuardAlertCooldown` 30 | 서버 |
| 5 | 잠 · 밤 건너뛰기 | 반경 안에 적(`IGrimTargetable` 종류 Enemy)이 있으면 못 자고, 자는 중이면 깬다(「전투 중 회피 금지」) | `[/Script/Grimoire.GrimSurvivalSettings] Sleep.HostileBlockRadius` 1500 | 서버 |
| 6 | 탈것 위 마법서 책 | 시전 · 조준 뒤 이만큼 책을 띄워 둔다(`AGrimGrimoireBook::NotifyCombatActivity`) | `MountedCombatHoldSeconds` 4 | 각 기계의 연출 · 복제 없음 |
| 7 | 기본 공격 연타 | 마지막 공격 시각으로 연타가 끊기는지(전투 상태라기보다 리듬) | `FGrimBasicAttackMath` · 연타 창 | 어빌리티 |
| 8 | 조준 대상 고르기 | 보이는 적이 있으면 사물보다 먼저(「전투 중 적 우선」) — 상태가 아니라 그 순간 보이는 것 | `bEnemiesBeforeObjects` | 각 기계 |

- **전투 금지 구역**(`Zone.NoCombat` — 마법탑 실내)은 「전투 중」과 다른 개념이다. 장소 태그이고, 피해만 막는다. 이 제안은 건드리지 않는다.
- **아직 없는 것**(스펙이 말하지만 코드가 없음): 전투 밖에서만 HP · 마나를 빨리 회복하기(지금 회복은 전투와 상관없이 늘 같다), 탈것 부르기 제한(`UGrimTamerComponent::SummonOwned` 에 전투 조건 없음), 동행의 전투 행동, 전투 음악.
- 정리하면 같은 뜻(「싸우는 중인가」)을 **다섯 곳(1 · 2 · 4 · 5 · 6)이 저마다 다른 시간 · 반경 · 위협 정의로** 판단한다. 그중 시간과 둘레를 둘 다 보는 것은 1뿐이다.

## 제안 — 공용 전투 상태 하나

**한 컴포넌트 · 한 태그 · 한 설정**으로 묶는다. 플레이어와 생물이 같이 쓴다.

- `UGrimCombatStateComponent`(아직 없음 — 서버 권위, 새 `Source/Grimoire/Core/` — 플레이어는 PlayerState, 생물은 `AGrimCreature` 에 붙인다).
  - **「싸움」을 받는 곳 하나**: `NotifyCombatActivity(Other)`. 피해를 주거나 받았을 때(피해 GE 가 걸린 뒤 — 마법 · 기본 공격 · 주먹 · 생물 공격이 모두 지나는 곳), 적대 시전이 대상을 맞혔을 때, 생물이 화났을 때(2) 부른다. 마지막 시각과 상대를 남긴다.
  - **판정**: `EvaluateInterval`(1초)마다 `IsCombatOver(지금 − 마지막, QuietSeconds, 가장 가까운 위협, ClearRadius)`. 순수 함수는 `GrimCreatureMath` 에서 공용 `FGrimCombatMath`(아직 없음 — Core)로 옮긴다.
  - **위협 찾기 하나**: 지금 1 의 `FindNearestThreatDistance`(플레이어 컨트롤러 + 생태계 생물 목록 — 물리 겹침이 아님)를 공용으로 옮긴다. 「위협」은 주인이 누구냐에 따라 한 함수 안에서 가른다. 생물에게는 지금대로(나를 노린 상대 · 플레이어 · 적대 생물). 플레이어에게는 나를 노린 생물 · 공격적 종 · 화난 생물(겁 많은 종 · 내 생물 · 다른 플레이어는 아님 — PvP 없음).
  - **결과**: 전투 중이면 ASC 에 루스 태그 **`State.InCombat`**, 바뀔 때 `OnCombatStateChanged(bool)`. 흔들림(경계에서 붙었다 떨어졌다)을 막으려 「전투 시작」은 싸움 알림 즉시, 「끝」은 위 조건을 다음 판정까지 한 번 더 채웠을 때.
- **수치는 데이터**: `[/Script/Grimoire.GrimCombatSettings]` 에 `QuietSeconds=10` · `ClearRadius=1200` · `EvaluateInterval=1.0`. 종 데이터는 비워 두면 공용 값을 쓰고, 적으면 그 종만 덮어쓴다 — 맨드레이크의 `Burrow.CombatQuietSeconds` · `CombatClearRadius` 는 「덮어쓰기」 칸이 된다.
- **쓰는 곳은 태그만 본다**: 「전투 중이면 X 를 막는다 / 늦춘다」는 `ASC->HasMatchingGameplayTag(State.InCombat)` 하나. 그래서 GAS 차단 태그(`ActivationBlockedTags`)로도 걸 수 있다.

### 바꿀 곳

| 무엇 | 바꾸는 것 | 언제 |
|---|---|---|
| 맨드레이크 다시 묻힘(1) | `LastCombatTime` · 자체 판정 → 컴포넌트의 「전투 끝」 시각 + `ReburyCalmSeconds` | 1단계 |
| 생물 「화남」 기억(2) | 지금대로 두되 화날 때 `NotifyCombatActivity` 를 부른다(기억 시간 12초는 「쫓기」 규칙이라 그대로) | 1단계 |
| 잠 · 밤 건너뛰기(5) | 「반경 1500 안 적」 → **`State.InCombat` 이면 못 잔다**(+ 지금의 적 반경은 「적이 다가오면 깬다」에만) | 1단계 — [Q339](../spec/decisions#미결-질문) |
| 거점 방범(4) | 주인이 맞으면 주인 쪽 컴포넌트가 「때린 상대」를 들고 있으므로 그것을 읽는다(같은 일을 두 번 세지 않음) | 2단계 |
| 탈것 위 마법서 책(6) | 그대로(각 기계의 연출 · 4초 — 전투 상태보다 짧아야 한다) | 바꾸지 않음 |
| 기본 공격 연타(7) · 조준 순서(8) | 그대로(전투 상태가 아니라 리듬 · 시야) | 바꾸지 않음 |
| 새로 쓰는 곳 | HP · 마나 회복, 탈것 부르기, 동행, 음악 — 무엇을 막을지는 [Q339](../spec/decisions#미결-질문) | 답 뒤 |

### 복제 비용

- **새 복제 속성은 없다.** 플레이어는 PlayerState ASC 가 이미 복제 루스 태그를 나른다(Mixed — 예: `Zone.NoCombat`). `State.InCombat` 은 상태가 **바뀔 때만** 태그 하나가 오간다(전투 한 번에 2번).
- 생물(ASC Minimal)은 클라이언트가 볼 일이 없으면 **서버 전용 태그**로 둔다(복제 0). 생물의 「싸우는 중」을 클라이언트 UI(체력 막대 · 음악)가 쓰게 되면 그때 복제 태그로 바꾼다 — 생물 수만큼 바뀔 때 1회.
- 서버 CPU: 1초마다 주인 하나에 위협 찾기 한 번. 오픈 베타 상한(플레이어 8 · 활동 생물 약 40)이면 초당 48 번이다. 목록 훑기이고 물리 겹침이 아니다. 지금 맨드레이크만 하는 일을 모두가 하게 되므로, **싸운 적 있는 주인만**(마지막 싸움이 있고 아직 「끝」이 아닌 동안) 판정한다. 평소엔 0이다.

### 위험

- **「위협」이 플레이어마다 다르게 느껴진다**: 공격적 종이 12 m 안을 지나가기만 해도 싸운 뒤라면 「전투 중」이 이어진다. 잠을 막는 데 쓰면 「적이 안 보이는데 못 잔다」가 생긴다. 막을 때 까닭(「가까이에 위협 — 검은 개 9 m」)을 알림으로 주고(Q64 방식), 반경은 데이터로 조정한다.
- **피해를 받는 길이 여럿**: 마법 GE · 주먹 · 생물 공격 · 불(속성 상태 피해) · 추위(생존 틱). 환경 피해(불 · 추위 · 배고픔)는 「싸움」이 아니어야 한다 — 알림은 **상대가 있는 피해**(Instigator 가 폰 · 생물)만 부른다.
- **NoCombat 구역 · 길들이기**: 탑 안에서는 피해가 0 이라 알림이 없어야 하고, 길들이기의 「약하게 만들기」는 싸움이 맞다(쫓기 · 화남과 같음).
- **기존 시험이 바뀐다**: `Grimoire.Creatures.Behavior.*`(다시 묻힘) · 잠 시험이 새 컴포넌트를 거치게 된다. 순수 판정 시험(`IsCombatOver`)은 그대로 옮긴다.
- **세이브 없음**: 전투 상태는 잠깐의 상태라 저장하지 않는다(다시 들어오면 전투 끝).

## 결정할 것

- [Q338](../spec/decisions#미결-질문) — 공용 전투 상태를 넣을지, 범위(플레이어 · 생물)와 기본 수치(10초 · 12 m, 종이 덮어씀).
- [Q339](../spec/decisions#미결-질문) — 「전투 중」이 무엇을 막거나 늦추나(잠 · HP · 마나 회복 · 탈것 부르기 · 음악).
