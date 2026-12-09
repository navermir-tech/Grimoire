# 인챈트 · 각인대

> 관련 요구사항: R19(인챈트), R18(내구도), R27 · R28. 기획(무엇)은 [인챈트 목록 · 밸런스](../spec/enchants) · [장비 — 인챈트](../spec/equipment#인챈트-—-강화-r19), 작업 계획은 [M5 갈래 E](./m5-plan#lane-e).
>
> 상태: **구현**(2026-12-09, 오픈 베타 범위). 각인대 · 후보 3개 · 숨은 덤 · 값 · 효과 28줄이 있다. 각인서 · 합치기 · 지우기(에라도) · 장비 툴팁의 인챈트 줄은 아직 없다. 「그 속성 마법을 알아야 각인」은 오픈 베타에 넣지 않는다(결정 12-09).

## 한눈에

```
각인대(AGrimEnchantTable, 거점 시설) ── F ──▶ 소지품 창 「각인대」 탭(UGrimEnchantTab)
                                              │ 장비 칸 고르기 · 후보 셋(복제된 장비 + 씨앗으로 화면이 직접 계산)
                                              ▼ 「후보 누름」
UGrimEquipmentComponent::Server_Enchant(각인대, 칸, 후보 번호, 화면이 본 인챈트 ID)
   └─ GrimEnchantService::Enchant — 서버가 다시 굴려 견준다 → 값(각인석 · 속성 재료 · 마나) → 장비 칸 Enchantments += 「Amplify.Fire:1」 → 씨앗 바꿈
        └─ SetSlotItem → RefreshEffects → 입은 장비의 인챈트 합 → GE 하나(UGrimEnchantEffect) + 마나 샘 주기 GE
                                                   │
피해 계산 한 곳(UGrimDamageExecution) ◀── 공격자 「<속성>.Power」 · 「SpellPower」, 맞는 쪽 「<속성>.DamageTaken」 · 「DamageTaken」
```

| 원칙 | 여기서 |
|---|---|
| 서버 권위 | 후보는 화면도 계산하지만 판정 · 굴림 · 값 내기는 서버만. 화면이 본 후보 ID 를 함께 보내 서버 후보와 다르면 거절(`CandidateChanged`) |
| GAS | 능력치는 GE 로만 — 장비 GE 하나(SetByCaller `Enchant.<능력치>`)와 마나 샘 주기 GE. 위력 · 받는 피해는 새 어트리뷰트 세트 `UGrimEnchantAttributeSet`(서버만, 복제 안 함 — 피해 계산이 서버에서만 돈다) |
| 데이터 주도 | 줄 · 단계 · 값 · 상한 · 칸 수 · 비용 · 후보 수 · 덤 확률 · 받는 피해 바닥 · 속성 재료 · 묶음 이름 모두 표 · ini. 코드에 숫자 없음(Q51) |
| 순수 계산 | `GrimEnchantMath` — 굴림 · 합 · 상한 · 배율 · 글. 세계 없이 테스트 |

## 데이터

| 파일 · 섹션 | 무엇 |
|---|---|
| `Content/Grimoire/Data/Enchants.csv` | 52줄. `bEnabled` = 오픈 베타에 켠 28줄(속성 증폭 10 · 속성 저항 8 · 보호 · 마나 순환 · 생기 · 강건 · 온기 · 서늘함 · 건강 · 마나 그릇 · 견고 · 마나 샘). 끈 줄은 후보에도 효과에도 없다. 얼음 · 흑마법 증폭 · 저항 넷(`Amplify.Ice` · `Amplify.Hex` · `Resist.Ice` · `Resist.Hex`)은 그 속성 마법이 생길 때까지 끈다(사용자 결정 12-09 「넷 다 추천대로」) |
| `Content/Grimoire/Data/EnchantLevels.csv` | 단계 Ⅰ~Ⅲ — 값 배율 · 각인석 수(`OreCost`) · 재료 수(`MaterialCount`) · 마나(`ManaCost`) · 장비 등급 문턱(`MinGearTier`). 줄 수 = 단계 수 |
| `Content/Grimoire/Data/Equipment.csv` | 장비마다 `EnchantSlots` · `MaxEnchantLevel`(지금 7종 모두 1 · 1) |
| `Content/Grimoire/Data/Circles.csv` | 서클별 후보 최고 단계 `MaxEnchantTier`(한 곳) |
| `Content/Grimoire/Data/BuildPieces.csv` | `EnchantTable` 「각인대」 — 돌 6 · 나무 4 · 각인석 1(제안) |
| `Config/DefaultGame.ini` `[/Script/Grimoire.GrimEnchantSettings]` | 표 경로, 각인석 아이템, 속성 재료(`ElementMaterials` · `DefaultMaterial`), 공격 태그 → 속성 키(`ElementKeys`), `MaxDamageReduction` 0.5, `CandidateCount` 3, `BonusEnchantChance` 0.3, `ReachExtra` 200, 묶음 이름 `GroupNames` |
| 같은 파일 `[/Script/Grimoire.GrimShopSettings]` | 각인석 값 `+Prices=(ItemId="EnchantStone",Price=25)` — **결정(12-09)**. 상점이 실제로 팔려면 탑 NPC 서비스 `Buy:EnchantStone`(`TowerNpcs.csv`, 탑 대화 갈래 몫)이 있어야 하고 지금은 없다 |
| 같은 파일 `[/Script/Grimoire.GrimItemSettings]` | `+InventoryTabClasses=/Script/Grimoire.GrimEnchantTab`(탭 순서 47 = 번식장 다음) |

- 표를 고친 뒤 게임 안에서 다시 읽기: `Grim.Enchant.Reload`.
- 표 검사(`FGrimEnchantDatabase::BuildFromCSV`): 단계값 빈칸 · `MaxLevel` > 단계 수 · 모르는 부위 · **켠 줄인데 효과 코드가 없는 능력치** · 부위 없는 켠 줄을 문제로 낸다(로그 Error, 테스트 `Grimoire.Enchant.Table`). 끈 줄은 능력치가 아직 없어도 된다.

### 공격 속성 → 속성 키

공격 GE 의 속성 태그와 **정확히 같은 것**만 맞춘다(부모 태그로 넓히지 않는다 — 물 `Element.Water` 와 얼음 `Element.Water.Ice` 가 다른 증폭이라서). 표에 없는 태그 · 태그 없음 = `Arcane`(무속성 — 순수 증폭).

ini 는 태그가 아니라 **태그 이름**으로 든다(`+ElementKeys=(Tag="Element.Fire",Key="Fire")`). 얼음 `Element.Water.Ice` · 흑마법 `Element.Dark.Hex` · 빛 `Element.Light.Radiance` 는 아직 게임에 등록된 태그가 아니다(`Skillbooks.csv` 의 계획 마법만 적고 있다 — 지금 공격은 `Element.Water` · `Element.Dark` · `Element.Light` 등만 단다). 그래서 얼음 · 흑마법 증폭 · 저항 넷은 표에서 꺼 두었다(결정 12-09) — 그 태그를 단 마법이 생기면 `bEnabled` 를 켠다(빛 증폭은 `Element.Light` 로 일해 켜 둔다).

| 태그 | 키 | 태그 | 키 |
|---|---|---|---|
| `Element.Water` | Water | `Element.Light.Holy` | Holy |
| `Element.Water.Ice` | Ice | `Element.Light.Radiance` · `Element.Light` | Light |
| `Element.Fire` | Fire | `Element.Dark.Hex` | Hex |
| `Element.Wind` | Wind | `Element.Dark.Shadow` · `Element.Dark` | Shadow |
| `Element.Earth` | Earth | `Element.None` · 없음 | Arcane |
| `Element.Earth.Plant` | Plant | | |

## 후보 굴림

- **씨앗**: 플레이어마다 하나(`UGrimEquipmentComponent::EnchantSeed`, 소유자에게만 복제 · 세이브 v3). 굴림 씨앗 = `HashCombine(플레이어 씨앗, CRC(장비 ID 글자), 칸, 이미 붙은 수)` — `FName` 해시는 프로세스마다 달라 글자 CRC 를 쓴다(서버 · 클라이언트가 같은 값). 각인하면 플레이어 씨앗이 다음 값으로 바뀐다(Q23 — 다시 열어도 같고 새기면 바뀐다).
- **고를 수 있는 것**(`IsEligible`): 켠 줄 · `bTableRoll` · 가중치 > 0 · 그 부위 · 이미 붙지 않음 · 이미 붙은 것과 같은 묶음이 아님.
- **후보 셋**: `RollWeight` 가중 무작위, 겹치지 않게. 단계는 첫째 Ⅰ, 둘째 Ⅱ, 셋째 = 허용 최고 단계(모두 허용 최고 단계로 자른다). 허용 최고 단계 = min(장비 `MaxEnchantLevel`, 서클 `MaxEnchantTier`, 단계 줄 수, 장비 등급이 `MinGearTier` 이상인 가장 높은 단계).
- **숨은 덤**: 보이는 것을 붙이고도 빈칸이 남으면 빈칸마다 `BonusEnchantChance` 로 하나 더(보이는 것 이하 단계, 같은 이름 · 묶음 피함). 화면에 안 보이고 새긴 뒤 알림으로 안다. 지금 장비는 모두 1칸이라 덤이 나오지 않는다.
- **빠진 묶음 알림**(Q54): `GetGroupExclusions` 가 「이미 붙은 묶음 때문에 이 부위에서 빠진 인챈트」를 묶음별로 낸다 → 탭의 회색 줄 「견고 Ⅰ이(가) 있어 … 은(는) 후보에 나오지 않는다(내구 묶음 — 하나만)」.

## 값 내기 · 판정 순서 (서버)

`GrimEnchantService::Enchant` — 막히면 그 까닭(`EGrimEnchantBlock`)을 돌려주고 **아무것도 바꾸지 않는다**.

1. 곁인가(`StationOpenRadius` + `ReachExtra`, 폰과 각인대 거리) → `TooFar`
2. 그 칸의 장비 · 칸 수 · 부러짐 · 빈칸 · 후보(`BuildView`) → `NoItem` · `NotEnchantable` · `Broken` · `SlotsFull` · `NoCandidate`
3. 후보 번호 · 화면이 본 ID 가 서버 후보와 같은가 → `CandidateChanged`
4. 값: 각인석 `OreCost` 개 · 속성 재료 `MaterialCount` 개(설정의 속성 재료, `#묶음` 가능) · 마나 `ManaCost` → `NotEnoughStone` · `NotEnoughMaterial` · `NotEnoughMana`
5. 낸다 — 가방은 작업대 제작과 같은 방식(사본에서 빼 보고 칸마다 뺀 만큼 `RemoveFromSlot`), 마나는 비용 GE `UGrimGE_SpellCost`
6. 칸에 보이는 것 + 덤을 붙이고 씨앗을 바꾼다 → `SetSlotItem` → 효과 다시 걸기
7. 결과 글을 그 플레이어에게(`Client_EnchantResult` — 탭 아래 줄): 「「불 증폭 Ⅰ」을(를) 새겼다」 또는 까닭 한 줄

속성 재료(결정 12-09 — 오픈 베타 동안 이대로): 물 · 얼음 = `#Water`(켈피 갈기 · 물 정수 · 세이렌 비늘), 식물 = `#Plant`, 나머지 = 마나초. 「그 속성 마법을 알아야 각인」(기획)은 오픈 베타에 넣지 않는다(결정 12-09).

## 효과

`UGrimEquipmentComponent::RefreshEffects`(장비가 바뀔 때마다 — 입기 · 벗기 · 닳기 · 수리 · 각인 · 세이브 읽기):

1. 입은 장비 가운데 **내구도 > 0** 인 것의 인챈트를 모은다(부러진 완드의 인챈트는 일하지 않는다).
2. `GrimEnchantMath::SumPlayerStats` — `Scope=Player` 인 켠 줄만, **인챈트 ID 마다** 합을 `StackCap`(절댓값)에서 자르고 표 순서로 능력치 키에 더한다.
3. `GrimEnchantEffects::Refresh` — 장비 GE 하나를 떼고 다시 건다. 능력치 → 어트리뷰트:

| 능력치 키 | 어트리뷰트 | 연산 |
|---|---|---|
| `<속성>.Power`(11) · `SpellPower` | `UGrimEnchantAttributeSet` 의 `<속성>Power` · `SpellPower`(%) | 더하기 |
| `<속성>.DamageTaken`(10) · `DamageTaken` | 같은 세트의 `<속성>Taken` · `AllTaken`(%, 음수 = 덜 받음) | 더하기 |
| `MaxHealth` · `ColdResist` · `HeatResist` · `DiseaseResist` | 생존 세트 같은 이름 | 더하기 |
| `HealthRegen` | 생존 `HealthRegenBonus`(×0.01 — 장비 반지와 같은 칸) | 더하기 |
| `MaxMana` | 마법 `MaxMana` | 더하기 |
| `ManaCost` | 마법 `ManaCostScale` | 곱하기(1 + 값/100) |
| `ManaRegen`(마나 샘) | 마법 `Mana` — 주기 1초 GE, 한 번에 `ManaRegenPerSecond × 값/100`. 배고프면 멈춘다(생존 회복과 같은 조건) | 주기 더하기 |
| `DurabilityWear`(견고, `Scope=Item`) | 없음 — `Wear` 가 **그 장비의** 닳는 양에 `1 + 값/100` 을 곱한다 | — |
| `BasicAttack.Power` | 받기만 하고 효과 없음(기본 공격은 무속성이라 순수 증폭이 맡는다 — 두 번 세지 않게) | — |

어트리뷰트 세트는 서버에서 처음 필요할 때 `AddAttributeSetSubobject` 로 붙인다(PlayerState 를 고치지 않으려고).

### 피해 계산 한 곳

`UGrimDamageExecution::Execute`:

```
속성 키 = 설정.GetElementKey(공격 속성 태그)
주는 배율 = 1 + (공격자 <키>Power + 공격자 SpellPower) / 100             (GetOutgoingScale)
받는 배율 = max((1 + 맞는 쪽 <키>Taken/100) × (1 + AllTaken/100), 1 − MaxDamageReduction)   (GetIncomingScale, 바닥 0.5)
피해 = CalcDamage(기본, 주는 배율, 상성) × (기존 받는 배율) × 받는 배율
```

- 위력 % 는 상성보다 먼저 곱한다(기획 「모든 출처의 위력을 더한 뒤 상성」). 성장 트리 「Fire.Power」는 아직 피해에 쓰이지 않아(트리 쪽 TODO) 지금은 인챈트만 들어간다 — 트리가 들어오면 같은 줄에 더한다.
- 그 세트가 없는 쪽(생물 · 과녁)은 0 으로 본다.
- `Verbose` 로그(`LogGrimEnchant`)에 키 · 배율이 찍힌다.

## 화면 — 「각인대」 탭

- 위: 입은 칸마다 단추(완드 · 머리 …), 고른 칸에 ▶. 고른 칸이 비면 첫 입은 칸으로.
- 올린 장비: 이름 · 「인챈트 칸 n/m · 최고 단계 Ⅰ」 · 붙은 것.
- 후보 셋: 「불 증폭 Ⅰ — 불 마법 피해 +8 % 〔증폭 묶음 — 하나만〕」. 값이 모자라면 줄 끝에 까닭. 누르면 `Server_Enchant`.
- 값: 후보마다 「각인석 1(가방 n) · 마나초 1(가방 n) · 마나 30(지금 n)」.
- 회색 줄: 묶음 때문에 빠진 것. 맨 아래: 서버 결과 글.
- 0.2초마다 다시 그린다(소지품 창 규칙). 모든 글은 C++ UMG(위젯 블루프린트 없음).

## 저장 · 복제

| 무엇 | 어디 | 복제 | 저장 |
|---|---|---|---|
| 붙은 인챈트 | 장비 칸 `FGrimItemInstance::Enchantments`(「Id:단계」) | 장비 칸과 함께 소유자에게 | 장비 칸 직렬화 그대로 |
| 플레이어 씨앗 | `UGrimEquipmentComponent::EnchantSeed` | 소유자에게(`COND_OwnerOnly`) | `Base.Equipment` **v3** = v2 + 끝에 `int32` 씨앗. v2 이하는 씨앗을 읽지 않고 지금 값을 둔다 |
| 효과 GE · 어트리뷰트 | 서버 ASC | 안 함(장비 칸이 복제되니 화면은 그걸로 글을 만든다) | 안 함 — 읽은 뒤 `RefreshEffects` 가 다시 건다 |
| 각인대 | 시설 공통(`EnchantTable.<이름>` + 구조) | 액터 | 시설 공통 |

## 코드

| 파일 | 내용 |
|---|---|
| `Source/Grimoire/Enchant/GrimEnchantTypes.*` | 표 줄 · 단계 줄 · `FGrimEnchantRef`(「Id:단계」) · 읽은 정의 · DB · 표 검사 · 능력치 키(`GrimEnchantStats`) |
| `GrimEnchantSettings.*` | ini 설정 · DB 한 번 읽기 · 속성 키 · 재료 · 묶음 이름 |
| `GrimEnchantMath.*` | 굴림 · 씨앗 · 묶음 · 합 · 상한 · 배율 · 견고 · 글(`Describe` · `ShortName` · `BlockText`) |
| `GrimEnchantAttributeSet.*` | 위력 12 · 받는 피해 11 어트리뷰트(서버만) |
| `GrimEnchantEffects.*` | 장비 GE · 마나 샘 주기 GE · 걸기 |
| `GrimEnchantService.*` | 보기(`BuildView`) · 값 · 판정 · 새기기 · 결과 글 |
| `GrimEnchantTable.*` · `GrimEnchantTab.*` | 각인대 시설(임시 모양 — 돌 받침 · 책 · 떠 있는 각인석) · 탭 |
| `GrimEnchantDebug.cpp` | 콘솔(아래) |
| `Base/GrimEquipmentComponent.*` | 씨앗 · `Server_Enchant` · `Client_EnchantResult` · 효과 · 견고 · 세이브 v3 |
| `Magic/GrimDamageExecution.cpp` | 위력 · 받는 피해 곱하기 |
| `Base/GrimBaseTypes.h` | 장비 표 줄에 `EnchantSlots` · `MaxEnchantLevel` |

## 콘솔 · 확인

| 명령 | 하는 일 |
|---|---|
| `Grim.Enchant.Stage [Host\|Client] [각인석=5]` | 서버: 그 플레이어 앞에 각인대 + 각인석 · 재료 · 마나 |
| `Grim.Enchant.Want [Host\|Client] <인챈트 ID> [칸]` | 서버: 그 인챈트가 후보에 나오는 씨앗을 찾아 둔다 |
| `Grim.Enchant.Seed [Host\|Client] <씨앗>` | 서버: 그 플레이어 씨앗을 그 값으로(2인 확인의 다시 읽기용) |
| `Grim.Enchant.Check [Host\|Client] [칸]` | 이 기기가 보는 후보 · 까닭 · 값 |
| `Grim.Enchant.Apply [Host\|Client] <번호\|ID> [칸]` | 새기기(클라이언트는 화면과 같은 RPC) |
| `Grim.Enchant.Dump [Local\|Remote]` | 장비 인챈트 · 씨앗 · 각인석(서버는 능력치 · 불 배율도) |
| `Grim.Enchant.Pick <칸\|번호>` | 열린 탭에서 칸 고르기 · 후보 누르기 |
| `Grim.Enchant.Reload` | 표 다시 읽기 |
| `Grim.Base.Bag EnchantTable` | 가장 가까운 각인대를 연 셈 |

- 자동화 테스트 `Grimoire.Enchant.*` — Table · Roll · Math · FireAmplify(완료 기준: 실제 GAS 피해 ×1.08) · Reject · Save.
- 2인 확인 `Scripts/Enchant/net_check_enchant.ps1`(`NETCHECK_RESULT fail=0`), 화면 `Scripts/Enchant/capture_enchant.ps1`. QA 는 [QA — 인챈트 · 각인대](../qa/enchants).

## 아직 없는 것 · 다음

- 각인서 · 합치기(R28) · 지우기(에라도, QA-ENC-004) · 장비 툴팁의 인챈트 줄 · 처음 만날 때 묶음 알림.
- 「그 속성 마법을 알아야 각인」(오픈 베타 뒤) · 대리 시전 · 마법탑 공용 각인대.
- 지역 · 돌연변이 · 보스 소재(지금은 임시 재료 대응). 각인대 아트(지금 상자 셋).
- 얼음 · 흑마법 증폭 · 저항 넷은 그 태그(`Element.Water.Ice` · `Element.Dark.Hex`)를 단 마법이 생길 때 켠다.
- 그 밖의 끈 20줄(이동 · 시전 속도 · 채집 · 생물 …)은 그 능력치 코드가 생길 때 줄을 켠다 — 켜기 전에 표 검사가 효과 코드를 요구한다.
- 생기 상한(50 %)은 인챈트 합에만 걸린다 — 반지 기본 효과와 함께 세는 것은 아직([장비](../spec/equipment)).
