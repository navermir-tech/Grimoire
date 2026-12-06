# 에르트헨 알 → 저장고 · 알 스튜(헤드리스, 갈래 W 의 남은 확인 — docs/qa/creatures 의 QA-CRE-227 뒤). 혼자 L_M1_Sandbox 를 -nullrhi 로 띄우고
# Grim.Work.Stage Erdhenne(거점 핵 · 저장고 · 밭 · 상자 + 풀어놓은 에르트헨)를 둔 채 기다리며 저장고 안을 몇 번 적는다(Grim.Base.Dump 의 chest=[…]).
# 그다음 가방에 알 2 · 허브 · 소금 · 곡물을 넣고 모닥불 · 냄비에서 끓여(Grim.Items.Pot = F) 스튜가 가방에 드는지 본다.
#
#   powershell -File Scripts\Creatures\check_egg_stew.ps1         # 결과: Saved\EggStew\run.log 요약 + EGGSTEW_RESULT fail=0
#
# 에르트헨은 초속 0.4 m 쯤 — 상자(-5 m)에서 저장고(+7 m)까지 30초 남짓 걸어 알을 넣는다(CreatureWork.csv EggLaying 5초).
param([int]$WaitSeconds = 120)

$UE = "C:\Program Files\Epic Games\UE_5.8"
$Exe = "$UE\Engine\Binaries\Win64\UnrealEditor-Cmd.exe"
$Root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$Project = Join-Path $Root "Grimoire.uproject"
$OutDir = Join-Path $Root "Saved\EggStew"
$Log = Join-Path $OutDir "run.log"
New-Item -ItemType Directory -Force $OutDir | Out-Null
Remove-Item $Log -ErrorAction SilentlyContinue

$Steps = @(@(6, "GrimSuperCheat 1"), @(7, "Grim.Work.Stage Erdhenne"))
for ($t = 20; $t -le $WaitSeconds; $t += 20) { $Steps += , @($t, "Grim.Base.Dump") }
$S = $WaitSeconds
$Steps += @(
	@(($S + 2), "Grim.Items.Give Egg 2"), @(($S + 2.2), "Grim.Items.Give Herb 1"), @(($S + 2.4), "Grim.Items.Give Salt 1"), @(($S + 2.6), "Grim.Items.Give Grain 1"),
	@(($S + 3), "Grim.Items.SpawnFire"), @(($S + 4), "Grim.Items.SpawnPot"), @(($S + 5), "Grim.Items.Pot"), @(($S + 5.5), "Grim.Items.Dump"),
	@(($S + 18), "Grim.Items.Pot"), @(($S + 19), "Grim.Items.Dump"), @(($S + 20), "quit")
)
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

Select-String -Encoding UTF8 -Path $Log -Pattern "chest=|일꾼|냄비|스튜|Stew|Egg|ItemsDump|Error: " | ForEach-Object { $_.Line -replace '^\[[^\]]*\]\[[^\]]*\]', '' } | Select-Object -Last 60
$Fail = 0
$Text = Get-Content -Encoding UTF8 -Raw $Log
if ($Text -notmatch 'piece=StorageChest[^\r\n]*chest=\[[^\]]*Egg×1') { $Fail++; "저장고에 알이 들지 않음" } else { "저장고에 알 1 — 맞음" }
if ($Text -notmatch 'EggStew 완성 → Stew' -or $Text -notmatch 'items=\[[^\]]*Stew×1') { $Fail++; "알 스튜가 끓어 가방에 들지 않음" } else { "알 스튜 → 가방 — 맞음" }
"EGGSTEW_RESULT fail=$Fail"
