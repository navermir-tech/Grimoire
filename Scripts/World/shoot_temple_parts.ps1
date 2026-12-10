# Star temple C++ parts shots (docs/qa/dungeon.md QA-DGN-043 / 044, docs/systems/dungeon.md "temple").
# One -game run of L_M1_Sandbox:
#   1) outside by day: Grim.Dungeon.SkyPreview 1 (dungeon sky with default values at my feet, outside sky hidden),
#      toward the sun and up at the aurora dome, then SkyPreview 0 (outside sky back)
#   2) inside the old ruin: hunters standing on the entrance room HunterSpawn markers (placed when the level loads)
#   3) inside the ruin: SkyPreview 1 again (sun / fog / sky light inside an enclosed room - must not break the room)
#
#   powershell -File Scripts\World\shoot_temple_parts.ps1
#
# Shots go to Saved\QA\temple\<name>.jpg, log Saved\QA\temple.log. Waits for the Unreal gate (Start-GrimUnreal).
param(
	[string]$Map = "/Game/Grimoire/Maps/L_M1_Sandbox",
	# Dungeon origin = entrance - 2 km (Dungeons.csv OldRuin_Sandbox, GrimDungeonSettings.BelowDistance), no rotation
	[double[]]$Origin = @(-1500, 1500, -200000),
	# Free camera outside, 4 m in front of the OldRuin_Sandbox entrance (-1500, 1500, 0) yaw -45, 3.5 m up
	[double[]]$Outside = @(-1217, 1217, 350),
	[double]$SunElevation = 14,
	[double]$SunYaw = 200,
	[double]$Start = 40,
	[int]$ResX = 1600,
	[int]$ResY = 900,
	[switch]$Windowed,
	[int]$RunSeconds = 300
)
. "$PSScriptRoot\..\QA\unreal_gate.ps1"

$UE = "C:\Program Files\Epic Games\UE_5.8"
$Exe = "$UE\Engine\Binaries\Win64\UnrealEditor-Cmd.exe"
$Root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$Project = Join-Path $Root "Grimoire.uproject"
$OutDir = Join-Path $Root "Saved\QA\temple"
$ShotRoot = Join-Path $Root "Saved\Screenshots"
New-Item -ItemType Directory -Force $OutDir | Out-Null
$Log = Join-Path $Root "Saved\QA\temple.log"
Remove-Item $Log -ErrorAction SilentlyContinue
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$Inv = [Globalization.CultureInfo]::InvariantCulture
function F([double]$v) { [string]::Format($Inv, "{0:0.##}", $v) }

# Camera from dungeon-local (x, y, z) looking at dungeon-local (tx, ty, tz)
function Cam([double]$x, [double]$y, [double]$z, [double]$tx, [double]$ty, [double]$tz, [double]$fov = 70) {
	$yaw = [math]::Atan2($ty - $y, $tx - $x) * 180 / [math]::PI
	$flat = [math]::Sqrt(($tx - $x) * ($tx - $x) + ($ty - $y) * ($ty - $y))
	$pitch = [math]::Atan2($tz - $z, $flat) * 180 / [math]::PI
	"Grim.Cam $(F ($x + $Origin[0])) $(F ($y + $Origin[1])) $(F ($z + $Origin[2])) $(F $pitch) $(F $yaw) $(F $fov)"
}
# Player at dungeon-local (x, y) looking at (tx, ty, tz)
function Stand([double]$x, [double]$y, [double]$tx, [double]$ty, [double]$tz = 60) {
	$yaw = [math]::Atan2($ty - $y, $tx - $x) * 180 / [math]::PI
	$flat = [math]::Sqrt(($tx - $x) * ($tx - $x) + ($ty - $y) * ($ty - $y))
	$pitch = [math]::Atan2($tz - 160, $flat) * 180 / [math]::PI
	"Grim.Perf.Goto $(F ($x + $Origin[0])) $(F ($y + $Origin[1])) $(F $yaw) $(F $pitch) 0 $(F $Origin[2])"
}

