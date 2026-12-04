# 빌드 나눠 주는 법

나눠 줄 실행 파일(Windows)을 만드는 절차다. 쿡 목록과 함정도 여기에 있다. 만든 파일은 저장소 밖 `C:\Dev\Grimoire-local\builds\` 에 두고 커밋하지 않는다.

## 만들기 {#build}

```powershell
powershell -File Scripts\Build\package.ps1 -CheckOnly           # 로컬 전용 에셋이 섞일지만 본다
powershell -File Scripts\Build\package.ps1                      # Development — 로그 · 콘솔 있음
powershell -File Scripts\Build\package.ps1 -Config Shipping     # 나눠 줄 판 — 치트 · 로그 없음
```

1. **팩 정션이 없는 새 워크트리**에서 만든다. 메인 체크아웃에는 받은 팩과 `Content/FabDerived` 가 있다. 스크립트가 정션이나 저장소에 없는 에셋을 찾으면 만들지 않고 끝난다(종료 코드 2).
2. 새 에셋 · 새 맵은 먼저 커밋한다. 안 올린 에셋도 종료 코드 2 로 막힌다.
3. 쿡도 언리얼이라 [언리얼 문지기](./qa)를 거친다. 다른 언리얼이 돌면 종료 코드 3 으로 끝난다 — 나중에 다시 한다.
4. 끝 줄 `PACKAGE_RESULT` 에 걸린 시간 · 크기 · 폴더가 나온다.

## 확인 {#check}

```powershell
powershell -File Scripts\Build\check_package.ps1 -Package <만든 폴더>
powershell -File Scripts\Build\check_package.ps1 -Package <만든 폴더> -Shipping
```

들어간 파일 목록, 새 게임, 이어하기, 두 명 IP 참가를 본다. 던전은 `Scripts/World/net_check_dungeon.ps1` 에 `-Package <폴더> -Map /Game/Grimoire/Maps/L_OpenBeta` 를 준다.

## 무엇이 들어가나 {#cook-list}

`Config/DefaultGame.ini` 의 `[/Script/UnrealEd.ProjectPackagingSettings]` 가 정한다.

| 설정 | 하는 일 | 고칠 때 |
|---|---|---|
| `MapsToCook` | 들어갈 맵. 맵이 가리키는 에셋은 저절로 따라온다 | 새 맵(던전)을 나눠 줄 때 한 줄 |
| `DirectoriesToAlwaysCook` | 코드 · ini · 표가 **경로 글자로** 부르는 에셋 폴더 | `Content/Grimoire` 에 새 시스템 폴더를 만들 때 한 줄. 빠뜨리면 에디터에서는 되고 나눠 준 판에서만 안 보인다 |
| `DirectoriesToAlwaysStageAsUFS` | CSV · JSON 표(`Content/Grimoire/Data/`) | 표를 다른 폴더에 둘 때 |
| `DirectoriesToNeverCook` | `Content/FabDerived` — 판매자 파일이 섞인 로컬 전용 폴더 | 지우지 않는다 |

**맵 목록을 비우면 안 된다.** 비면 엔진이 `Content/` 를 통째로 쿡해서 시험 맵과 로컬 전용 파일이 배포 파일에 들어간다.

### 넣는 폴더 · 빼는 폴더 {#folders}

| 폴더 | 어떻게 | 왜 |
|---|---|---|
| `Content/Grimoire/` 의 시스템 폴더(`Characters` · `Creatures` · `Magic` · `UI` …) | 늘 넣음 | 표와 코드가 경로 글자로만 가리킨다. 옷과 몸은 `AppearanceParts.csv`, 생물은 종 데이터 |
| `Content/Characters/Mannequins` · `Content/Input` | 늘 넣음 | 플레이어 몸 · 동작 · 조작을 코드가 부른다 |
| `Content/Grimoire/Maps/` | 정한 맵만 | 시험 맵을 빼려고 |
| 저장소에 올린 팩 소품(`StyleHex_Studio` · `EnchantedPotionRoom` …) | 맵이 가리키는 것만 저절로 | 폴더째 넣으면 안 쓰는 것까지 들어간다. 점검 스크립트가 빠진 것을 알려 준다 |
| `Content/FabDerived` · 받은 팩의 나머지 | 안 넣음 | 판매자 파일이라 배포하지 않는다 |

`check_package.ps1 -ListOnly` 가 게임을 켜지 않고 이 표를 검사한다. 글자로만 가리키는 에셋 가운데 빠진 것이 있으면 이름을 찍는다.
