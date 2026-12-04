# 땅 종 게임 루프 촬영(docs/qa/creatures.md — 흙닭 에르트헨): 한가함(대기 · 걷기) → 맞고 달아남(달리기) → 죽음을, 생물을 따라가는 카메라로
# 옆 · 앞 · 3/4 에서 잇달아 찍는다. 한 번 실행. 그림은 -OutDir/<Tag>_<장면>_<보기>_<번호>.png, 로그는 Saved/QA/shoot-creature-ground.log.
#  - 기본: 확인 맵 L_CreatureCheck 에 그 종을 불러낸다(Grim.Creature.Spawn).
#  - -Go "<콘솔 명령>": 불러내지 않고 그 명령으로 서식 구역 곁에 가서 스스로 나온 것을 찍는다 — 예: -Map L_OpenBeta -Go "Grim.Go Habitat.Erdhenne"
#    (같은 종 구역이 여럿이면 Grim.Go 는 첫 줄로 간다 — 다른 줄은 -Go "BugItGo <X> <Y> <땅보다 높은 Z> 0 0 0", 슈퍼 치트라 떨어져도 된다)
# 그림에 개발용 표식이 안 찍히게 기본으로 HUD(Grim.UI.HUD 0)와 소프트 락온(Grim.Targeting.SoftLock 0 — 가리킨 대상의 흰 고리)을 끄고,
# 불러낸 뒤에는 플레이어를 6 m 옆 · 12 m 위로 치운다(ghost + BugItGo — 앞 보기에 사람 다리가 걸리지 않게). -KeepHud 로 둘 다 그대로 둔다.
# 언리얼을 강제로 끊지 않는다 — 평소의 세 배를 넘기면 죽이지 않고 알린 뒤 exit 3(wait_unreal.ps1. 맵을 여는 도중에 끊긴 에디터가 프로세스로 남아 PC 전체를 막은 일, 2026-12-04).
# 판매자 에셋이 든 로컬 몸이 보일 수 있으니 문서에 올릴 그림은 -Pre "Grim.Creature.LocalRigBody 0" 으로 찍는다. 다른 언리얼이 돌면 시작하지 않는다.
#
# -Time <0~1> 시각 · -Fly <장 수> 나는 종의 뜨기 → 내려앉기 장면(보기마다).
#
#   powershell -File Scripts\Creatures\shoot_creature_ground.ps1 -Species Erdhenne -OutDir <폴더> [-Tag erd] [-Map L_OpenBeta -Go "Grim.Go Habitat.Erdhenne" -Start 60] [-Pre "Grim.Creature.LocalRigBody 0"]
param(
	[Parameter(Mandatory = $true)][string]$Species,
	[Parameter(Mandatory = $true)][string]$OutDir,
	[string]$Tag = "ground",
	[string]$Map = "L_CreatureCheck",
	[string]$Go = "",        # 비우면 불러내기, 주면 그 콘솔 명령으로 서식 구역 곁에 간다(스스로 나온 것을 찍음)
	[int]$Count = 1,
	[int]$Dist = 600,        # 불러낼 때 플레이어 앞 거리(cm)
	[int]$Distance = 260,    # 카메라 ↔ 생물(cm)
	[int]$Height = 45,
	[int]$Fov = 40,
	[int]$Calm = 8,          # 보기마다 한가한 장면 장 수
	[int]$Run = 5,
	[double]$Every = 0.5,     # 한가한 장면 간격. 0.45 아래로 주지 않는다 — 첫 장이 0.8 초 걸리는 사이 밀린 shot 이 한 프레임에 몰리면 하나에 0.34 초씩 걸려 끝까지 못 따라잡는다(12-04)
	[double]$RunEvery = 0.3,
	[double]$Damage = 1,     # 달아나게 하는 피해(0 이면 달리기 장면을 건너뜀)
	[string]$Pre = "",       # 맨 앞에 넣을 콘솔 명령(; 로 나눔)
	[int]$Start = 25,        # 맵이 뜰 때까지 기다리는 초(L_OpenBeta 는 60 쯤)
	[int]$Settle = 6,        # 불러낸(간) 뒤 첫 장까지 — 서식 구역은 플레이어가 60 m 안에 들어온 뒤 1 초 주기로 펼친다
	[int]$ResX = 1280,
	[int]$ResY = 720,
	[switch]$KeepHud,     # HUD · 소프트 락온 고리를 끄지 않는다
	[switch]$KeepPlayer,  # 불러낸 뒤 플레이어를 치우지 않는다(HUD · 고리는 끈다) — 플레이어가 곁에 있을 때의 행동을 볼 때
	[int]$ParkUp = 1200,  # 치운 플레이어의 높이(cm). 6 m 옆과 합쳐 FleeSafeDistance(20 m) 안이어야 맞고 달아난다
	[double]$Time = 0.45, # 시각(0 자정 · 0.5 정오) — 밤 그림은 밤 맵(-Map L_CreatureCheck_Night)과 같이 0 쯤
	[int]$Fly = 0,        # 나는 종: 보기마다 「뜨기(Grim.Creature.Act Fly) → 이만큼 찍기」 장면을 더한다(0 = 없음)
	[double]$FlyEvery = 0.4,
	[double]$FlyRest = 8,  # 다음 보기 전에 내려앉기를 기다리는 초(공중에서 Act Fly 를 또 부르면 뜨지 않고 내려앉는다)
	[int]$FallShots = 5,   # 죽인 바로 뒤 쓰러지는 장면 장 수 · 간격(죽기 동작을 프레임 줄로 볼 때 10 · 0.15 쯤)
	[double]$FallEvery = 0.4
)

