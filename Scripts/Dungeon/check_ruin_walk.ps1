# 옛 마법사 유적 걷기 점검(QA-DGN-010) — check_ruin_walk.py 를 언리얼 문지기를 거쳐 커맨드릿으로(docs/dev/ruin-rooms.md).
#
#   powershell -File Scripts\Dungeon\check_ruin_walk.ps1     # 끝에 WALK_RESULT 줄
$Root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$Log = Join-Path $Root "Saved\Logs\check_ruin_walk.log"
New-Item -ItemType Directory -Force (Split-Path -Parent $Log) | Out-Null
Remove-Item $Log -ErrorAction SilentlyContinue
. "$PSScriptRoot\..\QA\unreal_gate.ps1"
Start-GrimUnreal -FilePath "C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe" -Wait -WindowStyle Hidden -ArgumentList @(
	"`"$(Join-Path $Root "Grimoire.uproject")`"", "-run=pythonscript", "-script=`"$(Join-Path $PSScriptRoot "check_ruin_walk.py")`"",
	"-unattended", "-nop4", "-nosplash", "-nullrhi", "-abslog=`"$Log`"")
Select-String -Encoding UTF8 -Path $Log -Pattern "\[walk\]|WALK_RESULT|Error:|Traceback|error X|RuntimeError" | ForEach-Object { $_.Line }
