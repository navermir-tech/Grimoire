# 번개매 촬영(docs/qa/creatures.md — 나는 종): 땅 → 떠오름 → 돌아다님 → 내려앉음 → 땅 → 공중에서 죽음을 따라가는 카메라로 잇달아 찍는다.
# 확인 맵 L_CreatureCheck(낮)에서 한 번 실행. 그림은 -OutDir/<Tag>_<장면>_<번호>.png, 로그는 Saved/QA/shoot-creature-flight.log.
# 판매자 에셋이 든 로컬 몸이 보일 수 있으니 문서에 올릴 그림은 -Pre "Grim.Creature.LocalRigBody 0" 으로 찍는다. 다른 언리얼이 돌면 시작하지 않는다.
#
#   powershell -File Scripts\Creatures\shoot_creature_flight.ps1 -OutDir <폴더> [-Tag hawk] [-Around 90] [-Pre "Grim.Creature.LocalRigBody 0"] [-KeepHud]
param(
	[Parameter(Mandatory = $true)][string]$OutDir,
	[string]$Species = "ThunderHawk",
	[string]$Tag = "hawk",
	[int]$Distance = 1100,
	[int]$Height = 120,
	[int]$Around = 90,      # 카메라가 도는 각: 0 앞 · 90 옆 · 180 뒤
	[double]$Every = 0.4,
	[string]$Pre = "",      # 맨 앞에 넣을 콘솔 명령(; 로 나눔)
	[switch]$KeepHud,       # HUD · 소프트 락온 고리를 끄지 않는다
	[int]$Start = 25,
	[int]$ResX = 1280,
	[int]$ResY = 720
)

$Exe = "C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe"
$Root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$Project = Join-Path $Root "Grimoire.uproject"
$LogDir = Join-Path $Root "Saved\QA"
$ShotRoot = Join-Path $Root "Saved\Screenshots"
New-Item -ItemType Directory -Force $LogDir, $OutDir | Out-Null
$Log = Join-Path $LogDir "shoot-creature-flight.log"
Remove-Item $Log -ErrorAction SilentlyContinue
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$Busy = @(Get-Process | Where-Object { $_.ProcessName -match '^UnrealEditor' })
if ($Busy.Count) { Write-Output "[나는 종] 언리얼이 돈다(PID $($Busy.Id -join ', ')) — 멈춤"; exit 2 }

# 플레이어는 확인 맵의 (-15000, -6000) 에서 +X 를 본다(shoot_creature_check.ps1 과 같다)
$PX = -15000; $PY = -6000
$Cmds = @()
foreach ($X in ($Pre.Split(";") | Where-Object { $_.Trim() })) { $Cmds += $X.Trim() }
$Cmds += @("r.ScreenPercentage 100", "DisableAllScreenMessages", "r.Streaming.PoolSize 3000", "r.MotionBlurQuality 0", "GrimSuperCheat 1", "EnableCheats")
$script:T = [double]$Start
$script:Shots = @()
function Add-Shots([string]$Scene, [int]$Count) {
	for ($i = 0; $i -lt $Count; $i++) {
		$At = [math]::Round($script:T, 2)
		$script:Cmds += "Grim.At $At shot"
		$script:Shots += "${Tag}_${Scene}_$('{0:D2}' -f $i)"
		$script:T += $Every
	}
	$script:Cmds += "Grim.At $([math]::Round($script:T - 0.05, 2)) Grim.Creature.Dump"
}
$Cmds += "Grim.At $T Grim.Creature.Time 0.45"
# 그림에 개발용 표식이 안 찍히게 HUD 와 소프트 락온(가리킨 대상의 흰 고리)을 끈다 — shoot_creature_ground.ps1 과 같다
if (-not $KeepHud) {
	$Cmds += "Grim.At $($T + 0.2) Grim.UI.HUD 0"
	$Cmds += "Grim.At $($T + 0.2) Grim.Targeting.SoftLock 0"
}
$Cmds += "Grim.At $($T + 0.5) BugItGo $PX $PY 120 0 0 0"
$Cmds += "Grim.At $($T + 1) Grim.Creature.Spawn $Species 1 0 1500"
$Cmds += "Grim.At $($T + 1.2) Grim.Creature.Cam $Species $Distance $Height 50 $Around"
$script:T += 2
Add-Shots "ground" 3
$Cmds += "Grim.At $([math]::Round($T, 2)) Grim.Creature.Act Fly $Species"
Add-Shots "takeoff" 14
Add-Shots "cruise" 10
$Cmds += "Grim.At $([math]::Round($T, 2)) Grim.Creature.Act Fly $Species"
Add-Shots "land" 50
Add-Shots "walk" 12
$Cmds += "Grim.At $([math]::Round($T, 2)) Grim.Creature.Act Fly $Species"
$script:T += 6
$Cmds += "Grim.At $([math]::Round($T, 2)) Grim.Creature.Kill 0 $Species"
Add-Shots "dead" 10
$Cmds += "Grim.At $([math]::Round($T + 2, 2)) quit"

$Before = Get-Date
$GameArgs = @("`"$Project`"", "/Game/Grimoire/Maps/L_CreatureCheck", "-game", "-nosound", "-unattended", "-nosplash", "-nop4", "-log",
	"-windowed", "-ResX=$ResX", "-ResY=$ResY", "-RenderOffscreen", "-abslog=`"$Log`"", "-ExecCmds=`"$($Cmds -join ',')`"")
$Game = Start-Process -FilePath $Exe -PassThru -ArgumentList $GameArgs
Write-Output "[나는 종] $Species — $($Shots.Count) 장, 약 $([int]($T + 15)) 초(PID $($Game.Id))"
# 끝날 때까지 기다린다 — 강제로 끊지 않는다. 평소의 세 배를 넘기면 죽이지 않고 알린 뒤 exit 3(wait_unreal.ps1)
. (Join-Path $PSScriptRoot "wait_unreal.ps1")
Wait-GrimUnreal $Game ($T + 60) $Log "나는 종"
if (-not $Game.HasExited) { exit 3 }

if (Test-Path $Log) {
	Select-String -Path $Log -Pattern "리깅 몸 = |비행 $Species|생물 죽음| ai seed=" -Encoding UTF8 | ForEach-Object { "  " + $_.Line.Substring([Math]::Max(0, $_.Line.IndexOf("Log"))) }
}
$Pngs = @(Get-ChildItem -Path $ShotRoot -Recurse -Filter *.png -ErrorAction SilentlyContinue | Where-Object { $_.LastWriteTime -gt $Before } | Sort-Object LastWriteTime)
if ($Pngs.Count -ne $Shots.Count) { Write-Output "[FAIL] 스크린숏 $($Pngs.Count) 장 ≠ 바란 $($Shots.Count) 장"; exit 1 }
for ($i = 0; $i -lt $Shots.Count; $i++) { Copy-Item $Pngs[$i].FullName (Join-Path $OutDir "$($Shots[$i]).png") -Force }
Write-Output "[나는 종] 프레임 $($Shots.Count) → $OutDir"
Write-Output "PASS"
