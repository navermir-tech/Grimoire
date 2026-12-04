# 거점 일꾼

> 생물 상자에서 풀어놓은 생물이 거점 일을 스스로 한다: 물 주기 · 거두기 · 알 낳기. 기획은 [마법 생물](../spec/creatures#일꾼-·-자동화-팰월드-참고), 계획은 [갈래 W](./m5-plan#lane-w).

## 게임에서 보이는 것 {#play}

1. 거점 핵 · 생물 상자 · 밭 · 저장고를 짓는다.
2. 길들인 켈피를 생물 상자에 넣고 「풀어놓기」를 누른다.
3. 밭에 씨앗을 심으면 켈피가 걸어가 물을 준다.
4. 거점 핵에서 F → 「일꾼」 탭. 생물의 일마다 한 줄이 있고, 누르면 켜고 끈다. 처음에는 모두 켜져 있다.

| 일 | 적성 태그 | 하는 일 | 종 |
|---|---|---|---|
| 물 주기 | `Creature.Work.Watering` | 심은 밭의 물기가 60초 아래로 남으면 적신다 | 켈피 |
| 거두기 | `Creature.Work.Handiwork.Farming` | 다 자란 작물을 거둬 저장고에 넣는다. 자리가 없으면 거두지 않는다 | 맨드레이크 |
| 알 낳기 | `Creature.Work.Ranching` | 게임 하루에 한 번 저장고에 알을 하나 낳는다 | 에르트헨 |

- 싸움 · 도망 · 기절 · 방범이 늘 먼저다. 그때는 일을 바로 놓는다.
- 켜고 끄기는 그 거점 안에 있으면 누구나 한다(임시 — 저장고와 같은 규칙).
- 심기는 하지 않는다. 배고픔 · 피곤함도 아직 없다(계획).

## 어떻게 도나 {#how}

| 무엇 | 어디 |
|---|---|
| 일 고르기 · 시간 · 저장(순수 계산) | `Source/Grimoire/Creatures/Work/GrimWorkTypes.h` 의 `GrimWorkMath` |
| 거점 작업 보드 — 할 일 찾기 · 예약 · 끈 일 목록 | `Source/Grimoire/Creatures/Work/GrimWorkBoard.h` 의 `UGrimWorkBoard`(거점 핵에 붙음) |
| 생물 한 마리의 일하는 머리 | `Source/Grimoire/Creatures/Work/GrimWorkBrain.h` 의 `FGrimWorkBrain`(생물 AI 컨트롤러가 든다) |
| 일할 자리까지 걷기 | `Source/Grimoire/Creatures/Work/GrimWorkPath.h` 의 `FGrimWorkMover` |
| 켜고 끄기 | `Source/Grimoire/Creatures/Work/GrimWorkTab.h` 의 `UGrimWorkTab` → `UGrimWorkOrderComponent`(서버가 판정) |
| 일 표 | `Content/Grimoire/Data/CreatureWork.csv` |
| 수치 | `Config/DefaultGame.ini` 의 `[/Script/Grimoire.GrimWorkSettings]` |

1. 배회할 차례가 된 생물이 2초마다 작업 보드에 묻는다. 보드는 거점 안의 밭과 저장고를 훑어 할 일을 모은다.
2. `GrimWorkMath::PickOffer` 가 하나를 고른다: 적성이 있고, 꺼지지 않았고, 아무도 안 맡은 것 가운데 가장 가까운 것.
3. 생물이 걸어가 몇 초 일한다. 일 속도는 `GrimTamingMath::GetWorkSpeedScale`(충성도 × 성격)이고, 돌연변이는 1.5배(표의 `MutantSpeed`, 임시)다.
4. 물 주기는 플레이어의 물 마법과 **같은 속성 자극**을 밭에 준다. 밭은 누가 적셨는지 모른다.
5. 거둔 것은 바로 저장고에 들어가고, 생물은 저장고까지 걸어간다(나르는 모습).

**복제와 세이브**: 하는 일의 적성 태그를 생물에 붙여 모두에게 보인다. 끈 일 목록은 거점 핵이 복제한다. 끈 일과 오늘 알을 낳은 생물은 World 세이브 「WorkBoard.핵 이름」에 남는다.

`EGrimCreatureAIState` 에 새 상태를 더하지 않았다. 일하는 생물은 배회(Wander)이고 태그로 구별한다.

## 길 찾기 {#path}

<!-- P2 -->

## 콘솔 {#console}

| 명령 | 하는 일 |
|---|---|
| `Grim.Work.Stage [종 …]` | (서버) 곁에 작은 거점을 놓고 길들인 생물을 풀어놓는다 |
| `Grim.Work.Plant [작물] [자람 초]` | (서버) 빈 밭마다 심는다 |
| `Grim.Work.Set <일> <0\|1>` | 거점의 모든 일꾼에게 그 일을 켜고 끈다(화면 단추와 같은 길) |
| `Grim.Work.Dump` | 이 기기가 보는 일꾼과 밭 |
| `Grim.Work.Aptitude <종> <태그>` | 이 기기에서만 종에 일 적성을 더한다 |
| `Grim.Work.PathTrial [종] [길찾기 1\|0] [왕복 수]` | (서버) 길 시험 |

## 확인 {#check}

- 자동화 테스트 `Grimoire.Work.*`: 일 고르기 · 길 · 물 주기 · 거두기 · 알 · 싸움이 먼저.
- 2인 확인 `Scripts/Creatures/net_check_work.ps1`: 끄면 마른 채, 켜면 30초 안에 젖음 — 두 쪽 모두.
- 길 시험 `Scripts/Creatures/check_work_path.ps1`.
