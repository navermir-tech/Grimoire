# 탑 문턱 묶음 한 바퀴를 게임에서 해 본다 — Grim.Play.Run 각본(make_tour.py 가 만든 play/tower_poi_tour.txt), 키 · 마우스 입력만.
#   powershell -File Scripts\LevelDesign\run_tour.ps1                 # 그림(shot)만
#   powershell -File Scripts\LevelDesign\run_tour.ps1 -Video          # 프레임마다 그림(-dumpmovie) → 블렌더로 MP4
# 문지기(Scripts/QA/unreal_gate.ps1)로 차례를 기다린다. 바깥 시간제한은 없다 — 각본이 「끝」을 찍으면(맵은 이미 떠 있다) 띄운 PID 만 닫는다.
# 준비 명령(치트 아님 — 시작 자리 · 시각): 튜토리얼 건너뛰기, 앞마당(Tut_Yard)으로, 낮 11시. 시작 마법(플라미스 · 아쿠엘 · 벤투스)은 -GrimStartingSpells.
param([switch]$Video, [int]$Fps = 20, [int]$Start = 30, [string]$Script = "Scripts/LevelDesign/play/tower_poi_tour.txt", [string]$Name = "tour")
$ErrorActionPreference = "Stop"
$Root = (Resolve-Path "$PSScriptRoot\..\..").Path
. "$Root\Scripts\QA\unreal_gate.ps1"
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$UE = "C:\Program Files\Epic Games\UE_5.8"
$Out = "$Root\Saved\TowerPoi"
New-Item -ItemType Directory -Force "$Out\play" | Out-Null
Remove-Item "$Out\play\*.png" -ErrorAction SilentlyContinue
$Log = "$Out\$Name.log"
Remove-Item $Log -ErrorAction SilentlyContinue
$Shots = "$Root\Saved\Screenshots"
if ($Video) { Remove-Item "$Shots\*" -Recurse -ErrorAction SilentlyContinue }

$Cmds = @("DisableAllScreenMessages", "r.MotionBlurQuality 0", "Grim.At 6 grim.Time.Set 11",
	# 튜토리얼 25 단계를 하나씩 건너뛴다(Skip 은 한 번에 한 단계 — QuestSteps.csv Tutorial_00 ~ 24)
	((0..24) | ForEach-Object { "Grim.Base.AfterJoin 1 $($Start - 10 + $_ * 0.25) Grim.Quest.Run Skip" }) -join ",",
	"Grim.Base.AfterJoin 1 $($Start - 2) Grim.Quest.Run Teleport Tut_Yard",
	"Grim.Base.AfterJoin 1 $Start Grim.Play.Run $Script") -join ","
$GameArgs = @("`"$Root\Grimoire.uproject`"", "/Game/Grimoire/Maps/L_OpenBeta", "-game", "-windowed", "-ResX=1280", "-ResY=720", "-RenderOffscreen",
	"-nosound", "-unattended", "-nosplash", "-nop4", "-GrimStartingSpells", "-log", "-abslog=`"$Log`"", "-ExecCmds=`"$Cmds`"")
if ($Video) { $GameArgs += @("-benchmark", "-fps=$Fps", "-dumpmovie") }

$Before = Get-Date
$P = Start-GrimUnreal -FilePath "$UE\Engine\Binaries\Win64\UnrealEditor-Cmd.exe" -PassThru -ArgumentList $GameArgs
if (-not $P) { Write-Host "[run_tour] 띄우지 못함(문지기)"; exit 3 }
Write-Host "[run_tour] PID $($P.Id) — 로그 $Log"
while (-not $P.HasExited) {
	Start-Sleep -Seconds 3
	if (Select-String -Path $Log -Encoding UTF8 -Pattern "\[Play .*\] 끝" -Quiet -ErrorAction SilentlyContinue) {
		Start-Sleep -Seconds 4
		if (-not $P.HasExited) { Stop-Process -Id $P.Id }      # 맵이 뜬 뒤 각본이 끝난 때만 — 띄운 PID 하나
		break
	}
}
$P.WaitForExit()
Write-Host "[run_tour] 끝 — $([int]((Get-Date) - $Before).TotalSeconds) 초"
Get-Content $Log -Encoding UTF8 | Select-String "LogGrimPlaytest|Error:|런타임 서식 구역 OpenBeta_Jackalope" | ForEach-Object { ($_.Line -split "(LogGrimPlaytest|LogGrimCreatures): Display: ")[-1] }
Get-ChildItem "$Out\play\*.png" | ForEach-Object { Write-Host "[run_tour] 그림 $($_.Name)" }
if ($Video) {
	$Frames = Get-ChildItem $Shots -Recurse -Filter *.png | Sort-Object FullName
	Write-Host "[run_tour] 프레임 $($Frames.Count) 장 — $(if ($Frames) { $Frames[0].DirectoryName })"
}
