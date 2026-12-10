# 탑 문턱 묶음 한 바퀴를 게임에서 해 본다 — Grim.Play.Run 각본(make_tour.py 가 만든 play/tower_poi_tour.txt), 키 · 마우스 입력만.
#   powershell -File Scripts\LevelDesign\run_tour.ps1                 # 그림(shot)만
#   powershell -File Scripts\LevelDesign\run_tour.ps1 -Video          # 프레임마다 그림(-dumpmovie) → 블렌더로 MP4
#   powershell -File Scripts\LevelDesign\run_tour.ps1 -PlanOnly       # 조립된 명령 · 명령줄 · 상한만 찍고 띄우지 않음(띄우기 전에 먼저 본다)
# 문지기(Scripts/QA/unreal_gate.ps1)로 차례를 기다린다. 맵 로딩 중에는 끊지 않는다. 맵이 뜬 뒤 각본이 「끝」을 찍거나,
# 각본을 못 읽었거나(사용: 경고), 상한(각본 길이 + 10 분)을 넘기면 띄운 PID 하나만 닫는다.
# 준비 명령(치트 아님 — 시작 자리 · 시각): 튜토리얼 건너뛰기, 앞마당(Tut_Yard)으로, 낮 11시. 시작 마법(플라미스 · 아쿠엘 · 벤투스)은 -GrimStartingSpells.
param([switch]$Video, [switch]$PlanOnly,[int]$Fps = 20, [int]$Start = 30, [string]$Script = "Scripts/LevelDesign/play/tower_poi_tour.txt", [string]$Name = "tour", [int]$AppearanceSeed = 3, [string]$Extra = "")
$ErrorActionPreference = "Stop"
$Root = (Resolve-Path "$PSScriptRoot\..\..").Path
. "$Root\Scripts\QA\unreal_gate.ps1"
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$UE = "C:\Program Files\Epic Games\UE_5.8"
$Out = "$Root\Saved\TowerPoi"
New-Item -ItemType Directory -Force "$Out\play" | Out-Null
$Log = "$Out\$Name.log"
$Shots = "$Root\Saved\Screenshots"
# 지난 판의 로그 · 그림 · 프레임 지우기는 -PlanOnly 검사를 지난 뒤, 띄우기 바로 전에 한다(12-09: -PlanOnly 가 2차 로그 · 프레임 11034 장을 지웠다)

# 명령을 하나씩 목록에 넣고 마지막에 한 번만 잇는다.
# (2026-12-09 2차: `(…) -join ",", "다음"` 은 쉼표가 -join 보다 먼저 묶여 배열 전체가 구분자가 됐다 → 각본 경로가 깨져 게임이 2 시간 빈 채로 떠 있었다)
$CmdList = New-Object System.Collections.Generic.List[string]
$CmdList.Add("DisableAllScreenMessages")
$CmdList.Add("r.MotionBlurQuality 0")
$CmdList.Add("Grim.At 6 grim.Time.Set 11")
foreach ($i in 0..24) { $CmdList.Add("Grim.Base.AfterJoin 1 $($Start - 10 + $i * 0.25) Grim.Quest.Run Skip") }   # 튜토리얼 25 단계(Skip 은 한 번에 한 단계 — QuestSteps.csv Tutorial_00 ~ 24)
$CmdList.Add("Grim.DevLabels 0")      # 떠 있는 개발 글씨(POI 설명 · 구역 이름) 끔 — 출시 빌드는 늘 숨김. GrimDevLabel 은 틱마다 다시 보이게 해서 숨김(hidden in game)이 안 먹는다
# 튜토리얼 건너뛰기가 시각을 해 질 녘(19.7 시)으로 옮긴다(12-09 2차) — 건너뛴 뒤 다시 낮 11 시로
$CmdList.Add("Grim.Base.AfterJoin 1 $($Start - 3) grim.Time.Set 11")
$CmdList.Add("Grim.Base.AfterJoin 1 $($Start - 2) Grim.Quest.Run Teleport Tut_Yard")
# 세이브가 없으면 들어올 때마다 외형이 무작위다(민머리 Hair_Bald 도 후보 — 12-10 메인이 「대머리」로 봄) — 판마다 같은 사람으로 찍게 씨앗을 고정하고 로그에 남긴다
$CmdList.Add("Grim.Base.AfterJoin 1 $($Start - 1.5) Grim.Appearance.Randomize $AppearanceSeed")
$CmdList.Add("Grim.Base.AfterJoin 1 $($Start - 1) Grim.Appearance.Dump")
# 건너뛰기 중에 열리는 젬냥 이름 창(Q356)은 Grim.Play.Run 이 키 · 마우스 줄 앞에서 「나중에」로 닫는다(main 24285baee, QA-LVL-225)
# 덧붙일 명령(-Extra "초|명령~초|명령" — 각본 시작에서 그 초 뒤, 예: "4|Grim.Creature.Spawn BlackDog 1 0 1500"). 쉼표는 못 쓴다
$ExtraList = @($Extra.Split("~") | Where-Object { $_.Trim() })
foreach ($E in $ExtraList) { $At, $C = $E.Split("|", 2); $CmdList.Add("Grim.Base.AfterJoin 1 $($Start + [double]$At) $C") }
$CmdList.Add("Grim.Base.AfterJoin 1 $Start Grim.Play.Run $Script")

