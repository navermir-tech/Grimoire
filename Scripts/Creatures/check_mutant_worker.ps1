# 「M5 완료」 확인(헤드리스, 갈래 B · W — docs/systems/m5-plan): 번식장에서 난 돌연변이 켈피 새끼가 거점에서 마른 밭에 물을 준다.
# 혼자 L_M1_Sandbox 를 -nullrhi 로 띄워 돌연변이 확률을 1 로 두고(grim.Breed.MutantChance — 개발 빌드만) 켈피 암수를 넣어 시간을 당긴 뒤,
# 부모를 보관함으로 넣고(Grim.Breed.Stow — 일꾼이 새끼 하나만 남게) 새끼를 풀어놓고 밭에 심는다. 일꾼 덤프에서 새끼 씨앗이 물 주기를 하고, 밭이 젖어야 한다.
# 값은 Q433 「이대로」 — 돌연변이 일 속도 1.5 배(CreatureWork.csv MutantSpeed), 밭 물기 60초 아래면 물 주기.
#
#   powershell -File Scripts\Creatures\check_mutant_worker.ps1       # 결과: Saved\MutantWorker\run.log 요약 + MUTANTWORK_RESULT fail=0
param([int]$WaitSeconds = 90)

$UE = "C:\Program Files\Epic Games\UE_5.8"
$Exe = "$UE\Engine\Binaries\Win64\UnrealEditor-Cmd.exe"
$Root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$Project = Join-Path $Root "Grimoire.uproject"
$OutDir = Join-Path $Root "Saved\MutantWorker"
$Log = Join-Path $OutDir "run.log"
New-Item -ItemType Directory -Force $OutDir | Out-Null
Remove-Item $Log -ErrorAction SilentlyContinue

$Steps = @(
	@(5, "GrimSuperCheat 1"), @(5.5, "grim.Breed.MutantChance 1"),
	@(6, "Grim.Breed.Stage Host Kelpie 60 1"), @(8, "Grim.Breed.Start Host"), @(9, "Grim.Breed.Skip 1200"), @(10, "Grim.Breed.Dump Local"),
	@(11, "Grim.Breed.Stow Host"), @(12, "Grim.Breed.Release Host"), @(13, "Grim.Work.Plant")
)
for ($t = 20; $t -le $WaitSeconds; $t += 10) { $Steps += , @($t, "Grim.Work.Dump") }
$Steps += @(@(($WaitSeconds + 1), "Grim.Breed.Dump Local"), @(($WaitSeconds + 2), "quit"))
$Exec = ($Steps | ForEach-Object { "Grim.At $($_[0]) $($_[1])" }) -join ","

. "$PSScriptRoot\..\QA\unreal_gate.ps1"
Enter-UnrealGate -Map L_M1_Sandbox
$P = $null
try {
	# 언리얼 바깥에 시간 제한을 걸지 않는다 — 시간표 끝의 quit 으로 꺼진다.
	$P = Start-Process -FilePath $Exe -PassThru -ArgumentList @("`"$Project`"", "/Game/Grimoire/Maps/L_M1_Sandbox", "-game", "-GrimStartingSpells", "-nullrhi", "-nosound",
		"-unattended", "-nosplash", "-nop4", "-log", "-abslog=`"$Log`"", "-ExecCmds=`"$Exec`"")
	$P.WaitForExit()
} finally { Exit-UnrealGate @($P) }

Select-String -Encoding UTF8 -Path $Log -Pattern "BreedStage|번식 시작|새끼|BreedStow|BreedRelease|breedchild|breedworld|WorkDump|일 마침|Error: " |
	Where-Object { $_.Line -notmatch 'LogPython' } | ForEach-Object { $_.Line -replace '^\[[^\]]*\]\[[^\]]*\]', '' }
$Fail = 0
$Text = Get-Content -Encoding UTF8 -Raw $Log
$Child = if ($Text -match 'breedchild Kelpie seed=(\d+) [^\r\n]*mutant=(\d) gen=1') { @{ Seed = $Matches[1]; Mutant = $Matches[2] } } else { $null }
if (-not $Child) { $Fail++; "보관함에 1세대 켈피 새끼가 없음" }
else {
	"새끼 seed=$($Child.Seed) mutant=$($Child.Mutant)"
	if ($Child.Mutant -ne '1') { $Fail++; "새끼가 돌연변이가 아님" }
	if ($Text -notmatch "breedworld Kelpie seed=$($Child.Seed) mutant=1") { $Fail++; "풀어놓은 새끼가 세계에 없음" }
	if ($Text -notmatch "일꾼 Kelpie\.$($Child.Seed) Watering 켜짐=1 하는중=1") { $Fail++; "새끼가 물 주기를 하지 않음" } else { "새끼가 물 주기를 함 — 맞음" }
	$Others = [regex]::Matches($Text, '일꾼 Kelpie\.(\d+) Watering') | ForEach-Object { $_.Groups[1].Value } | Where-Object { $_ -ne $Child.Seed } | Sort-Object -Unique
	if ($Others) { $Fail++; "새끼 말고 다른 켈피 일꾼이 있음: $($Others -join ', ')" }
}
if (([regex]::Matches($Text, 'BreedStow Host Kelpie seed=\d+: 결과 0')).Count -ne 2) { $Fail++; "부모 둘이 보관함으로 가지 않음" }
if ($Text -notmatch '밭 [^\r\n]*젖음=1') { $Fail++; "밭이 젖지 않음" } else { "밭 젖음 — 맞음" }
"MUTANTWORK_RESULT fail=$Fail"
