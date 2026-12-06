# 사냥꾼 화면 확인(QA-HUN-001 완드 빛 · QA-HUN-004 사라짐) — RHI 단독 게임(L_OpenBeta)에서 Grim.At 시간표로 찍는다.
# 문지기(Start-GrimUnreal)를 거친다. 바깥 타임아웃 없이 게임이 시간표 끝의 quit 로 스스로 닫힌다.
#
#   powershell -File Scripts\Factions\shoot_hunters.ps1              # 창 없이(-RenderOffscreen)
#   powershell -File Scripts\Factions\shoot_hunters.ps1 -Windowed
#
# Grim.At 은 실제 시간(코어 티커)이라 slomo 를 걸면 완드 빛(게임 0.8초) · 사라짐(게임 1.2초 안)이 길게 보인다.
# 찍은 그림은 Saved\QA\hunters\<이름>.jpg(가로 1280) — 문서에 쓸 것만 골라 docs/public/qa 로 옮긴다.
param(
	[int]$Start = 45,
	[int]$ResX = 1600,
	[int]$ResY = 900,
	[switch]$Windowed
)
. "$PSScriptRoot\..\QA\unreal_gate.ps1"

$Exe = "C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe"
$Root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$Project = Join-Path $Root "Grimoire.uproject"
$OutDir = Join-Path $Root "Saved\QA\hunters"
$ShotRoot = Join-Path $Root "Saved\Screenshots"
New-Item -ItemType Directory -Force $OutDir | Out-Null
$Log = Join-Path $OutDir "shoot_hunters.log"
Remove-Item $Log -ErrorAction SilentlyContinue
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8

# 시간표: (실제 초, 명령, 그림 이름 — 찍을 때만)
$Timeline = New-Object System.Collections.ArrayList
function Add-Step([double]$At, [string]$Command, [string]$Shot = "") { [void]$Timeline.Add(@($At, $Command, $Shot)) }
$T = $Start
Add-Step $T "Grim.Weather.Set All Clear 0"; Add-Step ($T + 1) "Grim.Creature.Time 0.45"; Add-Step ($T + 2) "GrimSuperCheat 1"
Add-Step ($T + 3) "Grim.Go Jackalope"
# ① 추적자 완드 빛(불 · 바람 번갈아) — 1/5 속도: 빛 4 초, 한 번 쏘는 주기 약 16 초
$T += 8
# 나무 줄에 가리지 않게 화면마다 0.4 초 앞에 Grim.Hunters.Cam(그 사냥꾼을 5 m 옆에서 보는 고정 카메라)으로 다시 겨눈다
Add-Step $T "Grim.Hunters.Spawn Tracker 14"; Add-Step ($T + 0.5) "slomo 0.2"; Add-Step ($T + 1) "Grim.Hunters.Engage" # 첫 불 빛부터 느리게
for ($i = 1; $i -le 10; $i++) { Add-Step ($T + 1.6 + 2 * $i) "Grim.Hunters.Cam Tracker 5"; Add-Step ($T + 2 + 2 * $i) "shot showui" ("qa-hunter-glow-tracker-{0:D2}" -f $i) }
# ② 쓰러뜨림 → 사라짐 — 1/4 속도: 게임 0.2 · 0.6 · 1.0 · 1.5 초 = 실제 0.8 · 2.4 · 4.0 · 6.0 초
$T += 25
Add-Step $T "slomo 0.25"; Add-Step ($T + 0.5) "Grim.Hunters.Cam Tracker 5"; Add-Step ($T + 1) "Grim.Hunters.Damage 1000 Tracker"
foreach ($Game in @(0.2, 0.6, 1.0, 1.5)) { Add-Step ($T + 1 + $Game * 4) "shot showui" ("qa-hunter-vanish-{0:0.0}s" -f $Game) }
# ③ 대장 완드 빛(어둠) — 싸움이 시작되면 추적자 둘을 부른다
$T += 9
Add-Step $T "slomo 1"; Add-Step ($T + 1) "Grim.Hunters.Spawn Officer 14"; Add-Step ($T + 1.5) "slomo 0.2"; Add-Step ($T + 2) "Grim.Hunters.Engage"
for ($i = 1; $i -le 10; $i++) { Add-Step ($T + 2.6 + 2 * $i) "Grim.Hunters.Cam Officer 6"; Add-Step ($T + 3 + 2 * $i) "shot showui" ("qa-hunter-glow-officer-{0:D2}" -f $i) }
$T += 25
Add-Step $T "slomo 1"; Add-Step ($T + 0.5) "Grim.Cam"; Add-Step ($T + 1) "Grim.Hunters.Dump"; Add-Step ($T + 3) "quit"

$Cmds = (@("r.ScreenPercentage 100") + ($Timeline | ForEach-Object { "Grim.At $($_[0]) $($_[1])" })) -join ","
$Shots = @($Timeline | Where-Object { $_[2] } | ForEach-Object { $_[2] })

$GameArgs = @("`"$Project`"", "/Game/Grimoire/Maps/L_OpenBeta", "-game", "-nosound", "-unattended", "-nosplash", "-nop4", "-log",
	"-windowed", "-ResX=$ResX", "-ResY=$ResY", "-abslog=`"$Log`"", "-ExecCmds=`"$Cmds`"")
if (-not $Windowed) { $GameArgs += "-RenderOffscreen" }
$Game = Start-GrimUnreal -FilePath $Exe -PassThru -Wait -BeforeLaunch { $script:Before = Get-Date } -ArgumentList $GameArgs
"exit=$($Game.ExitCode)"

# 이번 실행에서 생긴 그림을 찍은 차례대로 이름에 맞춘다
$Pngs = @(Get-ChildItem -Path $ShotRoot -Recurse -Filter *.png -ErrorAction SilentlyContinue | Where-Object { $_.LastWriteTime -gt $Before } | Sort-Object LastWriteTime)
Add-Type -AssemblyName System.Drawing
$Codec = [System.Drawing.Imaging.ImageCodecInfo]::GetImageEncoders() | Where-Object { $_.MimeType -eq "image/jpeg" }
$Params = New-Object System.Drawing.Imaging.EncoderParameters(1)
$Params.Param[0] = New-Object System.Drawing.Imaging.EncoderParameter([System.Drawing.Imaging.Encoder]::Quality, [long]80)
$Failed = 0
for ($i = 0; $i -lt $Shots.Count; $i++) {
	$Name = $Shots[$i]
	if ($i -ge $Pngs.Count) { "[FAIL] $Name — 스크린숏 없음"; $Failed++; continue }
	$Image = [System.Drawing.Image]::FromFile($Pngs[$i].FullName)
	$W = [Math]::Min(1280, $Image.Width); $H = [int]($Image.Height * $W / $Image.Width)
	$Small = New-Object System.Drawing.Bitmap($Image, $W, $H)
	$Small.Save((Join-Path $OutDir "$Name.jpg"), $Codec, $Params)
	$Small.Dispose(); $Image.Dispose()
	"[OK]   $Name ← $($Pngs[$i].Name)"
}
"===== 로그"
Select-String -Encoding UTF8 -Path $Log -Pattern "LogGrimHunters|Grim.Go]" | ForEach-Object { $_.Line }
if ($Failed -eq 0) { "PASS" } else { "FAIL ($Failed)" }
