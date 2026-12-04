# P2 일꾼 길 시험(헤드리스 한 대): L_M1_Sandbox 에 거점 셋(빈 터 · 울타리 · 집 두 채 사이)을 게임 중에 놓고 일꾼이 상자 ↔ 밭을 오가게 해 잰다.
# 통과: 가기 · 돌아오기 저마다 60 번 가운데 57 번 이상 30 초 안에 도착, 옮기기 12 번 아래(docs/systems/openbeta-plan 「P2」).
#
#   powershell -File Scripts\Creatures\check_work_path.ps1                    # 켈피 · 길찾기
#   powershell -File Scripts\Creatures\check_work_path.ps1 -Species Mandrake -Straight
#
# 고정 시간 간격(60 fps)으로 실제보다 빠르게 돌린다. 결과: Saved\WorkPath\<종>-<방법>.log, 끝 줄 WORKPATH_RESULT.
param(
	[string[]]$Species = @("Kelpie"),
	[switch]$Straight,
	[int]$Rounds = 20,
	[int]$MaxMinutes = 20,
	[string]$Map = "/Game/Grimoire/Maps/L_M1_Sandbox"
)

$Exe = "C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe"
$Root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$OutDir = Join-Path $Root "Saved\WorkPath"
New-Item -ItemType Directory -Force $OutDir | Out-Null
$Method = if ($Straight) { 0 } else { 1 }
$Fail = 0

. "$PSScriptRoot\..\QA\unreal_gate.ps1"
foreach ($One in $Species) {
	$Log = Join-Path $OutDir "$One-$(if ($Straight) { 'straight' } else { 'path' }).log"
	$Game = $null
	Enter-UnrealGate -Map $Map
	try {
		Remove-Item $Log -ErrorAction SilentlyContinue
		$Game = Start-Process -FilePath $Exe -PassThru -ArgumentList @("`"$(Join-Path $Root 'Grimoire.uproject')`"", $Map, "-game", "-nullrhi", "-nosound", "-unattended", "-nosplash", "-nop4", "-log",
			"-benchmark", "-fps=60", "-abslog=`"$Log`"", "-ExecCmds=`"Grim.Base.AfterJoin 1 5 Grim.Work.PathTrial $One $Method $Rounds`"")
		$Until = (Get-Date).AddMinutes($MaxMinutes)
		while (-not $Game.HasExited -and (Get-Date) -lt $Until -and -not ((Test-Path $Log) -and (Select-String -Path $Log -Encoding UTF8 -Pattern '\[WorkTrial\] 끝' -Quiet))) { Start-Sleep -Seconds 2 }
	} finally { Exit-UnrealGate $Game }
	$Lines = @(Select-String -Path $Log -Encoding UTF8 -Pattern '\[WorkTrial\]' | ForEach-Object { $_.Line -replace '^.*\[WorkTrial\]', '[WorkTrial]' })
	$Lines
	if (-not ($Lines -match '→ PASS$')) { $Fail++ }
}
"WORKPATH_RESULT fail=$Fail"
