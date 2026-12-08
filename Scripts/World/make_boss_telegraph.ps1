# 유적 수호자의 예고 재질(M_GrimBoss_Telegraph)을 만든다 — make_boss_telegraph.py 를 언리얼 문지기를 거쳐 커맨드릿으로 돌린다(docs/systems/ruin-guardian 「예고」).
#
#   powershell -File Scripts\World\make_boss_telegraph.ps1     # 끝에 「[make_boss_telegraph] 저장 …」
$Root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$Log = Join-Path $Root "Saved\Logs\make_boss_telegraph.log"
New-Item -ItemType Directory -Force (Split-Path -Parent $Log) | Out-Null
Remove-Item $Log -ErrorAction SilentlyContinue
. "$PSScriptRoot\..\QA\unreal_gate.ps1"
Start-GrimUnreal -FilePath "C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe" -Wait -WindowStyle Hidden -ArgumentList @(
	"`"$(Join-Path $Root "Grimoire.uproject")`"", "-run=pythonscript", "-script=`"$(Join-Path $PSScriptRoot "make_boss_telegraph.py")`"",
	"-unattended", "-nop4", "-nosplash", "-nullrhi", "-abslog=`"$Log`"")
Select-String -Encoding UTF8 -Path $Log -Pattern "make_boss_telegraph\]|Error:|Traceback|error X" | ForEach-Object { $_.Line }
