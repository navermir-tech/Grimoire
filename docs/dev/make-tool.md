# 메이크 툴 쓰는 법

> 퀘스트 · 아이템 같은 콘텐츠를 보고 고치고, 모아 둔 리소스를 찾아보고, 떠 있는 언리얼 에디터에 바로 반영하는 툴이다. 이 PC 에서만 열린다. 까닭과 구조는 [메이크 툴 설계](../systems/make-tool).

## 열기

| 누가 | 어떻게 |
|---|---|
| 사람 | `Tools/MakeTool/MakeTool.cmd` 를 두 번 누른다. 검은 창을 닫으면 꺼진다 |
| 터미널 | 저장소 폴더에서 `npm run make-tool` |
| Claude 세션 | `.claude/launch.json` 의 `make-tool` 로 브라우저 창에 연다. 데이터만 다룰 때는 아래 명령이면 되고 서버는 필요 없다 |

주소는 `http://127.0.0.1:5190/` 이다. 처음 한 번은 작은 그림을 만드는 부품(`sharp`)을 내려받는다 — 인터넷이 없으면 원본 그림으로 대신 보여 준다.

화면 머리에 **지금 고치는 폴더와 브랜치**가 늘 보인다. 워크트리에서 열면 그 워크트리의 데이터를 고친다.

## 화면

| 화면 | 하는 일 |
|---|---|
| 퀘스트 | 퀘스트 하나를 단계 · 목표 · 대사 · 보상까지 한 흐름으로 본다. 누르면 오른쪽에서 고친다. **「복제해서 새로 만들기」** 는 퀘스트를 통째로 새 이름으로 베낀다 |
| 데이터 | 표 전부. 거르기 · 새 행 · 베끼기 · 이름 바꾸기 · 지우기. 「쓰는 곳」을 눌러 따라간다 |
| 리소스 | 그림 · GIF · 3D(돌려 보기) · 소리 · 언리얼 에셋. 원본 ↔ 에셋 ↔ 쓰는 표의 줄 ↔ 맵을 오간다. 한국어 이름(재칼로프)으로도 찾는다 |
| 기록 | 고친 기록과 되돌리기 |

- 저장은 `Ctrl+S`, 전체 찾기는 `Ctrl+K`.
- 오류가 새로 생기는 저장은 막고 까닭을 보여 준다. 알고도 저장하려면 「그래도 저장」.
- 읽은 뒤로 다른 곳에서 표가 바뀌었으면 덮어쓰지 않고 알린다. git 이 합치는 중이면 저장이 막힌다.
- **커밋은 하지 않는다.** 고친 파일은 Claude 세션이 커밋한다.

## 언리얼 에디터와 함께

이 폴더의 프로젝트를 에디터로 열면 저절로 이어진다(오른쪽 위 점이 청록색). 툴이 꺼져 있어도 파일이 바뀌면 에디터가 따라온다.

| 고친 것 | 에디터 |
|---|---|
| 표 | 바로 다시 읽는다(플레이 중에도). 기후 · 서식지 · 먹이 관계는 플레이를 다시 시작할 때, 스킬북 상점 목록은 에디터를 다시 열 때 — 저장할 때 알려 준다 |
| 그림 · 3D · 소리 원본 | 그 원본으로 만든 에셋을 다시 가져온다. **저장은 하지 않으니** 보고 나서 에디터나 툴의 에디터 창에서 저장한다 |
| 생물 · 젬냥 원본 | 자동으로 하지 않는다. 리소스 화면의 「다시 가져오기」로 한다 |

끄려면 환경 변수 `GRIM_MAKETOOL=0` 을 두거나, `Tools/MakeTool/local.config.json` 에 `{"engine": {"enabled": false}}` 를 적는다.

## Claude 가 쓰는 명령

서버 없이 파일을 직접 읽고 쓴다. 자기 체크아웃(워크트리)의 데이터를 고친다. 출력은 JSON 이고, 사람이 읽는 꼴은 `--text`.

```bash
T="node Tools/MakeTool/cli.mjs"
$T tables --text                              # 표 목록
$T schema Quests                              # 열 · 종류 · 고를 수 있는 값 · 지금 해시(rev)
$T find 스승 --table TowerDialogue            # 찾기
$T show QuestSteps Tutorial_00                # 행 보기
$T refs Quests Tutorial                       # 가리키는 것 · 쓰는 곳
$T check                                      # 모든 표 검증(오류가 있으면 종료 코드 1)
$T set Quests Tutorial RewardXP=120 --dry     # 쓰지 않고 검증만
$T set Quests Tutorial RewardXP=120           # 고치고, 에디터가 켜져 있으면 다시 읽었는지까지 알려 준다
$T clone-quest Trial_Circle2 NewQuest --title "새 퀘스트"
$T apply ops.json                             # 여러 일을 한 번에: [{"type":"add","table":"Items","row":"NewItem","values":{…}}]
$T undo                                       # 마지막에 고친 것 되돌리기
$T res 재칼로프 --kind model                  # 리소스 찾기
$T res-info art/env/rock-meadow-a/SM_Rock_MeadowA.glb
$T engine                                     # 에디터 상태. log · reload · reimport · save · open
```

읽고 나서 한참 뒤에 쓸 때는 `--rev <schema 가 준 해시>` 를 붙인다. 그 사이 표가 바뀌었으면 쓰지 않는다.

## 새 표 더하기

1. `Content/Grimoire/Data/` 에 CSV 를 만든다. 첫 열이 행 이름이다. 이것만으로 「데이터」 화면에 나온다.
2. `Tools/MakeTool/schema.json` 의 `tables` 에 한 줄: `label`(화면 이름) · `group`(묶음) · `struct`(C++ 행 구조체) · `title`(제목 열) · `reload`(다시 읽기 명령) · 열마다 `ref`(가리키는 표).

## 저장소 밖 폴더를 리소스로

```bash
node Tools/MakeTool/cli.mjs local add "<폴더>" --label "작업 그림"
```

이 PC 에만 남고 「로컬 전용 · 게시 금지」 표시가 붙는다. 세션 공유 노트는 남의 영상 프레임이 섞여 있으니 **통째로 넣지 말고 우리 것만 든 하위 폴더를 넣는다** — 이름으로 거르는 제외 목록은 빠뜨릴 수 있다. 남의 영상 프레임 · 남의 작품이 든 자리는 `Tools/MakeTool/config.json` 의 `resources.exclude` 에 적으면 목록에도 나오지 않는다.

## 검사

```bash
npm --prefix Tools/MakeTool test    # 표를 되써도 한 바이트도 안 바뀌는지, 충돌 · 합치는 중 막기, 퀘스트 복제
```