# 띄우기 전 검사 — 하나라도 어긋나면 언리얼을 띄우지 않는다
$Bad = @()
if (-not (Test-Path "$Root\$Script" -PathType Leaf)) { $Bad += "각본 파일 없음: $Script" }
foreach ($c in $CmdList) { if ($c -match '[,"]' -or $c -match 'System\.') { $Bad += "명령에 쉼표 · 따옴표 · System. 이 섞임: $c" } }
if ($CmdList.Count -ne 34 + $ExtraList.Count) { $Bad += "명령 수 $($CmdList.Count) (기대 $(34 + $ExtraList.Count))" }
$Cmds = $CmdList -join ","
if (($Cmds -split ",").Count -ne $CmdList.Count) { $Bad += "이은 뒤 나눈 수가 다름" }
if (-not $Cmds.EndsWith("Grim.Play.Run $Script")) { $Bad += "마지막 명령이 각본 실행이 아님" }

# 각본 길이 상한(초) — walk 는 12 초에 포기, wait · key 는 적힌 초, 나머지 줄은 2 초로 잡는다. 영상(-benchmark 고정 프레임)은 실제 시간이 늘어 3 배.
$ScriptSec = 0.0
if (Test-Path "$Root\$Script") {
	foreach ($line in Get-Content "$Root\$Script" -Encoding UTF8) {
		$parts = -split $line
		if ($parts.Count -eq 0 -or $parts[0].StartsWith("#")) { continue }
		$num = 0.0
		switch ($parts[0]) {
			"walk" { $ScriptSec += 12 }
			"wait" { if ([double]::TryParse($parts[-1], [ref]$num)) { $ScriptSec += $num } else { $ScriptSec += 2 } }
			"key"  { if ($parts.Count -ge 3 -and [double]::TryParse($parts[-1], [ref]$num)) { $ScriptSec += $num + 1 } else { $ScriptSec += 1 } }
			default { $ScriptSec += 2 }
		}
	}
}
$Slow = if ($Video) { 3 } else { 1 }
$LimitSec = [int]($Start + $ScriptSec * $Slow + 600)     # 맵이 뜬 때부터 센다(각본 길이 + 시작 대기 + 10 분)

$GameArgs = @("`"$Root\Grimoire.uproject`"", "/Game/Grimoire/Maps/L_OpenBeta", "-game", "-windowed", "-ResX=1280", "-ResY=720", "-RenderOffscreen",
	"-nosound", "-unattended", "-nosplash", "-nop4", "-GrimStartingSpells", "-log", "-abslog=`"$Log`"", "-ExecCmds=`"$Cmds`"")
if ($Video) { $GameArgs += @("-benchmark", "-fps=$Fps", "-dumpmovie") }

Write-Host "[run_tour] 명령 $($CmdList.Count) 개:"
$CmdList | ForEach-Object { Write-Host "    $_" }
Write-Host "[run_tour] 각본 상한 $([int]$ScriptSec) 초 × $Slow → 맵이 뜬 뒤 $LimitSec 초 안에 「끝」이 없으면 띄운 PID 를 닫는다"
Write-Host "[run_tour] 명령줄: $($GameArgs -join ' ')"
if ($Bad) { $Bad | ForEach-Object { Write-Host "[run_tour] 검사 실패 — $_" }; exit 4 }
if ($PlanOnly) { Write-Host "[run_tour] -PlanOnly — 띄우지 않음(로그 · 그림 · 프레임도 그대로)"; exit 0 }

