# 게임 안 리깅 몸 연속 촬영 — 종을 낳아 제멋대로 서고 걷게 두고 -Live 장, 죽인 뒤 -Dead 장(죽기 동작). docs/qa/rigging.md(로컬 전용 리깅 몸 · 새 플레이 검증).
# 확인 맵 L_CreatureCheck(낮)에서 한 번 실행. 프레임은 -OutDir/<Tag>_live_<번호>.png · <Tag>_dead_<번호>.png, 로그는 Saved/QA/shoot-rig-ingame-seq.log.
# 끝에 로그의 「리깅 몸 = …」 줄(어느 몸을 썼는지 — docs/systems/creatures.md 「로컬 전용 리깅 몸」)을 찍는다. 다른 언리얼이 돌면 시작하지 않는다.
#
#   powershell -File Scripts\Creatures\shoot_rig_ingame_seq.ps1 -Species Jackalope -Tag jack-local -OutDir <폴더> [-Count 3] [-Dist 1400] [-Pre "Grim.Creature.LocalRigBody 0"]
param(
	[Parameter(Mandatory = $true)][string]$Species,
	[Parameter(Mandatory = $true)][string]$OutDir,
	[string]$Tag = "seq",
	[int]$Count = 3,
	[int]$Dist = 1400,
	[int]$Live = 24,
	[int]$Dead = 10,
	[double]$Every = 0.5,
	[int]$CamZ = 200,
	[int]$CamBack = 1300,
	[int]$Fov = 60,
	[string]$Pre = "",      # 맨 앞에 넣을 콘솔 명령(; 로 나눔) — 종이 나오기 전에 먹어야 하는 것(Grim.Creature.LocalRigBody 0)
	[int]$Start = 25,
	[int]$ResX = 1280,
	[int]$ResY = 720
)

$Exe = "C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe"
$Root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$Project = Join-Path $Root "Grimoire.uproject"
$LogDir = Join-Path $Root "Saved\QA"
$ShotRoot = Join-Path $Root "Saved\Screenshots"
New-Item -ItemType Directory -Force $LogDir, $OutDir | Out-Null
$Log = Join-Path $LogDir "shoot-rig-ingame-seq.log"
Remove-Item $Log -ErrorAction SilentlyContinue
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$Busy = @(Get-Process | Where-Object { $_.ProcessName -match '^UnrealEditor' })
if ($Busy.Count) { Write-Output "[리깅 연속] 언리얼이 돈다(PID $($Busy.Id -join ', ')) — 멈춤"; exit 2 }

# 플레이어는 확인 맵의 (-15000, -6000) 에서 +X 를 본다(shoot_rig_ingame.ps1 과 같다). 카메라는 무리 옆(−Y)에서
$PX = -15000; $PY = -6000
$Cmds = @()
foreach ($X in ($Pre.Split(";") | Where-Object { $_.Trim() })) { $Cmds += $X.Trim() }
$Cmds += @("r.ScreenPercentage 100", "DisableAllScreenMessages", "r.Streaming.PoolSize 3000", "r.MotionBlurQuality 0", "GrimSuperCheat 1", "EnableCheats")
$T = $Start
$Cmds += "Grim.At $T Grim.Creature.Time 0.45"
$Cmds += "Grim.At $($T + 0.5) BugItGo $PX $PY 120 0 0 0"
$Cmds += "Grim.At $($T + 1) Grim.Creature.Spawn $Species $Count 0 $Dist"
$Cmds += "Grim.At $($T + 2) Grim.Cam $($PX + $Dist) $($PY - $CamBack) $CamZ -4 90 $Fov"
$T += 6
$Shots = @()
for ($i = 0; $i -lt $Live; $i++) { $Cmds += "Grim.At $T shot"; $Shots += "${Tag}_live_$('{0:D2}' -f $i)"; $T += $Every }
$Cmds += "Grim.At $T Grim.Creature.Dump"
$Cmds += "Grim.At $($T + 0.2) Grim.Creature.Kill 0 $Species"
$T += 0.5
for ($i = 0; $i -lt $Dead; $i++) { $Cmds += "Grim.At $T shot"; $Shots += "${Tag}_dead_$('{0:D2}' -f $i)"; $T += $Every }
$Cmds += "Grim.At $($T + 2) quit"

$Before = Get-Date
$GameArgs = @("`"$Project`"", "/Game/Grimoire/Maps/L_CreatureCheck", "-game", "-nosound", "-unattended", "-nosplash", "-nop4", "-log",
	"-windowed", "-ResX=$ResX", "-ResY=$ResY", "-RenderOffscreen", "-abslog=`"$Log`"", "-ExecCmds=`"$($Cmds -join ',')`"")
$Game = Start-Process -FilePath $Exe -PassThru -ArgumentList $GameArgs
Write-Output "[리깅 연속] $Species × $Count — $($Shots.Count) 장, 약 $([int]($T + 15)) 초(PID $($Game.Id))"
# 끝날 때까지 기다린다 — 강제로 끊지 않는다. 평소의 세 배를 넘기면 죽이지 않고 알린 뒤 exit 3(wait_unreal.ps1)
. (Join-Path $PSScriptRoot "wait_unreal.ps1")
Wait-GrimUnreal $Game ($T + 60) $Log "리깅 연속"
if (-not $Game.HasExited) { exit 3 }

$Pngs = @(Get-ChildItem -Path $ShotRoot -Recurse -Filter *.png -ErrorAction SilentlyContinue | Where-Object { $_.LastWriteTime -gt $Before } | Sort-Object LastWriteTime)
if (Test-Path $Log) {
	Select-String -Path $Log -Pattern "리깅 몸 = " -Encoding UTF8 | ForEach-Object { "  " + $_.Line.Substring([Math]::Max(0, $_.Line.IndexOf("Log"))) }
	Select-String -Path $Log -Pattern "LogGrimCreature.*$Species" -Encoding UTF8 | Select-Object -First 3 | ForEach-Object { "  " + $_.Line.Substring([Math]::Max(0, $_.Line.IndexOf("Log"))) }
}
if ($Pngs.Count -ne $Shots.Count) { Write-Output "[FAIL] 스크린숏 $($Pngs.Count) 장 ≠ 바란 $($Shots.Count) 장"; exit 1 }
for ($i = 0; $i -lt $Shots.Count; $i++) { Copy-Item $Pngs[$i].FullName (Join-Path $OutDir "$($Shots[$i]).png") -Force }
Write-Output "[리깅 연속] 프레임 $($Shots.Count) → $OutDir"
Write-Output "PASS"
