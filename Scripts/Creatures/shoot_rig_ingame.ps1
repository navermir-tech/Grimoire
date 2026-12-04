# 리깅 몸을 종 데이터(RigBody)에 건 뒤 게임 안에서 낮 · 밤 한 장씩(docs/art/rigging-guide.md 「다리 없는 몸」 · docs/qa/rigging.md).
# 확인 맵 L_CreatureCheck(낮) · L_CreatureCheck_Night(밤)에서 플레이어 앞 -Dist cm 에 그 종을 하나 낳고 옆에서 낮게 한 장씩 찍는다.
# 그림은 -OutDir(기본 docs/public/art/rigging)/ingame-<종>-day.jpg · -night.jpg, 로그 Saved/QA/shoot-rig-ingame.log
#
#   powershell -File Scripts\Creatures\shoot_rig_ingame.ps1 -Species Siren [-Dist 500] [-CamZ 70]
param(
	[Parameter(Mandatory = $true)][string]$Species,
	[int]$Dist = 500,
	[int]$CamZ = 70,
	[int]$Start = 25,
	[int]$ResX = 1600,
	[int]$ResY = 900,
	[string]$OutDir = ""
)

$Exe = "C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe"
$Root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$Project = Join-Path $Root "Grimoire.uproject"
$LogDir = Join-Path $Root "Saved\QA"
$ShotRoot = Join-Path $Root "Saved\Screenshots"
$ArtDir = if ($OutDir) { $OutDir } else { Join-Path $Root "docs\public\art\rigging" }
New-Item -ItemType Directory -Force $LogDir, $ArtDir | Out-Null
$Log = Join-Path $LogDir "shoot-rig-ingame.log"
Remove-Item $Log -ErrorAction SilentlyContinue
# 성능 측정(measure.ps1)이 돌면 시작하지 않는다
$Busy = @(Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -match 'measure' -and $_.Name -match 'powershell|pwsh' -and $_.ProcessId -ne $PID })
if ($Busy.Count) { Write-Output "[리깅 게임 안] 성능 측정이 돈다 — 멈춤"; exit 2 }

# 플레이어는 확인 맵의 (-15000, -6000) 에서 +X 를 본다(shoot_creature_behavior.ps1 과 같다). 밤은 밤 판 맵(L_CreatureCheck_Night — 달빛 · 노출)
$PX = -15000; $PY = -6000
Add-Type -AssemblyName System.Drawing
$Codec = [System.Drawing.Imaging.ImageCodecInfo]::GetImageEncoders() | Where-Object { $_.MimeType -eq "image/jpeg" }
$Params = New-Object System.Drawing.Imaging.EncoderParameters(1)
$Params.Param[0] = New-Object System.Drawing.Imaging.EncoderParameter([System.Drawing.Imaging.Encoder]::Quality, [long]84)
$Failed = 0
foreach ($Phase in @(@{ Name = "day"; Map = "L_CreatureCheck"; Time = 0.45 }, @{ Name = "night"; Map = "L_CreatureCheck_Night"; Time = 0.02 })) {
	$T = $Start
	$Cmds = @("r.ScreenPercentage 100", "DisableAllScreenMessages", "r.Streaming.PoolSize 3000", "r.MotionBlurQuality 0", "GrimSuperCheat 0", "EnableCheats",
		"Grim.At $T Grim.Creature.Time $($Phase.Time)",
		"Grim.At $($T + 0.5) BugItGo $PX $PY 120 0 0 0", "Grim.At $($T + 0.6) Walk",
		"Grim.At $($T + 1) Grim.Creature.Spawn $Species 1 0 $Dist",
		"Grim.At $($T + 2) Grim.Cam $($PX + $Dist + 150) $($PY - 900) $CamZ 0 90 55",
		"Grim.At $($T + 7) shot", "Grim.At $($T + 8) Grim.Creature.Dump", "Grim.At $($T + 10) quit") -join ","
	$Name = "ingame-$($Species.ToLower())-$($Phase.Name)"
	$Before = Get-Date
	$GameArgs = @("`"$Project`"", "/Game/Grimoire/Maps/$($Phase.Map)", "-game", "-nosound", "-unattended", "-nosplash", "-nop4", "-log",
		"-windowed", "-ResX=$ResX", "-ResY=$ResY", "-RenderOffscreen", "-abslog=`"$Log`"", "-ExecCmds=`"$Cmds`"")
	$Game = Start-Process -FilePath $Exe -PassThru -ArgumentList $GameArgs
	Write-Output "[리깅 게임 안] $Species $($Phase.Name) — $($Phase.Map), 약 $($T + 20) 초(PID $($Game.Id))"
	# 끝날 때까지 기다린다 — 강제로 끊지 않는다. 평소의 세 배를 넘기면 죽이지 않고 알린 뒤 exit 3(wait_unreal.ps1)
	. (Join-Path $PSScriptRoot "wait_unreal.ps1")
	Wait-GrimUnreal $Game ($T + 60) $Log "리깅 게임 안"
	if (-not $Game.HasExited) { exit 3 }
	$Png = Get-ChildItem -Path $ShotRoot -Recurse -Filter *.png -ErrorAction SilentlyContinue | Where-Object { $_.LastWriteTime -gt $Before } | Sort-Object LastWriteTime | Select-Object -First 1
	if (-not $Png) { Write-Output "[FAIL] $Name — 스크린숏 없음"; $Failed++; continue }
	$Image = [System.Drawing.Image]::FromFile($Png.FullName)
	$W = [Math]::Min(1280, $Image.Width); $H = [int]($Image.Height * $W / $Image.Width)
	$Small = New-Object System.Drawing.Bitmap($Image, $W, $H)
	$Jpg = Join-Path $ArtDir "$Name.jpg"
	$Small.Save($Jpg, $Codec, $Params)
	$Small.Dispose(); $Image.Dispose()
	Write-Output "[OK]   $Jpg"
}
# 로그: 리깅 몸을 썼는지(Dump 줄) · 오류
if (Test-Path $Log) {
	Select-String -Path $Log -Pattern "LogGrimCreature.*$Species" | Select-Object -First 4 | ForEach-Object { "  " + $_.Line.Substring([Math]::Max(0, $_.Line.IndexOf("Log"))) }
}
if ($Failed) { Write-Output "FAIL"; exit 1 }
Write-Output "PASS"
