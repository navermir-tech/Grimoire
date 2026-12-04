# 던전 — 같은 서버 안에 띄우기

> 상태: **시험 구현**(P1, 2026-12-04). 빈 방 하나로 방식만 확인했다. 방 · 문제 · 보스는 [M6 던전 갈래](./m6-plan#lane-d)가 이어서 만든다(계획).

던전은 바깥 땅과 **같은 서버 안에** 레벨 하나를 더 띄운 것이다. 판정과 잰 값은 [아래](#p1-result), 왜 이 방식인지는 [월드 설계](./world-multiplayer#인스턴스-던전)에 있다.

## 들어가고 나오는 순서 {#flow}

구현: `Source/Grimoire/World/Dungeon/` — 던전을 여닫는 `UGrimDungeonSubsystem`, 사람마다 하나인 표 `AGrimDungeonTicket`.

1. 서버가 레벨을 띄우고, 들어갈 사람에게 **표**를 준다. 표는 그 사람에게만 복제된다. 레벨 이름과 자리가 적혀 있다.
2. 그 사람의 컴퓨터가 표를 보고 **같은 이름 · 같은 자리로** 레벨을 띄운 뒤 「준비됨」을 보낸다. 이름이 다르면 안의 문과 상자가 서버 것과 이어지지 않는다.
3. 서버가 그 사람을 옮긴다. 그 사람 쪽에 바닥이 생길 때까지 움직임을 멈춰 둔다. 안 그러면 허공에서 떨어진다.
4. 나올 때도 같다. 바깥 바닥이 보일 때까지 멈췄다가 푼다. 그다음 표를 없애고, 표가 없어지면 그 사람의 레벨이 내려간다.
5. 모두 나가고 잠시 뒤(`UnloadDelaySeconds`) 서버도 레벨을 내린다. 열 때마다 새 이름을 쓰므로 안의 진행은 남지 않는다.

여러 명이 함께 있어도 한 명씩 이 순서를 밟는다. 안 들어간 사람의 컴퓨터는 던전을 띄우지 않는다.

## 띄우는 자리 {#place}

설정은 `Config/DefaultGame.ini` 의 `[/Script/Grimoire.GrimDungeonSettings]` — 레벨 `Level`, 자리 `Place`, 거리 `BelowDistance` · `FarDistance`.

- **나. 입구 바로 아래 2 km**(`Below`) — 바깥 땅이 내려가지 않아 나올 때 안 기다린다.
- **가. 100 km 옆**(`Far`) — 바깥 땅이 내려갔다가 나올 때 다시 올라온다.

아래 2 km 는 낙하 사망 높이(약 10.5 km 아래)보다 얕아서 안전하다.

## 세이브 {#save}

세이브 코드는 아직 고치지 않았다. D 갈래가 막아야 할 것이 셋이다.

- **던전 안의 양초가 저장된다.** `Source/Grimoire/Save/GrimSaveSubsystem.cpp` 의 `GatherWorldParticipants` 가 월드의 놓인 액터를 모두 모으기 때문이다. 한 번 저장된 줄은 다음에도 계속 남는다.
- **이름이 겹친다.** 세이브는 액터를 이름으로만 구분한다. 던전의 `GrimCandle_0` 과 바깥의 `GrimCandle_0` 이 부딪혀 하나가 건너뛰어진다.
- **바깥 것이 사라질 수 있다**(코드로만 읽음, 재현 안 해 봄). 던전에 놓인 것이 부서지면 `HandleActorDestroyed` 가 이름을 「없어짐」에 적는다. 다음에 켤 때 이름이 같은 바깥 것이 지워질 수 있다.

막는 법(제안): 두 함수에서 `Actor->GetLevel()` 이 던전 레벨이면 건너뛴다. 서버가 스폰한 양초는 저장되지 않았으므로, 레벨에 놓지 않고 스폰하는 방법도 된다.

안에서 저장하고 다시 켜면 플레이어가 던전 자리(허공)에서 시작한다. `UGrimDungeonSubsystem` 이 표 없이 던전 자리에 있는 사람을 입구로 되돌린다.

## 콘솔 · 확인 {#console}

| 명령(서버 · 호스트) | 하는 일 |
|---|---|
| `Grim.Dungeon.Enter [all\|host\|guests] [far\|below]` | 던전을 띄우고 들어간다 |
| `Grim.Dungeon.Leave [all\|host\|guests]` | 입구로 나온다 |
| `Grim.Dungeon.Entrance` | 지금 서 있는 자리를 입구로(이번 실행만) |
| `Grim.Dungeon.Dump` | 이 컴퓨터가 보는 문 · 상자 · 양초, 내 자리, 시각, 메모리(참가자도 된다) |
| `Grim.Dungeon.Test <번> [far\|below]` | 드나들며 양쪽 상태를 견준다 → `DUNGEONTEST_RESULT` 줄 |

- 2인 점검 `Scripts/World/net_check_dungeon.ps1`, 세이브 점검 `Scripts/World/check_dungeon_save.ps1`, 자동화 테스트 `Grimoire.Dungeon.Place`.
- 시험 맵 `Content/Grimoire/Maps/L_DungeonTest` 는 `Scripts/World/make_dungeon_test_map.py` 가 만든다.
