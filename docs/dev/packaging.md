# 빌드 나눠 주는 법

나눠 줄 실행 파일(Windows)을 만드는 절차다. 쿡 목록과 함정도 여기에 있다. 만든 파일은 저장소 밖 `C:\Dev\Grimoire-local\builds\` 에 두고 커밋하지 않는다.

## 만들기 {#build}

```powershell
powershell -File Scripts\Build\package.ps1 -CheckOnly           # 로컬 전용 에셋이 섞일지만 본다
powershell -File Scripts\Build\package.ps1                      # Development — 로그 · 콘솔 있음
powershell -File Scripts\Build\package.ps1 -Config Shipping     # 나눠 줄 판 — 치트 · 로그 없음
```

1. **팩 정션이 없는 새 워크트리**에서 만든다. 메인 체크아웃에는 받은 팩과 `FabDerived` 가 있다. 스크립트가 정션이나 저장소에 없는 에셋을 찾으면 만들지 않고 끝난다(종료 코드 2).
2. 새 에셋 · 새 맵은 먼저 커밋한다. 안 올린 에셋도 종료 코드 2 로 막힌다.
3. 쿡도 언리얼이라 [언리얼 문지기](./qa)를 거친다. 다른 언리얼이 돌면 종료 코드 3 으로 끝난다 — 나중에 다시 한다.
4. 끝 줄 `PACKAGE_RESULT` 에 걸린 시간 · 크기 · 폴더가 나온다.

## 확인 {#check}

```powershell
powershell -File Scripts\Build\check_package.ps1 -Package <만든 폴더>
powershell -File Scripts\Build\check_package.ps1 -Package <만든 폴더> -Shipping
```

들어간 파일 목록, 새 게임, 이어하기, 두 명 IP 참가를 본다. 던전은 `Scripts/World/net_check_dungeon.ps1` 에 `-Package <폴더> -Map /Game/Grimoire/Maps/L_OpenBeta` 를 준다.

배포판에는 로그도 콘솔도 없다. 그래서 `-Shipping` 은 소스에 등록된 콘솔 명령 이름이 실행 파일에 남았는지 찾고, 메뉴 화면을 `Saved/PackageCheck/shipping.png` 로 남긴다. 배포판 컴파일은 테스트와 개발용 코드를 빼므로, 에디터에서 되는 코드가 여기서만 깨질 수 있다(`#endif` 바깥에 놓인 테스트가 그랬다).

### 결과 (2026-12-04 · 12-05) {#result}

| 볼 것 | 잰 것 | 판정 |
|---|---|---|
| 새 게임이 시작되고 튜토리얼 첫 단계까지 | 기숙사에서 시작, 스승과 대화하면 다음 단계. 로그의 「못 찾음」 0 | ✅ |
| 같은 PC 둘이 IP 로 참가 | 양쪽 로그에 두 사람. 참가자가 쏜 불이 양초에 붙고 양쪽에서 탄다 | ✅ |
| 들어간 파일 목록 | `FabDerived` 0. 맵은 메뉴 · `L_OpenBeta` · `L_Dungeon_OldRuin`(12-05 에 시험 맵과 바꿈) | ✅ |
| 저장하고 다시 켠다 | 튜토리얼 같은 단계로 이어진다 | ✅ |
| Shipping | 켜져서 메뉴가 나온다. 치트 · 디버그 명령 0([QA-CHT-015](../qa/cheats)) | ✅ |
| 크기 · 시간 · 프레임 | [QA-PRF-009](../qa/perf) | 적어 둠 |
| 다른 PC · 공유기 포트 | 사람이 한다 | ⏸ |

던전은 12-05 개발판에서 두 명이 열 번 드나들었다([QA-DGN-008](../qa/dungeon)). 배포판에서는 메뉴까지만 봤다. 그 안에서 새 게임을 누르는 것은 사람이 확인한다.

![12-05 나눠 준 판 — 베다 · 마렌 · 체형 A 와 B · 펼치고 거둔 그리모리 · 맑은 한밤](/qa/package-look.jpg)

## 여러 명 확인은 패키지로 {#multi}

