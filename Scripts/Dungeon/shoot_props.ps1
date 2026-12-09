# Dungeon gate / chest look shots (docs/qa/dungeon.md QA-DGN-040..042, docs/systems/dungeon.md "chest and gate look").
# One -game run of L_M1_Sandbox: the outside entrance gate by day (OldRuin_Sandbox), then inside the old ruin
# the R1 exit gate, the library chest (closed / open) and the guardian room (boss chest closed / open, exit gate).
#
#   powershell -File Scripts\Dungeon\shoot_props.ps1
#
# Shots go to Saved\QA\props\<name>.jpg, log Saved\QA\props.log. Waits for the Unreal gate (Start-GrimUnreal).
param(
	[string]$Map = "/Game/Grimoire/Maps/L_M1_Sandbox",
	# Dungeon origin = entrance - 2 km (Dungeons.csv OldRuin_Sandbox, GrimDungeonSettings.BelowDistance), no rotation
	[double[]]$Origin = @(-1500, 1500, -200000),
	# Outside entrance of OldRuin_Sandbox and its yaw
	[double[]]$Entrance = @(-1500, 1500, 0),
	[double]$EntranceYaw = -45,
	[double]$Start = 40,
	[int]$ResX = 1600,
	[int]$ResY = 900,
	[switch]$Windowed,
	[int]$RunSeconds = 400
)
. "$PSScriptRoot\..\QA\unreal_gate.ps1"

$UE = "C:\Program Files\Epic Games\UE_5.8"
$Exe = "$UE\Engine\Binaries\Win64\UnrealEditor-Cmd.exe"
$Root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$Project = Join-Path $Root "Grimoire.uproject"
$OutDir = Join-Path $Root "Saved\QA\props"
$ShotRoot = Join-Path $Root "Saved\Screenshots"
New-Item -ItemType Directory -Force $OutDir | Out-Null
$Log = Join-Path $Root "Saved\QA\props.log"
Remove-Item $Log -ErrorAction SilentlyContinue
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$Inv = [Globalization.CultureInfo]::InvariantCulture
function F([double]$v) { [string]::Format($Inv, "{0:0.##}", $v) }

# Camera from world (x, y, z) looking at world (tx, ty, tz)
function CamWorld([double]$x, [double]$y, [double]$z, [double]$tx, [double]$ty, [double]$tz, [double]$fov = 70) {
	$yaw = [math]::Atan2($ty - $y, $tx - $x) * 180 / [math]::PI
	$flat = [math]::Sqrt(($tx - $x) * ($tx - $x) + ($ty - $y) * ($ty - $y))
	$pitch = [math]::Atan2($tz - $z, $flat) * 180 / [math]::PI
	"Grim.Cam $(F $x) $(F $y) $(F $z) $(F $pitch) $(F $yaw) $(F $fov)"
}
# Same, dungeon-local coordinates
function Cam([double]$x, [double]$y, [double]$z, [double]$tx, [double]$ty, [double]$tz, [double]$fov = 70) {
	CamWorld ($x + $Origin[0]) ($y + $Origin[1]) ($z + $Origin[2]) ($tx + $Origin[0]) ($ty + $Origin[1]) ($tz + $Origin[2]) $fov
}
# Player at dungeon-local (x, y) looking at (tx, ty, tz)
function Stand([double]$x, [double]$y, [double]$tx, [double]$ty, [double]$tz = 60) {
	$yaw = [math]::Atan2($ty - $y, $tx - $x) * 180 / [math]::PI
	$flat = [math]::Sqrt(($tx - $x) * ($tx - $x) + ($ty - $y) * ($ty - $y))
	$pitch = [math]::Atan2($tz - 160, $flat) * 180 / [math]::PI
	"Grim.Perf.Goto $(F ($x + $Origin[0])) $(F ($y + $Origin[1])) $(F $yaw) $(F $pitch) 0 $(F $Origin[2])"
}
# Outside gate frame: point at gate-local (fx forward, ry right, z)
function Gate([double]$fx, [double]$ry) {
	$a = $EntranceYaw * [math]::PI / 180
	@(($Entrance[0] + $fx * [math]::Cos($a) - $ry * [math]::Sin($a)), ($Entrance[1] + $fx * [math]::Sin($a) + $ry * [math]::Cos($a)))
}
$GWide = Gate 700 250; $GStele = Gate 210 205; $GSteleAt = Gate 10 205; $GDoor = Gate -60 0

# Guardian room: boss home (12300, 0) faces -X, chest 9 m behind it (13200, 0), exit gate (13850, 0) yaw 180
$Steps = @(
	@(0, "GrimSuperCheat 1"),
	@(1, "Grim.Dungeon.Go"),
	@(3, "SHOT out-gate-eye"),
	@(0.5, (CamWorld $GWide[0] $GWide[1] 260 $GDoor[0] $GDoor[1] 170 70)),
	@(2.5, "SHOT out-gate-wide"),
	@(0.5, (CamWorld $GStele[0] $GStele[1] 140 $GSteleAt[0] $GSteleAt[1] 85 55)),
	@(2.5, "SHOT out-gate-stele"),
	@(0.5, "Grim.Cam"),
	@(0.5, "Grim.Dungeon.Enter"),
	@(9, "Grim.Dungeon.Dump"),
	@(0.5, (Stand -240 0 -480 0 170)),
	@(2.5, "SHOT r1-exit-eye"),
	@(0.5, (Cam 250 -330 230 -480 0 160 75)),
	@(2.5, "SHOT r1-exit-wide"),
	@(0.5, "Grim.Cam"),
	@(0.5, (Stand 9900 -570 9900 -760 40)),
	@(1, (Cam 10090 -470 175 9900 -760 40 65)),
	@(2.5, "SHOT lib-chest-closed"),
	@(0.5, "Grim.Meadow Interact"),
	@(1.2, "SHOT lib-chest-open"),
	@(0.5, "Grim.Cam"),
	@(0.5, "Grim.Boss.Go"),
	@(1, "Grim.Boss.Hold 1"),
	@(0.5, (Cam 12450 520 320 13450 0 110 75)),
	@(3, "SHOT g-chest-gate"),
	@(0.5, (Cam 12850 -280 180 13200 0 50 65)),
	@(2.5, "SHOT g-chest-closed"),
	@(0.5, (Cam 13300 380 250 13850 0 160 70)),
	@(2.5, "SHOT g-gate"),
	@(0.5, "Grim.Boss.Kill"),
	@(3, (Stand 12990 0 13200 0 40)),
	@(1, (Cam 12850 -280 180 13200 0 50 65)),
	@(1, "Grim.Meadow Interact"),
	@(1.2, "SHOT g-chest-open"),
	@(0.5, "Grim.Boss.Dump")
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
Select-String -Encoding UTF8 -Path $Log -Pattern "LogGrimDungeon|LogGrimBoss.*(Warning|Error|Dump|Server)|Error: " | ForEach-Object { $_.Line } | Select-Object -Last 30
if ($Failed -eq 0) { Write-Output "PASS(shots $($Names.Count))"; exit 0 } else { Write-Output "FAIL ($Failed)"; exit 1 }
