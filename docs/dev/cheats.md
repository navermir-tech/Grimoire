# 테스트 치트

개발 빌드(Editor · Development · DebugGame)에서만 쓰는 콘솔 명령(`~`). 출시 빌드(Shipping)에는 CheatManager 가 아예 만들어지지 않고(`UE_WITH_CHEAT_MANAGER` 0), 서버 RPC 본문과 `*Debug.cpp` 의 명령도 `#if !UE_BUILD_SHIPPING` 으로 빠진다. 코드는 `Source/Grimoire/Core/Cheats/` 와 시스템 폴더마다 `*Debug.cpp`.

- 출시 빌드에도 남는 것: 표 다시 읽기(`Grim.*.Reload` · `Grim.Interaction.ReloadReactions` · `Grim.Magic.ReloadProficiency` · `Grim.Magic.ReloadCircles`), 접속 · 메뉴(`Grim.Online.*`), UI(`Grim.UI.*`), 시간(`grim.Time.*`), 콘솔 변수 `Grim.Sky.SunRotationStep` · `Grim.Targeting.Debug` · `grim.Survival.ShowDebug`.
- 인자 끝의 `[지연초]` 는 점검 스크립트가 `-ExecCmds` 로 맵이 뜬 뒤 실행하려고 쓴다. 「(서버)」 는 단독 · 리슨 호스트에서, 「(로컬)」 은 누구나 자기 콘솔에서(서버 RPC 로 적용).
- 콘솔 명령은 대소문자를 가리지 않는다(`grim.Survival.*` · `grim.Time.*` 만 소문자로 등록돼 있다).

## 슈퍼치트 `GrimSuperCheat`

| 명령 | 효과 |
|---|---|
| `GrimSuperCheat 1` | 친 플레이어의 HP · 마나 · 배고픔을 최대로, 체온을 정상 체온으로 **고정**한다 |
| `GrimSuperCheat 0` | 끈다. 값은 최대(체온은 정상)에서 원래 흐름(배고픔 감소 · 체온 수렴 · 비용)으로 돌아간다 |

- 켜 있으면 화면 왼쪽 위 생존 디버그 표시 아래에 노란 `CHEAT Super ON` 이 뜬다.
- 마법 비용 · 피해 · 생존 틱이 와도 값이 그대로다. `Status.Hungry` · `Status.Starving` · `Status.Hypothermia` · `Status.Hyperthermia` 는 켜는 즉시 풀리고 다시 붙지 않는다(마나 회복도 멈추지 않는다).
- 최대치가 바뀌면(레벨업으로 MaxMana 증가 등) 따라간다.

### 동작 (GAS)

- 무한 지속 GE `UGrimSuperCheatEffect`(C++ CDO, 에셋 없음 — `Source/Grimoire/Core/Cheats/GrimSuperCheat.h`)가 **현재 값**을 Override 로 덮는다: Health ← `MaxHealth`, Mana ← `MaxMana`(대상 어트리뷰트, 스냅샷 없음), Hunger ← 설정 `MaxHunger`, BodyTemperature ← 설정 `NormalBodyTemperature`(SetByCaller). 태그 `Cheat.Super` 를 준다.
- 비용 · 생존 틱은 베이스 값을 바꾸므로 켜 있는 동안 베이스는 줄어든다. 끌 때 베이스를 최대(체온은 정상)로 채운 뒤 GE 를 뗀다 — 끈 순간 줄어든 값으로 떨어지지 않는다.
- 생존 컴포넌트는 현재 값으로 상태를 판정하므로 따로 고칠 것이 없다.

### 멀티(리슨 서버)에서

- 콘솔은 로컬에서 돌지만 `UGrimCheatManager::GrimSuperCheat`(`Source/Grimoire/Core/Cheats/GrimCheatManager.h`)는 `AGrimPlayerController::Server_SetSuperCheat` 로 **서버에서** 적용한다. 호스트도 클라이언트도 그냥 자기 콘솔(`~`)에 치면 되고, **친 사람에게만** 걸린다.
- 엔진 기본은 멀티 클라이언트에 CheatManager 를 만들지 않는다. `AGrimPlayerController::AddCheats` 가 개발 빌드에서 강제로 만들어 `EnableCheats` 를 따로 칠 필요가 없다.
- 결과는 그 클라이언트 화면에 `GrimSuperCheat ON/OFF` 메시지로, 서버 로그에 `LogGrimoire` 로 남는다.

## 이동 · 생물 · 지연 명령

플레이 테스트용. 서버(단독 · 리슨 호스트)에서 친다.

