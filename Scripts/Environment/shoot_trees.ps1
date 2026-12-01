# 나무 검수 촬영(2026-12-01 — 나무 검수 2판): L_OpenBeta 실제 배치에서 사용자가 볼 만한 자리를 같은 구도로 찍는다(전 · 후 비교).
#   powershell -File Scripts\Environment\shoot_trees.ps1 -Tag before     (자리는 Saved\TreeCheck\spots.json — pick_tree_spots.py 가 만든다)
#   → Saved\TreeCheck\<Tag>\<자리>.png
# 맵은 고치지 않는다. 시각 0.42(오전 해 — 잎 덩이 위아래 대비가 보이게), HUD 끔.
param(
	[string]$Tag = "after",
	[int]$RunSeconds = 360,
	[int]$ResX = 1600,
	[int]$ResY = 900
)

$UE = "C:\Program Files\Epic Games\UE_5.8"
$Exe = "$UE\Engine\Binaries\Win64\UnrealEditor-Cmd.exe"
$Root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$Project = Join-Path $Root "Grimoire.uproject"
$ShotDir = Join-Path $Root "Saved\TerrainCheck"
$OutDir = Join-Path $Root "Saved\TreeCheck\$Tag"
New-Item -ItemType Directory -Force $ShotDir, $OutDir | Out-Null
$Log = Join-Path $Root "Saved\TreeCheck\shoot_$Tag.log"
Remove-Item $Log -ErrorAction SilentlyContinue
$Spots = Get-Content (Join-Path $Root "Saved\TreeCheck\spots.json") -Raw | ConvertFrom-Json

$Cmds = @("r.ScreenPercentage 100", "Grim.UI.HUD 0", "GrimSuperCheat 1", "Grim.At 12 Grim.Creature.Time 0.42 0")
$T = 25
$Names = @()
foreach ($S in $Spots) {
	$N = "tree-$($S.name)"
	$Cmds += "Grim.Terrain.ViewFrom $($S.cx) $($S.cy) +$($S.cz) $($S.yaw) $($S.pitch) $T $N"
	$Names += $N
	$T += 9
}
foreach ($N in $Names) { Remove-Item (Join-Path $ShotDir "$N.png") -ErrorAction SilentlyContinue }
$CmdLine = $Cmds -join ","

$GameArgs = @("`"$Project`"", "/Game/Grimoire/Maps/L_OpenBeta", "-game", "-RenderOffscreen", "-nosound", "-unattended", "-nosplash", "-nop4", "-log",
	"-windowed", "-ResX=$ResX", "-ResY=$ResY", "-abslog=`"$Log`"", "-ExecCmds=`"$CmdLine`"")
$Game = Start-Process -FilePath $Exe -PassThru -ArgumentList $GameArgs
Write-Output "PID $($Game.Id)"
$Deadline = (Get-Date).AddSeconds($RunSeconds)
$Last = Join-Path $ShotDir "$($Names[-1]).png"
while (-not $Game.HasExited -and (Get-Date) -lt $Deadline -and -not (Test-Path $Last)) { Start-Sleep -Seconds 2 }
Start-Sleep -Seconds 3
if (-not $Game.HasExited) { Stop-Process -Id $Game.Id -Force }
$Failed = 0
foreach ($N in $Names) {
	$Png = Join-Path $ShotDir "$N.png"
	if (Test-Path $Png) { Move-Item -Force $Png (Join-Path $OutDir "$N.png"); Write-Output "[OK]   $N" } else { Write-Output "[FAIL] $N"; $Failed++ }
}
if ($Failed -eq 0) { Write-Output "PASS"; exit 0 } else { Write-Output "FAIL ($Failed)"; exit 1 }
