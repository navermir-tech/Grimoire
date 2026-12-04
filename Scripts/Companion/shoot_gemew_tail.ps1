# 젬냥 런타임 꼬리 확인(QA-GEM) — 같은 장면(땅: 출발 → 90° 돌기 → 급정지, 하늘: 날다 90° 기울여 돌기)을 옆 · 위 · 게임 카메라로 세 번.
# 땅 장면은 날지 않게 이 실행에서만 Follow.FlyDistance 를 늘린다(설정 파일은 그대로). 꼬리 휨은 매 프레임 로그(gemew-trace tail=좌우,위아래,기울기).
#
#   powershell -File Scripts\Companion\shoot_gemew_tail.ps1 [-Tag tail]
# 프레임 Saved\GemewGait\<Tag>\<장면>_<보기>_<번호>.png, GIF 는 python Scripts\Companion\make_gemew_tail_gif.py
param(
	[string]$Tag = "tail",
	[string]$Map = "/Game/Grimoire/Maps/L_M1_Sandbox",
	[double]$Slomo = 0.25,
	[double]$Step = 0.0667,
	[int]$ResX = 960,
	[int]$ResY = 540,
	[string[]]$Views = @("Side", "Top", "Back"),
	[switch]$Off   # 런타임 꼬리를 끄고(견줌)
)
. "$PSScriptRoot\..\QA\unreal_gate.ps1"

$Exe = "C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe"
$Root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$Project = Join-Path $Root "Grimoire.uproject"
$FrameDir = Join-Path $Root "Saved\GemewGait\$Tag"
New-Item -ItemType Directory -Force (Join-Path $Root "Saved\QA"), $FrameDir | Out-Null
Get-ChildItem $FrameDir -Filter *.png -ErrorAction SilentlyContinue | Remove-Item
$Log = Join-Path $Root "Saved\QA\shoot-gemew-$Tag.log"
Remove-Item $Log -ErrorAction SilentlyContinue
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8

$Cmds = New-Object System.Collections.ArrayList
$Shots = New-Object System.Collections.ArrayList
$Start = 16.0
function Real([double]$G) { return $Start + $G / $Slomo }
function At([double]$RealT, [string]$Cmd) { [void]$Cmds.Add(("Grim.At {0:F2} {1}" -f $RealT, $Cmd)) }
function AtG([double]$G, [string]$Cmd) { At (Real $G) $Cmd }
function Shots([string]$Scene, [double]$From, [double]$To) {
	$i = 0
	for ($G = $From; $G -lt $To - 1e-6; $G += $Step) { AtG $G "shot"; [void]$Shots.Add(("{0}_{1:D3}" -f $Scene, $i)); $i++ }
}

At 2 "Grim.Creature.Time 0.42 0"
At 2.5 "Grim.Weather.Set All Clear 0"
At 5 "Grim.Gemew.Grid 80 80 900 75"
At 7 "Grim.Gemew.Meet Follow"
At 8 "Grim.Gemew.NameWindow Later"
if ($Off) { At 9 "Grim.Gemew.Tail 0" }
At 15 "Grim.Gemew.HideOwner 1"
At $Start ("slomo {0}" -f $Slomo)
$G = 0.0
AtG 0 "Grim.Gemew.Trace 200"
foreach ($V in $Views) {
	$Cam = @{ Side = "Side 230 50 45 1"; Top = "Top 260 0 45 1"; Back = "Back 240 130 45 1" }[$V]
	# 땅: 주인이 앞 5 m → 젬냥 출발 · 달리기 → 오른쪽 90° 5 m → 돌기 → 바로 곁 → 급정지
	AtG ($G + 0.2) "Grim.Gemew.MovePlayer Host Host 170"
	AtG ($G + 2.2) ("Grim.Gemew.Cam {0}" -f $Cam)
	AtG ($G + 2.2) ("r.ExposureOffset {0}" -f @{ Side = 0; Top = -0.5; Back = -0.1 }[$V]) # 흰 털이 날아가지 않게
	AtG ($G + 2.5) "Grim.Gemew.MovePlayer Host Host 700"
	AtG ($G + 4.2) "Grim.Gemew.MovePlayer Host Host 700 90"
	AtG ($G + 6.0) "Grim.Gemew.MovePlayer Host Host 60"
	Shots "ground_$V" ($G + 2.4) ($G + 7.4)
	$G += 8.0
}
AtG $G "Grim.Gemew.OwnerSpeed 500"
foreach ($V in $Views) {
	# 하늘: 주인이 달림(젬냥 날아 따라옴) → 왼쪽으로 90° 꺾음
	$Cam = @{ Side = "Side 330 40 45 1"; Top = "Top 330 0 45 1"; Back = "Back 300 110 45 1" }[$V]
	AtG ($G + 0.2) "Grim.Gemew.MovePlayer Host Host 170"
	AtG ($G + 2.0) ("Grim.Taming.Move 1 0 {0:F2}" -f (2.6 / $Slomo))
	AtG ($G + 3.6) ("Grim.Gemew.Cam {0}" -f $Cam)
	AtG ($G + 3.6) ("r.ExposureOffset {0}" -f @{ Side = 0; Top = -0.5; Back = -0.1 }[$V]) # 흰 털이 날아가지 않게
	AtG ($G + 4.62) ("Grim.Taming.Move 0 1 {0:F2}" -f (2.2 / $Slomo))
	Shots "fly_$V" ($G + 3.8) ($G + 7.4)
	$G += 13.0
}
$End = (Real $G) + 1
At $End "quit"

$CmdLine = "r.ScreenPercentage 100,DisableAllScreenMessages,r.MotionBlurQuality 0,r.Streaming.PoolSize 3000," + ($Cmds -join ",")
$GameArgs = @("`"$Project`"", $Map, "-game", "-nosound", "-unattended", "-nosplash", "-nop4", "-log", "-windowed", "-ResX=$ResX", "-ResY=$ResY",
	"-RenderOffscreen", "-abslog=`"$Log`"", "`"-ini:Game:[/Script/Grimoire.GrimCompanionSettings]:Follow=(FlyDistance=5000)`"", "-ExecCmds=`"$CmdLine`"")
$Game = Start-GrimUnreal -FilePath $Exe -PassThru -BeforeLaunch { $script:Before = Get-Date } -ArgumentList $GameArgs
"[젬냥 꼬리 $Tag] $($Shots.Count) 장 · 약 $([int]$End) 초 · PID $($Game.Id)"
$Deadline = (Get-Date).AddSeconds($End + 300)
while (-not $Game.HasExited -and (Get-Date) -lt $Deadline) { Start-Sleep -Seconds 3 }
if (-not $Game.HasExited) { Stop-Process -Id $Game.Id -Force; "멈춤(시간 넘김) PID $($Game.Id)" }

$Pngs = @(Get-ChildItem -Path (Join-Path $Root "Saved\Screenshots") -Recurse -Filter *.png -ErrorAction SilentlyContinue | Where-Object { $_.LastWriteTime -gt $Before } | Sort-Object LastWriteTime)
if ($Pngs.Count -ne $Shots.Count) {
	"[FAIL] 스크린숏 $($Pngs.Count) 장 ≠ 바란 $($Shots.Count) 장"
	exit 1
}
for ($i = 0; $i -lt $Shots.Count; $i++) { Copy-Item $Pngs[$i].FullName (Join-Path $FrameDir "$($Shots[$i]).png") -Force }
"[젬냥 꼬리 $Tag] 프레임 $($Shots.Count) → $FrameDir"
