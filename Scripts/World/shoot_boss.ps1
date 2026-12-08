# 유적 수호자(보스) 화면 확인 — docs/qa/dungeon.md QA-DGN-020 · 023 · 025 · 027. 단독 게임 하나로 L_M1_Sandbox 를 열어
# 던전(OldRuin_Sandbox)에 들어가 보스를 고정 카메라(Grim.Boss.Cam)로 찍는다: 잠듦 · 다리 세기(옆 · 앞 · 뒤 · 위) · 뿔 빛(평소 · 지침 · 성남) ·
# 공격 셋의 예고(판단을 멈추고 Grim.Boss.Attack) · 진짜 돌진(찢어짐 보기) · 체력 막대 · 3서클 파크툼 · 쓰러짐.
#
#   powershell -File Scripts\World\shoot_boss.ps1              # 창 없이(-RenderOffscreen)
#   powershell -File Scripts\World\shoot_boss.ps1 -Windowed    # 창을 띄워(오프스크린에서 UI 가 안 찍히면)
#   powershell -File Scripts\World\shoot_boss.ps1 -Set ring   # 예고 고리(Q444) — 머리 위 호박색 · 붉은 두 겹
#   powershell -File Scripts\World\shoot_boss.ps1 -Set telegraph,exposure   # 붉은 예고(어두운 방 · 밝은 효과 위 · 바깥 낮)와 자동 노출 전후(Q437 다 · 라)
#   powershell -File Scripts\World\shoot_boss.ps1 -Set check2   # 노출 셋(옛 고정 · 엔진 · 자동 + 상한)과 호박색 고리를 바깥 밤 · 수호자 방에서
#
# 그림은 Saved\QA\boss\<이름>.jpg, 로그는 Saved\QA\boss.log. 판정은 사람이(그림을 열어) 하고, 로그의 [Server] 공격 · 서클 줄을 함께 본다.
param(
	[string]$Map = "/Game/Grimoire/Maps/L_M1_Sandbox",
	[double]$Start = 40,
	[int]$ResX = 1600,
	[int]$ResY = 900,
	[switch]$Windowed,
	[int]$RunSeconds = 360,
	[string[]]$Set = @("all")
)
. "$PSScriptRoot\..\QA\unreal_gate.ps1"

$UE = "C:\Program Files\Epic Games\UE_5.8"
$Exe = "$UE\Engine\Binaries\Win64\UnrealEditor-Cmd.exe"
$Root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$Project = Join-Path $Root "Grimoire.uproject"
$OutDir = Join-Path $Root "Saved\QA\boss"
$ShotRoot = Join-Path $Root "Saved\Screenshots"
New-Item -ItemType Directory -Force $OutDir | Out-Null
$Log = Join-Path $Root "Saved\QA\boss.log"
Remove-Item $Log -ErrorAction SilentlyContinue
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8

