# 피곤함을 푸는 음료 확인(헤드리스, Q164): 혼자 하는 게임(-game -nullrhi), 맵 L_Tower.
# 가방에서 깨움차 · 각성 강장제를 마셔 피곤함이 풀리고, 하루 제한(깨움차 2 · 강장제 1)에 걸리면 못 마시며(아이템 그대로),
# 밤에 자서 날짜가 넘어가면(밤 건너뛰기 — 자정을 지난다) 다시 마실 수 있는지 서버 로그로 본다.
#
#   powershell -File Scripts\Survival\check_drinks.ps1     # 끝 줄 DRINKCHECK_RESULT fail=0
#
# 시간표(시작 기준 초). 칸: 0 깨움차 ×3 · 1 각성 강장제 ×2. 시작하자마자 22시(밤).
#   20 비우고 지급 · 22 피곤함 90
#   24 깨움차 1   기대: 약 90 → 65 (1/2잔) — 명령 사이에 피곤함이 조금 쌓이므로 판정은 전 · 후 차이
#   26 깨움차 2   기대: 65 → 40 (2/2잔)
#   28 깨움차 3   기대: 하루 제한(2잔) — 피곤함 · 아이템 그대로
#   30 강장제 1   기대: 40 → 0
#   31 피곤함 70
#   32 강장제 2   기대: 하루 제한(1잔)
#   34 그 자리에서 잔다 → 밤 건너뛰기(다음 날 아침)
#   46 피곤함 70 · 47 깨움차   기대: 다음 날 70 → 45 (1/2잔)
param(
	[int]$RunSeconds = 150,
	# 게임을 띄우지 않고 지난 로그만 다시 본다
	[switch]$SkipRun
)
. "$PSScriptRoot\..\QA\unreal_gate.ps1"

$UE = "C:\Program Files\Epic Games\UE_5.8"
$Exe = "$UE\Engine\Binaries\Win64\UnrealEditor-Cmd.exe"
$Root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$Project = Join-Path $Root "Grimoire.uproject"
$OutDir = Join-Path $Root "Saved\NetCheck"
New-Item -ItemType Directory -Force $OutDir | Out-Null
$Log = Join-Path $OutDir "drinks.log"
if (-not $SkipRun) { Remove-Item $Log -ErrorAction SilentlyContinue }

$Common = @("-game", "-nullrhi", "-nosound", "-unattended", "-nosplash", "-nop4", "-log", "-windowed", "-ResX=320", "-ResY=240")

$Cmds = @(
	"grim.Time.Set 22",
	"Grim.Items.At 20 Clear",
	"Grim.Items.At 20.5 Give WakeTea 3",
	"Grim.Items.At 21 Give WakeTonic 2",
	"grim.Survival.At 22 Fatigue 90",
	"Grim.Items.At 23 Dump",
	"Grim.Items.At 24 Use 0",
	"Grim.Items.At 26 Use 0",
	"Grim.Items.At 28 Use 0",
	"Grim.Items.At 29 Dump",
	"Grim.Items.At 30 Use 1",
	"grim.Survival.At 31 Fatigue 70",
	"Grim.Items.At 32 Use 1",
	"Grim.Items.At 33 Dump",
	"grim.Survival.At 34 Sleep",
	"grim.Survival.At 45 Dump",
	"grim.Survival.At 46 Fatigue 70",
	"Grim.Items.At 47 Use 0",
	"Grim.Items.At 48 Dump"
) -join ","

if (-not $SkipRun) {
	$Game = Start-GrimUnreal -FilePath $Exe -PassThru -ArgumentList (@("`"$Project`"", "/Game/Grimoire/Maps/L_Tower", "-abslog=`"$Log`"", "-ExecCmds=`"$Cmds`"") + $Common)
	Start-Sleep -Seconds $RunSeconds
	if (-not $Game.HasExited) { Stop-Process -Id $Game.Id -Force }
}

$Fail = 0
function Check([string]$Name, [bool]$Ok, [string]$Detail) {
	if ($Ok) { "PASS  $Name  $Detail" } else { "FAIL  $Name  $Detail"; $script:Fail++ }
}

$Drank = @(Select-String -Path $Log -Pattern "\[Server\].*을\(를\) 마셨다 — 피곤함" | ForEach-Object { $_.Line })
$Limit = @(Select-String -Path $Log -Pattern "\[Server\].*하루 제한" | ForEach-Object { $_.Line })
$Drank | ForEach-Object { "  $_" }
$Limit | ForEach-Object { "  $_" }

function DayOf([string]$Line) { if ($Line -match "\(Day (\d+),") { [int]$Matches[1] } else { -1 } }
# 「마셨다」 줄이 그 음료 · 그 잔 번호이고, 피곤함이 Restore 만큼(0 아래로는 안 감) 줄었는가 — 명령 사이에 피곤함이 조금 쌓이므로 전 · 후 차이로 본다
function IsDrink([string]$Line, [string]$Item, [string]$Cup, [double]$Restore) {
	if ($Line -notmatch "$Item 을\(를\) 마셨다 — 피곤함 ([\d.]+) → ([\d.]+) \(Day \d+, ${Cup}잔\)") { return $false }
	$Before = [double]$Matches[1]; $After = [double]$Matches[2]
	[Math]::Abs($After - [Math]::Max([double]0, $Before - $Restore)) -lt 0.05
}
function At([int]$Index) { if ($Drank.Count -gt $Index) { $Drank[$Index] } else { "" } }

Check "깨움차 1잔(−25)" (IsDrink (At 0) "WakeTea" "1/2" 25) (At 0)
Check "깨움차 2잔(−25)" (IsDrink (At 1) "WakeTea" "2/2" 25) (At 1)
Check "깨움차 3잔째는 막힘" (@($Limit | Where-Object { $_ -match "WakeTea 하루 제한\(2잔\)" }).Count -ge 1) ""
Check "강장제 1잔(−50, 0 아래로 안 감)" (IsDrink (At 2) "WakeTonic" "1/1" 50) (At 2)
Check "강장제 2잔째는 막힘" (@($Limit | Where-Object { $_ -match "WakeTonic 하루 제한\(1잔\)" }).Count -ge 1) ""
$Skipped = @(Select-String -Path $Log -Pattern "밤 건너뜀 —" | ForEach-Object { $_.Line })
Check "밤 건너뛰기" ($Skipped.Count -ge 1) $(if ($Skipped.Count -ge 1) { $Skipped[0] })
Check "다음 날 다시 마심" ((IsDrink (At 3) "WakeTea" "1/2" 25) -and (DayOf (At 3)) -eq (DayOf (At 0)) + 1) (At 3)
$Dumps = @(Select-String -Path $Log -Pattern "\[ItemsDump.*WakeTea" | ForEach-Object { $_.Line })
Check "막힌 깨움차 3잔째는 가방에 남는다(3 → 1)" (@($Dumps | Where-Object { $_ -match "0:WakeTea×1 1:WakeTonic×2 " }).Count -ge 1) ""
Check "막힌 강장제 2잔째는 가방에 남는다(2 → 1)" (@($Dumps | Where-Object { $_ -match "0:WakeTea×1 1:WakeTonic×1 " }).Count -ge 1) ""
$Dumps | ForEach-Object { "  $_" }

"DRINKCHECK_RESULT fail=$Fail"
