# 옛 마법사 유적 L_Dungeon_OldRuin 을 방 목록(ruin_rooms.json)대로 다시 만든다 — build_ruin.py 를 언리얼 문지기를 거쳐 커맨드릿으로(docs/dev/ruin-rooms.md).
#
#   powershell -File Scripts\Dungeon\build_ruin.ps1     # 끝에 「[build_ruin] 저장 …」
$Root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$Log = Join-Path $Root "Saved\Logs\build_ruin.log"
New-Item -ItemType Directory -Force (Split-Path -Parent $Log) | Out-Null
Remove-Item $Log -ErrorAction SilentlyContinue
. "$PSScriptRoot\..\QA\unreal_gate.ps1"
Start-GrimUnreal -FilePath "C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe" -Wait -WindowStyle Hidden -ArgumentList @(
	"`"$(Join-Path $Root "Grimoire.uproject")`"", "-run=pythonscript", "-script=`"$(Join-Path $PSScriptRoot "build_ruin.py")`"",
	"-unattended", "-nop4", "-nosplash", "-nullrhi", "-abslog=`"$Log`"")
Select-String -Encoding UTF8 -Path $Log -Pattern "build_ruin\]|Error:|Traceback|error X|RuntimeError" | ForEach-Object { $_.Line }
