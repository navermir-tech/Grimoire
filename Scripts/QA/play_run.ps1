# 각본대로 사람처럼 해 보기 — 키 · 마우스 입력만(Grim.Play.Run, Source/Grimoire/Core/GrimPlaytestDebug.cpp). 순간이동 · 콘솔 조작 없이 길이 되는지 본다.
#   powershell -File Scripts\QA\play_run.ps1 -Script Scripts/QA/play/dorm_to_hall.txt
# 로그의 [Play …] 줄 = 게임 초 · 자리 · 시선 · 누른 횟수 · 그때 화면의 상호작용 안내 글
param([Parameter(Mandatory)][string]$Script, [int]$Start = 35, [int]$RunSeconds = 240, [string]$Map = "/Game/Grimoire/Maps/L_OpenBeta", [string]$ExtraCmds = "")
. "$PSScriptRoot\..\QA\unreal_gate.ps1"
$UE = "C:\Program Files\Epic Games\UE_5.8"
$Root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
New-Item -ItemType Directory -Force "$Root\Saved\QA\play" | Out-Null
$Log = "$Root\Saved\QA\play\play.log"
Remove-Item $Log, "$Root\Saved\QA\play\*.png" -ErrorAction SilentlyContinue
$Cmds = "Grim.Base.AfterJoin 1 $Start Grim.Play.Run $Script"
if ($ExtraCmds) { $Cmds = "$ExtraCmds,$Cmds" }
$P = Start-GrimUnreal -FilePath "$UE\Engine\Binaries\Win64\UnrealEditor-Cmd.exe" -PassThru -ArgumentList @("`"$Root\Grimoire.uproject`"", $Map, "-game", "-windowed", "-ResX=1600", "-ResY=900", "-nosound", "-unattended", "-nosplash", "-nop4", "-log", "-abslog=`"$Log`"", "-ExecCmds=`"$Cmds`"")
$Deadline = (Get-Date).AddSeconds($RunSeconds)
while (-not $P.HasExited -and (Get-Date) -lt $Deadline) {
	Start-Sleep -Seconds 3
	if (Select-String -Path $Log -Encoding UTF8 -Pattern "\[Play .*\] 끝" -Quiet -ErrorAction SilentlyContinue) { Start-Sleep -Seconds 4; break }
}
if (-not $P.HasExited) { Stop-Process -Id $P.Id -Force }
Get-Content $Log -Encoding UTF8 | Select-String "LogGrimPlaytest" | ForEach-Object { ($_.Line -split "LogGrimPlaytest: Display: ")[-1] }
