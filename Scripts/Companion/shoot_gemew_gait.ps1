# 젬냥 걸음 · 날아 따라가기 촬영(Q360 속도 사다리) — 격자 판 위 옆 카메라, 전 · 후 나란히 GIF 의 프레임 — docs/systems/companion 「확인」.
# 장면(게임 시간): 서 있음 → 주인 걷기 시작(뜸) → 달리기 800(날아 따라옴) → 멈춤(맴돌다 내려앉음) → 짧게 몇 걸음(트롯) → 물어 오기.
# 시간을 늦춰(slomo) 게임 0.1 초마다 한 장. 프레임은 Saved\GemewGait\<Tag>\<장면>_<nnn>.png, 이어서 make_gemew_gait_gif.py 가 전 · 후 GIF 를 만든다.
#
#   powershell -File Scripts\Companion\shoot_gemew_gait.ps1 -Tag after
#   powershell -File Scripts\Companion\shoot_gemew_gait.ps1 -Tag before   # 지금 main 빌드에서(격자 판 · 주인 속도 명령만 더해) 찍는다
param(
	[string]$Tag = "after",
	[string]$Map = "/Game/Grimoire/Maps/L_M1_Sandbox",
	[double]$Slomo = 0.2,
	[int]$ResX = 960,
	[int]$ResY = 540
)
. "$PSScriptRoot\..\QA\unreal_gate.ps1"

$UE = "C:\Program Files\Epic Games\UE_5.8"
$Exe = "$UE\Engine\Binaries\Win64\UnrealEditor-Cmd.exe"
$Root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$Project = Join-Path $Root "Grimoire.uproject"
$LogDir = Join-Path $Root "Saved\QA"
$ShotRoot = Join-Path $Root "Saved\Screenshots"
$FrameDir = Join-Path $Root "Saved\GemewGait\$Tag"
New-Item -ItemType Directory -Force $LogDir, $FrameDir | Out-Null
Get-ChildItem $FrameDir -Filter *.png -ErrorAction SilentlyContinue | Remove-Item
$Log = Join-Path $LogDir "shoot-gemew-gait-$Tag.log"
Remove-Item $Log -ErrorAction SilentlyContinue
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8

$Cmds = New-Object System.Collections.ArrayList
$Shots = New-Object System.Collections.ArrayList
$Start = 16.0   # 이때(실제 초) 늦춤을 건다 — 그 전은 자리 잡기
function Real([double]$G) { return $Start + $G / $Slomo }
function At([double]$RealT, [string]$Cmd) { [void]$Cmds.Add(("Grim.At {0:F2} {1}" -f $RealT, $Cmd)) }
function AtG([double]$G, [string]$Cmd) { At (Real $G) $Cmd }
function Walk-Owner([double]$G, [double]$Fwd, [double]$GameSeconds) { AtG $G ("Grim.Taming.Move {0} 0 {1:F2}" -f $Fwd, ($GameSeconds / $Slomo)) }
function Shots([string]$Scene, [double]$From, [double]$To, [double]$Step) {
	$i = 0
	for ($G = $From; $G -lt $To - 1e-6; $G += $Step) {
		AtG $G "shot"
		[void]$Shots.Add(("{0}_{1:D3}" -f $Scene, $i))
		$i++
	}
}

# 자리 잡기(보통 빠르기)
At 2 "Grim.Creature.Time 0.42 0"
At 2.5 "Grim.Weather.Set All Clear 0"
At 3 "Grim.Creature.Time 0.42 0"
At 5 "Grim.Gemew.Grid 60 16"
At 7 "Grim.Gemew.Meet Follow"
At 8 "Grim.Gemew.NameWindow Later"
At 10 "Grim.Gemew.Cam Side 430 70 45 1"
At $Start ("slomo {0}" -f $Slomo)

# A 서 있음 · B 걷기 시작(500 — 뜸)
Shots "walk" 0 7 0.1
Walk-Owner 2 1 5
# C 달리기 800(날아 따라옴)
AtG 6.95 "Grim.Gemew.OwnerSpeed 800"
Walk-Owner 7 1 2.5
Shots "run" 7 9.5 0.1
# D 멈춤 — 맴돌다 내려앉음 · 가만히
AtG 9.5 "Grim.Gemew.OwnerSpeed Reset"
Shots "stop" 9.5 15 0.1
# E 짧게 몇 걸음(앞으로 2.25 m 세 번 — 한 번은 250 cm 안이라 뜨지 않고, 곁 자리에서 3 m 넘게 멀어지면 트롯으로 따라붙음)
Walk-Owner 15.5 1 0.45
Walk-Owner 17.5 1 0.45
Walk-Owner 19.5 1 0.45
Shots "short" 15 23 0.1
# F 물어 오기
AtG 23 "Grim.Gemew.Gift"
Shots "fetch" 23.2 43 0.2
AtG 43.2 "Grim.Gemew.Dump"
AtG 43.5 "slomo 1"
At ((Real 43.5) + 2) "quit"

$CmdLine = "r.ScreenPercentage 100,DisableAllScreenMessages,r.MotionBlurQuality 0,r.Streaming.PoolSize 3000," + ($Cmds -join ",")
$GameArgs = @("`"$Project`"", $Map, "-game", "-nosound", "-unattended", "-nosplash", "-nop4", "-log", "-windowed", "-ResX=$ResX", "-ResY=$ResY",
	"-RenderOffscreen", "-abslog=`"$Log`"", "-ExecCmds=`"$CmdLine`"")
$Game = Start-GrimUnreal -FilePath $Exe -PassThru -BeforeLaunch { $script:Before = Get-Date } -ArgumentList $GameArgs
$End = (Real 43.5) + 2
"[젬냥 걸음 $Tag] $($Shots.Count) 장 · 약 $([int]$End) 초 · PID $($Game.Id)"
$Deadline = (Get-Date).AddSeconds($End + 240)
while (-not $Game.HasExited -and (Get-Date) -lt $Deadline) { Start-Sleep -Seconds 3 }
if (-not $Game.HasExited) { Stop-Process -Id $Game.Id -Force; "멈춤(시간 넘김) PID $($Game.Id)" }

$Pngs = @(Get-ChildItem -Path $ShotRoot -Recurse -Filter *.png -ErrorAction SilentlyContinue | Where-Object { $_.LastWriteTime -gt $Before } | Sort-Object LastWriteTime)
if ($Pngs.Count -ne $Shots.Count) {
	# 중간에 빠지면 뒤 이름이 밀린다 — 옮기지 않고 실패(다시 찍는다)
	"[FAIL] 스크린숏 $($Pngs.Count) 장 ≠ 바란 $($Shots.Count) 장"
	exit 1
}
for ($i = 0; $i -lt $Shots.Count; $i++) { Copy-Item $Pngs[$i].FullName (Join-Path $FrameDir "$($Shots[$i]).png") -Force }
"[젬냥 걸음 $Tag] 프레임 $($Shots.Count) → $FrameDir"
Select-String -Path $Log -Pattern "날아 따라가기|Grim.Gemew.Grid|OwnerSpeed|선물|젬냥 애님" | ForEach-Object { $_.Line } | Select-Object -First 60