# 차례표: @(앞 일과의 간격(초), 명령) — 명령이 "SHOT <이름>" 이면 그때 찍는다(UI 까지)
$AllSteps = @(
	@(0, "GrimSuperCheat 1"),
	@(1, "Grim.Dungeon.Enter"),
	@(9, "Grim.Boss.Go"),
	@(1, "Grim.Boss.Hold 1"),
	# 잠듦 — 선 채 잠든 몸, 뿔 빛(Q435 를 기다리는 동안 기본 그대로)
	@(1, "Grim.Boss.Cam 1100 25 300 200 55"),
	@(3, "SHOT boss-sleep"),
	@(1, "Grim.Boss.Cam 350 35 60 horn 45"),
	@(2, "SHOT boss-sleep-horn"),
	# 들어선 자리의 플레이어 카메라(빛의 문 원판 너머로 보지 않는가) · 임시 방 자동 노출 견주기(고정 EV — 표의 ArenaMinExposure · ArenaMaxExposure 를 고른다. 끝나면 표 값으로)
	@(0.5, "Grim.Boss.Cam"),
	@(2, "SHOT boss-entry"),
	@(0.5, "Grim.Boss.Cam 1100 25 300 200 55"),
	@(0, "Grim.Boss.Exposure 0"),
	@(3, "SHOT boss-ev0"),
	@(0, "Grim.Boss.Exposure 1"),
	@(3, "SHOT boss-ev1"),
	@(0, "Grim.Boss.Exposure 2"),
	@(3, "SHOT boss-ev2"),
	@(0, "Grim.Boss.Exposure 3"),
	@(3, "SHOT boss-ev3"),
	@(0, "Grim.Boss.Exposure 4"),
	@(3, "SHOT boss-ev4"),
	@(0, "Grim.Boss.Exposure -1 0"),
	@(3, "SHOT boss-ev-table"),
	# 깨워서 준비(서 있음)에서 판단을 멈춘다
	@(1, "Grim.Boss.Hold 0"),
	@(0.2, "Grim.Boss.Wake"),
	@(2.6, "Grim.Boss.Hold 1"),
	@(0.5, "Grim.Boss.Dump"),
	# 다리 세기 — 옆 · 앞 · 뒤 · 위(뿔 1 · 다리 4 · 귀 2 · 꼬리 1)
	@(0, "Grim.Boss.Cam 1100 90 200 220 55"),
	@(2, "SHOT boss-limbs-side"),
	@(1, "Grim.Boss.Cam 1100 0 200 220 55"),
	@(2, "SHOT boss-limbs-front"),
	@(1, "Grim.Boss.Cam 1100 180 200 220 55"),
	@(2, "SHOT boss-limbs-back"),
	@(1, "Grim.Boss.Cam 500 45 1000 150 60"),
	@(2, "SHOT boss-limbs-top"),
	# 뿔 빛 — 평소 · 지침(청백색, 고개 숙임) — 입이 빛나지 않는가
	@(1, "Grim.Boss.Cam 350 35 40 horn 45"),
	@(2, "SHOT boss-glow-ready"),
	@(1, "Grim.Boss.Tire"),
	@(1.5, "Grim.Boss.Cam 350 35 40 horn 45"),
	@(0.7, "SHOT boss-glow-tired"),
	@(0.5, "Grim.Boss.Cam 320 5 -30 horn 50"),
	@(0.7, "SHOT boss-glow-tired-front"),
	# 공격 예고(판단을 멈춘 채 — 맞지 않고 움직이지 않는다). 뒤 옆 높이에서 보스와 노린 사람을 함께
	@(1, "Grim.Boss.Cam 1500 150 900 150 70 600"),
	@(1, "Grim.Boss.Attack Beam"),
	@(0.6, "SHOT boss-beam-windup"),
	@(1, "Grim.Boss.Attack Beam"),
	@(1.6, "SHOT boss-beam-active"),
	@(1, "Grim.Boss.Attack Charge"),
	@(1.0, "SHOT boss-charge-windup"),
	@(1, "Grim.Boss.Attack Stomp"),
	@(1.0, "SHOT boss-stomp-windup"),
	@(1, "Grim.Boss.Attack Stomp"),
	@(1.7, "SHOT boss-stomp-pillar"),
	# 진짜 돌진 — 달리는 몸(엉덩이 위 찢어짐 · 뒷다리 늘어남 — 다듬을 것 19). 돌진 길 가운데의 옆에서
	@(1, "Grim.Boss.Hold 0"),
	@(0, "Grim.Boss.Cam 1000 90 250 200 60 700"),
	@(0.5, "Grim.Boss.Attack Charge"),
	@(1.75, "SHOT boss-charge-run1"),
	@(0.2, "SHOT boss-charge-run2"),
	@(0.2, "SHOT boss-charge-run3"),
	@(3, "Grim.Boss.Hold 1"),
	@(0, "Grim.Boss.Reset"),
	@(1, "Grim.Boss.Go"),
	@(1, "Grim.Boss.Dump"),
	@(0, "Grim.Boss.Hold 0"),
	@(0.2, "Grim.Boss.Wake"),
	@(2.6, "Grim.Boss.Hold 1"),
	# 체력 막대 — 플레이어 카메라
	@(0.3, "Grim.Boss.Cam"),
	@(2, "SHOT boss-bar"),
	# 성남 — 체력 반 아래(막대 색 · 뿔 빛)
	@(1, "Grim.Boss.Damage 800"),
	@(1.5, "SHOT boss-bar-enraged"),
	@(0.5, "Grim.Boss.Cam 350 35 40 horn 45"),
	@(2, "SHOT boss-glow-enraged"),
	# 3서클 파크툼(QA-DGN-025) — 굴리지 않고 「서클이 너무 모자람」
	@(1, "Grim.Boss.Cam"),
	@(0, "Grim.Taming.Grant 3"),
	@(3, "Grim.Taming.Cast DA_Spell_Pactum Unicorn"),
	@(1.5, "SHOT boss-pactum"),
	# 쓰러짐
	@(2, "Grim.Boss.Kill"),
	@(0.5, "Grim.Boss.Cam 1300 40 400 100 55"),
	@(3.5, "SHOT boss-dead"),
	@(0.5, "Grim.Boss.Dump")
)

