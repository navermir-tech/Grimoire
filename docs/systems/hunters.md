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

- 모든 수치는 **제안**이다(표에 잠정이라고 적혀 있다). 보고 고친다. Claude 가 1인으로 직접 싸워 재고 영상을 낸 뒤 사용자가 정한다([Q440](../spec/decisions#q440)). 대장의 책은 지금처럼 마쿨라와 파크툼 움브라 가운데 하나다([Q439](../spec/decisions#q439), 12-07 사용자 확인). 야영지 크기마다 몇 명인지는 [세력](../spec/factions#사냥꾼-세력-r09)에 있다([Q441](../spec/decisions#q441)).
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
- **놓침**: 마지막으로 본 뒤 `LoseSightSeconds` 가 지나면 돌아간다. 집(스폰 자리)에서 `LeashRadius` 를 넘어도 돌아간다. 돌아가는 동안 체력은 그대로다. 줄을 넘어 돌아가는 사냥꾼은 맞아도 줄보다 `LeashReengageMargin`(ini, 8 m) 더 안쪽에 와야 다시 싸운다 — 12-06 1인 플레이테스트에서 줄 끝에서 생각할 때마다(0.25초) 싸움 ↔ 돌아감을 오가다 결국 집으로 가 버려 대장 판의 「시간 끝」 대부분이 이것이었다([자동 플레이테스트](../dev/playtest#results)).
- **전투 상태**: 플레이어의 「둘레에 위협이 없다」 판정(`FindNearestThreat`, Core)은 쓰러지지 않은 사냥꾼을 반경(`ClearRadius`) 안의 위협으로 센다 — 12-06 전에는 생물만 세어, 곁에 사냥꾼이 서 있어도 10초 뒤 「전투 끝」이 되었다(시험 `Grimoire.Combat.HunterThreat`).
- **대상 고르기**: 맞힌 이(10초 기억)가 먼저, 다음은 종류의 규칙 — 추적자 · 대장은 보이는 가장 가까운 플레이어, 도살자는 보이는 가장 가까운 생물을 먼저, 없으면 플레이어. 쓰러진 플레이어는 노리지 않는다.
- **쏘기**: 대상이 사거리 안이고 보이고 쉬는 시간이 끝났을 때. **나나 대상이 전투 금지 구역(`Zone.NoCombat`)이면 쏘지 않는다** — 그 자리에서 기다린다.
- **폭주**(대장): 체력이 `EnrageHealthRatio` 아래로 처음 내려가면 한 번. 쉬는 시간 × `EnrageCooldownScale`, 피해 × `EnrageDamageScale`, 완드 빛은 × `EnrageWindupScale`(그래도 0.6초 넘게 보인다). 말풍선.
- **부하 부르기**(대장): 처음 싸움에 들어갈 때 한 번, `MinionKind` 를 `MinionCount` 명 곁에 세운다. 부하의 집은 대장의 집이다.

## 시전 — 보이고 나서 쏜다 {#cast}

1. 멈춰 서서 대상을 본다. 완드 끝에 그 속성 색 빛이 `CastWindup`(0.8초) 동안 커진다 — 모든 화면이 본다(시전 상태가 복제된다).
   완드는 플레이어와 같은 것(`UGrimMagicSettings::StartingWandClass`)을 각 화면이 오른손(`WandBone` = `hand_r`)에 쥐어 준다 — 보이기만 하는 것이라 복제하지 않는다. 빛과 볼트는 그 끝(`GetMuzzleTransform`)에서 나온다. 완드를 못 만드는 곳(전용 서버)은 손 + `WandTipOffset`(12-06 화면 확인 전에는 완드가 없어 빛이 손 앞 허공에 떴다).
2. 끝나면 오른팔을 튕기며(플레이어 시전 동작 `Flick`) **그때 대상이 선 자리로** 볼트를 쏜다. 유도는 없다 — 쏜 뒤에 옆으로 걸으면 빗나간다.
3. 대상이 그 사이 안 보이게 됐거나 전투 금지 구역에 들어갔으면 쏘지 않는다.

**투사체**(`AGrimHunterProjectile`): 마법 투사체와 같은 길로 맞는다(피해 GE · 속성 자극 · 맞음 큐). 다른 점 셋.

| 맞은 것 | 결과 |
|---|---|
| 다른 사냥꾼 · 다른 사냥꾼의 볼트 | 지나간다(피해 · 자극 없음). 볼트끼리도 지나간다 — 대장이 부른 추적자 둘이 같은 자리에서 함께 쏘면 서로 맞아 하나가 사라졌다(12-06 화면 확인) |
| 방어막 태그(`BlockingTags`, 기본 `State.Shielded`)가 붙은 대상 | 막힌다 — 피해 0, 자극 없음, 터짐 큐만. 로그 「막음」 |
| 그 밖 | 마법 투사체 그대로 |

- **방어막 마법(스쿠툼)은 아직 없다**(M7). 막을 수 있는지는 [예고](#telegraph)의 받는 법(`Blockable`)이 정한다. 막기는 태그 하나로 걸어 두었다. 스쿠툼이 생기면 펴는 동안 이 태그를 붙이면 된다. 그 전에는 시험용 `Grim.Hunters.Shield 1` 이 붙인다.
- 벽 · 바위 · 땅은 볼트를 막는다(마법 투사체 그대로) — 숨어서 피할 수 있다.

## 예고 — 막을 것 · 피할 것 {#telegraph}

Q444(2026-12-07 사용자: 「호그와트 레거시 전투 레퍼런스 참고해서 예고 넣어줘. 나중에 방어막 / 방어막 강화(주문 쳐내기 — 반사) 이런 거 넣을 거야」). 방어막 자체는 아직 만들지 않는다 — 「이 공격은 막을 수 있는가」를 값 하나로 두고, 두 가지가 다르게 보이게만 한다.

### 참고한 구조 — 호그와트 레거시 {#telegraph-reference}

다른 게임의 화면은 참고만 한다(저장소 · 문서 · 메시지에 넣지 않는다). 가져온 것은 **무엇을 · 언제 · 어떻게 알리는가**의 짜임뿐이고, 모양 · 색 · 그림은 우리 것이다.

| 무엇 | 그 게임 | 그리모리 |
|---|---|---|
| 어디에 | 적이 공격을 준비하면 **플레이어 머리 둘레**에 표시가 뜬다 — 적을 보지 않아도 「내가 노려진다」를 안다 | 공격을 받을 사람 머리 둘레 고리(`AGrimThreatRing`) — 각 화면의 카메라를 마주 본다 |
| 둘로 가름 | 노랑 · 주황 = 방어 주문(Protego)으로 막을 수 있음, 빨강(뾰족한 모양) = 막을 수 없음, 구르기로 피해야 함 | 호박색 한 겹 = 막을 수 있음, **붉은 두 겹 = 피해야 함**(Q437 「스킬 예고는 붉은색」과 같은 뜻 — 붉은색은 피해야 하는 것에만) |
| 언제 | 표시가 맞는 때로 갈수록 줄어든다 — 그 끝에 막으면 「완벽한 막기」 | 고리가 예고 시간 동안 좁혀 들어오고 가늘어진다. 끝 반지름에 닿는 때 = 맞는 때 |
| 막기와 잇기 | 막은 직후 반격(Stupefy), 길게 누르면 되받아치기 | 나중: 방어막(스쿠툼)이 `Blockable` 만 막고, 방어막 강화가 고리 끝 무렵 막으면 쳐내기 · 반사 |
| 쉬운 난이도 | 표시 옆에 버튼 안내 | 나중(조작 안내 UI) |
| 적의 방어막 | 방어막 색이 그걸 깨는 주문 계열을 알린다 | 범위 밖(적 방어막 없음) |

글 · 영상 출처(2026-12-07 읽음):
[eip.gg — Combat basics](https://eip.gg/hogwarts-legacy/guides/combat-basics/) ·
[Prima Games — block · counter · stun](https://primagames.com/gaming/hogwarts-legacy-stupefy-block-counter-stun) ·
[Fextralife 위키 — Combat](https://hogwartslegacy.wiki.fextralife.com/Combat) ·
[Fextralife 위키 — Protego](https://hogwartslegacy.wiki.fextralife.com/Protego) ·
[Upcomer — Protego 시점](https://upcomer.com/how-to-time-protego-to-block-attacks-in-hogwarts-legacy) ·
[Destructoid — block · parry](https://www.destructoid.com/how-to-block-parry-attacks-in-hogwarts-legacy/) ·
[GamerTweak — block · parry · dodge](https://gamertweak.com/block-parry-dodge-attacks-hogwarts-legacy/) ·
[Steam 토론 — 표시 색](https://steamcommunity.com/app/990080/discussions/0/3771239049938171649/) ·
[eip.gg — 방어막 깨기](https://eip.gg/hogwarts-legacy/guides/how-to-break-shields/)

### 값과 길 {#telegraph-data}

- **받는 법** `EGrimAttackGuard`(`Core/GrimAttackGuard.h`): `Blockable` · `Dodge`. 사냥꾼 볼트는 `UGrimHunterSettings::BoltGuard`(ini, 기본 `Blockable`), 수호자 공격은 `Bosses.csv` 의 `Attacks` 칸 `Guard`(적지 않으면 `Dodge`). 나중에 방어막이 이 값을 본다.
- **겉모습** `UGrimThreatSettings`(`Config/DefaultGame.ini` `[/Script/Grimoire.GrimThreatSettings]`): 받는 법마다 색(막을 수 있음 호박색 1.0 · 0.30 · 0.04 — 12-07 낮 · 밤 · 수호자 방에서 G 0.42 · 0.30 · 0.22 를 견줘 0.42 는 노랑, 0.22 는 밤에 붉은색과 가까워 0.30 — [Q450](../spec/decisions#q450) 나 ①(12-09)로 정함, 피해야 함 붉은색 1.0 · 0.05 · 0.03) · 처음 · 끝 반지름(40 → 18 cm) · 처음 · 끝 굵기(6 → 3 cm) · 두 겹 여부, 공용으로 밝기 1.3(재질이 노출을 되돌려 1 ≈ 화면 흰 점) · 불투명 · 어두운 테(밝은 하늘 · 효과 앞에서도 보이게) · 두 겹 간격 9 cm · 가운데 = 머리 뼈 `head` + 8 cm(뼈가 없으면 캡슐 꼭대기 − 12 cm — 달리며 숙이면 머리가 캡슐보다 낮아 고리가 머리 위 허공에 떴다, 12-07 Mix4 영상) · 카메라 쪽으로 35 cm(몸에 안 가리게) · 끝난 뒤 0.15초. 고리는 그 화면의 카메라를 마주 본다 — 처음엔 머리 위 18 cm 의 가로 고리(110 → 42 cm)였는데 3인칭 카메라가 그보다 낮아 머리 위 허공에 큰 타원으로 떴고, 마주 보게 한 뒤 55 cm 는 머리보다 훨씬 커 앞을 가렸으며 호박색(G 0.55)은 노랗게 보였다(12-07 그림 두 번). 그림은 수호자 바닥 예고와 같은 재질(`M_GrimBoss_Telegraph`) 의 원 모양을 채움 없이 가장자리만.
- **복제**: 고리는 복제하지 않는다. 사냥꾼은 시전 상태(`FGrimHunterCastRep`)에 노리는 대상 · 받는 법을 함께 실어, 각 화면이 완드 빛과 같은 때 그 대상 머리 둘레에 띄운다. 수호자는 상태(`Phase` · `AttackIndex`)가 바뀔 때 각 화면이 방 안 플레이어마다 띄운다(남은 예고 시간 = 예고 − 지난 시간, 서버 시계). 그래서 2인이면 두 화면 모두 두 사람의 고리를 본다.
- **겹침**: 같은 대상에 같은 받는 법의 고리가 여럿이면(사냥꾼 둘이 함께 시전) **먼저 맞는 하나만** 보이고, 그것이 끝나면 다음 것이 남은 시간만큼 이어서 보인다 — 호박색 둘이 겹쳐 「두 겹 = 피해야 함」처럼 읽혔다(12-07 Mix4 영상). 받는 법이 다르면(호박색 + 붉은색) 둘 다 보인다.
- 쏘기 전에 시전이 끊기거나 공격자가 쓰러지면 아직 끝에 닿지 않은 고리를 거둔다. 플레이어가 아닌 대상(생물)에게는 그리지 않는다(`bShowOnCreatures`).
- 시험 · 그림: `Grim.Threat.Ring [Blockable|Dodge] [초]` — 내 머리 둘레에 띄운다(개발 빌드). 로그 「예고 고리 〈대상〉 〈받는 법〉 〈초〉 ← 〈공격자〉」.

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
| `Grim.Hunters.Cam [종류\|Any] [거리 m=5] [옆 각도=70]` | 그 종류에서 가장 나중에 선 사냥꾼(쓰러지지 않은 것 먼저)을 대상 쪽에서 옆으로 돈 자리에서 보는 고정 카메라(`Grim.Cam`). 인자 없는 `Grim.Cam` 으로 돌아온다 — 화면 확인용 |

## 확인 {#check}

- 자동화 `Grimoire.Hunters.*`(순수 계산 · 표 · 작은 월드) — [QA](../qa/hunters).
- 2인 `Scripts/Factions/net_check_hunters.ps1` — 추적자에게 맞음 → 방어막으로 막음 → 옆으로 피함 → 쓰러뜨려 전리품 → 대장 폭주 · 부하 부르기 순서로, 사냥꾼 체력 · 상태 · 막은 수 · 바닥 전리품 · 플레이어 체력을 두 쪽 덤프에서 견준다. 끝에 `NETCHECK_RESULT fail=0`.
- 연출 시각은 각 화면의 로그로 남는다: `[Client] 사냥꾼 #N 완드 빛 0.80초`, `쓰러짐 — 사라지는 연출 시작`, `사라짐 0.9초(몸 숨김 · 불티)`.
- `-AnalyzeOnly`(와 `-LogDir`)는 언리얼을 띄우지 않고 남은 두 로그만 다시 판정한다. 덤프의 플레이어 칸은 `p<PlayerId>:<체력>` 을 PlayerId 차례로 적는다(먼저 들어온 호스트가 첫 칸). 끝 표시는 실제로 실행된 줄(`AtLogins → HUNTERCHECK_DONE`)로 본다 — 명령줄에도 같은 글자가 찍히기 때문이다.
- 참가자 덤프는 서버 명령에서 2 초 넘게 떨어진 조용한 틈 가운데에 찍는다. 참가자의 `Grim.Save.At` 시계와 서버의 「접속 뒤 N 초」는 0.5 초 안팎만 어긋나서, 서버 명령 바로 뒤에 찍으면 두 쪽이 다른 순간을 본다(12-06 첫 판의 실패 셋이 그것이었다).
- `Enter-UnrealGate` 는 차례를 기다리지 않고 바로 「띄우지 않음」(종료 코드 3)을 낸다. 다른 세션이 언리얼을 쓰는 중이면 2인 확인을 다시 부른다.
- 볼트 정의 셋은 `Scripts/Factions/make_hunter_spells.ps1` 이 문지기를 거쳐 만든다(커맨드릿, 언리얼 하나). 표의 짧은 이름(`Fire`)은 설정 `SpellFolder` · `SpellAssetPrefix` 로 `/Game/Grimoire/Magic/Spells/Hunter/DA_HunterSpell_Fire` 가 된다.
- 화면 `Scripts/Factions/shoot_hunters.ps1`(QA-HUN-001 · 004): RHI 단독 게임에서 재칼로프 무리 자리에 추적자 → 대장을 부르고, 1/5 속도로 완드 빛을, 1/4 속도로 사라짐을 찍는다(`Grim.At` 은 실제 시간이라 `slomo` 로 길게 본다). 찍기 0.4초 앞마다 `Grim.Hunters.Cam` 으로 그 사냥꾼을 5 ~ 6 m 옆에서 다시 겨눈다(플레이어 카메라로는 앞 나무 줄에 가렸고, `Grim.Go Jackalope` 는 갈 때마다 다른 무리로 가서 좌표를 정해 둘 수 없다). 그림은 `Saved\QA\hunters\`, 문서에 쓸 것만 `docs/public/qa/` 로.
- 거점 `Scripts/Factions/check_hunters_work.ps1 [-Set Work|Guard]`(QA-HUN-006, 화면 없는 단독 게임 하나): `Work` = `Grim.Work.Stage Kelpie` · 물 주기 끔 · 마른 밭에 심음 → 도살자를 부르고 물 주기를 켬 → `[WorkDump]` · `[HunterDump]` · `Grim.Creature.Dump` 로 일 놓기와 다시 일하기를 본다. `Guard` = 켈피 + 세이렌, 방범 로그 「침입자 GrimHunter_N 영역=거점」.

### 무게 — 언리얼 둘로 줄여 잰다 {#perf}

`Scripts/Factions/perf_hunters.ps1`(QA-HUN-005): `L_OpenBeta` 에서 재칼로프 40 마리 옆에 사냥꾼을 6 → 12 → 18(종류마다 같은 수)로 늘리며 모두 호스트와 싸우게 하고, 구간마다 서버 월드 틱(`Grim.Perf.Sample`) · 연결별 대역폭과 복제 객체(`Grim.Perf.Net`)를 잰다. 문지기를 거쳐 **언리얼 둘**(헤드리스 리슨 호스트 + 참가자 1)만 띄운다.

예산은 4인 기준이라([성능 예산](./performance)) 2인 숫자는 이렇게 읽는다.

| 숫자 | 2인에서 잰 것 | 4인 예산과 견주기 |
|---|---|---|
| 서버 → 참가자 kB/s | 참가자 한 사람이 받는 양 | **그대로 견준다**(한 사람 평균 15 · 전투 최대 40 kB/s). 넷이 한곳에 모이면 각자 같은 사냥꾼을 받으므로 한 사람 몫은 거의 같다 |
| 서버 월드 틱 ms | 사냥꾼 생각 · 이동 · 투사체 + 연결 하나의 복제 | 사냥꾼 몫은 사람 수와 거의 상관없다. 복제 몫은 연결 수만큼 는다 — 연결 셋이면 복제 몫이 약 세 배. 2인에서 **2.5 ms 아래**면 4인 4 ms 안에 들 것으로 보고, 넘으면 4인 측정(언리얼 넷 — 사용자 허락)으로 확인한다 |
| 복제 객체 | 그 연결의 관련 액터 | 사람마다 따로라 **그대로 견준다**(300 이하) |

**12-06 잰 값**(언리얼 둘, `L_OpenBeta`, 호스트 `GrimSuperCheat 1`). 대장이 싸움을 시작하며 추적자 둘을 불러, 단계마다 넣은 6 · 12 · 18 이 10 · 20 · 30 이 됐다.

| 구간 | 사냥꾼 | 서버 월드 틱 ms | 서버 → 참가자 kB/s | 참가자 → 서버 kB/s | 복제 객체(활성) |
|---|---|---|---|---|---|
| 생물 40 | 0 | 1.23 | 7.11 | 4.05 | 120(98) |
| + 사냥꾼 | 10 | 1.93 | 8.81 | 4.11 | 132(110) |
| + 사냥꾼 | 20 | 2.33 | 10.01 | 4.02 | 149(127) |
| + 사냥꾼 | 30 | **2.89** | 12.01 | 4.17 | 158(136) |

- 대역폭 · 복제 객체는 30 마리에서도 예산 안(한 사람 평균 15 · 전투 최대 40 kB/s, 300).
- 서버 월드 틱은 사냥꾼 하나에 약 0.055 ms. 20 마리(2.33 ms)까지는 4인 4 ms 안으로 읽히고, 30 마리(2.89 ms)는 위 읽는 법의 2.5 ms 를 넘어 **4인 측정(언리얼 넷)으로 확인해야 한다**. 야영지는 소 · 중 · 대형 셋이고 크기마다 사냥꾼 수를 정한다. 그 수가 정해지면 그 수로 4인을 잰다([Q438](../spec/decisions#q438)).
- 그 사이 PC 남은 메모리 12.4 → 최저 7.2 GB, 언리얼 2.6 + 2.7 GB(문지기 줄).

## 남은 것 · 나중 {#later}

- 길찾기는 곧장 걷기다. 막히면 잠깐 옆으로 비킨다. 야영지(Q)를 놓을 때 집 둘레를 비우면 충분하다.
- 겉모습 · 동작 · 목소리는 임시([대신 쓸 것](./openbeta-plan#substitutes)).
- **예고**(12-07, [Q444](../spec/decisions#q444)): 호그와트 레거시의 전투를 참고해 예고를 넣는다. 나중에 방어막 · 방어막 강화(주문 쳐내기 · 반사)가 들어오므로 「막을 수 있는 공격 / 피해야 하는 공격」을 가를 수 있게 만든다. 전투 플레이테스트 세션이 조사하고 만든다(구조만 참고, 그 화면 그림은 저장소 · 사이트에 넣지 않는다). 만든 고리(막을 수 있음 한 겹 · 피해야 함 붉은 두 겹)는 12-08 `main` 에 합쳤고, 색은 [Q450](../spec/decisions#q450) 답(12-09 — 가 ① 틀 · 나 ① 호박색 G 0.30 · 다 ① 붉은 고리 그대로)으로 정했다.
- 퀄업(12-06 화면 확인): 완드 빛이 밝기에 눌려 불은 옅은 주황, 바람은 거의 흰빛으로 보인다 — 색을 짙게. 사라질 때 0.9초 터짐이 「어두운 불티」보다 희다.
