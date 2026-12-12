# 탑 문턱 한 바퀴에서 막힌 자리에서 무엇이 막는지 이름으로 찾는다(Scripts/LevelDesign/tower_poi_probe.py) — 언리얼 문지기를 거쳐 커맨드렛 하나, 맵은 저장하지 않는다.
#   powershell -File Scripts\LevelDesign\run_probe.ps1          # 결과: Saved/TowerPoi/probe.json · probe.log
# 문턱 · 잠금은 Scripts/QA/unreal_gate.ps1 그대로(L_OpenBeta 12 GB). 바깥 시간제한 · 강제 종료 없음 — 끝날 때까지 기다린다.
#   powershell -File Scripts\LevelDesign\run_probe.ps1 -Script tower_poi_sight.py -Name sight   # 큰길에서 돌무더기 시선(12-12)
param([string]$Script = "tower_poi_probe.py", [string]$Name = "probe")
$ErrorActionPreference = "Stop"
$Root = Resolve-Path "$PSScriptRoot\..\.."
. "$Root\Scripts\QA\unreal_gate.ps1"
$UE = "C:\Program Files\Epic Games\UE_5.8"
$Out = "$Root\Saved\TowerPoi"
New-Item -ItemType Directory -Force $Out | Out-Null
$Log = "$Out\$Name.log"
$p = Start-GrimUnreal -FilePath "$UE\Engine\Binaries\Win64\UnrealEditor-Cmd.exe" -PassThru -WindowStyle Hidden -ArgumentList @(
    "`"$Root\Grimoire.uproject`"", "-run=pythonscript", "-script=`"$Root\Scripts\LevelDesign\$Script`"",
    "-unattended", "-nop4", "-nosplash", "-AllowCommandletRendering", "-log", "-abslog=`"$Log`"")
if (-not $p) { Write-Host "[run_probe] 띄우지 못함(문지기)"; exit 3 }
Write-Host "[run_probe] PID $($p.Id) — 로그 $Log"
$p.WaitForExit()
$code = $p.ExitCode
Select-String -Path $Log -Pattern "tower_poi_probe:|tower_poi_sight:|Error:|Traceback" -Encoding UTF8 | Select-Object -Last 120 | ForEach-Object { $_.Line }
Write-Host "exit=$code"
exit $code