| 명령 | 효과 |
|---|---|
| `Grim.Go <이름 일부> [지연초]` | 그곳 4m 앞으로 순간이동(호스트면 모든 플레이어가 함께). 생물이 먼저 잡힌다 — `Grim.Go Jackalope` 는 서식 구역 한가운데가 아니라 **실제 무리** 곁으로 간다. 탑 안 대상(`Tut_*`)이면 그 층 바닥에 선다 |
| `Grim.Go.List [이름 일부]` | 갈 수 있는 곳 목록(화면 40개 · 전체는 로그). 생물 · 아직 안 나온 무리 · 표식(`Landmark.*` · `Poi.*` · `Habitat.*`) · 태그 액터(`Tut_` · `Npc_` · `Hunter_`) |
| `Grim.Spawn <종 이름 일부> [수] [거리m]` | 앞에 생물을 놓는다(기본 1마리 · 6m, 최대 20). 인자 없이 치면 종 목록. 예: `Grim.Spawn Jack 3`, `Grim.Spawn BlackDog` |
| `Grim.Creature.Mark [1/0]` | 생물 위치 표시 켜기 · 끄기. 나온 생물은 굵은 기둥(초록 순함 · 빨강 사나움), **아직 안 나온 무리는 노란 가는 기둥**. 화면 위에 가장 가까운 생물의 이름 · 거리 · 방향 |
| `Grim.Creature.Time <0~1> [지연초]` | 시각(0 자정 · 0.5 정오). 검은 개는 밤에만 나온다 |
| `Grim.At <초> <명령 …>` | 명령을 몇 초 뒤 실행 — 점검 스크립트가 `-ExecCmds` 로 맵이 뜬 뒤 · 시전 도중에 무엇을 할 때(`Grim.At 20 HighResShot 1280x720`) |
| `Grim.Bot.Run <판+판…> <실력+실력…> <판마다 몇 번> [결과 이름] [영상 초] [끝나면 끄기 0\|1]` · `Grim.Bot.Stop` | 자동 플레이어가 넓은 바닥에서 판을 돌려 잰다 — [플레이테스트](playtest#run) |
| `Grim.Bot.Here <실력> <Hunters\|Boss\|Creatures> [반경 m] [시간 끝 초] [결과 이름]` | 자동 플레이어가 지금 자리에서 한 판 싸운다(바닥 · 레벨 · 슬롯 · 적 부르기 없음, 반경 안 적만 — `Creatures` 는 사나운 생물) — [플레이테스트](playtest#here) |
| `Grim.Bot.LedgeGuard <-1\|0\|1>` | 봇 가장자리 막기 — -1 = `Here … Creatures` 갈래만(기본), 0 = 끔, 1 = 모든 갈래. 1.5 m 앞 아래에 바닥이 없으면 옆으로 돌거나 멈춘다([플레이테스트](playtest)). 신전 각본(`make_temple_play.py`)은 모두 둘째 줄에서 1 로 켠다 |
| `Grim.Bot.WallStep <0\|1>` | 봇 서서 쏠 때 벽 떨어지기(12-12) — 1 = 켬(기본): `Here` 사냥꾼 · 생물 판에서 서 있는데 뒤(카메라 쪽) 팔 길이 안이 막히고 대상이 거리 띠 안쪽 끝 + 0.5 m 보다 멀면 대상 쪽으로 걷는다. 0 = 끔(사슬 69 봇). 수호자 판은 그대로([플레이테스트](playtest)) |
| `Grim.Bot.EngagedFirst <1\|0>` | 봇 생물 대상 고르기 — 1 = 싸우는 중인 생물(싸움 상태 · 12 초 안에 봇에게 맞음 · 봇을 묾) 가운데 가장 가까운 것 먼저, 없을 때만 가장 가까운 안 깬 생물(기본), 0 = 사슬 63 고르기(보이는 것 먼저 · 가장 가까운 것)([플레이테스트](playtest)) |
| `Grim.Camera.SelfHide <-1\|0\|1\|2>` | 카메라 자기 숨김 — -1 = `DefaultGame.ini` 대로, 0 = 끔, 1 = 켬, 2 = 거리와 상관없이 늘 숨김(그림자 확인) — [카메라 자기 숨김](../systems/magic#camera-self-hide) |
| `Grim.Camera.LogClip <0\|1\|2>` | 카메라 로그(12-12, 개발 빌드만 — 출시 빌드엔 CVar 째 없음) — 1 = 0.25 초마다 카메라가 들어간 정적 메시(`[Camera] 안에 있음 …` — 이름 · 충돌 · 프로필 · 카메라 채널)와 붐이 목표 길이 60 % 아래로 당겨졌을 때 당긴 것(`[Camera] 붐 당겨짐 N / L cm ← …`), 2 = 거기에 더해 틱마다 카메라가 든 후처리 볼륨(우선 · 섞임 · 경계 거리 · 노출 하한 · 상한 · 보정 · 빠르기)과 높이 안개 값(`[Camera] 후처리 …`) — 흰 화면 · 파묻힘 가리기 |
| `Grim.Bot.GuestFollow <0\|1>` | 2인 판 서버(호스트): 1 = 0.5 초마다 원격 플레이어 폰이 호스트에게서 6 m(높이 3 m) 넘게 떨어지면 호스트 뒤 · 옆으로 옮긴다(`[Guest] … 따라 옮김`) — 헤드리스 참가자가 각본 없이 같은 방에 있게(12-12, 개발 빌드만) |
| `Grim.Bot.GuestPrep <read\|circle\|xp <주문> <양>\|wear <양>>` | 2인 판 서버: 원격 플레이어마다 — read = 가장 가까운 읽을 스킬북 줍기, circle = 서클 올림(강제), xp = 숙련 XP, wear = 지팡이를 그만큼 닳게(`[Guest] 준비 … — 지팡이 −95 → 305`, 사슬 79). 참가자 3서클 채비용(12-12, 개발 빌드만). `play_temple` 은 `read` 를 안 쓴다 — `SpawnSkillbook` 이 모두에게 곧바로 배우게 한다 |
| `Grim.Bot.BossMaxHealth <체력\|1\|-1>` | 서버 · 개발 판: 보스가 깨어날 때마다 최대 체력을 이 값으로 덮어쓴다(사람 수 배율 대신 — 표 · 코드 값은 그대로, `[Bot] 보스 최대 체력 덮어씀 2400 → 1800`). 켜 있는 동안 누가 보스에게 피해를 얼마나 줬는지 5 초마다 `[Bot] 보스가 받은 피해 합 — GrimPlayerState_1 639 · GrimPlayerState_0 923`. 1 = 덮어쓰지 않고 피해만 적음, -1 = 끔. 「2인 배율만 낮추면」을 재는 판용(사슬 83, 12-12) |
| `Grim.Bot.GuestAuto <실력\|off> [반경 m=20]` | 참가자(클라이언트): 0.5 초마다 봇이 꺼져 있고 지난 봇에서 3 초 지났으면 곁(반경, 보스는 ×2)의 깨어 싸우는 적 — 깬 보스 · 싸움 · 사냥 · 경계(`Wary`) · 달아남(`Flee`) 중 생물 · 알아챔/싸움 중 안 쓰러진 사냥꾼 — 을 보고 `Grim.Bot.Here` 를 켠다(`[Guest] 깨어 싸우는 적 곁 → 봇 켬 …`). 자기가 쓰러진 동안은 안 켠다(사슬 77: 0 초짜리 Down 판이 70 번 켜짐). 꺼져 있는 동안 2 초마다 `[Guest] 곁 보기 — 나 · 가장 가까운 생물 · 사냥꾼의 거리 · 상태`. 12-12, 개발 빌드만 |
| `Grim.Bot.DumpMovie <0\|1> [N=1]` | 찍는 판(`-dumpmovie`): 1 = 그림 쌓기 켬, 0 = 끔(`[Bot] 그림 쌓기 켬(N 장마다 한 장)/끔`). `N` 을 주면 N 틱마다 한 장만 쌓는다(고정 180 에서 `6` = 30 fps — 디스크 6 분의 1, 사슬 78). 높은 고정 걸음(`-fps=180`)에서 판 전체를 쌓으면 수십 GB 라, 시작에 끄고 각본 `cmd` 줄로 싸움 앞에서 켠다 — [플레이테스트](playtest#here) 「찍는 판 걸음」. 명령 줄의 `-dumpmovie` 는 그대로 둔다(창 그리기 방식). 12-12, 개발 빌드만 |
| `Grim.Cam <X> <Y> <Z> <피치> <요> [FOV]` | 그 자리 고정 카메라로 본다(캐릭터는 계속 조종 · 시전). 인자 없으면 캐릭터 카메라로. 이펙트를 옆에서 찍을 때 |
| `Grim.FX.Bolt <마법 정의[#서클][@속성]> <X> <Y> <Z> <요> [피치] [터질 거리cm] [당김초]` | 시전 없이 볼트 연출만 날린다(판정 없음, 섬광 · 몸통 · 덧그림 · 터짐). 정의에 연출 묶음이 없으면(파크툼) 속성 기본 묶음(Q113). `당김초` > 0 이면 원격 시전자의 지연 당김처럼 그만큼 앞에서 나타나고 그 틈에 발사 빛줄기를 긋는다 — 0(기본)은 혼자 · 호스트처럼 긋지 않는다(Q110). 예: `Grim.FX.Bolt DA_Spell_Ember 30 -1000 150 0 0 1500 0.15` — `Scripts/MagicFX/capture_bolt.ps1` 가 `slomo` 와 함께 쓴다. 정의 이름 뒤에 `@속성 태그`(예: `DA_Spell_Pactum@Element.Light`)를 붙이면 정의를 복사해 속성만 바꾼다 — 그 속성 마법이 아직 없을 때(Q192). `#서클`(예: `DA_Spell_Ember#3`)을 붙이면 서클만 바꾼 복사본으로 쏜다 — 서클 사다리(Q298, `CircleVisualScale`)를 같은 속성으로 견줄 때. |
| `Grim.FX.Spawn <마법 정의> <Muzzle\|Trail\|Impact\|Launch> <X> <Y> <Z> <요> [피치] [초] [이름=값 …]` | 시전 없이 연출 묶음의 Niagara 하나를 그 자리 · 방향(+Z)에 띄운다. 값은 사용자 변수(수 또는 `x,y,z`). 예: `Grim.FX.Spawn DA_Spell_Breeze Trail 30 -1000 120 0 0 0 ConeRange=1000 ConeHalfAngle=30` — 시전하면 조준 = 카메라라 `Grim.Cam` 옆 · 위 시점에서 쓸 수 없는 물줄기 · 미풍을 볼 때(`capture_bolt.ps1 -FxCmd`) |

생물은 서식 구역(수백 m)에 무리로 기록만 되어 있다가 **플레이어 60m 안**에 들어오면 나온다(설정 `Ecosystem.SpawnRadius`). 구역 한가운데에 서도 무리가 멀면 아무것도 안 보인다 — `Grim.Creature.Mark 1` 의 노란 기둥을 따라가거나 `Grim.Go <종>` 을 쓴다.

## 생물 데리고 다니기 · 보관함 · 거점 상자 (R38)

길들이기 명령(`Grim.Taming.*`)과 같은 꼴. 「로컬」 명령은 호스트 · 클라이언트 누구나 자기 콘솔에 치면 서버 RPC 로 적용된다.

| 명령 | 효과 |
|---|---|
| `Grim.Taming.StorageLearn [1/0] [지연초]` | (서버) 모든 플레이어가 생물 보관함을 배운다 · 잊는다. 스킬북으로 배우려면 `Grim.Items.Give Skillbook_Custodia 1` → 가방(L)에서 사용(또는 `Grim.Items.Eat Skillbook_Custodia`) |
| `Grim.Items.Give Solidus 200` | 솔 200 — 마법탑 마렌 「스킬북: 쿠스토디아 사기 (120 솔)」 시험 |
| `Grim.Taming.SpawnBox [거리cm] [지연초] [Host/Client]` | (서버) 그 플레이어 앞에 거점 생물 상자. 다가가 F 로 관리 화면 |
| `Grim.Taming.Storage <From> <To> [종 id\|*] [지연초]` | (로컬) 생물 옮기기 — 자리 `Party`(데리고 다님) · `Storage`(보관함) · `Box`(상자 안) · `Released`(풀어놓음). 예: `Grim.Taming.Storage Party Storage Jackalope` |
| `Grim.Taming.Box Open/Close [지연초]` | (로컬) 곁의 상자 관리 화면 |
| `Grim.Taming.StorageDump [지연초] [Local/Remote]` | 데리고 다님 · 보관함 · 상자 목록을 로그로(Remote = 서버가 본 원격 클라이언트) |
| `Grim.Taming.Grant [서클=3] [지연초]` | (서버) 모든 플레이어 서클을 올리고 파크툼을 가르친다. 서클이 오르면 데리고 다니는 수 · 보관함 칸이 오른다(1~2서클 3 · 8, 3서클 4 · 12, 5서클 5 · 16 — `[/Script/Grimoire.GrimCreatureStorageSettings]`) |

- 데리고 다니는 수가 가득일 때 파크툼이 맞으면 보관함 → 거점 상자 순으로 보내고, 둘 다 안 되면 계약이 걸리지 않는다(「더 데리고 다닐 수 없다」).
- 2인 확인: `powershell -File Scripts\Creatures\net_check_storage.ps1` → `NETCHECK_RESULT fail=0`.

## 길들이기 · 탑승

코드 `Source/Grimoire/Creatures/GrimTamingDebug.cpp`. 2인 확인 `Scripts/Creatures/net_check_taming.ps1`.

| 명령 | 효과 |
|---|---|
| `Grim.Taming.Cast <마법 에셋 이름> <종 id\|*> [누르는 초] [지연초]` | (로컬) 가장 가까운 야생 생물에 시전(예: 파크툼). 겨누는 시간은 콘솔 변수 `Grim.Taming.CastAimSeconds`(기본 0.6 · 0 = 돌자마자 쏘기 — 「홱 돌아 바로 쏘기」 재현) |
| `Grim.Taming.Act <Follow\|Wait\|Mount\|Feed\|Release\|Dismount\|Name> [종 id\|*] [이름] [지연초]` | (로컬) 내 생물에게 행동 |
| `Grim.Taming.Move <앞> <옆> <초> [지연초]` | (로컬) 이동 입력(탄 채 이동 시험) |
| `Grim.Taming.Loyalty <사건\|Set> [값] [종 id\|*] [지연초]` | (서버) 충성도 사건(`Fed` · `Starved` …) 또는 값 |
| `Grim.Taming.Hold <종 id\|*> [초=3] [지연초] [Client\|Host]` | (서버) 원격 클라이언트(Host 면 호스트)에게 가장 가까운 야생 생물을 몇 초 제자리에(이동만 끔 — 2인 점검에서 시전 직전 표적이 달아나지 않게) |
| `Grim.Taming.Place <종 id\|*> [거리cm] [지연초]` · `Grim.Taming.SpawnNearClient <종 id> [거리cm] [지연초]` | (서버) 원격 클라이언트를 야생 생물 앞에 · 원격 클라이언트 앞에 생물(앞이 맵 밖이면 좌우 · 뒤 · 가까운 거리로 다시 찾는다) |
| `Grim.Taming.AfterJoin <플레이어 수> <초> <명령 …>` | 플레이어가 그 수만큼 모이고 몇 초 뒤 명령 |
| `Grim.Taming.Dump [지연초]` | 이 프로세스에서 본 생물의 길들이기 상태 |
| `Grim.Taming.ForceRoll <0~1>` | (콘솔 변수) 포획 굴림 고정. 0 = 늘 성공, 0.999 = 거의 늘 실패, 음수 = 끔 |

## 젬냥 동행 (Q263 묶음 1)

코드 `Source/Grimoire/Companion/GrimCompanionDebug.cpp`, 설계 [젬냥 동행](../systems/companion#콘솔-·-확인). 2인 확인 `Scripts/Companion/net_check_gemew.ps1`. 「로컬」은 호스트 · 클라이언트 누구나 — 요청 RPC 로 서버에 간다. 서버 명령 뒤 `[All|Host|Client]` 로 누구의 젬냥인지.

| 명령 | 효과 |
|---|---|
| `Grim.Gemew.Meet [Follow\|Night] [All\|Host\|Client]` | (서버) 젬냥을 만난다 — 기본 바로 따라옴, `Night` 는 첫 밤 모닥불에 웅크림 |
| `Grim.Gemew.Act <Wait\|Follow\|Pet\|Interact\|Feed <아이템>\|Name <이름>>` | (로컬) 기다려 · 따라와 · 쓰다듬기 · F 와 같은 길 · 먹이 · 이름 |
| `Grim.Gemew.Gift` | (서버) 지금 선물 하나 물어 오기 |
| `Grim.Gemew.Hold <초> [Pet\|WaitOrFollow\|Feed\|Name]` · `Grim.Gemew.NameWindow [이름\|Later]` | (로컬) F 를 그만큼 누른 것처럼(짧게 = 쓰다듬기, 길게 = 동행 메뉴의 그 칸) · 이름 창 열기 / 정하기 / 나중에 |
| `Grim.Gemew.ForceMood <기분> [초]` | (서버) 기분을 붙잡음 — 결정 빛 색 보기 |
| `Grim.Gemew.Grid [길이m=60] [폭m=16] [높이cm=40]` · `Grim.Gemew.OwnerSpeed <cm/s\|Reset>` | (서버) 첫 플레이어 발밑부터 앞으로 격자 판을 깔고 그 위로(발 밀림 보기) · 첫 플레이어 걷기 속도를 바꿈(촬영 — 달리기 800) |
| `Grim.Gemew.Say <갈래>` · `Grim.Gemew.Mood <사건>` · `Grim.Gemew.Emote <Greet\|Startle\|Alert\|Sulk\|Shake\|Purr>` · `Grim.Gemew.Wet` | (서버) 대사 한 줄(쉬는 시간 무시) · 기분 사건 · 몸짓 · 물 자극 |
| `Grim.Gemew.Teleport` · `Grim.Gemew.MovePlayer <Host\|Client> <HostGemew\|ClientGemew> [거리]` | (서버) 젬냥을 주인 곁으로 · 플레이어를 어느 젬냥 앞에 |
| `Grim.Gemew.Dump` · `Grim.Gemew.Reload` | 젬냥 상태 · 자막 수 · 표 다시 읽기 |
| `Grim.Gemew.Cam <Front\|Side\|Back\|Q34\|Top\|Off> [거리] [높이] [FOV] [Track 0\|1]` | (로컬) 내 젬냥 기준 고정 카메라 — Track 1 이면 따라감(촬영) |
| `Grim.Gemew.GoTo <Water\|Campfire\|Harvest\|Bed> [거리]` · `Grim.Gemew.Ledge <높이cm> [앞cm]` · `Grim.Gemew.Fire [앞cm]` | (서버) 첫 플레이어를 연못 안 · 모닥불 · 채집점 · 침대 곁에 · 앞에 블록을 놓고 그 위로 · 앞에 불붙은 모닥불 |
| `Grim.Gemew.Cinematic <1\|0>` · `Grim.Gemew.Hide <1\|0>` | (로컬) 시네마틱 모드(컷신 자리 — 젬냥이 말하지 않음) · 이 기기에서 젬냥 숨김(비용 견줌) |

## 생물 · 생태계 (서버)

코드 `Source/Grimoire/Creatures/GrimCreatureDebug.cpp`. 2인 확인 `Scripts/Creatures/net_check_creatures.ps1`.

| 명령 | 효과 |
|---|---|
| `Grim.Creature.Spawn <종 id> [수] [지연초] [거리cm] [씨앗]` | 플레이어 앞에 생물(`Grim.Spawn` 의 스크립트용). 씨앗을 주면 같은 개체가 다시 나온다 |
| `Grim.Creature.Habitat <종 id> [상한=4] [지연초] [거리cm] [반크기cm]` | 플레이어 앞에 서식 구역 |
| `Grim.Creature.Damage <양> [지연초] [종 id\|*] [Element.*]` | 첫 플레이어가 쏜 마법 피해 |
| `Grim.Creature.Stimulus <Element.*> <세기> [지연초] [종 id\|*]` | 생물에 속성 자극 |
| `Grim.Creature.Kill [지연초] [종 id\|*]` | 첫 플레이어가 죽인 것으로(전리품 · 퀘스트 이벤트) |
| `Grim.Creature.Act <Wake\|Sing\|Guard\|Cry\|Rebury\|Stun\|Tame\|AfterRain> [종 id\|*] [지연초] [값]` | (서버) 종 행동([생물 행동](../spec/creature-behaviors)): 묻힌 것 깨움(비명) · 혼란 노래 · 방범 노래 · 울음 · 다시 묻힘 · 값 초 기절 · 첫 플레이어의 생물로 하고 기다리기(방범 장면) · 비 온 뒤(값 1 · 0, -1 = 날씨대로) |
| `Grim.Creature.Dump [지연초]` · `Grim.Creature.Eco [지연초]` | 본 생물 · 서식 구역 개체군을 로그로 |

### 거점 일꾼

코드 `Source/Grimoire/Creatures/Work/GrimWorkDebug.cpp` · `GrimWorkTrial.cpp`. 2인 확인 `Scripts/Creatures/net_check_work.ps1`. 설명은 [거점 일꾼](../systems/creature-work).

| 명령 | 효과 |
|---|---|
| `Grim.Work.Stage [종 …]` | (서버) 곁에 작은 거점(핵 · 생물 상자 · 밭 · 저장고)을 놓고 길들인 생물을 풀어놓는다 |
| `Grim.Work.Plant [작물] [자람 초]` | (서버) 빈 밭마다 심는다 |
| `Grim.Work.Set <일> <0\|1>` | 거점의 모든 일꾼에게 그 일을 켜고 끈다 |
| `Grim.Work.Dump` | 이 기기가 보는 일꾼과 밭을 로그로 |
| `Grim.Work.PathTrial [종] [길찾기 1\|0] [왕복 수]` | (서버) 길 시험 |

## 마법 · 조작

코드 `Source/Grimoire/Magic/GrimMagicDebug.cpp` · `GrimMagicGrowthDebug.cpp` · `GrimSpellInputDebug.cpp`. 2인 확인 `Scripts/Integration/net_check_delivery.ps1` · `net_check_controls.ps1` · `check_growth.ps1`.

| 명령 | 효과 |
|---|---|
| `Grim.Magic.Cast <마법 이름 일부> [대상 클래스\|None] [누르는 초] [지연초]` | (로컬) 대상 고정 조준으로 시전. 대상 OtherPlayer = 나 말고 가장 가까운 다른 플레이어(쿠라 — 2026-12-02) |
| `Grim.Magic.SyncAimView 0\|1`(콘솔 변수, 기본 1) | 원격 클라이언트가 마법 조준보다 먼저 지금 시선을 서버에 보낸다(`Server_SyncAimView`). 0 = 예전 동작 — 같은 바이너리 전후 확인용 |
| `Grim.Magic.Place <대상 클래스> <거리cm> [지연초]` | (서버) 원격 클라이언트 폰을 대상 앞에 두고 보게(호스트는 사선 밖으로 비킨다) |
| `Grim.Magic.Bring <대상 클래스> <거리cm> [지연초]` | (서버) 대상을 첫 플레이어 앞 거리만큼의 바닥 위로 옮김 — 지붕 있는 찍기 방에서 소환한 생물이 지붕 위에 놓일 때(`fx_showcase.py` 의 `cast_macula_creature`) |
| `Grim.Magic.DumpWands [지연초]` | 완드 부착 부모 · 소켓 · 손에서 떨어진 거리 |
| `Grim.Magic.CircleUp [강제 0\|1] [지연초]` | (로컬) 서클 승급(서클 표의 숙련도 자격 확인 — 모자라면 까닭 알림, 1 이면 무시) |
| `Grim.Magic.ReadSkillbook [지연초]` · `Grim.Magic.SpawnSkillbook <마법 이름 일부> [앞cm] [지연초]` | (로컬) 곁의 스킬북 읽기 · (서버) 플레이어마다 앞에 스킬북 |
| `Grim.Magic.AddXP <마법 이름 일부> <양> [지연초]` · `Grim.Magic.XPRate [배율]` | 숙련도 경험 더하기 · 서버 배율(`GlobalXPRate`) |
| `Grim.Magic.Proficiency [지연초]` | 서클 · 숙련도 · 승급 조건을 로그로 |
| `Grim.Magic.ReloadProficiency` | 숙련도 등급표 `ProficiencyGrades.csv` 다시 읽기 |
| `Grim.Magic.ReloadCircles` | 서클 표 `Circles.csv`(Q122 — 보정 · 해금 · 승급 자격) 다시 읽기 |
| `Grim.Input.Press <Basic\|Slot1~4\|Protego\|Dodge> [대상 클래스\|None] [누르는 초] [지연초] [횟수] [간격초]` | (로컬) 실제 입력과 같은 길로 누른다 |
| `Grim.Input.SlotSet <1부터> [지연초]` · `Grim.Input.Dump [지연초]` | 보이는 슬롯 세트 바꾸기 · 세트 · 입력 태그 · 연타 상태 로그 |

## 조준 (R17 · R24)

코드 `Source/Grimoire/Targeting/GrimTargetingDebug.cpp`.

| 명령 | 효과 |
|---|---|
| `Grim.Targeting.SoftLock <0\|1>` · `Grim.Targeting.Reference <Camera\|Movement>` | 소프트 락온 켜기(Q18) · 선정 기준 |
| `Grim.Targeting.Lock` | 고정 락온 토글(R3 · Caps Lock 과 같음) |
| `Grim.Targeting.Zoom <0\|1>` · `Grim.Targeting.ZoomToggle <0\|1>` | 줌인 조준 켜기 · 끄기, 방식(1 토글 · 0 누르는 동안) |
| `Grim.Targeting.Look <요> <피치>` | 시점 입력 한 번(고정 중 옆 대상 넘기기) |
| `Grim.Targeting.SpawnDummy [앞cm=800] [오른쪽cm=0] [Enemy\|Creature\|Object\|Ally]` | 로컬 폰 앞에 조준 더미(`AGrimTargetDummy`) |
| `Grim.Targeting.Dump` · `Grim.Targeting.DumpServer` · `Grim.Targeting.DumpAimingTags` | 로컬 조준 · 모든 컨트롤러 · `State.Aiming` 복제 로그 |
| `Grim.Targeting.Debug 1` | (콘솔 변수) 소프트 락온 후보 점수를 그린다 |

모든 명령 끝에 `[지연초]` 를 줄 수 있다(`Debug` 제외).

## 생존 · 시간

코드 `Source/Grimoire/Survival/GrimSurvivalDebug.cpp` · `Source/Grimoire/Environment/GrimTimeOfDaySubsystem.cpp`. 2인 확인 `Scripts/Survival/net_check_survival.ps1`.

| 명령 | 효과 |
|---|---|
| `grim.Survival.Sleep` · `grim.Survival.Wake` | 눕기(반경 안 침대가 있으면 그 침대 = 부활 지점) · 일어나기 |
| `grim.Survival.Down` · `grim.Survival.Revive` · `grim.Survival.Die` | 쓰러짐(`Status.Downed`) · 일으키기 · 바로 사망 → 마지막 침대(없으면 탑 기숙사 침대 가운데 무작위 — Q242, 탑 방이 없는 맵은 PlayerStart)에서 부활 |
| `grim.Survival.Health <값>` | HP 를 값으로(물약 · 쿠라 확인, 2026-11-30) |
| `grim.Survival.Bleed <n>` | 출혈 상처 n 개(Q295 — 상처 3까지), 0 = 모두 멎게(2026-12-02) |
| `grim.Survival.Fight` | 싸운 셈 — 공용 전투 상태가 전투 중이 된다(`State.InCombat` · 잠 거부 시험, Q338). 상대가 없으니 조용한 10초 뒤 끝나고 1분 동안 회복 ×1.5. 덤프 `Fight=` · `Rest=`(서버만) |
| `grim.Survival.Fatigue <값>` · `grim.Survival.EatRaw` · `grim.Survival.Sick <0 배탈\|1 감기\|2 열병>` · `grim.Survival.Cure` | 피곤함 · 날것 먹기(배탈 굴림) · 질병 걸기 · 모두 낫기 |
| `grim.Survival.SpawnBed [1 = 침낭]` | (서버) 앞 1.5m 에 침대 |
| `grim.Survival.Resist <더위> <추위>` | 시험용 저항 버프(장비 M4 전). `0 0` 이면 뗀다 |
| `grim.Survival.Dump` · `grim.Survival.At <초> <명령 …>` | 생존 상태 로그 · 몇 초 뒤 생존 명령(명령은 앞 `grim.Survival.` 를 뺀 이름) |
| `grim.Survival.ShowDebug 0/1` | (콘솔 변수) 왼쪽 위 생존 · 시간 디버그 표시 |
| `grim.Time.Set <시 0~24>` · `grim.Time.DayLength <분>` | 시각 · 하루 길이 |

## 날씨 · 상호작용

코드 `Source/Grimoire/Environment/GrimWeatherDebug.cpp` · `Source/Grimoire/Interaction/GrimInteractionDebug.cpp`. 2인 확인 `Scripts/Environment/net_check_weather.ps1` · `Scripts/Integration/net_check.ps1`.

| 명령 | 효과 |
|---|---|
| `Grim.Weather.Set <지역\|All> <날씨> [블렌드초] [지연초]` | (서버) 지역 날씨 — `Clear` · `Cloudy` · `Fog` · `Rain` · `Thunderstorm` · `Snow` · `Sandstorm`. 예: `Grim.Weather.Set Meadow Rain 0` |
| `Grim.Weather.Strike <지역> [지연초]` | (서버) 그 지역 플레이어 둘레에 낙뢰 하나 |
| `Grim.Weather.Dump [지연초]` · `Grim.Weather.Probe <X> <Y> <Z> [지연초]` | 지역 날씨 · 내 자리 / 그 자리의 기온 · 등급 · 비 · 지붕 로그 |
| `Grim.Interaction.Stimulus <Element> <세기> [지연초] [클래스 이름 일부]` | (서버) 모든 속성 사물에 자극 |
| `Grim.Interaction.Dump [지연초]` | 속성 사물 상태 · 불꽃 · 빛 로그 |
| `Grim.Interaction.ReloadReactions` | 반응 규칙표 `ElementalReactions.csv` 다시 읽기 |
| `Grim.Sky.SunRotationStep <도>` | (콘솔 변수) 해 · 달 빛을 돌리는 최소 각. 음수 = 액터 값, 0 = 매 프레임(성능 비교용) |
| `Grim.Sky.Set <속성> <값>` | 밤 화면 · 하늘 값을 실행 중에 바꿔 본다(이 프로세스에만, 저장 안 함). 환경 설정 속성(`NightExposureMinEV100` · `TwilightExposureMinEV100` · `NightSaturation` · `NightShadowSaturation` · `NightShadowsMax` · `Indoor*`)이면 거기에, 아니면 하늘 컨트롤러 속성(`MoonIntensity` · `MoonMinElevationDegrees` · `NightSkyLightIntensity` 등)에. 예: `Grim.Sky.Set NightExposureMinEV100 -1` — [환경 「밤 화면」](../systems/environment#밤-화면-q101-·-bug-008-2026-11-18) |
| `Grim.Sky.Aurora <-1\|0\|1>` | (콘솔 변수, 내 화면만) 오로라: −1 = 밤 · 구역대로, 0 = 끔, 1 = 밤이면 늘 켬 |
| `Grim.Sky.Night <-1\|밤 번호>` | (콘솔 변수, 내 화면만) 몇 번째 밤의 하늘로 볼까 — 달 모양 · 오로라. 4 = 보름, 8 = 그믐, 12 = 두 달 모두 보름 |
| `Grim.Sky.Dome <1\|0>` | (콘솔 변수, 내 화면만) 밤하늘 돔 켜기 · 끄기 — 비용 · 밝기를 견줄 때 |
| `Grim.Sky.Status` | 지금 밤하늘(밤 번호 · 달 모양 · 오로라 · 선 곳)을 로그에 |

## 아이템 · 요리

코드 `Source/Grimoire/Items/GrimItemDebug.cpp`. 2인 확인 `Scripts/Items/net_check_items.ps1` · `Scripts/Items/net_check_bag_doubleclick.ps1`(가방 더블클릭). 아이템 id 는 `Content/Grimoire/Data/Items.csv`.

| 명령 | 효과 |
|---|---|
| `Grim.Items.Give <id> [수]` · `Grim.Items.Spawn <id> [수]` | 가방에 넣기 · 폰 앞 1.5m 에 픽업 |
| `Grim.Items.SpawnOwned <id> <수> <Host\|Client\|Far> <우선 Host\|Client\|키> [초]` | (서버) 그 사람 앞 1.5 m(Far = 호스트 앞 20 m)에 우선권 붙은 픽업(Q280 — 기본 10초). 2인 점검용 |
| `Grim.Items.ExpireNow [더할 일]` | (서버) 안 주운 픽업 사라짐을 「지금 게임 일 + 더할 일」로 한 번 본다(Q284 — 예: `1.01` 이면 지금 땅에 있는 것이 사라진다). 덤프(`Grim.Items.Dump`)에 `prio=` · `expire=` · 땅의 픽업 합계 |
| `Grim.Items.PickUp` · `Grim.Items.Use <칸>` · `Grim.Items.Eat <id>` | 가장 가까운 픽업 줍기(F) · 칸 쓰기(먹기 · 읽기) · 그 아이템 첫 칸 쓰기 |
| `Grim.Items.Drop <칸> [수]` · `Grim.Items.DropId <id> [수]` · `Grim.Items.Move <칸> <칸>` · `Grim.Items.Clear` | 버리기 · 옮기기(합치기 · 바꾸기) · 비우기 |
| `Grim.Items.SpawnFire` · `Grim.Items.SpawnPot` · `Grim.Items.Pot` · `Grim.Items.Fire [세기]` | 모닥불 · 냄비 놓기, 곁 냄비에 재료 넣기(F), 가장 가까운 픽업에 불 자극(요리) |
| `Grim.Items.SpawnCauldron` · `Grim.Items.Water [세기]` | 가까운 모닥불 위에 연금 솥 놓기(Q231), 가장 가까운 연금 솥(6 m)에 물 자극 — 물이 찬다. 넣기는 `Grim.Items.Pot`, 상태는 `Grim.Items.Dump` 의 `cauldron … water=n` |
| `Grim.Items.Hunger <값>` | 배고픔을 값으로 |
| `Grim.Items.BagClick <칸> [횟수=1] [간격초=0.1]` | (로컬) 가방 화면을 열고 칸을 누른다 — 두 번 · 짧은 간격이면 더블클릭(바로 사용) |
| `Grim.Items.BagMouse <칸>` | (로컬) 열린 가방 칸에 슬레이트 더블클릭 입력(이동 · 누름 · 뗌 · 더블클릭 · 뗌)을 흘린다. 화면이 그려진 뒤에만 된다 |
| `Grim.Items.At <초> <하위 명령 …>` · `Grim.Items.Dump` | 몇 초 뒤 아이템 명령(`Give` · `Dump` …) · 가방 · 픽업 · 냄비 로그 |
| `Grim.Items.Reload` | 아이템 · 요리 표 다시 읽기 |

## 초원 꾸밈

코드 `Source/Grimoire/Dressing/GrimDressingDebug.cpp`. 2인 확인 `Scripts/Dressing/net_check_meadow.ps1`. 소품 id 는 `Content/Grimoire/Data/ReactiveProps.csv`, 채집점은 `HarvestNodes.csv` — [초원 꾸밈 구현](../systems/meadow-dressing).

| 명령 | 효과 |
|---|---|
| `Grim.Meadow Dump` | 이 프로세스(서버 · 클라이언트 각자)의 소품 · 셀 상태 — 처음과 다른 것만 한 줄씩 + 종류별 합계 · 도감 줄 수 |
| `Grim.Meadow Spawn <PropId> [앞 cm] [Host\|Client\|All]` | (서버) 플레이어 앞에 반응 소품. 음수면 뒤 |
| `Grim.Meadow SpawnCell <Kind> [앞 cm] [Host\|Client\|All]` | (서버) 플레이어마다 앞에 채집점 하나씩 든 셀 하나 |
| `Grim.Meadow Hit <Element> <세기> [반경 cm, 0 = 전부] [PropId]` | (서버) 플레이어 둘레 소품에 속성 자극. 예: `Grim.Meadow Hit Element.Wind 1 0 D01_WindCotton` |
| `Grim.Meadow Dawn` | (서버) 해 뜸 처리 — 아침에 되돌리는 소품(등잔). 자원은 아침이 아니라 게임 3일 뒤(아래 `Respawn`) |
| `Grim.Meadow RespawnDays <일>` | (서버) 자원 재생 게임 일수(Q153 — 기본 3, ini `ResourceRespawnGameDays`). 이번 실행만 · 이미 적힌 재생 시각은 그대로 |
| `Grim.Meadow Respawn [더할 일]` | (서버) 「지금 게임 일 + 더할 일」로 재생 검사 — 예: `Grim.Meadow Respawn 3.01` 이면 지금 거둔 자원이 다시 난다 |
| `Grim.Meadow Interact` | F 와 같다(가장 가까운 소품 · 채집점 — 클라이언트면 서버 RPC) |
| `Grim.Meadow Go <PropId\|Cell\|채집점 종류> [번째] [거리 cm] [Host\|Client\|All]` | (서버) 소품이 아니면 맵 셀의 그 종류 점(`D12_Herb` …)으로도. 그 소품 · 셀 첫 점을 바라보는 자리로 순간 이동(스크린숏). 다섯째 인자로 클라이언트만 · 모두(2인 점검 — 12-01 `Client` 더함) |
| `Grim.Meadow Reload` | 표 셋 다시 읽기(놓인 소품에 다시 입힌다) |
| `Grim.Journal` | 내 도감(임시 목록) |
| `Grim.Dressing.ForceRewardRoll <0~1 \| -1>` | (서버 · 콘솔 변수) 꾸밈 소품의 「하나 고르기」 보상 굴림을 그 값으로 고정 — 0 = 표의 첫 보상(금 간 항아리의 솔), 0.9 = 빈손. −1(기본) = 끔. 2인 점검 `net_check_gather.ps1` 이 쓴다 |

## 레벨 · 성장 트리 · UI

코드 `Source/Grimoire/Progression/GrimProgressionDebug.cpp` · `Source/Grimoire/UI/GrimUISubsystem.cpp`.

| 명령 | 효과 |
|---|---|
| `Grim.Level.AddXP <양> [출처: Debug\|Quest\|Hunt\|Craft\|Skillbook …] [지연초]` · `Grim.Level.Set <레벨> [지연초]` | 경험치 주기 · 레벨 정하기 |
| `Grim.Tree.Unlock <노드 id> [지연초]` · `Grim.Tree.Reset <트리 id> [지연초]` | 노드 찍기 · 트리 비우기(정화 의식, 비용 없이) |
| `Grim.Level.Dump [지연초]` | 레벨 · 경험 · 포인트 · 노드 · 보너스 어트리뷰트 로그 |
| `Grim.Level.Reload` · `Grim.Tree.Reload` | `LevelCurve.csv` · `SkillTreeNodes.csv` 다시 읽기 |
| `Grim.UI.HUD 0/1` · `Grim.UI.Grimoire [0\|1]` · `Grim.UI.GrimoireTab <0~3>` · `Grim.UI.SlotSet <세트>` · `Grim.UI.Level [0\|1]` | HUD 보이기 · 그리모어 화면 · 그리모어를 열고 탭 고르기(0 마법 · 1 성장 트리 · 2 도감 · 3 서클) · 단축 슬롯 세트 · 레벨 막대 단독 |

## 퀘스트 · 튜토리얼

코드 `Source/Grimoire/Quest/GrimQuestDebug.cpp`. 확인 `Scripts/Tutorial/check_tutorial.ps1`.

| 명령 | 효과 |
|---|---|
| `Grim.Quest.Run <명령> [인자 …]` | 바로 — `Dump` · `Talk <NPC>` · `Service <NPC> <서비스>` · `Teleport <태그\|NPC> [거리]` · `Stimulus <태그> <Element.X> [세기]` · `Start <퀘스트>` · `Skip [퀘스트]` · `Fail <퀘스트>` · `Event <이벤트 ID> [수]` |
| `Grim.Quest.At <초> <명령> [인자 …]` | 위 명령을 몇 초 뒤 |
| `Grim.Quest.Run SpawnNpc <NPC> [거리]` | (서버) 맵에 없는 마법탑 NPC 를 첫 플레이어 앞에 둔다 — 예: `SpawnNpc Librarian`(서고지기, Q317). 이미 있으면 그대로 |
| `Grim.Tower.Disc [번호]` | (서버) 마법탑 떠오르는 원판을 그 서는 곳으로 보낸다(0 = 지하 1층, 1 = 대홀, 2 = 9 m 회랑, 3 ~ 13 = 18 ~ 68 m, 14 = 등실). 인자 없으면 지금 상태를 로그로 — [마법탑 튜토리얼](../systems/tutorial#마법탑-구조-리디자인) |
| `Grim.Shop.SetSellSol <아이템> <솔>` · `Grim.Shop.Dump` | 이 프로세스의 아이템 표 팔 값 바꾸기(시험용 — 서버 · 클라이언트 둘 다에) · 각 플레이어의 솔 · 가방 · 오늘 판 수 · 상점 목록(Q318) |
| `Grim.Quest.Dump` | 플레이어별 퀘스트 진행 로그 |
| `Grim.Quest.Reload` | 퀘스트 · NPC · 대사 표 다시 읽기 |

### 사냥꾼 야영지 · 폐허 상자 (M6 갈래 Q)

코드 `Source/Grimoire/Factions/Hunters/GrimHunterCampDebug.cpp` · `Source/Grimoire/World/Ruins/GrimRuinChest.cpp`. 확인 `Scripts/Factions/net_check_hunters.ps1 -Set Camps`. 자세히는 [사냥꾼 — 야영지](../systems/hunters#camps) · [던전 — 폐허 상자](../systems/dungeon#ruin-chests).

| 명령 | 효과 |
|---|---|
| `Grim.Hunters.Camp.Dump` | 야영지마다 폄 · 잡힘 · 산 사냥꾼 · 가장 가까운 사람 · 다시 나올 때까지 |
| `Grim.Hunters.Camp.Go <이름> [남쪽 m=0] [all]` | (서버) 첫 플레이어(`all` = 모두)를 야영지로 |
| `Grim.Hunters.Camp.Unfold <이름>` · `Fold <이름>` · `Update` | (서버) 지금 펴기 · 접기 · 한 번 살피기 |
| `Grim.Hunters.Camp.Kill <이름> [플레이어 번호]` | (서버) 야영지 사냥꾼 모두 쓰러뜨림(그 플레이어가 친 것으로) |
| `Grim.Hunters.Camp.Reset [이름]` | (서버) 다 잡힘 기록 지우기 |
| `Grim.Hunters.Camp.Dressing [show]` | 각 화면: 꾸밈(천막 · 모닥불 · 연기)을 지금 살핌(`show` = 모두 띄움) |
| `Grim.Hunters.Camp.View <이름> [피치\|auto] [거리 m=0] [U V]` | (서버) 야영지에서 가장 가까운 길 위에 서서(거리 > 0 이면 야영지 가운데에서 그 m, U V 면 그 지도 자리에) 야영지를 바라봄(그림 `Scripts/Factions/shoot_camps.ps1`) |
| `Grim.Hunters.Camp.Probe <U> <V> [반경 m] [간격 m] [야영지 반지름 m] [길 m] [피할 U] [피할 V] [피할 m] [최대°] [최저 높이 m] [걸어 닿나 볼 곳 수]` | (서버) 야영지 자리 재기 — 땅 높이 · 고리 기울기 · 길 · 피할 곳까지 · 길에서 보이나, 평평한 순 15 줄 |
| `Grim.Hunters.Camp.Try <이름> <U> <V>` | 야영지를 이 판에서만 그 지도 자리로 옮겨 봄(꾸밈 · 표지) |
| `Grim.Hunters.Camp.Descent <목표 U> <목표 V> [최대°] [반경 m] [간격 m] [목표 m]` | (서버) 길에서 목표까지 그 기울기 아래로 걸어갈 수 있나 — 가장 짧은 줄 · 갈림 자리 · 칸 전부(`[CampDescentCell]`, 바닥 법선 Z 포함) · 걷기 한계. 칸 사이 높이 차만 보므로 바닥이 걷기 한계보다 가파른 줄이 나올 수 있다 |
| `Grim.Hunters.Camp.WatchFall [초=300]` | 지금 자리 기준 그 초 동안 10 m 아래로 떨어진 자리 · 직전 자리 · 2 초 발자취를 로그에(봇 `Fell` 자리 찾기) |
| `Grim.Hunters.Camp.Reach <야영지> [반경 m=300] [간격 m=3] [길 이름\|any]` | (서버) 야영지에서 그 길까지 걸어 닿나 — 바닥 비탈(44.77°) · 턱(45 cm)으로 퍼짐, 닿으면 칸 줄(`[CampReachCell]`), 못 닿으면 가장 좁은 틈 |
| `Grim.Hunters.Camp.Profile <U0> <V0> <U1> <V1> [간격 m]` | (서버) 지도 두 점 사이 땅 높이 |
| `Grim.Hunters.Camp.Walk <이름> [m/s=5] [반경 m=200] [플레이어 번호]` | (서버) 야영지를 펼쳐 둔 채 둘레 길을 걸어 들키나 본다(`[CampWalk]`) |
| `Grim.Ruins.Chests.Dump` · `Place` | 폐허 상자 일곱의 놓음 · 열림 · 자리 / (서버) 지금 놓기 |
| `Grim.Ruins.Chests.Go <줄\|ChestId> [거리 m=3] [방위°=180] [피치=-15]` | (서버) 첫 플레이어를 그 상자 옆(방위 0 북 · 90 동 · 180 남)에 세워 상자를 보게. 상자가 아직 없으면 땅을 쏘아 그 위에(못 찾으면 400 m 위에서 떨어짐) |

## 지형 · 개발 글씨

코드 `Source/Grimoire/World/GrimTerrainDebug.cpp` · `GrimDevLabel.cpp`. 확인 `Scripts/Terrain/check_openbeta.ps1` · `shoot_openbeta.ps1`.

| 명령 | 효과 |
|---|---|
| `Grim.Terrain.Teleport <X> <Y> [지연초]` | 로컬 플레이어를 그 XY 의 땅 위로 |
| `Grim.Terrain.ViewFrom <X> <Y> <Z> <Yaw> <Pitch> [지연초] [스크린숏 이름]` | 그 카메라로 보고, 이름을 주면 4초 뒤 `Saved/TerrainCheck/<이름>.png` |
| `Grim.Terrain.Walk <지연초> <걷는초> [Yaw]` · `Grim.Terrain.Probe [지연초]` | 걸려 보고 처음 · 끝 위치 로그 · 땅 높이 · 프록시 수 · 시간 · 날씨 로그 |
| `Grim.DevLabels 0/1` · `Grim.DevLabels.MaxDistance <cm>` | (콘솔 변수) 떠 있는 개발 글씨 보이기 · 숨기는 거리(0 = 액터 값 250 m) |
| `Grim.Zones Where` · `Dump` · `Reset` · `Show <구역> [1/0]` · `Reload` | 구역 이름 표시(Q130): 지금 자리의 구역 · (서버) 본 구역 · (서버) 본 구역을 잊어 「처음」 배너 다시 보기 · 배너만 띄우기 · 구역 표 다시 읽기. 지연은 `Grim.Zones.At <초> <명령…>` — [구역 이름 표시 — 콘솔](../systems/world-zones#콘솔-개발-빌드) |
| `Grim.Map Where` · `Reveal [m]` · `RevealAll` · `Reset` · `Pin <U> <V>` · `Creatures 0/1` · `Zoom <단계>` · `North 1/0` · `Floor <실내> <층>` · `Span <m>` · `Spawn <Kind> <앞 m> [오른쪽 m] [이름]` · `Reload`, `Grim.UI.Map [0/1]` | 지도 · 미니맵(Q167 ~ Q169): 지도 좌표 · 실내 층 · 가 본 곳 · 아이콘 수, (서버) 둘레 · 전부 밝히기 · 잊기, 내 핀, 마법 생물 표시(시험) 끄기, 미니맵 줌 · 북쪽 고정, 큰 지도 층 지도 · 범위, 로컬 시험 표식(적 아이콘), 큰 지도 열기 — [지도 · 미니맵 구현 — 콘솔](../systems/map-minimap) |
| `Grim.Online.Settings [0/1]` | 설정 화면을 연다(0 = 설정 탭, 1 = 크레딧 확인 탭). 메인 메뉴가 떠 있으면 그 설정, 아니면 Esc 메뉴의 설정 |
| `Grim.DevLabels.Sections 0/1` | (콘솔 변수) 하늘에 떠 있는 **구역 이름**(레벨 디자인 2차 — 「마탑 곶」「봉화 언덕」 …)만 끄고 켜기. 기본 1. `Grim.DevLabels 0` 이면 이것도 숨는다. `MaxDistance` 덮어쓰기를 받지 않는다(구역 이름 4.5 km · 마탑 구간 소구역 이름 1.6 km 까지 보임). 출시 빌드는 늘 숨김 — [지형 — 하늘 구역 이름](../systems/terrain#하늘-구역-이름-레벨-디자인-2차) |

## 세이브 · 접속 · 성능

전체 표는 각 문서에 있다.

- 세이브 `Grim.Save.Now` · `Load` · `Dump` · `Delete` · `At` · `AtLogins` · `Quit` · `SetAttr` — [월드 · 멀티 — 세이브 콘솔](../systems/world-multiplayer#콘솔-서버-·-호스트-프로세스).
- 접속 · 메뉴 `Grim.Online.Host` · `Solo` · `Join` · `Cancel` · `FindLAN` · `JoinLAN` · `Leave` · `Quit` · `Name` · `Slots` · `Status` · `Invite` · `Pause` · `When` — [월드 · 멀티 — 콘솔](../systems/world-multiplayer#세션-·-접속-·-메뉴-m3-갈래-j).
- 던전 `Grim.Dungeon.Go [all|host|guests]`(입구 문 앞으로) · `Enter` · `Leave` · `Dump` · `Test <번>` — [던전](../systems/dungeon#console).
- 성능 `Grim.Perf.Goto` · `Sample` · `Net` — [성능 측정 방법](./perf-measure#콘솔-명령-개발-빌드).

## 캐릭터 외형

[커스터마이징](../spec/customization) (R39) 확인용. 코드는 `Source/Grimoire/Appearance/`, 표는 `Content/Grimoire/Data/Appearance/*.csv`.

| 명령 | 어디서 | 효과 |
|---|---|---|
| `GrimCreator` | 누구나(자기 콘솔) | 캐릭터 생성 화면을 연다. 고르는 동안은 내 화면에만 보이고, 「확인」하면 서버가 검사해 모두에게 보인다. Esc · 「취소」 = 되돌림 |
| `GrimAppearanceRandom [씨앗]` | 누구나 | 친 사람 외형을 무작위 견습생 한 벌로(서버). 씨앗을 주면 늘 같은 한 벌 |
| `Grim.Appearance.Lineup <규칙> [수=5] [씨앗=1]` | 서버 | 첫 플레이어 5m 앞에 규칙대로 사람을 줄 세운다. 인자 없이 치면 규칙 목록. 예: `Grim.Appearance.Lineup Tower_Examiner 3` |
| `Grim.Appearance.Turn <규칙> [씨앗=1] [애님 경로\|-] [멈출 초] [간격 cm]` | 서버 | 같은 사람 넷을 앞 · 3/4 · 옆 · 뒤로 세우고 애님 한 순간에 멈춘다(옷 확인). 규칙에 `None` 이면 치우기만 |
| `Grim.Book.Origin <출신>` | 이 화면 | 보이는 그리모리를 모두 그 출신(`Grimoires.csv` 의 행 이름: `Tower` · `Hunter`)의 책으로 바꾼다 |
| `Grim.Appearance.Randomize [씨앗]` | 서버 | 모든 플레이어 외형을 무작위로(씨앗 + 순번) |
| `Grim.Appearance.Dump` | 아무 데나 | 외형마다 열쇠(플레이어 이름 · 규칙#씨앗) · 해시 · 조각 수 · 고리 수를 로그(`LogGrimAppearance`)에 |
| `Grim.Appearance.Reload` | 아무 데나 | 외형 CSV 를 다시 읽고 월드의 외형을 다시 조립한다 — 자리 표시 오프셋을 고치며 볼 때 |
| `Grim.Appearance.CreatorFocus <Face\|Body>` | 자기 화면 | 열린 생성 화면의 카메라를 얼굴 가까이 · 전신으로(칸을 누른 것과 같다 — Q102) |
| `Grim.Appearance.CreatorOrbit <도> [내려다보는 도]` | 자기 화면 | 열린 생성 화면의 카메라를 정면에서 돌린다(마우스 끌기와 같다). 예: `Grim.Appearance.CreatorOrbit 45 -5` |

- 규칙: `Player_Start`(플레이어 시작) · `Tower_Apprentice` · `Tower_Instructor` · `Tower_Librarian` · `Tower_Examiner`.
- 서클 고리는 스톨 오른쪽 띠의 놋쇠 고리 — 서클이 오르면 하나씩 는다. 수염 · 모자 · 어깨 망토는 아직 엔진 기본 도형이다.
- 2인 복제 확인: `powershell -File Scripts\Character\net_check_appearance.ps1 [-Start 35]` → 끝에 `PASS` / `FAIL`. 다른 에디터가 여럿 떠 있어 맵이 늦게 뜨면 `-Start 90`.

## 테스트

`Grimoire.Cheat.Super`(`Source/Grimoire/Core/Cheats/Tests/GrimCheatTests.cpp`) — 켜면 최대로 고정(비용 · 감소 뒤에도), 상태 태그 해제, MaxHealth 변화 추종, 끄면 최대에서 감소 재개.

`Grimoire.Appearance.*`(`Source/Grimoire/Appearance/Tests/GrimAppearanceTests.cpp`) — 표 읽기, 저장 · 복제 직렬화 왕복, NPC 씨앗 결정성, 서버 검사(Sanitize), 조립(고리 수 · 미리보기 · 체형).

```powershell
# 에디터 없이 전체 자동화 테스트
& "C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe" "$PWD\Grimoire.uproject" -ExecCmds="Automation RunTests Grimoire; Quit" -unattended -nopause -nosplash -NullRHI -log
```