화면 없는 여러 명 확인(호스트 + 참가자)은 에디터 대신 Development 패키지로 띄운다. 언리얼 하나가 차지하는 메모리가 훨씬 작아서, 같은 PC 에서 4인을 문턱 12 GB 로 띄울 수 있다(2026-12-09 [사냥꾼 무게 4인](../systems/hunters#perf)).

| 띄우는 것 | 인스턴스 하나 메모리 |
|---|---|
| 에디터 `-game -nullrhi` | 2.6 GB |
| 패키지 Development `Grimoire.exe -nullrhi` | 호스트 0.7 · 참가자 0.6 GB |

```powershell
powershell -File Scripts\Build\package.ps1                      # 팩 정션 없는 워크트리에서 — 위 「만들기」
powershell -File Scripts\Factions\perf_hunters.ps1 -Package C:\Dev\Grimoire-local\builds\<만든 폴더> -Guests 3 -UserApproved -InstanceGb 1.5
```

- **문턱**: 스크립트는 「인스턴스 수 × `-InstanceGb` + 바닥(`-GuestMinFreeGb`, 기본 4)」 을 [문지기](./qa) 문턱 12 GB 와 견줘 큰 쪽을 쓴다. 12 GB 아래로는 내리지 않는다. 언리얼 셋 이상(`-Guests 2` 이상)은 사용자 허락이 있어야 하고, 그때만 `-UserApproved` 를 준다.
- **개발 명령**: Development 패키지에서도 `Grim.*` 개발 명령(`Grim.Perf.*` · `Grim.Spawn` · `Grim.Hunters.*` · `GrimSuperCheat`)이 된다. 모두 `#if !UE_BUILD_SHIPPING` 이라 Shipping 에서는 없다.
- **폴더**: 패키지는 `C:\Dev\Grimoire-local\builds\` 에 둔다. 커밋하지 않는다. 다른 확인 스크립트도 같은 폴더를 `-Package` 로 받는다.
- **복제 객체 수**: 쿡된 패키지는 `WorldSettings` 144 개가 복제 목록에 들어 에디터보다 약 145 많게 잡힌다(`L_OpenBeta`, 사냥꾼 0 일 때 260 언저리). 예산(300)과 견줄 때는 이 몫을 따로 본다 — [사냥꾼 — 무게](../systems/hunters#perf).

## 무엇이 들어가나 {#cook-list}

`Config/DefaultGame.ini` 의 `[/Script/UnrealEd.ProjectPackagingSettings]` 가 정한다.

| 설정 | 하는 일 | 고칠 때 |
|---|---|---|
| `MapsToCook` | 들어갈 맵. 맵이 가리키는 에셋은 저절로 따라온다 | 새 맵(던전)을 나눠 줄 때 한 줄 |
| `DirectoriesToAlwaysCook` | 코드 · ini · 표가 **경로 글자로** 부르는 에셋 폴더 | `Content/Grimoire` 에 새 시스템 폴더를 만들 때 한 줄. 빠뜨리면 에디터에서는 되고 나눠 준 판에서만 안 보인다 |
| `DirectoriesToAlwaysStageAsUFS` | CSV · JSON 표(`Content/Grimoire/Data/`) | 표를 다른 폴더에 둘 때 |
| `DirectoriesToNeverCook` | `FabDerived` — 판매자 파일이 섞인 로컬 전용 폴더 | 지우지 않는다 |

**맵 목록을 비우면 안 된다.** 비면 엔진이 `Content/` 를 통째로 쿡해서 시험 맵과 로컬 전용 파일이 배포 파일에 들어간다.

### 넣는 폴더 · 빼는 폴더 {#folders}

| 폴더 | 어떻게 | 왜 |
|---|---|---|
| `Content/Grimoire/` 의 시스템 폴더(`Characters` · `Creatures` · `Magic` · `UI` …) | 늘 넣음 | 표와 코드가 경로 글자로만 가리킨다. 옷과 몸은 `AppearanceParts.csv`, 생물은 종 데이터 |
| `Content/Characters/Mannequins` · `Content/Input` | 늘 넣음 | 플레이어 몸 · 동작 · 조작을 코드가 부른다 |
| `Content/Grimoire/Maps/` | 정한 맵만 | 시험 맵을 빼려고 |
| 저장소에 올린 팩 소품(`StyleHex_Studio` · `EnchantedPotionRoom` …) | 맵이 가리키는 것만 저절로 | 폴더째 넣으면 안 쓰는 것까지 들어간다. 점검 스크립트가 빠진 것을 알려 준다 |
| `FabDerived` · 받은 팩의 나머지 | 안 넣음 | 판매자 파일이라 배포하지 않는다 |

`check_package.ps1 -ListOnly` 가 게임을 켜지 않고 이 표를 검사한다. 글자로만 가리키는 에셋 가운데 빠진 것이 있으면 이름을 찍는다.

## 재질 — 나눠 준 판에서만 회색으로 보인다면 {#material-usage}

재질은 「어디에 쓰이는지」 표시(나나이트 · 인스턴스 …)가 저장돼 있어야 나눠 준 판에서 제대로 그려진다. 에디터는 표시가 없어도 그때그때 다시 만들어 그려서 안 보인다. 나눠 준 판의 로그에는 `missing usage flag … Default Material will be used in game` 가 남고, 점검 스크립트가 이 줄을 잡는다.

찾기: `Scripts/Build/fix_material_usage.py`(`--fix=<이름 일부>` 를 주면 그 재질만 켠다). 모양과 그래프는 그대로다.

| 켠 재질 (2026-12-04) | 켠 표시 | 다시 사라지는 때 |
|---|---|---|
| `Content/BlackCherryBrokenTrunks01/2_Low/Materials/M_BlackCherryBrokenTrunk01_LOW` | 인스턴스 | 팩을 다시 받아 덮을 때 |
| 초원 바위 `Content/Grimoire/Environment/Rocks/SM_Rock_MeadowA/Materials/` | 나나이트 | `Scripts/Environment/import_env_asset.py` 로 다시 가져올 때 |
