# 젬냥 계약 전 동행 촬영(낮 · 밤 같은 자리 — L_OpenBeta 초원의 채집점 곁 · 연못. 탑 앞마당은 벽 · 화단이 카메라를 가려 옮김) — docs/systems/companion 「확인」.
# 장면: 따라오기 · 날기(2.2 m 턱) · 활공(7 m) · 선물 · 알리기(낮 = 뇌우, 밤 = 검은 개) · 모닥불 · 곁잠 · 깸 · 물 위.
# 프레임은 Saved\GemewCompanionShots\<day|night>\<장면>_<nn>.png — 이어서 make_gemew_board.py 가 JPG · GIF · 콘셉트 나란히 보드를 만든다.
#
#   powershell -File Scripts\Companion\shoot_gemew_companion.ps1          # 낮
#   powershell -File Scripts\Companion\shoot_gemew_companion.ps1 -Night   # 밤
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
$OutDir = Join-Path $Root "Saved\GemewCompanionShots\$Tag"
$LogDir = Join-Path $Root "Saved\QA"
New-Item -ItemType Directory -Force $OutDir, $LogDir | Out-Null
Get-ChildItem $OutDir -Filter *.png -ErrorAction SilentlyContinue | Remove-Item
$Log = Join-Path $LogDir "shoot-gemew-companion-$Tag.log"
Remove-Item $Log -ErrorAction SilentlyContinue
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8

$Items = New-Object System.Collections.ArrayList   # "초 명령"
$Names = New-Object System.Collections.ArrayList   # 찍는 차례의 이름
function At([double]$T, [string]$Cmd) { [void]$Items.Add(("{0:F2} {1}" -f $T, $Cmd)) }
function Shots([string]$Scene, [double]$From, [double]$Step, [int]$Count, [switch]$UI) {
	for ($i = 0; $i -lt $Count; $i++) {
		At ($From + $Step * $i) $(if ($UI) { "shot showui" } else { "shot" })
		[void]$Names.Add([ordered]@{ name = ("{0}_{1:D2}" -f $Scene, $i); t = [Math]::Round($From + $Step * $i, 2) })
	}
}

At 2 $(if ($Night) { "Grim.Creature.Time 0.93 0" } else { "Grim.Creature.Time 0.42 0" })
At 2.5 "Grim.Weather.Set All Clear 0"
At 3 "Grim.Gemew.GoTo Harvest 450"
At 6 "Grim.Gemew.Meet Follow"
# A 따라오기
At 10 "Grim.Gemew.Cam Side 380 70 45 1"
At 10.5 "Grim.Taming.Move 1 0 3"
Shots "follow" 11 0.2 14
# B 날기 — 2.2 m 턱 위로
At 15.5 "Grim.Gemew.Cam Side 520 120 45 1"
At 16 "Grim.Gemew.Ledge 220 260"
Shots "fly" 16.2 0.2 15
# C 활공 — 7 m 블록에서 걸어 떨어짐
At 21 "Grim.Gemew.Ledge 700 200"
At 23 "Grim.Gemew.Cam Side 700 150 50 1"
At 24 "Grim.Taming.Move 1 0 1.5"
Shots "glide" 24.2 0.2 15
# D 앞마당으로 · 선물
At 29 "Grim.Gemew.GoTo Harvest 450"
At 31 "Grim.Gemew.Gift"
At 31.5 "Grim.Gemew.Cam Q34 520 300 45 1"
Shots "gift" 32 0.4 28 -UI
# E 알리기 — 낮 = 뇌우가 섞이기 시작, 밤 = 검은 개
At 44 "Grim.Gemew.Cam Side 340 90 45 1"
At 44.5 $(if ($Night) { "Grim.Creature.Spawn BlackDog 1 0 1600" } else { "Grim.Weather.Set All Thunderstorm 8" })
Shots "callout" 45 0.5 12 -UI
At 52 "Grim.Weather.Set All Clear 2"
# F 모닥불 곁 웅크림(주인이 불 곁에 가만히)
At 54 "Grim.Gemew.Cam Off"
At 54.5 "Grim.Gemew.GoTo Harvest 450"
At 55.5 "Grim.Gemew.Fire 200"
At 63 "Grim.Gemew.Cam Q34 300 90 45"
Shots "campfire" 60 1 6 -UI
# G 곁잠 — 침낭에 누우면 배(가슴) 자리 위
At 66.5 "grim.Survival.Fatigue 90"
At 67 "grim.Survival.SpawnBed 1"
At 68 "grim.Survival.Sleep"
At 71 "Grim.Gemew.Cam Q34 260 150 45"
Shots "sleep" 70 0.75 5 -UI
At 74.5 "grim.Survival.Wake"
Shots "wake" 74.8 0.4 8 -UI
# H 물 위 — 연못 안에서 헤엄치는 주인 곁에 낮게 떠 있음
At 80 "Grim.Gemew.Cam Off"
At 80.5 "Grim.Gemew.GoTo Water"
At 84 "Grim.Gemew.Cam Q34 460 140 45 1"
At 84.5 "Grim.Taming.Move 1 0.2 3"
Shots "water" 85 0.25 14
At 90 "Grim.Gemew.Dump"
At 92 "quit"

$Cmds = "r.ScreenPercentage 100,DisableAllScreenMessages,r.MotionBlurQuality 0," + (($Items | ForEach-Object { $P = $_ -split ' ', 2; "Grim.Base.AfterJoin 1 $($P[0]) $($P[1])" }) -join ",")
# 혼자 자면 밤 건너뛰기 비율(1 로 잘림)을 늘 채운다 — 건너뛰기 전 페이드를 길게 해 곁잠 장면을 붙잡는다(페이드를 그리는 UI 는 아직 없다).
# -ini: 덮어쓰기는 쉼표에서 끊겨 구조체 값을 여러 칸 쓰면 깨진다 — 한 칸만(나머지는 C++ 기본값)
$SleepIni = "-ini:Game:[/Script/Grimoire.GrimSurvivalSettings]:Sleep=(SkipFadeSeconds=120.0)"

$GameArgs = @("`"$Project`"", $Map, "-game", "-nosound", "-unattended", "-nosplash", "-nop4", "-log", "-windowed", "-ResX=$ResX", "-ResY=$ResY",
	"-RenderOffscreen", "-abslog=`"$Log`"", $SleepIni, "-ExecCmds=`"$Cmds`"")
$Game = Start-GrimUnreal -FilePath $Exe -PassThru -BeforeLaunch { $script:Before = Get-Date } -ArgumentList $GameArgs
"[젬냥 촬영 $Tag] $($Names.Count) 장 · PID $($Game.Id)"
$Deadline = (Get-Date).AddSeconds(480)
while (-not $Game.HasExited -and (Get-Date) -lt $Deadline) { Start-Sleep -Seconds 3 }
if (-not $Game.HasExited) { Stop-Process -Id $Game.Id -Force; "멈춤(시간 넘김) PID $($Game.Id)" }

# 한 프레임에 겹친 샷은 하나로 합쳐져 수가 모자랄 수 있다 — 이름은 로그의 스크린샷 시각을 일정표 시각에 맞춰 붙인다(make_gemew_board.py)
$Names | ConvertTo-Json | Set-Content -Encoding UTF8 (Join-Path $OutDir "schedule.json")
"찍힘 $(@(Select-String -Path $Log -Pattern 'Tracing Screenshot').Count) / $($Names.Count)"
python (Join-Path $PSScriptRoot "make_gemew_board.py") --map $Tag