# Outside: the player stands at the entrance gate (Grim.Dungeon.Go). A free camera looks toward the sun, then up.
$Steps = @(
	@(0, "GrimSuperCheat 1"),
	@(1, "Grim.Dungeon.Go"),
	@(3, "SHOT sky-off-day"),
	@(0.5, "Grim.Dungeon.SkyPreview 1 $(F $SunElevation) $(F $SunYaw)"),
	@(3, "SHOT sky-preview-eye"),
	@(0.5, "Grim.Cam $(F $Outside[0]) $(F $Outside[1]) $(F $Outside[2]) $(F ($SunElevation + 4)) $(F $SunYaw) 80"),
	@(2.5, "SHOT sky-preview-sun"),
	@(0.5, "Grim.Cam $(F $Outside[0]) $(F $Outside[1]) $(F $Outside[2]) 55 $(F ($SunYaw + 180)) 90"),
	@(2.5, "SHOT sky-preview-up"),
	@(0.5, "Grim.Cam"),
	@(0.5, "Grim.Dungeon.SkyPreview 0"),
	@(2.5, "SHOT sky-preview-off"),
	@(0.5, "Grim.Dungeon.Enter"),
	@(9, "Grim.Dungeon.Dump"),
	@(0.5, (Stand -200 0 730 0 100)),
	@(2.5, "SHOT r1-hunters"),
	@(0.5, (Cam 200 -600 350 730 0 90 70)),
	@(2.5, "SHOT r1-hunters-wide"),
	@(0.5, "Grim.Cam"),
	@(0.5, "Grim.Dungeon.SkyPreview 1 $(F $SunElevation) $(F $SunYaw)"),
	@(3, "SHOT r1-sky-preview"),
	@(0.5, "Grim.Dungeon.SkyPreview 0"),
	@(2.5, "SHOT r1-sky-off")
)

$Cmds = @("r.ScreenPercentage 100", "r.MotionBlurQuality 0")
$Names = @()
$T = $Start
foreach ($Step in $Steps) {
	$T += [double]$Step[0]
	$Time = F $T
	if ($Step[1] -like "SHOT *") { $Cmds += "Grim.At $Time shot showui"; $Names += $Step[1].Substring(5) }
	else { $Cmds += "Grim.At $Time $($Step[1])" }
}
$Cmds += "Grim.At $([int]$T + 5) quit"
$Cmds = $Cmds -join ","

$GameArgs = @("`"$Project`"", $Map, "-game", "-GrimStartingSpells", "-nosound", "-unattended", "-nosplash", "-nop4", "-log",
	"-windowed", "-ResX=$ResX", "-ResY=$ResY", "-abslog=`"$Log`"", "-ExecCmds=`"$Cmds`"")
if (-not $Windowed) { $GameArgs += "-RenderOffscreen" }
$Game = Start-GrimUnreal -FilePath $Exe -PassThru -BeforeLaunch { $script:Before = Get-Date } -ArgumentList $GameArgs
$Deadline = (Get-Date).AddSeconds($RunSeconds)
while (-not $Game.HasExited -and (Get-Date) -lt $Deadline) { Start-Sleep -Seconds 2 }
if (-not $Game.HasExited) { Write-Output "[WARN] still running after $RunSeconds s - left alone (PID $($Game.Id))" }

$Pngs = @(Get-ChildItem -Path $ShotRoot -Recurse -Filter *.png -ErrorAction SilentlyContinue | Where-Object { $_.LastWriteTime -gt $Before } | Sort-Object LastWriteTime)
Add-Type -AssemblyName System.Drawing
$Codec = [System.Drawing.Imaging.ImageCodecInfo]::GetImageEncoders() | Where-Object { $_.MimeType -eq "image/jpeg" }
$Params = New-Object System.Drawing.Imaging.EncoderParameters(1)
$Params.Param[0] = New-Object System.Drawing.Imaging.EncoderParameter([System.Drawing.Imaging.Encoder]::Quality, [long]85)
$Failed = 0
for ($i = 0; $i -lt $Names.Count; $i++) {
	if ($i -ge $Pngs.Count) { Write-Output "[FAIL] $($Names[$i]) - no screenshot"; $Failed++; continue }
	$Image = [System.Drawing.Image]::FromFile($Pngs[$i].FullName)
	$Jpg = Join-Path $OutDir "$($Names[$i]).jpg"
	$Image.Save($Jpg, $Codec, $Params)
	$Image.Dispose()
	Write-Output "[OK]   $Jpg <- $($Pngs[$i].Name)"
}
Select-String -Encoding UTF8 -Path $Log -Pattern "LogGrimDungeon|LogGrimHunters.*(Warning|Error)|Error: " | ForEach-Object { $_.Line } | Select-Object -Last 30
if ($Failed -eq 0) { Write-Output "PASS(shots $($Names.Count))"; exit 0 } else { Write-Output "FAIL ($Failed)"; exit 1 }
