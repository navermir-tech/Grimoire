# 신전 E1 둘레 점검(읽기만) — audit_e1.py 를 언리얼 문지기를 거쳐 커맨드릿으로. 「[audit_e1]」 줄만 보인다.
#   powershell -File Scripts\Dungeon\audit_e1.ps1
$Root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$Log = Join-Path $Root "Saved\Logs\audit_e1.log"
New-Item -ItemType Directory -Force (Split-Path -Parent $Log) | Out-Null
Remove-Item $Log -ErrorAction SilentlyContinue
. "$PSScriptRoot\..\QA\unreal_gate.ps1"
Start-GrimUnreal -FilePath "C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe" -Wait -WindowStyle Hidden -ArgumentList @(
	"`"$(Join-Path $Root "Grimoire.uproject")`"", "-run=pythonscript", "-script=`"$(Join-Path $PSScriptRoot "audit_e1.py")`"",
	"-unattended", "-nop4", "-nosplash", "-nullrhi", "-abslog=`"$Log`"")
Select-String -Encoding UTF8 -Path $Log -Pattern "audit_e1\]|Traceback|Error:" | ForEach-Object { $_.Line -replace '^.*LogPython: ', '' }