# 붉은 예고(Q437 다) — 판단을 멈춘 채 공격마다 차오름 반쯤 · 거의 다 · 맞는 순간. 어두운 방 → 플레이어 눈높이 → 빛의 문 → 바깥 낮(보스를 호스트 앞에 새로)
$TelegraphSteps = @(
	@(0, "GrimSuperCheat 1"),
	@(0, "grim.Time.Set 12"),
	@(1, "Grim.Dungeon.Enter"),
	@(9, "Grim.Boss.Go"),
	@(1, "Grim.Boss.Hold 0"),
	@(0.2, "Grim.Boss.Wake"),
	@(2.6, "Grim.Boss.Hold 1"),
	@(0.5, "Grim.Boss.Cam 1500 150 900 150 70 600"),
	@(1, "Grim.Boss.Attack Beam"),
	@(0.5, "SHOT tg-dark-beam-50"),
	@(1.5, "Grim.Boss.Attack Beam"),
	@(0.92, "SHOT tg-dark-beam-92"),
	@(1.5, "Grim.Boss.Attack Beam"),
	@(1.5, "SHOT tg-dark-beam-active"),
	@(1.5, "Grim.Boss.Attack Charge"),
	@(0.75, "SHOT tg-dark-charge-50"),
	@(1.5, "Grim.Boss.Attack Stomp"),
	@(0.8, "SHOT tg-dark-stomp-50"),
	@(1.5, "Grim.Boss.Attack Stomp"),
	@(1.72, "SHOT tg-dark-stomp-pillar"),
	@(0.3, "SHOT tg-dark-stomp-pillar2"),
	# 플레이어 카메라(실제로 보이는 크기)
	@(1.5, "Grim.Boss.Cam"),
	@(0.5, "Grim.Boss.Attack Charge"),
	@(0.9, "SHOT tg-player-charge"),
	@(1.5, "Grim.Boss.Attack Beam"),
	@(0.6, "SHOT tg-player-beam"),
	@(1.5, "Grim.Boss.Attack Stomp"),
	@(0.9, "SHOT tg-player-stomp"),
	# 빛의 문(옛 그림의 「흰 공」) — 보스 앞쪽 끝을 등 뒤에서
	@(1.5, "Grim.Boss.Cam 700 180 250 200 60 1250"),
	@(1.5, "SHOT tg-gate"),
	# 바깥 낮 — 던전을 나와 호스트 앞 15 m 에 보스를 새로(집이 그 자리)
	@(0.5, "Grim.Boss.Cam"),
	@(0, "Grim.Dungeon.Leave"),
	@(6, "Grim.Boss.Respawn here"),
	@(1, "Grim.Boss.Hold 0"),
	@(0.2, "Grim.Boss.Wake"),
	@(2.6, "Grim.Boss.Hold 1"),
	@(0.5, "Grim.Boss.Cam 1500 150 900 150 70 600"),
	@(1, "Grim.Boss.Attack Beam"),
	@(0.5, "SHOT tg-day-beam-50"),
	@(1.5, "Grim.Boss.Attack Charge"),
	@(0.75, "SHOT tg-day-charge-50"),
	@(1.5, "Grim.Boss.Attack Stomp"),
	@(0.8, "SHOT tg-day-stomp-50"),
	@(1.5, "Grim.Boss.Attack Stomp"),
	@(1.72, "SHOT tg-day-stomp-pillar"),
	@(1.5, "Grim.Boss.Cam 1100 90 200 220 55"),
	@(1.5, "SHOT tg-day-limbs-side")
)

