# 묻히는 종 행동 촬영(docs/qa/creatures.md — 맨드레이크 리깅 몸): 확인 맵에 그 종을 불러내(묻힌 채로 나온다)
# 묻혀 있기 → 맞고 튀어나오기 · 비명(느리게) → 달아나기(느리게) → 가라앉아 돌아다니기 → 다시 묻히기 → 다시 깨워 죽기 → 죽은 몸을,
# 생물을 따라가는 카메라로 옆 · 앞 · 3/4 에서 잇달아 찍는다. 기존 행동이 리깅 몸에서도 그대로 도는지(몸이 땅속에 잠기고 · 솟고 · 달리고 · 눕는지)를 그림과 로그로 본다.
# 그림은 -OutDir/<Tag>_<장면>_<보기>_<번호>.png, 로그는 Saved/QA/shoot-creature-burrow.log. 한 번 실행.
# 언리얼을 강제로 끊지 않는다(wait_unreal.ps1 — 평소의 세 배를 넘기면 죽이지 않고 알린 뒤 exit 3). 다른 언리얼이 돌면 시작하지 않는다.
# Grim.At 은 실제 시간으로 센다(slomo 에 안 늘어난다) — 느린 장면의 간격은 「실제 간격 × slomo」 가 게임 시간이다.
# 달리기 한 주기가 0.12 s 쯤으로 짧은 종은 간격 × slomo 가 주기의 정수 배에 걸리면 같은 자세만 찍힌다 → -RunSlomo 0.1(0.45 s × 0.1 = 0.045 s, 주기의 0.4 배).
#
#   powershell -File Scripts\Creatures\shoot_creature_burrow.ps1 -OutDir <폴더> [-Species Mandrake] [-Tag burrow] [-Pre "<콘솔 명령>"]
param(
	[Parameter(Mandatory = $true)][string]$OutDir,
	[string]$Species = "Mandrake",
	[string]$Tag = "burrow",
	[string]$Map = "L_CreatureCheck",
	[int]$Dist = 350,        # 불러낼 때 플레이어 앞 거리(cm)
	[int]$Distance = 300,    # 카메라 ↔ 생물(cm) — 카메라는 생물 캡슐 가운데를 본다
	[int]$Height = 30,
	[int]$Fov = 30,
	[int]$Still = 1,         # 보기마다 멈춘 장면(묻힘 · 다시 묻힘 · 죽은 몸) 장 수
	[int]$Emerge = 7,        # 튀어나오기 장 수(옆)
	[int]$Shots = 5,         # 보기마다 달아나기 · 돌아다니기 장 수
	[int]$Fall = 7,          # 죽기 장 수(3/4)
	[double]$Every = 0.45,   # 장면 간격(실제 초). 0.45 아래로 주지 않는다(shoot_creature_ground.ps1 의 같은 까닭)
	[double]$EmergeSlomo = 0.2,
	[double]$RunSlomo = 0.1,
	[double]$WalkSlomo = 0.2,
	[double]$FallSlomo = 0.4,
	[double]$CalmWait = 10,  # 달아난 뒤 가라앉기를 기다리는 시간(실제 초)
	[string]$Pre = "",
	[int]$Start = 25,
	[int]$ResX = 1280,
	[int]$ResY = 720,
	[double]$Time = 0.45
)

$Exe = "C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe"
$Root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$Project = Join-Path $Root "Grimoire.uproject"
$LogDir = Join-Path $Root "Saved\QA"
$ShotRoot = Join-Path $Root "Saved\Screenshots"
New-Item -ItemType Directory -Force $LogDir, $OutDir | Out-Null
$Log = Join-Path $LogDir "shoot-creature-burrow.log"
Remove-Item $Log -ErrorAction SilentlyContinue
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$Busy = @(Get-Process | Where-Object { $_.ProcessName -match '^UnrealEditor' })
if ($Busy.Count) { Write-Output "[묻힘] 언리얼이 돈다(PID $($Busy.Id -join ', ')) — 멈춤"; exit 2 }

