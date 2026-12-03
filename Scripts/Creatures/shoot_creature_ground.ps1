# 땅 종 게임 루프 촬영(docs/qa/creatures.md — 흙닭 에르트헨): 한가함(대기 · 걷기) → 맞고 달아남(달리기) → 죽음을, 생물을 따라가는 카메라로
# 옆 · 앞 · 3/4 에서 잇달아 찍는다. 한 번 실행. 그림은 -OutDir/<Tag>_<장면>_<보기>_<번호>.png, 로그는 Saved/QA/shoot-creature-ground.log.
#  - 기본: 확인 맵 L_CreatureCheck 에 그 종을 불러낸다(Grim.Creature.Spawn).
#  - -Go "<콘솔 명령>": 불러내지 않고 그 명령으로 서식 구역 곁에 가서 스스로 나온 것을 찍는다 — 예: -Map L_OpenBeta -Go "Grim.Go Habitat.Erdhenne"
#    (같은 종 구역이 여럿이면 Grim.Go 는 첫 줄로 간다 — 다른 줄은 -Go "BugItGo <X> <Y> <땅보다 높은 Z> 0 0 0", 슈퍼 치트라 떨어져도 된다)
# 판매자 에셋이 든 로컬 몸이 보일 수 있으니 문서에 올릴 그림은 -Pre "Grim.Creature.LocalRigBody 0" 으로 찍는다. 다른 언리얼이 돌면 시작하지 않는다.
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
	[double]$Every = 0.5,
	[double]$RunEvery = 0.3,
	[double]$Damage = 1,     # 달아나게 하는 피해(0 이면 달리기 장면을 건너뜀)
	[string]$Pre = "",       # 맨 앞에 넣을 콘솔 명령(; 로 나눔)
	[int]$Start = 25,        # 맵이 뜰 때까지 기다리는 초(L_OpenBeta 는 60 쯤)
	[int]$Settle = 6,        # 불러낸(간) 뒤 첫 장까지 — 서식 구역은 플레이어가 60 m 안에 들어온 뒤 1 초 주기로 펼친다
	[int]$ResX = 1280,
	[int]$ResY = 720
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
Add-At "Grim.Creature.Time 0.45"
$script:T += 0.5
if ($Go) {
	Add-At $Go
	$script:T += 3
	Add-At "Grim.Creature.Eco"
} else {
	Add-At "BugItGo $PX $PY 120 0 0 0"
	$script:T += 0.5
	Add-At "Grim.Creature.Spawn $Species $Count 0 $Dist"
}
$script:T += $Settle
foreach ($V in $Views) { Add-View "calm" $V $Calm $Every }
if ($Damage -gt 0) {
	Add-At "Grim.Creature.Damage $Damage 0 $Species"
	$script:T += 0.6
	foreach ($V in $Views) { Add-View "run" $V $Run $RunEvery }
}
Add-At "Grim.Creature.Cam $Species $Distance $Height $Fov 90"
$script:T += 0.3
Add-At "Grim.Creature.Kill 0 $Species"
$script:T += 0.2
Add-Shots "dead_fall" 5 0.4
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
$Deadline = (Get-Date).AddSeconds($T + 240)
while (-not $Game.HasExited -and (Get-Date) -lt $Deadline) { Start-Sleep -Seconds 2 }
if (-not $Game.HasExited) { Stop-Process -Id $Game.Id -Force }

if (Test-Path $Log) {
	Select-String -Path $Log -Pattern "리깅 몸 = |런타임 서식 구역.*$Species|\[Grim\.Go\]|생물 죽음|Damage .* -> | ai seed=|LogGrimCreatures.*(eco|Eco|개체군)" -Encoding UTF8 |
		ForEach-Object { "  " + $_.Line.Substring([Math]::Max(0, $_.Line.IndexOf("Log"))) }
}
$Pngs = @(Get-ChildItem -Path $ShotRoot -Recurse -Filter *.png -ErrorAction SilentlyContinue | Where-Object { $_.LastWriteTime -gt $Before } | Sort-Object LastWriteTime)
if ($Pngs.Count -ne $Shots.Count) { Write-Output "[FAIL] 스크린숏 $($Pngs.Count) 장 ≠ 바란 $($Shots.Count) 장"; exit 1 }
for ($i = 0; $i -lt $Shots.Count; $i++) { Copy-Item $Pngs[$i].FullName (Join-Path $OutDir "$($Shots[$i]).png") -Force }
Write-Output "[땅 종] 프레임 $($Shots.Count) → $OutDir"
Write-Output "PASS"