# 예고 고리(Q444) — 공격을 받을 사람 머리 둘레. 바깥 낮(보스를 호스트 앞 15 m 에 새로) 앞 · 플레이어 카메라, 수호자 공격 때 저절로 뜨는 붉은 두 겹
$RingSteps = @(
	@(0, "GrimSuperCheat 1"),
	@(0, "grim.Time.Set 12"),
	@(1, "Grim.Boss.Respawn here"),
	@(1, "Grim.Boss.Hold 1"),
	# 플레이어를 보스 쪽(조금 옆)에서 4.5 m, 머리 높이(보스 앞 15 m = 플레이어 자리. 각 20 은 플레이어 뒤 건물 속이었다)
	@(0.5, "Grim.Boss.Cam 450 160 200 170 50 1500"),
	@(1, "Grim.Threat.Ring Blockable 1.5"),
	@(0.2, "SHOT ring-day-block-start"),
	@(1.0, "SHOT ring-day-block-end"),
	@(1, "Grim.Threat.Ring Dodge 1.5"),
	@(0.2, "SHOT ring-day-dodge-start"),
	@(1.0, "SHOT ring-day-dodge-end"),
	# 플레이어 카메라(실제로 보이는 크기)
	@(0.5, "Grim.Boss.Cam"),
	@(0.5, "Grim.Threat.Ring Blockable 1.5"),
	@(0.6, "SHOT ring-player-block"),
	@(1, "Grim.Threat.Ring Dodge 1.5"),
	@(0.6, "SHOT ring-player-dodge"),
	# 수호자 공격 — 고리가 저절로(붉은 두 겹) + 땅의 붉은 원
	@(1, "Grim.Boss.Hold 0"),
	@(0.2, "Grim.Boss.Wake"),
	@(2.6, "Grim.Boss.Hold 1"),
	@(0.5, "Grim.Boss.Attack Stomp"),
	@(0.8, "SHOT ring-player-boss-stomp"),
	@(1.5, "Grim.Boss.Cam 450 160 200 170 50 1500"),
	@(0.5, "Grim.Boss.Attack Stomp"),
	@(0.8, "SHOT ring-day-boss-stomp")
)

# 임시 방 자동 노출 전후(Q437 라) — 같은 카메라에서 옛 고정(-1 ~ 0)과 표 값(-99 = 엔진에 맡김). 잠듦 · 넓게 · 빛줄기 · 빛기둥 · 들어선 자리
$ExposureSteps = @(
	@(0, "GrimSuperCheat 1"),
	@(1, "Grim.Dungeon.Enter"),
	@(9, "Grim.Boss.Go"),
	@(1, "Grim.Boss.Hold 1"),
	@(0.5, "Grim.Boss.Cam"),
	@(0, "Grim.Boss.Exposure -1 0"),
	@(4, "SHOT ex-before-entry"),
	@(0, "Grim.Boss.Exposure -99 -99"),
	@(5, "SHOT ex-after-entry"),
	@(0.5, "Grim.Boss.Cam 1100 25 300 200 55"),
	@(0, "Grim.Boss.Exposure -1 0"),
	@(4, "SHOT ex-before-wide"),
	@(0, "Grim.Boss.Exposure -99 -99"),
	@(5, "SHOT ex-after-wide"),
	@(0, "Grim.Boss.Hold 0"),
	@(0.2, "Grim.Boss.Wake"),
	@(2.6, "Grim.Boss.Hold 1"),
	@(0.5, "Grim.Boss.Cam 1500 150 900 150 70 600"),
	@(0, "Grim.Boss.Exposure -1 0"),
	@(4, "Grim.Boss.Attack Beam"),
	@(1.5, "SHOT ex-before-beam"),
	@(0, "Grim.Boss.Exposure -99 -99"),
	@(5, "Grim.Boss.Attack Beam"),
	@(1.5, "SHOT ex-after-beam"),
	@(0, "Grim.Boss.Exposure -1 0"),
	@(4, "Grim.Boss.Attack Stomp"),
	@(1.72, "SHOT ex-before-pillar"),
	@(0, "Grim.Boss.Exposure -99 -99"),
	@(5, "Grim.Boss.Attack Stomp"),
	@(1.72, "SHOT ex-after-pillar"),
	@(1, "Grim.Boss.Cam 1500 150 900 150 70 600")
)

