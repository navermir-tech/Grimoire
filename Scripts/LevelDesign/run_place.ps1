# 탑 문턱 묶음 블록아웃을 L_OpenBeta 에 놓는다(Scripts/LevelDesign/tower_poi_place.py) — 언리얼 문지기를 거쳐 커맨드렛 하나.
#   powershell -File Scripts\LevelDesign\run_place.ps1            # 놓기
#   powershell -File Scripts\LevelDesign\run_place.ps1 -Dry       # 자리 · 검사만(맵 안 바꿈)
#   powershell -File Scripts\LevelDesign\run_place.ps1 -Revert    # 걷고 숨긴 것 되돌리기
#   powershell -File Scripts\LevelDesign\run_place.ps1 -Assets    # 꾸밈 에셋(tower_poi_assets.py — 땅 패치 데칼 재질 · 굴 둔덕 메시 · FT_TowerPoi_*)을 먼저 만들고 놓기
# 문턱 · 잠금은 Scripts/QA/unreal_gate.ps1 그대로(L_OpenBeta 12 GB). 바깥 시간제한 · 강제 종료 없음 — 끝날 때까지 기다린다.
param([switch]$Dry, [switch]$Revert, [switch]$Assets)
$ErrorActionPreference = "Stop"
$Root = Resolve-Path "$PSScriptRoot\..\.."
. "$Root\Scripts\QA\unreal_gate.ps1"
$UE = "C:\Program Files\Epic Games\UE_5.8"
$Out = "$Root\Saved\TowerPoi"
New-Item -ItemType Directory -Force $Out | Out-Null
$Log = "$Out\place.log"
if ($Assets) {
    $ALog = "$Out\assets.log"
    $a = Start-GrimUnreal -FilePath "$UE\Engine\Binaries\Win64\UnrealEditor-Cmd.exe" -PassThru -WindowStyle Hidden -ArgumentList @(
        "`"$Root\Grimoire.uproject`"", "-run=pythonscript", "-script=`"$Root\Scripts\LevelDesign\tower_poi_assets.py`"",
        "-unattended", "-nop4", "-nosplash", "-AllowCommandletRendering", "-log", "-abslog=`"$ALog`"")
    if (-not $a) { Write-Host "[run_place] 에셋 단계 띄우지 못함(문지기)"; exit 3 }
    $a.WaitForExit()
    Select-String -Path $ALog -Pattern "tower_poi_assets:|Error:|Traceback" -Encoding UTF8 | Select-Object -Last 25 | ForEach-Object { $_.Line }
    Write-Host "assets exit=$($a.ExitCode)"
    if ($a.ExitCode -ne 0) { exit $a.ExitCode }
}
$env:GRIM_TOWER_POI_DRY = if ($Dry) { "1" } else { "" }
$env:GRIM_TOWER_POI_REVERT = if ($Revert) { "1" } else { "" }
$p = Start-GrimUnreal -FilePath "$UE\Engine\Binaries\Win64\UnrealEditor-Cmd.exe" -PassThru -WindowStyle Hidden -ArgumentList @(
    "`"$Root\Grimoire.uproject`"", "-run=pythonscript", "-script=`"$Root\Scripts\LevelDesign\tower_poi_place.py`"",
    "-unattended", "-nop4", "-nosplash", "-AllowCommandletRendering", "-log", "-abslog=`"$Log`"")
if (-not $p) { Write-Host "[run_place] 띄우지 못함(문지기)"; exit 3 }
Write-Host "[run_place] PID $($p.Id) — 로그 $Log"
$p.WaitForExit()
$code = $p.ExitCode
Select-String -Path $Log -Pattern "tower_poi_place:|Error:|Traceback" -Encoding UTF8 | Select-Object -Last 40 | ForEach-Object { $_.Line }
Write-Host "exit=$code"
exit $code