$Views = @(@("side", 90), @("front", 0), @("q34", 45))
$PX = -15000; $PY = -6000
$Cmds = @()
foreach ($X in ($Pre.Split(";") | Where-Object { $_.Trim() })) { $Cmds += $X.Trim() }
$Cmds += @("r.ScreenPercentage 100", "DisableAllScreenMessages", "r.Streaming.PoolSize 3000", "r.MotionBlurQuality 0", "GrimSuperCheat 1", "EnableCheats")
$script:T = [double]$Start
$script:Names = @()
function Add-At([string]$Command) { $script:Cmds += "Grim.At $([math]::Round($script:T, 2)) $Command" }
function Add-View([string]$Scene, [object[]]$View, [int]$N, [double]$Step) {
	Add-At "Grim.Creature.Cam $Species $Distance $Height $Fov $($View[1])"
	$script:T += 0.3
	Add-At "Grim.Creature.Dump"
	$script:T += 0.1
	for ($i = 0; $i -lt $N; $i++) {
		Add-At "shot"
		$script:Names += "${Tag}_${Scene}_$($View[0])_$('{0:D2}' -f $i)"
		$script:T += $Step
	}
}
Add-At "Grim.Creature.Time $Time"
$script:T += 0.5
Add-At "Grim.UI.HUD 0"
Add-At "Grim.Targeting.SoftLock 0"
Add-At "BugItGo $PX $PY 120 0 0 0"
$script:T += 0.5
Add-At "Grim.Creature.Spawn $Species 1 0 $Dist"
$script:T += 2.0
# 1. 묻혀 있기
foreach ($V in $Views) { Add-View "buried" $V $Still $Every }
# 2. 맞고 튀어나오기 · 비명 — 느리게, 옆에서
Add-At "Grim.Creature.Cam $Species $Distance $Height $Fov 90"
$script:T += 0.3
Add-At "slomo $EmergeSlomo"
$script:T += 0.3
Add-At "Grim.Creature.Damage 1 0 $Species"
$script:T += 0.15
for ($i = 0; $i -lt $Emerge; $i++) {
	Add-At "shot"
	$script:Names += "${Tag}_emerge_side_$('{0:D2}' -f $i)"
	$script:T += $Every
}
# 3. 달아나기 — 더 느리게, 세 보기
Add-At "slomo $RunSlomo"
$script:T += 0.2
foreach ($V in $Views) { Add-View "flee" $V $Shots $Every }
# 4. 가라앉아 돌아다니기(걷기 칸)
Add-At "slomo 1"
$script:T += $CalmWait
Add-At "slomo $WalkSlomo"
$script:T += 0.2
foreach ($V in $Views) { Add-View "calm" $V $Shots $Every }
Add-At "slomo 1"
$script:T += 0.3
# 5. 다시 묻히기
Add-At "Grim.Creature.Act Rebury $Species"
$script:T += 1.0
foreach ($V in $Views) { Add-View "rebury" $V $Still $Every }
# 6. 다시 깨워(솟은 뒤) 죽기 — 느리게, 3/4 에서
Add-At "Grim.Creature.Damage 1 0 $Species"
$script:T += 1.2
Add-At "Grim.Creature.Cam $Species $Distance $Height $Fov 45"
$script:T += 0.3
Add-At "slomo $FallSlomo"
$script:T += 0.2
Add-At "Grim.Creature.Kill 0 $Species"
$script:T += 0.1
for ($i = 0; $i -lt $Fall; $i++) {
	Add-At "shot"
	$script:Names += "${Tag}_fall_q34_$('{0:D2}' -f $i)"
	$script:T += $Every
}
Add-At "slomo 1"
$script:T += 1.5
# 7. 죽은 몸
foreach ($V in $Views) { Add-View "dead" $V $Still $Every }
$script:T += 0.5
Add-At "quit"

$Before = Get-Date
$GameArgs = @("`"$Project`"", "/Game/Grimoire/Maps/$Map", "-game", "-nosound", "-unattended", "-nosplash", "-nop4", "-log",
	"-windowed", "-ResX=$ResX", "-ResY=$ResY", "-RenderOffscreen", "-abslog=`"$Log`"", "-ExecCmds=`"$($Cmds -join ',')`"")
$Game = Start-Process -FilePath $Exe -PassThru -ArgumentList $GameArgs
Write-Output "[묻힘] $Species($Map) — $($Names.Count) 장, 약 $([int]($T + 15)) 초(PID $($Game.Id))"
. (Join-Path $PSScriptRoot "wait_unreal.ps1")
Wait-GrimUnreal $Game ($T + 60) $Log "묻힘"
if (-not $Game.HasExited) { exit 3 }

$Fail = 0
if (Test-Path $Log) {
	$Lines = @(Select-String -Path $Log -Pattern "리깅 몸 = |깨어남 $Species|비명 $Species|다시 묻힘 $Species|LogGrimCreatures.* ai seed=" -Encoding UTF8 |
		ForEach-Object { $_.Line.Substring([Math]::Max(0, $_.Line.IndexOf("Log"))) })
	$Lines | Select-Object -First 70 | ForEach-Object { "  $_" }
	foreach ($Want in @(@("깨어남 $Species", 2), @("비명 $Species", 2), @("다시 묻힘 $Species", 1))) {
		$Got = @($Lines | Where-Object { $_ -match [regex]::Escape($Want[0]) }).Count
		if ($Got -lt $Want[1]) { Write-Output "[FAIL] 로그 「$($Want[0])」 $Got 번 < 바란 $($Want[1]) 번"; $Fail = 1 }
	}
}
$Pngs = @(Get-ChildItem -Path $ShotRoot -Recurse -Filter *.png -ErrorAction SilentlyContinue | Where-Object { $_.LastWriteTime -gt $Before } | Sort-Object LastWriteTime)
if ($Pngs.Count -ne $Names.Count) { Write-Output "[FAIL] 스크린숏 $($Pngs.Count) 장 ≠ 바란 $($Names.Count) 장"; exit 1 }
for ($i = 0; $i -lt $Names.Count; $i++) { Copy-Item $Pngs[$i].FullName (Join-Path $OutDir "$($Names[$i]).png") -Force }
Write-Output "[묻힘] 프레임 $($Names.Count) → $OutDir"
if ($Fail) { exit 1 }
Write-Output "PASS"
