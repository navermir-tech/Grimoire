# 젬냥 결정 빛(기분 여덟 색 — Q355) · 곁잠(눕는 자세 · 잠 카메라 — Q354) 촬영. L_OpenBeta 초원 같은 자리, 낮 · 밤 — docs/systems/companion 「확인」.
# 프레임은 Saved\GemewRestShots\<day|night>\<장면>_<nn>.png — 이어서 make_gemew_rest_board.py 가 보드를 만든다.
#
#   powershell -File Scripts\Companion\shoot_gemew_rest.ps1          # 낮
#   powershell -File Scripts\Companion\shoot_gemew_rest.ps1 -Night   # 밤
param(
	[switch]$Night,
	[string]$Map = "/Game/Grimoire/Maps/L_OpenBeta",
	[int]$ResX = 1280,
	[int]$ResY = 720
)
. "$PSScriptRoot\..\QA\unreal_gate.ps1"

$UE = "C:\Program Files\Epic Games\UE_5.8"
$Exe = "$UE\Engine\Binaries\Win64\UnrealEditor-Cmd.exe"
$Root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$Project = Join-Path $Root "Grimoire.uproject"
$Tag = if ($Night) { "night" } else { "day" }
$OutDir = Join-Path $Root "Saved\GemewRestShots\$Tag"
$LogDir = Join-Path $Root "Saved\QA"
New-Item -ItemType Directory -Force $OutDir, $LogDir | Out-Null
Get-ChildItem $OutDir -Filter *.png -ErrorAction SilentlyContinue | Remove-Item
$Log = Join-Path $LogDir "shoot-gemew-rest-$Tag.log"
Remove-Item $Log -ErrorAction SilentlyContinue
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8

$Items = New-Object System.Collections.ArrayList
$Names = New-Object System.Collections.ArrayList
function At([double]$T, [string]$Cmd) { [void]$Items.Add(("{0:F2} {1}" -f $T, $Cmd)) }
function Shot([string]$Name, [double]$T, [switch]$UI) {
	At $T $(if ($UI) { "shot showui" } else { "shot" })
	[void]$Names.Add([ordered]@{ name = $Name; t = [Math]::Round($T, 2) })
}

At 2 $(if ($Night) { "Grim.Creature.Time 0.93 0" } else { "Grim.Creature.Time 0.42 0" })
At 2.5 "Grim.Weather.Set All Clear 0"
At 3 "Grim.Gemew.GoTo Harvest 450"
At 6 "Grim.Gemew.Meet Follow"
At 8 "Grim.Gemew.NameWindow Later"
# A 결정 빛 — 기분 여덟 색(얼굴 앞에서)
# 새 재질 셰이더가 처음 컴파일되는 동안 기본 재질로 그려질 수 있어 조금 기다린다
At 14 "Grim.Gemew.Cam Front 175 52 32"
$T = 15
foreach ($Mood in @("Calm", "Joy", "Curious", "Surprise", "Sleepy", "Wary", "Sulky", "Affection")) {
	At $T "Grim.Gemew.ForceMood $Mood 6"
	Shot "crystal_$Mood" ($T + 1.2)
	$T += 2
}
At $T "Grim.Gemew.Cam Q34 200 55 35"
$T += 0.5
foreach ($Mood in @("Calm", "Joy", "Wary", "Affection")) {
	At $T "Grim.Gemew.ForceMood $Mood 6"
	Shot "crystalq_$Mood" ($T + 1.2)
	$T += 2
}
# B 곁잠 — 침대(잠 카메라 · 3 인칭 둘)
At 41 "Grim.Gemew.Cam Off"
At 41.5 "grim.Survival.Fatigue 90"
At 42 "grim.Survival.SpawnBed 0"
At 43 "grim.Survival.Sleep"
Shot "bed_sleepcam_0" 47 -UI
Shot "bed_sleepcam_1" 48.5
At 49.5 "Grim.Gemew.Cam Side 260 110 50"
Shot "bed_side" 50.5
At 51 "Grim.Gemew.Cam Q34 300 170 50"
Shot "bed_q34" 52
At 52.5 "Grim.Gemew.Cam Top 230 0 55"
Shot "bed_top" 53.5
At 54 "Grim.Gemew.Cam Off"
At 54.5 "grim.Survival.Wake"
Shot "bed_wake" 56 -UI
# C 곁잠 — 침낭(7 m 옆으로 걸어가서)
At 58 "Grim.Taming.Move 0 1 1.2"
At 61 "grim.Survival.Fatigue 90"
At 61.5 "grim.Survival.SpawnBed 1"
At 62.5 "grim.Survival.Sleep"
Shot "roll_sleepcam" 67 -UI
At 68 "Grim.Gemew.Cam Side 240 90 50"
Shot "roll_side" 69
At 69.5 "Grim.Gemew.Cam Q34 280 150 50"
Shot "roll_q34" 70.5
At 71 "Grim.Gemew.Cam Off"
At 71.5 "grim.Survival.Wake"
Shot "roll_wake" 73.5 -UI
At 75 "Grim.Gemew.Dump"
At 76 "quit"

$Cmds = "r.ScreenPercentage 100,DisableAllScreenMessages,r.MotionBlurQuality 0," + (($Items | ForEach-Object { $P = $_ -split ' ', 2; "Grim.Base.AfterJoin 1 $($P[0]) $($P[1])" }) -join ",")
# 혼자 자면 밤 건너뛰기 비율(1 로 잘림)을 늘 채운다 — 건너뛰기 전 페이드를 길게 해 곁잠 장면을 붙잡는다(페이드를 그리는 UI 는 아직 없다).
# -ini: 덮어쓰기는 쉼표에서 끊겨 구조체 값을 여러 칸 쓰면 깨진다 — 한 칸만(나머지는 C++ 기본값)
$SleepIni = "-ini:Game:[/Script/Grimoire.GrimSurvivalSettings]:Sleep=(SkipFadeSeconds=120.0)"

$GameArgs = @("`"$Project`"", $Map, "-game", "-nosound", "-unattended", "-nosplash", "-nop4", "-log", "-windowed", "-ResX=$ResX", "-ResY=$ResY",
	"-RenderOffscreen", "-abslog=`"$Log`"", $SleepIni, "-ExecCmds=`"$Cmds`"")
$Game = Start-GrimUnreal -FilePath $Exe -PassThru -ArgumentList $GameArgs
"[젬냥 쉼 · 결정 빛 촬영 $Tag] $($Names.Count) 장 · PID $($Game.Id)"
$Deadline = (Get-Date).AddSeconds(480)
while (-not $Game.HasExited -and (Get-Date) -lt $Deadline) { Start-Sleep -Seconds 3 }
if (-not $Game.HasExited) { Stop-Process -Id $Game.Id -Force; "멈춤(시간 넘김) PID $($Game.Id)" }

$Names | ConvertTo-Json | Set-Content -Encoding UTF8 (Join-Path $OutDir "schedule.json")
"찍힘 $(@(Select-String -Path $Log -Pattern 'Tracing Screenshot').Count) / $($Names.Count)"
python (Join-Path $PSScriptRoot "make_gemew_rest_board.py") --map $Tag
