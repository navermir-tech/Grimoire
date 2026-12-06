# 젬냥 쉼 자세(잠 웅크림 · 식빵 · 앉기)를 다섯 방향으로 — 같은 자리 · 같은 빛에서 「전 | 후」를 견줄 때.
#
#   powershell -File Scripts\Companion\shoot_gemew_pose.ps1 [-Tag pose] [-Night]
# 프레임 Saved\GemewGait\<Tag>\<동작>_<방향>.png (Game 게임 카메라 · Eye 사람 눈높이 · Back · Q34 앞 오른쪽 · Top 바로 위)
param(
	[string]$Tag = "pose",
	[switch]$Night,
	[string]$Map = "/Game/Grimoire/Maps/L_M1_Sandbox",
	[int]$ResX = 1280,
	[int]$ResY = 720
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
function At([double]$T, [string]$Cmd) { [void]$Cmds.Add(("Grim.At {0:F2} {1}" -f $T, $Cmd)) }

At 2 $(if ($Night) { "Grim.Creature.Time 0.93 0" } else { "Grim.Creature.Time 0.42 0" })
At 2.5 "Grim.Weather.Set All Clear 0"
At 5 $(if ($Night) { "Grim.Gemew.Grid 60 40 900 180" } else { "Grim.Gemew.Grid 60 40 900 75" }) # 해가 늘 같은 쪽
At 7 "Grim.Gemew.Meet Follow"
At 8 "Grim.Gemew.NameWindow Later"
At 10 "Grim.Gemew.Act Wait"
At 11 "Grim.Gemew.HideOwner 1"
$Views = [ordered]@{ Game = "Back 330 170 30"; Eye = "Side 240 130 30"; Back = "Back 200 35 30"; Q34 = "Q34 200 70 30"; Top = "Top 220 0 32"; Q34Wide = "Q34 300 110 34"; TopWide = "Top 330 0 40" }
$T = 14.0
foreach ($Clip in @(@("SleepCurl", 4), @("SleepBelly", 5), @("Sit", 3))) {
	At $T ("Grim.Gemew.Clip {0}" -f $Clip[1])
	$T += 4 # 눕는 섞기 · 털 · 자동 노출이 가라앉게
	foreach ($V in $Views.Keys) {
		At $T ("Grim.Gemew.Cam {0}" -f $Views[$V])
		At ($T + 1.2) "shot"
		[void]$Shots.Add(("{0}_{1}" -f $Clip[0], $V))
		$T += 1.6
	}
}
$End = $T + 1
At $End "quit"

$CmdLine = "r.ScreenPercentage 100,DisableAllScreenMessages,r.MotionBlurQuality 0,r.Streaming.PoolSize 3000," + ($Cmds -join ",")
$GameArgs = @("`"$Project`"", $Map, "-game", "-nosound", "-unattended", "-nosplash", "-nop4", "-log", "-windowed", "-ResX=$ResX", "-ResY=$ResY",
	"-RenderOffscreen", "-abslog=`"$Log`"", "-ExecCmds=`"$CmdLine`"")
$Game = Start-GrimUnreal -FilePath $Exe -PassThru -BeforeLaunch { $script:Before = Get-Date } -ArgumentList $GameArgs
"[젬냥 쉼 자세 $Tag] $($Shots.Count) 장 · 약 $([int]$End) 초 · PID $($Game.Id)"
$Deadline = (Get-Date).AddSeconds($End + 300)
while (-not $Game.HasExited -and (Get-Date) -lt $Deadline) { Start-Sleep -Seconds 3 }
if (-not $Game.HasExited) { Stop-Process -Id $Game.Id -Force; "멈춤(시간 넘김) PID $($Game.Id)" }

$Pngs = @(Get-ChildItem -Path (Join-Path $Root "Saved\Screenshots") -Recurse -Filter *.png -ErrorAction SilentlyContinue | Where-Object { $_.LastWriteTime -gt $Before } | Sort-Object LastWriteTime)
if ($Pngs.Count -ne $Shots.Count) {
	"[FAIL] 스크린숏 $($Pngs.Count) 장 ≠ 바란 $($Shots.Count) 장"
	exit 1
}
for ($i = 0; $i -lt $Shots.Count; $i++) { Copy-Item $Pngs[$i].FullName (Join-Path $FrameDir "$($Shots[$i]).png") -Force }
"[젬냥 쉼 자세 $Tag] 프레임 $($Shots.Count) → $FrameDir"
