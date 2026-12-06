# 감기 · 열병 낫기 · 약 · 들풀 반지 · 붕대(출혈 멎음) 확인(헤드리스, Q190 · Q163 · Q202 · Q295): 혼자 하는 게임(-game -nullrhi), 맵 L_Tower.
# 추위는 시험 저항(grim.Survival.Resist 0 -3 → 추위 모자람 3)으로 만들고, 서버 로그 · 생존 덤프(Recover=감기/열병 남은 낫는 시간)로 본다.
#
#   powershell -File Scripts\Survival\check_sickness.ps1     # 끝 줄 SICKCHECK_RESULT fail=0
#
# 시간표(시작 기준 초). 칸: 0 들꽃차 ×2 · 1 들풀 반지 · 2 붕대 · 3 해독 물약
#   20 비우고 지급 · 21 감기 걸기 · 22 추위 모자람 3(시험 저항 −3)
#   23 덤프(낫는 시간 300) · 43 덤프(추운 20초 — 그대로 300)
#   44 저항 0(정상 체온) · 64 덤프(정상 20초 — 약 280)
#   65 들꽃차 → 280 → 130 · 67 들꽃차 → 0 → 나음(「약」)
#   69 덤프(감기 없음) · 70 반지 끼기 · 71 덤프(Regen=0.10)
#   72 HP 50 · 출혈 상처 2 · 73 붕대 → 상처 2 멎음(HP 는 채우지 않음 — Q295)
#   74 열병 걸기 · 75 해독 물약 → 바로 나음 · 76 덤프
param(
	[int]$RunSeconds = 110,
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
$Log = Join-Path $OutDir "sickness.log"
if (-not $SkipRun) { Remove-Item $Log -ErrorAction SilentlyContinue }

$Common = @("-game", "-nullrhi", "-nosound", "-unattended", "-nosplash", "-nop4", "-log", "-windowed", "-ResX=320", "-ResY=240")

$Cmds = @(
	"grim.Time.Set 12",
	"Grim.Items.At 20 Clear",
	"Grim.Items.At 20.2 Give PetalTea 2",
	"Grim.Items.At 20.4 Give WildgrassRing 1",
	"Grim.Items.At 20.6 Give Bandage 1",
	"Grim.Items.At 20.8 Give AntidotePotion 1",
	"grim.Survival.At 21 Sick 1",
	"grim.Survival.At 22 Resist 0 -3",
	"grim.Survival.At 23 Dump",
	"grim.Survival.At 43 Dump",
	"grim.Survival.At 44 Resist 0 0",
	"grim.Survival.At 64 Dump",
	"Grim.Items.At 65 Use 0",
	"Grim.Items.At 67 Use 0",
	"grim.Survival.At 69 Dump",
	"Grim.Items.At 70 Use 1",
	"grim.Survival.At 71 Dump",
	"grim.Survival.At 72 Health 50",
	"grim.Survival.At 72.2 Bleed 2",
	"Grim.Items.At 73 Use 2",
	"grim.Survival.At 74 Sick 2",
	"Grim.Items.At 75 Use 3",
	"grim.Survival.At 76 Dump"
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

$Dumps = @(Select-String -Path $Log -Pattern "\[SurvivalDump Server\]" | ForEach-Object { $_.Line })
$Dumps | ForEach-Object { "  $($_ -replace '^.*\[SurvivalDump', '[SurvivalDump')" }
function DumpAt([int]$Index) { if ($Dumps.Count -gt $Index) { $Dumps[$Index] } else { "" } }
function RecoverCold([string]$Line) { if ($Line -match "Recover=([\d.]+)/") { [double]$Matches[1] } else { -1 } }
function Field([string]$Line, [string]$Name) { if ($Line -match "$Name=([-\d.]+)") { [double]$Matches[1] } else { -999 } }

$D0 = DumpAt 0; $D1 = DumpAt 1; $D2 = DumpAt 2; $D3 = DumpAt 3; $D4 = DumpAt 4; $D5 = DumpAt 5
Check "감기 걸림 · 추위 모자람 3" (($D0 -match "Status\.Sick\.Cold") -and ($D0 -match "Deficit=3/0")) ""
# 걸고(21초) 추위를 만들기(22초)까지 1~2초는 정상 체온이라 조금 준다 — 300 근처
Check "낫는 시간 약 300" ((RecoverCold $D0) -ge 295 -and (RecoverCold $D0) -le 300) "$(RecoverCold $D0)"
Check "추운 20초 — 낫는 시간 그대로" ([Math]::Abs((RecoverCold $D1) - (RecoverCold $D0)) -lt 0.5 -and ($D1 -match "Status\.Sick\.Cold")) "$(RecoverCold $D0) → $(RecoverCold $D1)"
$Drop = (RecoverCold $D1) - (RecoverCold $D2)
Check "정상 체온 20초 — 그만큼 줄어든다" ($Drop -ge 17 -and $Drop -le 25 -and ($D2 -match "Deficit=0/0")) "$(RecoverCold $D1) → $(RecoverCold $D2)"
$Tea = @(Select-String -Path $Log -Pattern "Status\.Sick\.Cold 낫는 시간" | ForEach-Object { $_.Line })
$Tea | ForEach-Object { "  $_" }
Check "들꽃차 한 잔 −150초" ($Tea.Count -ge 1 -and $Tea[0] -match "낫는 시간 (\d+) → (\d+)초" -and ([double]$Matches[1] - [double]$Matches[2]) -eq 150) $(if ($Tea.Count -ge 1) { $Tea[0] })
Check "들꽃차 두 잔 — 감기 나음(약)" (@(Select-String -Path $Log -Pattern "Status\.Sick\.Cold 이\(가\) 나았다 — 약").Count -ge 1 -and -not ($D3 -match "Status\.Sick")) ""
Check "들풀 반지 — HP 자연 회복 보너스 0.10" ([Math]::Abs((Field $D4 "Regen") - 0.1) -lt 0.001) "Regen=$(Field $D4 'Regen')"
$Bandage = @(Select-String -Path $Log -Pattern "Bandage 을\(를\) 감았다: 상처 (\d+) 멎음" | ForEach-Object { $_.Line })
Check "붕대 — 출혈 상처 2 멎음(Q295)" ($Bandage.Count -ge 1 -and $Bandage[0] -match "상처 2 멎음") $(if ($Bandage.Count -ge 1) { $Bandage[0] })
Check "붕대 뒤 덤프 — 상처 0 · 출혈 태그 없음" (($D5 -match "Wounds=0 ") -and -not ($D5 -match "Status\.Bleeding")) ""
Check "해독 물약 — 열병 바로 나음" ((@(Select-String -Path $Log -Pattern "AntidotePotion 을\(를\) 마셨다.*질병 나음").Count -ge 1) -and -not ($D5 -match "Status\.Sick")) ""

"SICKCHECK_RESULT fail=$Fail"
