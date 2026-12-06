# 사냥꾼이 오면 일꾼이 일을 놓는가(QA-HUN-006) — 화면 없는 단독 게임 하나(문지기 Start-GrimUnreal).
#
#   powershell -File Scripts\Factions\check_hunters_work.ps1
#
# Grim.Work.Stage Kelpie Siren 으로 곁에 작은 거점(핵 · 상자 · 밭 · 저장고)과 일꾼 둘(켈피 = 농사, 세이렌 = 방범)을 두고 밭에 심은 뒤,
# 도살자(보이는 가장 가까운 생물을 먼저 침)를 부른다. 일꾼 덤프([WorkDump]) · 사냥꾼 덤프([HunterDump]) · 방범 로그를 앞 · 싸움 · 뒤로 견준다.
# 게임은 시간표 끝의 quit 로 스스로 닫힌다(바깥 타임아웃 없음).
param(
	# Work = 켈피 혼자 마른 밭(맞으면 일을 놓고, 사냥꾼이 사라지면 다시 함), Guard = 켈피 + 세이렌(방범이 사냥꾼을 침입자로 노림)
	[ValidateSet("Work", "Guard")]
	[string]$Set = "Work",
	[string]$Map = "/Game/Grimoire/Maps/L_M1_Sandbox",
	[int]$Start = 20
)
. "$PSScriptRoot\..\QA\unreal_gate.ps1"

$Exe = "C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe"
$Root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$Project = Join-Path $Root "Grimoire.uproject"
$OutDir = Join-Path $Root "Saved\QA\hunters"
New-Item -ItemType Directory -Force $OutDir | Out-Null
$Log = Join-Path $OutDir "check_hunters_work_$Set.log"
Remove-Item $Log -ErrorAction SilentlyContinue
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8

$T = $Start
if ($Set -eq "Guard") {
	# 방범: 세이렌이 사냥꾼을 침입자로 노리는가(켈피는 곁에서 물 주기)
	$Steps = @(
		@(0, "Grim.Creature.Time 0.5"), @(1, "GrimSuperCheat 1"),
		@(2, "Grim.Work.Stage Kelpie Siren"), @(8, "Grim.Work.Plant Grain"),
		@(20, "Grim.Work.Dump"),
		@(22, "Grim.Hunters.Spawn Butcher 15")
	)
} else {
	# 일 놓기: 켈피 혼자, 물 주기를 끄고 마른 밭에 심은 뒤 → 도살자를 부르고 곧 물 주기를 켠다.
	# 맞는 동안 물을 주지 않아(하는중=0 · 물기 0) 사냥꾼이 사라진 뒤에 준다(물기 > 0)면 맞다.
	$Steps = @(
		@(0, "Grim.Creature.Time 0.5"), @(1, "GrimSuperCheat 1"),
		@(2, "Grim.Work.Stage Kelpie"), @(4, "Grim.Work.Set Watering 0"), @(8, "Grim.Work.Plant Grain"),
		@(20, "Grim.Work.Dump"), @(21, "Grim.Creature.Dump"),
		@(22, "Grim.Hunters.Spawn Butcher 15"), @(23, "Grim.Work.Set Watering 1")
	)
}
foreach ($s in 0..9) { $Steps += , @((25 + 4 * $s), "Grim.Work.Dump"); $Steps += , @((26 + 4 * $s), "Grim.Hunters.Dump"); $Steps += , @((27 + 4 * $s), "Grim.Creature.Dump") } # 싸움
$Steps += , @(66, "Grim.Hunters.Damage 10000 All")
foreach ($s in 0..7) { $Steps += , @((70 + 5 * $s), "Grim.Work.Dump") }                                                  # 뒤: 다시 일함
$Steps += , @(112, "Grim.Hunters.Dump")
$Steps += , @(114, "quit")
$Cmds = ($Steps | ForEach-Object { "Grim.At $($T + $_[0]) $($_[1])" }) -join ","

$GameArgs = @("`"$Project`"", $Map, "-game", "-nullrhi", "-nosound", "-unattended", "-nosplash", "-nop4", "-log", "-abslog=`"$Log`"", "-ExecCmds=`"$Cmds`"")
$Game = Start-GrimUnreal -FilePath $Exe -PassThru -Wait -WindowStyle Hidden -ArgumentList $GameArgs
"exit=$($Game.ExitCode)"
Select-String -Encoding UTF8 -Path $Log -Pattern "\[WorkDump|\[HunterDump\]|\] (ai )?seed=5101 |방범|Grim.Hunters.Spawn|사냥꾼 사라짐|Grim.Work.Stage|LogGrimHunters: (Warning|Error)" | ForEach-Object { $_.Line -replace '^\[[^\]]+\]\[[^\]]+\]', '' }