$Exe = "C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe"
$Root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$Project = Join-Path $Root "Grimoire.uproject"
$LogDir = Join-Path $Root "Saved\QA"
$ShotRoot = Join-Path $Root "Saved\Screenshots"
New-Item -ItemType Directory -Force $LogDir, $OutDir | Out-Null
$Log = Join-Path $LogDir "shoot-creature-ground.log"
Remove-Item $Log -ErrorAction SilentlyContinue
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$Busy = @(Get-Process | Where-Object { $_.ProcessName -match '^UnrealEditor' })
if ($Busy.Count) { Write-Output "[땅 종] 언리얼이 돈다(PID $($Busy.Id -join ', ')) — 멈춤"; exit 2 }

# 카메라가 도는 각(생물이 보는 쪽 기준): 90 옆 · 0 앞 · 45 3/4
$Views = @(@("side", 90), @("front", 0), @("q34", 45))
# 확인 맵의 플레이어 시작 자리(shoot_creature_check.ps1 과 같다)
$PX = -15000; $PY = -6000
$Cmds = @()
foreach ($X in ($Pre.Split(";") | Where-Object { $_.Trim() })) { $Cmds += $X.Trim() }
$Cmds += @("r.ScreenPercentage 100", "DisableAllScreenMessages", "r.Streaming.PoolSize 3000", "r.MotionBlurQuality 0", "GrimSuperCheat 1", "EnableCheats")
$script:T = [double]$Start
$script:Shots = @()
function Add-At([string]$Command) { $script:Cmds += "Grim.At $([math]::Round($script:T, 2)) $Command" }
function Add-Shots([string]$Scene, [int]$N, [double]$Step) {
	for ($i = 0; $i -lt $N; $i++) {
		Add-At "shot"
		$script:Shots += "${Tag}_${Scene}_$('{0:D2}' -f $i)"
		$script:T += $Step
	}
}
function Add-View([string]$Scene, [object[]]$View, [int]$N, [double]$Step) {
	Add-At "Grim.Creature.Cam $Species $Distance $Height $Fov $($View[1])"
	$script:T += 0.3
	Add-At "Grim.Creature.Dump"
	$script:T += 0.1
	Add-Shots "${Scene}_$($View[0])" $N $Step
}
Add-At "Grim.Creature.Time $Time"
$script:T += 0.5
if (-not $KeepHud) {
	Add-At "Grim.UI.HUD 0"
	Add-At "Grim.Targeting.SoftLock 0"
}
if ($Go) {
	Add-At $Go
	$script:T += 3
	Add-At "Grim.Creature.Eco"
} else {
	Add-At "BugItGo $PX $PY 120 0 0 0"
	$script:T += 0.5
	Add-At "Grim.Creature.Spawn $Species $Count 0 $Dist"
	if (-not $KeepHud -and -not $KeepPlayer) {
		# 플레이어를 불러낸 자리의 6 m 옆 · -ParkUp(12 m) 위로(ghost = 충돌 없이 떠 있음). 너무 멀리 치우면 안 된다 — 때린 쪽이 FleeSafeDistance(20 m)보다
		# 멀면 생물이 맞고도 「충분히 멀다」 며 바로 멈춘다(12-04: 30 m 옆 · 40 m 위, 6 m 옆 · 20 m 위 둘 다 달리기 장면에서 그냥 서 있었다).
		# 12 m 위는 에르트헨 경보(4.5 m) · 볼퍼팅어 알아챔(9 m)보다 멀다. 알아채는 거리가 더 먼 겁 많은 종(재칼로프 14 m)은 -ParkUp 을 올린다
		$script:T += 1.0
		Add-At "ghost"
		$script:T += 0.2
		Add-At "BugItGo $($PX + $Dist) $($PY - 600) $ParkUp 0 0 0"
	}
}
$script:T += $Settle
foreach ($V in $Views) { Add-View "calm" $V $Calm $Every }
if ($Fly -gt 0) {
	# 나는 종(볼퍼팅어 막 펴기 → 활공 → 막 접기 · 새의 이륙 → 날갯짓 → 착지): 보기마다 한 번 띄워 내려앉을 때까지 찍는다
	foreach ($V in $Views) {
		Add-At "Grim.Creature.Cam $Species $Distance $Height $Fov $($V[1])"
		$script:T += 0.3
		Add-At "Grim.Creature.Act Fly $Species"
		Add-Shots "fly_$($V[0])" $Fly $FlyEvery
		Add-At "Grim.Creature.Dump"
		$script:T += $FlyRest
	}
}
if ($Damage -gt 0) {
	Add-At "Grim.Creature.Damage $Damage 0 $Species"
	$script:T += 0.6
	foreach ($V in $Views) { Add-View "run" $V $Run $RunEvery }
}
Add-At "Grim.Creature.Cam $Species $Distance $Height $Fov 90"
$script:T += 0.3
Add-At "Grim.Creature.Kill 0 $Species"
$script:T += 0.2
Add-Shots "dead_fall" $FallShots $FallEvery
$script:T += 1.0
foreach ($V in $Views) { Add-View "dead" $V 1 0.4 }
Add-At "Grim.Creature.Eco"
$script:T += 2
Add-At "quit"