Remove-Item "$Out\play\*.png" -ErrorAction SilentlyContinue
Remove-Item $Log -ErrorAction SilentlyContinue
if ($Video) { Remove-Item "$Shots\*" -Recurse -ErrorAction SilentlyContinue }

$Before = Get-Date
$P = Start-GrimUnreal -FilePath "$UE\Engine\Binaries\Win64\UnrealEditor-Cmd.exe" -PassThru -ArgumentList $GameArgs
if (-not $P) { Write-Host "[run_tour] 띄우지 못함(문지기)"; exit 3 }
Write-Host "[run_tour] PID $($P.Id) — 로그 $Log"
$Loaded = $null      # 맵 로딩이 끝난 때(LogLoad: Took … LoadMap(L_OpenBeta)). 그 전에는 어떤 이유로도 끊지 않는다.
$Why = $null
while (-not $P.HasExited) {
	Start-Sleep -Seconds 3
	if (-not (Test-Path $Log)) { continue }
	if (-not $Loaded) {
		if (Select-String -Path $Log -Encoding UTF8 -Pattern "LogLoad: Took .*LoadMap\(/Game/Grimoire/Maps/L_OpenBeta\)" -Quiet) { $Loaded = Get-Date; Write-Host "[run_tour] 맵 뜸 — $([int]($Loaded - $Before).TotalSeconds) 초" }
		continue
	}
	if (Select-String -Path $Log -Encoding UTF8 -Pattern "\[Play .*\] 끝" -Quiet) { Start-Sleep -Seconds 4; $Why = "각본 끝" }
	elseif (Select-String -Path $Log -Encoding UTF8 -Pattern "사용: Grim\.Play\.Run" -Quiet) { $Why = "각본을 읽지 못함(사용: 경고)" }
	elseif (((Get-Date) - $Loaded).TotalSeconds -gt $LimitSec) { $Why = "상한 $LimitSec 초 넘김 — 각본 「끝」 없음" }
	if ($Why) {
		Write-Host "[run_tour] 닫음 — $Why"
		if (-not $P.HasExited) { Stop-Process -Id $P.Id }      # 맵이 뜬 뒤에만 — 띄운 PID 하나
		break
	}
}
$P.WaitForExit()
Write-Host "[run_tour] 끝 — $([int]((Get-Date) - $Before).TotalSeconds) 초"
Get-Content $Log -Encoding UTF8 | Select-String "LogGrimPlaytest|Error:|런타임 서식 구역 OpenBeta_Jackalope" | ForEach-Object { ($_.Line -split "(LogGrimPlaytest|LogGrimCreatures): Display: ")[-1] }
Get-ChildItem "$Out\play\*.png" | ForEach-Object { Write-Host "[run_tour] 그림 $($_.Name)" }
if ($Video) {
	$Frames = Get-ChildItem $Shots -Recurse -Filter *.png | Sort-Object FullName
	$FrameDir = if ($Frames) { $Frames[0].DirectoryName } else { $null }
	Write-Host "[run_tour] 프레임 $($Frames.Count) 장 — $FrameDir"
	# -dumpmovie 중에는 shot 요청이 저장되지 않는다(12-09 2차) — 로그에서 shot 바로 앞의 MovieFrame 번호를 찾아 그 프레임(+3)을 shot 이름으로 복사
	if ($FrameDir) {
		$Last = $null
		foreach ($line in Get-Content $Log -Encoding UTF8) {
			if ($line -match 'Screenshot "MovieFrame(\d+)"') { $Last = [int]$Matches[1]; continue }
			if ($line -match '\[Play \+\s*[\d.]+\] shot \S+/([^/\s]+\.png)' -and $null -ne $Last) {
				$Src = Join-Path $FrameDir ("MovieFrame{0:D5}.png" -f ($Last + 3))
				if (Test-Path $Src) { Copy-Item $Src "$Out\play\$($Matches[1])"; Write-Host "[run_tour] 그림 $($Matches[1]) ← $(Split-Path $Src -Leaf)" }
			}
		}
	}
}
