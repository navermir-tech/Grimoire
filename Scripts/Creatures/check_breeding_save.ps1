# 번식장 저장 → 다시 켜기 확인(헤드리스, 갈래 B — docs/systems/creatures 「번식」). 리슨 서버 하나를 세 번 차례로 띄운다(같은 슬롯).
#
#   powershell -File Scripts\Creatures\check_breeding_save.ps1     # 결과: Saved\BreedingSave\run_*.log 요약 + BREEDSAVE_RESULT fail=0
#
#   A: 거점 · 번식장 · 켈피 암수(충성도 60) → 넣기 → 500초 당기기 → 덤프(남은 시간) → 끔(종료 저장)
#   B: 같은 슬롯으로 켬 → 덤프: 남은 시간이 A 마지막 덤프와 5초 안 → 1200초 당기기 → 새끼가 보관함으로 → 덤프(새끼 색) → 끔
#   C: 같은 슬롯으로 켬 → 덤프: 보관함의 새끼 색 · 크기 · 돌연변이 · 세대가 B 와 같다
# 시간표는 Grim.Save.At(그 프로세스가 준비 — 로컬 폰 — 된 때 기준). -GrimPlayerId 로 주인 id 를 고정한다(세 번 모두 같은 주인).
# 언리얼은 한 번에 하나 — 문지기(Scripts\QA\unreal_gate.ps1)를 잡고 셋을 차례로 띄운다.
param(
	[int]$Port = 17795,
	[string]$Slot = "BreedCheck",
	# 띄우지 않고 지난 로그(Saved\BreedingSave)만 다시 견준다
	[switch]$ParseOnly
)

$UE = "C:\Program Files\Epic Games\UE_5.8"
$Exe = "$UE\Engine\Binaries\Win64\UnrealEditor-Cmd.exe"
$Root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$Project = Join-Path $Root "Grimoire.uproject"
$OutDir = Join-Path $Root "Saved\BreedingSave"
$SlotDir = Join-Path $Root "Saved\SaveGames\Grimoire\$Slot"
New-Item -ItemType Directory -Force $OutDir | Out-Null

$Map = "/Game/Grimoire/Maps/L_M1_Sandbox?listen?SaveSlot=$Slot"
$Common = @("-game", "-GrimStartingSpells", "-nullrhi", "-nosound", "-unattended", "-nosplash", "-nop4", "-log", "-windowed", "-ResX=320", "-ResY=240")
$Logs = @{}
foreach ($Name in @("A", "B", "C")) { $Logs[$Name] = Join-Path $OutDir "run_$Name.log"; if (-not $ParseOnly) { Remove-Item $Logs[$Name] -ErrorAction SilentlyContinue } }

function Start-Run([string]$Name, [string[]]$Cmds) {
	$ArgList = @("`"$Project`"", $Map, "-port=$Port", "-GrimPlayerId=BreedHost", "-abslog=`"$($Logs[$Name])`"", "-ExecCmds=`"$($Cmds -join ",")`"") + $Common
	return Start-Process -FilePath $Exe -PassThru -ArgumentList $ArgList
}

if (-not $ParseOnly) {
. "$PSScriptRoot\..\QA\unreal_gate.ps1"
Enter-UnrealGate -Map L_M1_Sandbox
Remove-Item -Recurse -Force $SlotDir -ErrorAction SilentlyContinue
$Started = @()
try {
	# 언리얼 바깥에 시간 제한을 걸지 않는다 — 스스로 Grim.Save.Quit 으로 꺼진다.
	$A = Start-Run "A" @(
		"Grim.Save.At 3 Grim.Breed.Stage Host Kelpie 60 0",
		"Grim.Save.At 6 Grim.Breed.Start Host",
		"Grim.Save.At 7 Grim.Breed.Skip 500",
		"Grim.Save.At 11 Grim.Breed.Dump Local",
		"Grim.Save.At 11.2 Grim.Save.Quit")
	$Started += $A; $A.WaitForExit()
	$B = Start-Run "B" @(
		"Grim.Save.At 4 Grim.Breed.Dump Local",
		"Grim.Save.At 6 Grim.Breed.Skip 1200",
		"Grim.Save.At 9 Grim.Breed.Dump Local",
		"Grim.Save.At 9.2 Grim.Save.Quit")
	$Started += $B; $B.WaitForExit()
	$C = Start-Run "C" @(
		"Grim.Save.At 4 Grim.Breed.Dump Local",
		"Grim.Save.At 5 Grim.Save.Quit")
	$Started += $C; $C.WaitForExit()
} finally { Exit-UnrealGate $Started }
}

foreach ($Name in @("A", "B", "C")) {
	"===== run_$Name.log"
	Select-String -Encoding UTF8 -Path $Logs[$Name] -Pattern "번식|새끼|BreedStage|BreedStart|BreedSkip|breedpen|breedchild|BreedDump|Error: " |
		Where-Object { $_.Line -notmatch 'LogPython' } | ForEach-Object { $_.Line -replace '^\[[^\]]*\]\[[^\]]*\]', '' }
}

function Get-Lines([string]$Name, [string]$Kind) {
	Select-String -Encoding UTF8 -Path $Logs[$Name] -Pattern "\] $Kind " | ForEach-Object { $_.Line -replace '^.*\] (breed\w+ )', '$1' }
}
$Fail = 0
$PenA = @(Get-Lines "A" "breedpen")
$PenB = @(Get-Lines "B" "breedpen")
$RemainA = if ($PenA.Count -ge 1 -and $PenA[-1] -match 'remain=(\d+)') { [int]$Matches[1] } else { -1 }
# 다시 켠 뒤 번식장이 읽은 남은 시간(「번식장 … 를 읽었다: … 남은 X초」)을 끄기 0.2초 전 덤프와 견준다(2초 안).
# B 의 첫 덤프는 읽은 뒤 몇 초 더 센 값이라 견주지 않는다 — 켜져 있는 동안 세는 것이 맞다.
$Loaded = Select-String -Encoding UTF8 -Path $Logs["B"] -Pattern '를 읽었다: .* 남은 ([\d.]+)초' | Select-Object -First 1
$RemainB = if ($Loaded) { [double]$Loaded.Matches[0].Groups[1].Value } else { -1 }
"남은 시간: 끄기 전 덤프 $RemainA 초 · 다시 켜 읽은 값 $RemainB 초"
if ($RemainA -le 0 -or $RemainB -le 0 -or [Math]::Abs($RemainA - $RemainB) -ge 2) { $Fail++; "남은 시간 차이가 2초 이상(또는 없음)" }
if ($PenB.Count -lt 1 -or $PenB[0] -notmatch 'state=[12] ') { $Fail++; "다시 켠 뒤 번식 중이 아님: $($PenB[0])" }

$ChildB = @(Get-Lines "B" "breedchild")
$ChildC = @(Get-Lines "C" "breedchild")
"새끼(B): $($ChildB -join ' | ')"
"새끼(C): $($ChildC -join ' | ')"
if ($ChildB.Count -ne 1) { $Fail++; "B 에서 보관함의 새끼가 하나가 아님($($ChildB.Count))" }
elseif ($ChildC.Count -ne 1 -or $ChildC[0] -ne $ChildB[0]) { $Fail++; "다시 켠 뒤 새끼 기록이 다름" }
if ($ChildB.Count -ge 1 -and $ChildB[0] -notmatch 'gen=1 ') { $Fail++; "새끼 세대가 1 이 아님" }
"BREEDSAVE_RESULT fail=$Fail"