# 다시 보기(12-07 메인 확인) — 노출 셋(옛 고정 -1 ~ 0 · 엔진에 맡김 -99 · 하한만 -1 = 자동 + 상한)과 호박색 고리를 어두운 곳(바깥 밤 · 수호자 방)에서.
# 바깥 밤을 먼저 찍는다(던전에 들어간 뒤에는 바깥이 그려지지 않는다)
$Check2Steps = @(
	@(0, "GrimSuperCheat 1"),
	@(0, "grim.Time.Set 23"),
	@(4, "Grim.Threat.Ring Blockable 1.5"),
	@(0.6, "SHOT rc-night-block"),
	@(1, "Grim.Threat.Ring Dodge 1.5"),
	@(0.6, "SHOT rc-night-dodge"),
	@(1, "grim.Time.Set 12"),
	@(1, "Grim.Dungeon.Enter"),
	@(9, "Grim.Boss.Go"),
	@(1, "Grim.Boss.Hold 1"),
	@(0.5, "Grim.Boss.Cam"),
	@(0, "Grim.Boss.Exposure -1 0"),
	@(4, "SHOT x3-fixed-entry"),
	@(0, "Grim.Boss.Exposure -99 -99"),
	@(5, "SHOT x3-auto-entry"),
	@(0.5, "Grim.Threat.Ring Blockable 1.5"),
	@(0.6, "SHOT rc-room-auto-block"),
	@(1, "Grim.Threat.Ring Dodge 1.5"),
	@(0.6, "SHOT rc-room-auto-dodge"),
	@(0, "Grim.Boss.Exposure -1 -99"),
	@(5, "SHOT x3-cap-entry"),
	@(0.5, "Grim.Threat.Ring Blockable 1.5"),
	@(0.6, "SHOT rc-room-cap-block"),
	@(1, "Grim.Threat.Ring Dodge 1.5"),
	@(0.6, "SHOT rc-room-cap-dodge"),
	@(0.5, "Grim.Boss.Cam 1100 25 300 200 55"),
	@(0, "Grim.Boss.Exposure -1 0"),
	@(4, "SHOT x3-fixed-wide"),
	@(0, "Grim.Boss.Exposure -99 -99"),
	@(5, "SHOT x3-auto-wide"),
	@(0, "Grim.Boss.Exposure -1 -99"),
	@(5, "SHOT x3-cap-wide"),
	@(0, "Grim.Boss.Hold 0"),
	@(0.2, "Grim.Boss.Wake"),
	@(2.6, "Grim.Boss.Hold 1"),
	@(0.5, "Grim.Boss.Cam 1500 150 900 150 70 600"),
	@(0, "Grim.Boss.Exposure -1 0"),
	@(4, "Grim.Boss.Attack Stomp"),
	@(1.72, "SHOT x3-fixed-pillar"),
	@(0, "Grim.Boss.Exposure -99 -99"),
	@(5, "Grim.Boss.Attack Stomp"),
	@(1.72, "SHOT x3-auto-pillar"),
	@(0, "Grim.Boss.Exposure -1 -99"),
	@(5, "Grim.Boss.Attack Stomp"),
	@(1.72, "SHOT x3-cap-pillar"),
	@(0, "Grim.Boss.Exposure -1 0"),
	@(4, "Grim.Boss.Attack Beam"),
	@(1.5, "SHOT x3-fixed-beam"),
	@(0, "Grim.Boss.Exposure -99 -99"),
	@(5, "Grim.Boss.Attack Beam"),
	@(1.5, "SHOT x3-auto-beam"),
	@(0, "Grim.Boss.Exposure -1 -99"),
	@(5, "Grim.Boss.Attack Beam"),
	@(1.5, "SHOT x3-cap-beam"),
	@(1, "Grim.Boss.Cam 1500 150 900 150 70 600")
)

# 호박색 견주기(12-07 — G 0.42 는 밤 · 방에서 노랑으로 보였다). 같은 곳에서 G 0.42 · 0.30 · 0.22 와 붉은 두 겹을 차례로. 낮 · 밤 바깥 → 수호자 방
$RingColorPlace = {
	param([string]$Place)
	@(
		@(0.5, "Grim.Threat.Ring Blockable 1.5 1 0.42 0.04"),
		@(0.6, "SHOT rcol-$Place-g42"),
		@(1, "Grim.Threat.Ring Blockable 1.5 1 0.30 0.03"),
		@(0.6, "SHOT rcol-$Place-g30"),
		@(1, "Grim.Threat.Ring Blockable 1.5 1 0.22 0.02"),
		@(0.6, "SHOT rcol-$Place-g22"),
		@(1, "Grim.Threat.Ring Dodge 1.5"),
		@(0.6, "SHOT rcol-$Place-dodge")
	)
}
$RingColorSteps = @(@(0, "GrimSuperCheat 1"), @(0, "grim.Time.Set 12"), @(3, "stat none"))
$RingColorSteps += & $RingColorPlace "day"
$RingColorSteps += @(@(1, "grim.Time.Set 23"), @(4, "stat none"))
$RingColorSteps += & $RingColorPlace "night"
$RingColorSteps += @(@(1, "grim.Time.Set 12"), @(1, "Grim.Dungeon.Enter"), @(9, "Grim.Boss.Go"), @(1, "Grim.Boss.Hold 1"), @(0.5, "Grim.Boss.Cam"), @(0, "Grim.Boss.Exposure -1 -99"), @(5, "Grim.Boss.Cam"))
$RingColorSteps += & $RingColorPlace "room"

