# 별빛 신전 하늘 재질(구름 바다 · 지평선 띠)을 만든다 — make_temple_materials.py 를 언리얼 문지기를 거쳐 커맨드릿으로(docs/dev/ruin-temple.md).
#
#   powershell -File Scripts\Dungeon\make_temple_materials.ps1     # 끝에 「[temple_mats] 끝」
$Root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$Log = Join-Path $Root "Saved\Logs\make_temple_materials.log"
New-Item -ItemType Directory -Force (Split-Path -Parent $Log) | Out-Null
Remove-Item $Log -ErrorAction SilentlyContinue
. "$PSScriptRoot\..\QA\unreal_gate.ps1"
Start-GrimUnreal -FilePath "C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe" -Wait -WindowStyle Hidden -ArgumentList @(
	"`"$(Join-Path $Root "Grimoire.uproject")`"", "-run=pythonscript", "-script=`"$(Join-Path $PSScriptRoot "make_temple_materials.py")`"",
	"-unattended", "-nop4", "-nosplash", "-nullrhi", "-abslog=`"$Log`"")
Select-String -Encoding UTF8 -Path $Log -Pattern "temple_mats]|Error:|Traceback|error X|RuntimeError" | ForEach-Object { $_.Line }
