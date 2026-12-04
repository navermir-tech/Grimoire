# 젬냥 확인 맵(L_GemewCheck · _Night) 촬영 — docs/art/mascot-3d.md 「언리얼 확인」.
# gemew_check.py 가 남긴 Saved/GemewCheck/stations.json 의 카메라로 A · B 마다 셋(1.8 m 마네킹 곁 · 돌린 넷 가까이 · 얼굴)을 찍어
# docs/public/art/mascot/gemew-ue-<A|B>-<cam|close|face>[-night].jpg 로 줄여 둔다. 촬영 방식은 shoot_creature_check.ps1 과 같다.
#
#   powershell -File Scripts\Creatures\shoot_gemew_check.ps1
#   powershell -File Scripts\Creatures\shoot_gemew_check.ps1 -Night
#   -Rig: 리깅 확인 맵 L_GemewRigCheck(_Night) — gemew_rig_check.py 의 Saved/GemewRigCheck/stations.json(장면 이름은 kinds) → gemew-rig-<장면>[-night].jpg
param(
	[switch]$Night,
	[switch]$Rig,
	[int]$Start = 25,
	[int]$ResX = 1600,
	[int]$ResY = 900,
	[string]$OutDir = ""
)

$UE = "C:\Program Files\Epic Games\UE_5.8"
$Exe = "$UE\Engine\Binaries\Win64\UnrealEditor-Cmd.exe"
$Root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$Project = Join-Path $Root "Grimoire.uproject"
$LogDir = Join-Path $Root "Saved\QA"
$ShotRoot = Join-Path $Root "Saved\Screenshots"
$ArtDir = if ($OutDir) { $OutDir } else { Join-Path $Root "docs\public\art\mascot" }
New-Item -ItemType Directory -Force $LogDir, $ArtDir | Out-Null
$Log = Join-Path $LogDir "shoot-gemew-check.log"
Remove-Item $Log -ErrorAction SilentlyContinue
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8

$StationDir = if ($Rig) { "GemewRigCheck" } else { "GemewCheck" }
$Stations = Get-Content (Join-Path $Root "Saved\$StationDir\stations.json") -Raw -Encoding UTF8 | ConvertFrom-Json
$Cmds = @("r.ScreenPercentage 100", "DisableAllScreenMessages", "r.Streaming.PoolSize 3000")
$T = $Start
$Shots = @()
foreach ($S in $Stations) {
	$Kinds = if ($S.kinds) { $S.kinds } else { @("cam", "close", "face") }
	foreach ($Kind in $Kinds) {
		$C = $S.$Kind
		$Cmds += ("Grim.At {0} Grim.Cam {1:F0} {2:F0} {3:F0} {4:F1} {5:F1} {6:F0}" -f $T, $C.x, $C.y, $C.z, $C.pitch, $C.yaw, $C.fov)
		$T += 6
		$Cmds += "Grim.At $T shot"
		$T += 2
		$Shots += $(if ($Rig) { "gemew-rig-$Kind" } else { "gemew-ue-$($S.variant)-$Kind" })
	}
}
$Cmds += "Grim.At $($T + 2) quit"
$Cmds = $Cmds -join ","

$Before = Get-Date
$MapBase = if ($Rig) { "/Game/Grimoire/Maps/L_GemewRigCheck" } else { "/Game/Grimoire/Maps/L_GemewCheck" }
$Map = if ($Night) { "${MapBase}_Night" } else { $MapBase }
$GameArgs = @("`"$Project`"", $Map, "-game", "-nosound", "-unattended", "-nosplash", "-nop4", "-log",
	"-windowed", "-ResX=$ResX", "-ResY=$ResY", "-RenderOffscreen", "-abslog=`"$Log`"", "-ExecCmds=`"$Cmds`"")
$Game = Start-Process -FilePath $Exe -PassThru -ArgumentList $GameArgs
Write-Output "[젬냥 확인 맵] $($Shots.Count) 장면, 약 $($T + 10) 초 뒤 끝남(PID $($Game.Id))"
# 끝날 때까지 기다린다 — 강제로 끊지 않는다. 평소의 세 배를 넘기면 죽이지 않고 알린 뒤 exit 3(wait_unreal.ps1)
. (Join-Path $PSScriptRoot "wait_unreal.ps1")
Wait-GrimUnreal $Game ($T + 60) $Log "젬냥 확인 맵"
if (-not $Game.HasExited) { exit 3 }

$Pngs = @(Get-ChildItem -Path $ShotRoot -Recurse -Filter *.png -ErrorAction SilentlyContinue | Where-Object { $_.LastWriteTime -gt $Before } | Sort-Object LastWriteTime)
Add-Type -AssemblyName System.Drawing
$Codec = [System.Drawing.Imaging.ImageCodecInfo]::GetImageEncoders() | Where-Object { $_.MimeType -eq "image/jpeg" }
$Params = New-Object System.Drawing.Imaging.EncoderParameters(1)
$Params.Param[0] = New-Object System.Drawing.Imaging.EncoderParameter([System.Drawing.Imaging.Encoder]::Quality, [long]86)
$Failed = 0
for ($i = 0; $i -lt $Shots.Count; $i++) {
	$Name = $Shots[$i]
	if ($i -ge $Pngs.Count) { Write-Output "[FAIL] $Name — 스크린숏 없음"; $Failed++; continue }
	$Image = [System.Drawing.Image]::FromFile($Pngs[$i].FullName)
	$W = [Math]::Min(1280, $Image.Width); $H = [int]($Image.Height * $W / $Image.Width)
	$Small = New-Object System.Drawing.Bitmap($Image, $W, $H)
	$Jpg = Join-Path $ArtDir ("$Name" + $(if ($Night) { "-night" } else { "" }) + ".jpg")
	$Small.Save($Jpg, $Codec, $Params)
	$Small.Dispose(); $Image.Dispose()
	Write-Output "[OK]   $Jpg"
}
if ($Failed -eq 0) { Write-Output "PASS"; exit 0 } else { Write-Output "FAIL ($Failed)"; exit 1 }