$Set = @($Set | ForEach-Object { $_ -split "," })
$Steps = @()
if ($Set -contains "all") { $Steps += $AllSteps }
# 노출은 맨 앞 — 예고 · 고리 묶음이 보스를 바깥(호스트 앞)에 새로 놓으면 던전 안에서는 바깥이 그려지지 않아 까맣다(12-07)
if ($Set -contains "exposure") { $Steps += $ExposureSteps }
if ($Set -contains "telegraph") { $Steps += $TelegraphSteps }
if ($Set -contains "ring") { $Steps += $RingSteps }
if ($Set -contains "check2") { $Steps += $Check2Steps }
if ($Set -contains "ringcolor") { $Steps += $RingColorSteps }

$Cmds = @("r.ScreenPercentage 100", "r.MotionBlurQuality 0")
$Names = @()
$T = $Start
foreach ($Step in $Steps) {
	$T += [double]$Step[0]
	$Time = [string]::Format([Globalization.CultureInfo]::InvariantCulture, "{0:0.##}", $T)
	if ($Step[1] -like "SHOT *") { $Cmds += "Grim.At $Time shot showui"; $Names += $Step[1].Substring(5) }
	else { $Cmds += "Grim.At $Time $($Step[1])" }
}
$Cmds += "Grim.At $([int]$T + 5) quit"
$Cmds = $Cmds -join ","

$GameArgs = @("`"$Project`"", $Map, "-game", "-nosound", "-unattended", "-nosplash", "-nop4", "-log",
	"-windowed", "-ResX=$ResX", "-ResY=$ResY", "-abslog=`"$Log`"", "-ExecCmds=`"$Cmds`"")
if (-not $Windowed) { $GameArgs += "-RenderOffscreen" }
$Game = Start-GrimUnreal -FilePath $Exe -PassThru -BeforeLaunch { $script:Before = Get-Date } -ArgumentList $GameArgs
$Deadline = (Get-Date).AddSeconds($RunSeconds)
while (-not $Game.HasExited -and (Get-Date) -lt $Deadline) { Start-Sleep -Seconds 2 }
if (-not $Game.HasExited) { Write-Output "[경고] $RunSeconds 초가 지나도 끝나지 않음 — 그대로 둔다(PID $($Game.Id))" }

$Pngs = @(Get-ChildItem -Path $ShotRoot -Recurse -Filter *.png -ErrorAction SilentlyContinue | Where-Object { $_.LastWriteTime -gt $Before } | Sort-Object LastWriteTime)
Add-Type -AssemblyName System.Drawing
$Codec = [System.Drawing.Imaging.ImageCodecInfo]::GetImageEncoders() | Where-Object { $_.MimeType -eq "image/jpeg" }
$Params = New-Object System.Drawing.Imaging.EncoderParameters(1)
$Params.Param[0] = New-Object System.Drawing.Imaging.EncoderParameter([System.Drawing.Imaging.Encoder]::Quality, [long]85)
$Failed = 0
for ($i = 0; $i -lt $Names.Count; $i++) {
	if ($i -ge $Pngs.Count) { Write-Output "[FAIL] $($Names[$i]) — 스크린숏 없음"; $Failed++; continue }
	$Image = [System.Drawing.Image]::FromFile($Pngs[$i].FullName)
	$Jpg = Join-Path $OutDir "$($Names[$i]).jpg"
	$Image.Save($Jpg, $Codec, $Params)
	$Image.Dispose()
	Write-Output "[OK]   $Jpg ← $($Pngs[$i].Name)"
}
Select-String -Encoding UTF8 -Path $Log -Pattern "LogGrimBoss|LogGrimTaming|TameCircleTooLow" | ForEach-Object { $_.Line } | Select-Object -Last 60
if ($Failed -eq 0) { Write-Output "PASS"; exit 0 } else { Write-Output "FAIL ($Failed)"; exit 1 }