$Before = Get-Date
$GameArgs = @("`"$Project`"", "/Game/Grimoire/Maps/$Map", "-game", "-nosound", "-unattended", "-nosplash", "-nop4", "-log",
	"-windowed", "-ResX=$ResX", "-ResY=$ResY", "-RenderOffscreen", "-abslog=`"$Log`"", "-ExecCmds=`"$($Cmds -join ',')`"")
$Game = Start-Process -FilePath $Exe -PassThru -ArgumentList $GameArgs
Write-Output "[땅 종] $Species($Map) — $($Shots.Count) 장, 약 $([int]($T + 15)) 초(PID $($Game.Id))"
# 끝날 때까지 기다린다 — 강제로 끊지 않는다. 평소의 세 배를 넘기면 죽이지 않고 알린 뒤 exit 3(wait_unreal.ps1)
. (Join-Path $PSScriptRoot "wait_unreal.ps1")
Wait-GrimUnreal $Game ($T + 60) $Log "땅 종"
if (-not $Game.HasExited) { exit 3 }

if (Test-Path $Log) {
	Select-String -Path $Log -Pattern "리깅 몸 = |런타임 서식 구역.*$Species|\[Grim\.Go\]|생물 죽음|Damage .* -> | ai seed=|LogGrimCreatures.*(eco|Eco|개체군)" -Encoding UTF8 |
		ForEach-Object { "  " + $_.Line.Substring([Math]::Max(0, $_.Line.IndexOf("Log"))) }
}
$Pngs = @(Get-ChildItem -Path $ShotRoot -Recurse -Filter *.png -ErrorAction SilentlyContinue | Where-Object { $_.LastWriteTime -gt $Before } | Sort-Object LastWriteTime)
if ($Pngs.Count -ne $Shots.Count) { Write-Output "[FAIL] 스크린숏 $($Pngs.Count) 장 ≠ 바란 $($Shots.Count) 장"; exit 1 }
for ($i = 0; $i -lt $Shots.Count; $i++) { Copy-Item $Pngs[$i].FullName (Join-Path $OutDir "$($Shots[$i]).png") -Force }
Write-Output "[땅 종] 프레임 $($Shots.Count) → $OutDir"
Write-Output "PASS"
