# 사냥꾼 — 들판의 적 마법사

> 상태: **만드는 중**(M6 갈래 H, 2026-12-06). 계획은 [M6 갈래 H](./m6-plan#lane-h), 이야기는 [세력](../spec/factions#사냥꾼-세력-r09). 자리 잡기(야영지)는 [갈래 Q](./m6-plan#lane-q), 쫓아오는 사냥꾼은 [갈래 S](./m6-plan#lane-s) 가 한다. 확인은 [QA — 사냥꾼](../qa/hunters).

사냥꾼은 플레이어를 보면 멀리서 마법을 쏘는 적 사람이다. 쏘기 전에 완드가 0.8초 빛나서 보고 피할 틈이 있다. 쓰러뜨리면 죽지 않고 **순간이동하듯 사라지며**(Q405) 솔과 소지품을 떨어뜨린다.

## 무엇이 어디에 {#parts}

| 것 | 코드(`Source/Grimoire/Factions/Hunters/`) | 하는 일 |
|---|---|---|
| 사냥꾼 | `AGrimHunter` | 캐릭터 하나. 생물을 물려받지 않고 부품을 가져다 쓴다(아래) |
| 생각 | `GrimHunterMath::Decide` | 0.25초마다 부르는 순수 계산. 상태 · 움직임 · 쏠지를 정한다 |
| 시전 | `UGrimHunterCastAbility` | 완드 빛 → 발사. 서버에서만 돈다 |
| 투사체 | `AGrimHunterProjectile` | 마법 투사체(`AGrimSpellProjectile`)의 자식. 사냥꾼끼리는 지나가고, 방어막에는 막힌다 |
| 사라짐 | `AGrimHunter` 의 `OnRep_Down` | 서버는 「쓰러짐」만 복제하고, 연출은 각 화면이 튼다 |
| 표 · 설정 | `UGrimHunterSettings` · `FGrimHunterCatalog` | 두 표와 ini 를 읽는다 |
| 콘솔 | `GrimHunterDebug.cpp` | `Grim.Hunters.*` — 시험용 부르기 · 덤프 · 방어막 |

**가져다 쓰는 부품**(고치지 않고 부르기만): 능력치(`UGrimAbilitySystemComponent` + `UGrimVitalAttributeSet`), 전투 상태(`UGrimCombatStateComponent`), 조준 대상(`IGrimTargetable` — 「적」), 속성 상태(`UGrimElementalStateComponent`), 외형(`UGrimAppearanceComponent` — 탑 NPC 와 같은 몸), 시전 동작(플레이어의 `ABP_GrimPlayer`), 그리모리 생김새(`Grimoires.csv` 의 `Hunter`), 줍기 아이템(`UGrimItemStatics::SpawnPickup`), 빛 펄스(`AGrimFXPulse`), 볼트 이펙트(`NS_BoltEl_*`).

## 수치는 표에 {#data}

| 파일 | 내용 |
|---|---|
| `Content/Grimoire/Data/Hunters.csv` | 종류 한 줄: 체력 · 걸음 · 보는 거리와 각 · 놓치는 시간 · 집에서 멀어질 수 있는 거리 · 지키는 거리 · 마법(정의 · 피해 · 완드 빛 · 쉬는 시간 · 사거리) · 생물을 노리나 · 폭주 · 부하 · 속성 · 옷 색 · 말풍선 · 전리품 줄 |
| `Content/Grimoire/Data/HunterLoot.csv` | 전리품 한 줄: 솔 범위와 확률 · 소지품 · **책(`Skillbook`)** 과 확률 |
| `Config/DefaultGame.ini` 의 `[/Script/Grimoire.GrimHunterSettings]` | 생각 간격 · 사라지는 시간 · 방어막 태그 · 이펙트 경로 · 표 경로 |
| `Content/Grimoire/Magic/Spells/Hunter/DA_HunterSpell_*` | 사냥꾼 볼트 셋(불 · 바람 · 어둠). `Scripts/Factions/make_hunter_spells.py` 가 만든다(`make_hunter_spells.ps1` 이 문지기를 거쳐 커맨드릿으로 돌림) — 속도 · 크기 · 유도의 정본. 피해 · 완드 빛 · 쉬는 시간은 표가 정한다. 정의의 완드 빛은 0(시전 큐가 한 번 더 기다리지 않게), 숙련도 없음, 태그 `Spell.Hunter.Fire|Wind|Dark` · `Cooldown.Spell.Hunter`(사냥꾼 코드가 들여옴). 이펙트는 속성별 볼트 묶음(`VS_Ember` · `VS_Wind` · `VS_Dark`) |

## 세 종류 {#kinds}

| | 추적자 `Tracker` | 도살자 `Butcher` | 대장 `Officer` |
|---|---|---|---|
| 싸움 | 멀리서 불 · 바람을 번갈아 | 가까이서 센 불, 느림 | 어둠 볼트 |
| 거리 | 12 ~ 20 m 를 지킨다 | 붙는다(3 m 안) | 8 ~ 15 m |
| 생물 | 안 노림 | **가까운 생물을 먼저** 친다 | 안 노림 |
| 특징 | — | — | 체력 반에서 폭주(빨리 · 세게), 싸움이 시작되면 추적자 둘을 부름 |
| 겉모습 | 밤 남색 · 주황(불) 완드 빛 | 엄버 갈색 · 밀랍 적색 | 밤 남색 · 밀랍 적색 · 보라 완드 빛, 고리 다섯 |

- 모든 수치는 **제안**이다(표에 잠정이라고 적혀 있다). 보고 고친다.
- 어둠 마법을 쓰는 대장은 몸에 `Element.Dark` 를 지녀 빛 · 신성에 약하다 — 피해 계산은 속성 상성 그대로(`GrimDamageExecution`).
- 모든 사냥꾼은 `Faction.Intruder`(ASC 태그 + 액터 태그)를 단다 — 방범 일을 하는 생물(세이렌)이 거점 · 집 둘레에서 침입자로 노린다([생물 — 방범](./creatures)). 일꾼은 맞거나 방범 · 싸움이 시작되면 일을 놓는다([거점 일꾼](./creature-work)).

## 생각 — 0.25초마다 {#think}

```
순찰 ──(봄)──▶ 알아챔(0.6초, 말풍선) ──▶ 싸움 ──(놓침 · 집에서 너무 멂)──▶ 돌아가기 ──(집 도착)──▶ 순찰
  ▲                                         │  거리 벌리기 · 다가가기 · 옆걸음                │
  └──────────────── 맞으면 어느 상태에서든 바로 싸움 ◀───────────────────────────────────┘
쓰러짐(체력 0) — 끝. 사라짐 연출 뒤 지워진다
```

- **봄**: 보는 거리 안, 보는 각 안(뒤는 못 봄. 다만 가까운 거리 `HearRadius` 안은 각과 상관없이), 그리고 눈에서 대상 가슴까지 가리는 것이 없다. 싸움 중에는 각을 보지 않는다.
- **놓침**: 마지막으로 본 뒤 `LoseSightSeconds` 가 지나면 돌아간다. 집(스폰 자리)에서 `LeashRadius` 를 넘어도 돌아간다. 돌아가는 동안 체력은 그대로다.
- **대상 고르기**: 맞힌 이(10초 기억)가 먼저, 다음은 종류의 규칙 — 추적자 · 대장은 보이는 가장 가까운 플레이어, 도살자는 보이는 가장 가까운 생물을 먼저, 없으면 플레이어. 쓰러진 플레이어는 노리지 않는다.
- **쏘기**: 대상이 사거리 안이고 보이고 쉬는 시간이 끝났을 때. **나나 대상이 전투 금지 구역(`Zone.NoCombat`)이면 쏘지 않는다** — 그 자리에서 기다린다.
- **폭주**(대장): 체력이 `EnrageHealthRatio` 아래로 처음 내려가면 한 번. 쉬는 시간 × `EnrageCooldownScale`, 피해 × `EnrageDamageScale`, 완드 빛은 × `EnrageWindupScale`(그래도 0.6초 넘게 보인다). 말풍선.
- **부하 부르기**(대장): 처음 싸움에 들어갈 때 한 번, `MinionKind` 를 `MinionCount` 명 곁에 세운다. 부하의 집은 대장의 집이다.

## 시전 — 보이고 나서 쏜다 {#cast}

1. 멈춰 서서 대상을 본다. 완드 끝에 그 속성 색 빛이 `CastWindup`(0.8초) 동안 커진다 — 모든 화면이 본다(시전 상태가 복제된다).
2. 끝나면 오른팔을 튕기며(플레이어 시전 동작 `Flick`) **그때 대상이 선 자리로** 볼트를 쏜다. 유도는 없다 — 쏜 뒤에 옆으로 걸으면 빗나간다.
3. 대상이 그 사이 안 보이게 됐거나 전투 금지 구역에 들어갔으면 쏘지 않는다.

**투사체**(`AGrimHunterProjectile`): 마법 투사체와 같은 길로 맞는다(피해 GE · 속성 자극 · 맞음 큐). 다른 점 셋.

| 맞은 것 | 결과 |
|---|---|
| 다른 사냥꾼 · 다른 사냥꾼의 볼트 | 지나간다(피해 · 자극 없음). 볼트끼리도 지나간다 — 대장이 부른 추적자 둘이 같은 자리에서 함께 쏘면 서로 맞아 하나가 사라졌다(12-06 화면 확인) |
| 방어막 태그(`BlockingTags`, 기본 `State.Shielded`)가 붙은 대상 | 막힌다 — 피해 0, 자극 없음, 터짐 큐만. 로그 「막음」 |
| 그 밖 | 마법 투사체 그대로 |

- **방어막 마법(스쿠툼)은 아직 없다**(M7). 막기는 태그 하나로 걸어 두었다. 스쿠툼이 생기면 펴는 동안 이 태그를 붙이면 된다. 그 전에는 시험용 `Grim.Hunters.Shield 1` 이 붙인다.
- 벽 · 바위 · 땅은 볼트를 막는다(마법 투사체 그대로) — 숨어서 피할 수 있다.

## 쓰러짐 — 순간이동처럼 사라진다 {#down}

- 서버: 체력 0 → `bDown` 복제, 생각 · 시전 멈춤, 충돌 끔, 조준 대상에서 빠짐. `VanishSeconds`(1.2초) 뒤 그 자리에 전리품을 떨어뜨리고 곧 지운다.
- 각 화면(`OnRep_Down`): 0 ~ 0.35초 무릎(몸이 가라앉고 앞으로 숙임) → 0.35 ~ 0.9초 한 점으로 말려듦(몸이 돌며 0 으로 줄고, 어두운 껍질 빛이 안으로 접힘) → 0.9초 어두운 불티(`NS_BoltEl_Dark_Impact`)와 보라 섬광. 1.2초 안에 끝난다.
- 「호그와트 레거시」의 순간이동은 분위기만 참고했다. 그 게임의 캡처는 저장소와 사이트에 두지 않는다.

## 전리품 {#loot}

생물 전리품과 같은 길이다(`AGrimItemPickup`, 마지막으로 친 플레이어가 `OwnerPriorityWindow` 10초 먼저 — Q280, 하루 뒤 사라짐 — Q284).

- 솔: `SolChance` 로 `SolMin ~ SolMax`.
- 소지품: `아이템:개수:확률|…`(개수는 `1-2` 처럼 범위).
- 책: `Skillbook` 칸(여럿이면 `|` 로, 하나를 고른다)을 `SkillbookChance` 로.
- **아이템 표에 없는 이름은 떨어뜨리지 않는다.** 로그 한 줄(`Log` 수준)만 남기고 오류는 내지 않는다. 지금 추적자의 책 `Skillbook_Macula` 가 그렇다 — 마쿨라 책은 [C 갈래](./m6-plan#lane-c)가 만들고, 합쳐지면 표를 안 고쳐도 떨어진다.
- 굴림은 서버에서 한 번. 사라지는 사냥꾼 하나에 한 번만 떨어진다.

## 시험용 부르기 {#console}

| 명령 | 하는 일 |
|---|---|
| `Grim.Hunters.Spawn <Tracker\|Butcher\|Officer> [거리 m=15] [수=1]` | 서버: 첫 플레이어 앞에 세운다. 집 = 선 자리 |
| `Grim.Hunters.Dump` | `[HunterDump]` — 사냥꾼마다 종류 · 상태 · 체력 · 폭주 · 쏜 수 · 대상 · 거리, 끝 줄에 사냥꾼 수 · 막은 수 · 바닥 줍기 아이템 · 플레이어 체력(서버와 클라이언트 모두 찍을 수 있다) |
| `Grim.Hunters.Engage` | 서버: 모든 사냥꾼이 첫 플레이어와 바로 싸운다 |
| `Grim.Hunters.Loot <종류> [번=1000]` | 전리품을 여러 번 굴려 아이템마다 최소 · 최대 · 나온 비율(`[HunterLoot]`), 아이템 표에 없어 뺀 이름 |
| `Grim.Hunters.Reload` | 두 표를 다시 읽는다 |
| `grim.Hunters.AutoDodge <cm>` | 시험용 피하기: 사냥꾼이 쏘고 0.1초 뒤 맞을 플레이어를 옆으로 옮긴다(0 = 끔) |
| `Grim.Hunters.Shield <0\|1> [플레이어 번호]` | 서버: 그 플레이어에게 방어막 태그를 붙이거나 뗀다(스쿠툼 자리) |
| `Grim.Hunters.Damage <양> [종류]` | 서버: 사냥꾼에게 피해(쓰러짐 확인) |
| `Grim.Hunters.Clear` | 서버: 모두 지운다 |

## 확인 {#check}

- 자동화 `Grimoire.Hunters.*`(순수 계산 · 표 · 작은 월드) — [QA](../qa/hunters).
- 2인 `Scripts/Factions/net_check_hunters.ps1` — 추적자에게 맞음 → 방어막으로 막음 → 옆으로 피함 → 쓰러뜨려 전리품 → 대장 폭주 · 부하 부르기 순서로, 사냥꾼 체력 · 상태 · 막은 수 · 바닥 전리품 · 플레이어 체력을 두 쪽 덤프에서 견준다. 끝에 `NETCHECK_RESULT fail=0`.
- 연출 시각은 각 화면의 로그로 남는다: `[Client] 사냥꾼 #N 완드 빛 0.80초`, `쓰러짐 — 사라지는 연출 시작`, `사라짐 0.9초(몸 숨김 · 불티)`.
- `-AnalyzeOnly`(와 `-LogDir`)는 언리얼을 띄우지 않고 남은 두 로그만 다시 판정한다. 덤프의 플레이어 칸은 `p<PlayerId>:<체력>` 을 PlayerId 차례로 적는다(먼저 들어온 호스트가 첫 칸). 끝 표시는 실제로 실행된 줄(`AtLogins → HUNTERCHECK_DONE`)로 본다 — 명령줄에도 같은 글자가 찍히기 때문이다.
- 참가자 덤프는 서버 명령에서 2 초 넘게 떨어진 조용한 틈 가운데에 찍는다. 참가자의 `Grim.Save.At` 시계와 서버의 「접속 뒤 N 초」는 0.5 초 안팎만 어긋나서, 서버 명령 바로 뒤에 찍으면 두 쪽이 다른 순간을 본다(12-06 첫 판의 실패 셋이 그것이었다).
- `Enter-UnrealGate` 는 차례를 기다리지 않고 바로 「띄우지 않음」(종료 코드 3)을 낸다. 다른 세션이 언리얼을 쓰는 중이면 2인 확인을 다시 부른다.
- 볼트 정의 셋은 `Scripts/Factions/make_hunter_spells.ps1` 이 문지기를 거쳐 만든다(커맨드릿, 언리얼 하나). 표의 짧은 이름(`Fire`)은 설정 `SpellFolder` · `SpellAssetPrefix` 로 `/Game/Grimoire/Magic/Spells/Hunter/DA_HunterSpell_Fire` 가 된다.
- 화면 `Scripts/Factions/shoot_hunters.ps1`(QA-HUN-001 · 004): RHI 단독 게임에서 재칼로프 무리 자리에 추적자 → 대장을 부르고, 1/5 속도로 완드 빛을, 1/4 속도로 사라짐을 찍는다(`Grim.At` 은 실제 시간이라 `slomo` 로 길게 본다). 앞 나무 줄에 가리지 않게 플레이어 뒤 9 m 위의 고정 카메라(`Grim.Cam`)로 본다. 그림은 `Saved\QA\hunters\`, 문서에 쓸 것만 `docs/public/qa/` 로.
- 거점 `Scripts/Factions/check_hunters_work.ps1 [-Set Work|Guard]`(QA-HUN-006, 화면 없는 단독 게임 하나): `Work` = `Grim.Work.Stage Kelpie` · 물 주기 끔 · 마른 밭에 심음 → 도살자를 부르고 물 주기를 켬 → `[WorkDump]` · `[HunterDump]` · `Grim.Creature.Dump` 로 일 놓기와 다시 일하기를 본다. `Guard` = 켈피 + 세이렌, 방범 로그 「침입자 GrimHunter_N 영역=거점」.

### 무게 — 언리얼 둘로 줄여 잰다 {#perf}

`Scripts/Factions/perf_hunters.ps1`(QA-HUN-005): `L_OpenBeta` 에서 재칼로프 40 마리 옆에 사냥꾼을 6 → 12 → 18(종류마다 같은 수)로 늘리며 모두 호스트와 싸우게 하고, 구간마다 서버 월드 틱(`Grim.Perf.Sample`) · 연결별 대역폭과 복제 객체(`Grim.Perf.Net`)를 잰다. 문지기를 거쳐 **언리얼 둘**(헤드리스 리슨 호스트 + 참가자 1)만 띄운다.

예산은 4인 기준이라([성능 예산](./performance)) 2인 숫자는 이렇게 읽는다.

| 숫자 | 2인에서 잰 것 | 4인 예산과 견주기 |
|---|---|---|
| 서버 → 참가자 kB/s | 참가자 한 사람이 받는 양 | **그대로 견준다**(한 사람 평균 15 · 전투 최대 40 kB/s). 넷이 한곳에 모이면 각자 같은 사냥꾼을 받으므로 한 사람 몫은 거의 같다 |
| 서버 월드 틱 ms | 사냥꾼 생각 · 이동 · 투사체 + 연결 하나의 복제 | 사냥꾼 몫은 사람 수와 거의 상관없다. 복제 몫은 연결 수만큼 는다 — 연결 셋이면 복제 몫이 약 세 배. 2인에서 **2.5 ms 아래**면 4인 4 ms 안에 들 것으로 보고, 넘으면 4인 측정(언리얼 넷 — 사용자 허락)으로 확인한다 |
| 복제 객체 | 그 연결의 관련 액터 | 사람마다 따로라 **그대로 견준다**(300 이하) |

## 남은 것 · 나중 {#later}

- 전투 상태의 「둘레에 위협이 없다」 판정(`FindNearestThreat`, Core)은 사냥꾼을 아직 위협으로 세지 않는다. 사냥꾼에게 맞으면 싸움은 시작되지만, 곁에 사냥꾼이 서 있기만 하면 10초 뒤 「전투 끝」이 된다.
- 길찾기는 곧장 걷기다. 막히면 잠깐 옆으로 비킨다. 야영지(Q)를 놓을 때 집 둘레를 비우면 충분하다.
- 겉모습 · 동작 · 목소리는 임시([대신 쓸 것](./openbeta-plan#substitutes)).
