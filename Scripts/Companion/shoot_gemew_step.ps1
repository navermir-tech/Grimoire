# 젬냥 걷기 출발 · 멈춤 · 제자리 돌기 · 모닥불 웅크림 확인(QA-RIG-082) — 격자 판 위 옆 카메라 + 매 프레임 발끝 자리 로그.
# 평소엔 마지막 40 cm 만 걷는다(Follow.WalkRemaining) — 걷기를 길게 보려고 이 실행에서만 늘린다(설정 파일은 그대로).
# 장면(게임 시간): 앉음 → 주인이 4.6 m 감(젬냥 출발 · 걷기 · 멈춤) → 걷는 중 주인이 뛰어감(날기로) → 내려앉음 → 모닥불 쪽으로 돌아 걸어가 웅크림.
#
#   powershell -File Scripts\Companion\shoot_gemew_step.ps1 [-Tag step]
# 프레임 Saved\GemewGait\<Tag>\, 표는 python Scripts\Companion\read_gemew_trace.py Saved\QA\shoot-gemew-<Tag>.log
param(
	[string]$Tag = "step",
	[string]$Map = "/Game/Grimoire/Maps/L_M1_Sandbox",
	[double]$Slomo = 0.25,
	[int]$WalkRemaining = 2000,
	[int]$ResX = 960,
	[int]$ResY = 540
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
$Start = 26.0 # 만난 뒤 10 초 넘게 서 있어 앉은 다음
function Real([double]$G) { return $Start + $G / $Slomo }
function At([double]$RealT, [string]$Cmd) { [void]$Cmds.Add(("Grim.At {0:F2} {1}" -f $RealT, $Cmd)) }
function AtG([double]$G, [string]$Cmd) { At (Real $G) $Cmd }
function Walk-Owner([double]$G, [double]$Fwd, [double]$Side, [double]$GameSeconds) { AtG $G ("Grim.Taming.Move {0} {1} {2:F2}" -f $Fwd, $Side, ($GameSeconds / $Slomo)) }
function Shots([string]$Scene, [double]$From, [double]$To, [double]$Step) {
	$i = 0
	for ($G = $From; $G -lt $To - 1e-6; $G += $Step) { AtG $G "shot"; [void]$Shots.Add(("{0}_{1:D3}" -f $Scene, $i)); $i++ }
}

At 2 "Grim.Creature.Time 0.42 0"
At 2.5 "Grim.Weather.Set All Clear 0"
At 5 "Grim.Gemew.Grid 60 30 900 75"
At 7 "Grim.Gemew.Meet Follow"
At 8 "Grim.Gemew.NameWindow Later"
At 10 "Grim.Gemew.Cam Side 230 45 40 1"
At $Start ("slomo {0}" -f $Slomo)
AtG 0 "Grim.Gemew.Trace 70"

# A 출발 · 걷기 · 멈춤 — 2.3 m 씩 두 번(한 번은 곁 자리에서 3 m 안이라 안 움직이고, 한 번에 다 가면 날아온다)
Walk-Owner 0.2 1 0 0.45
Walk-Owner 1.2 1 0 0.45
Shots "start" 1.2 4.2 0.1
Shots "stop" 8 11 0.1
# B 걷기 시작했는데 주인이 멀리 감 — 끝까지 걷지 않고 박차고 날기로
Walk-Owner 12 1 0 0.45
Walk-Owner 13 1 0 0.45
Walk-Owner 14.2 1 0 2
Shots "abort" 13.4 16.4 0.1
# C 내려앉은 뒤 모닥불 — 그쪽으로 돌고 걸어가, 멈추고 돌아 누워 웅크림(얼굴이 불 쪽)
AtG 22 "Grim.Gemew.Fire"
Shots "turn" 21.8 25.8 0.1
AtG 35 "Grim.Gemew.Cam Q34 260 70 45 1"
Shots "curl" 36 45 0.15
AtG 45.2 "Grim.Gemew.Dump"
At ((Real 45.4) + 1) "quit"

$CmdLine = "r.ScreenPercentage 100,DisableAllScreenMessages,r.MotionBlurQuality 0,r.Streaming.PoolSize 3000," + ($Cmds -join ",")
$GameArgs = @("`"$Project`"", $Map, "-game", "-nosound", "-unattended", "-nosplash", "-nop4", "-log", "-windowed", "-ResX=$ResX", "-ResY=$ResY",
	"-RenderOffscreen", "-abslog=`"$Log`"", "`"-ini:Game:[/Script/Grimoire.GrimCompanionSettings]:Follow=(WalkRemaining=$WalkRemaining)`"", "-ExecCmds=`"$CmdLine`"")
$Game = Start-GrimUnreal -FilePath $Exe -PassThru -BeforeLaunch { $script:Before = Get-Date } -ArgumentList $GameArgs
$End = (Real 45.4) + 1
"[젬냥 발걸음 $Tag] $($Shots.Count) 장 · 약 $([int]$End) 초 · PID $($Game.Id)"
$Deadline = (Get-Date).AddSeconds($End + 240)
while (-not $Game.HasExited -and (Get-Date) -lt $Deadline) { Start-Sleep -Seconds 3 }
if (-not $Game.HasExited) { Stop-Process -Id $Game.Id -Force; "멈춤(시간 넘김) PID $($Game.Id)" }

$Pngs = @(Get-ChildItem -Path (Join-Path $Root "Saved\Screenshots") -Recurse -Filter *.png -ErrorAction SilentlyContinue | Where-Object { $_.LastWriteTime -gt $Before } | Sort-Object LastWriteTime)
if ($Pngs.Count -ne $Shots.Count) {
	"[FAIL] 스크린숏 $($Pngs.Count) 장 ≠ 바란 $($Shots.Count) 장"
	exit 1
}
for ($i = 0; $i -lt $Shots.Count; $i++) { Copy-Item $Pngs[$i].FullName (Join-Path $FrameDir "$($Shots[$i]).png") -Force }
"[젬냥 발걸음 $Tag] 프레임 $($Shots.Count) → $FrameDir"
