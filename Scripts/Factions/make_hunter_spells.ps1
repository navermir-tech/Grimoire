# 사냥꾼 볼트 정의 셋을 만든다 — make_hunter_spells.py 를 언리얼 문지기를 거쳐 커맨드릿으로 돌린다(docs/systems/hunters 「수치는 표에」).
#
#   powershell -File Scripts\Factions\make_hunter_spells.ps1     # 끝에 「[make_hunter_spells] … 저장」 셋
$Root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$Log = Join-Path $Root "Saved\Logs\make_hunter_spells.log"
New-Item -ItemType Directory -Force (Split-Path -Parent $Log) | Out-Null
Remove-Item $Log -ErrorAction SilentlyContinue
. "$PSScriptRoot\..\QA\unreal_gate.ps1"
Start-GrimUnreal -FilePath "C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe" -Wait -WindowStyle Hidden -ArgumentList @(
	"`"$(Join-Path $Root "Grimoire.uproject")`"", "-run=pythonscript", "-script=`"$(Join-Path $PSScriptRoot "make_hunter_spells.py")`"",
	"-unattended", "-nop4", "-nosplash", "-nullrhi", "-abslog=`"$Log`"")
Select-String -Encoding UTF8 -Path $Log -Pattern "make_hunter_spells\]|Error:|GameplayTag 없음|Traceback" | ForEach-Object { $_.Line }
