# 마법 생물 3D 확인 맵(L_CreatureCheck) 촬영 — docs/art/creature-3d.md 「확인 맵 촬영」, docs/dev/qa.md 「검증 수단」 ③.
# build_creature_check_map.py 가 남긴 Saved/CreatureCheck/stations.json 의 카메라로 종마다 한 장(돌린 넷 + 1.8 m 마네킹)을 찍어
# docs/public/art/creatures-3d/check-<종>.jpg 로 줄여 둔다.
#
#   powershell -File Scripts\Creatures\shoot_creature_check.ps1
#   powershell -File Scripts\Creatures\shoot_creature_check.ps1 -Only Kelpie,HillBoar -OutDir C:\tmp\shots
param(
	[string]$Only = "",
	# 게임 안 생물(AGrimCreature — 종 정의의 진짜 메시 부위)을 플레이어 앞에 불러내 찍는다(check-live-<종>.jpg)
	[switch]$Live,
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
$ArtDir = if ($OutDir) { $OutDir } else { Join-Path $Root "docs\public\art\creatures-3d" }
New-Item -ItemType Directory -Force $LogDir, $ArtDir | Out-Null
$Log = Join-Path $LogDir "shoot-creature-check.log"
Remove-Item $Log -ErrorAction SilentlyContinue
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8

$Stations = Get-Content (Join-Path $Root "Saved\CreatureCheck\stations.json") -Raw -Encoding UTF8 | ConvertFrom-Json
if ($Only) { $Names = $Only.Split(",") | ForEach-Object { $_.Trim() }; $Stations = @($Stations | Where-Object { $Names -contains $_.species }) }

$Cmds = @("r.ScreenPercentage 100", "DisableAllScreenMessages", "r.Streaming.PoolSize 3000")
$T = $Start
$Shots = @()
if ($Live) {
	# 종마다: 불러내기(앞 거리 cm) → 옆에서 본 고정 카메라 → 찍기 → 죽여 치우기. 플레이어는 (-15000, -6000) 에서 +X 를 본다.
	$LiveSet = @(@("Jackalope", 300, "-14700 -6250 60 -8 90 50"), @("Kelpie", 600, "-14400 -7100 170 -6 90 55"), @("BlackDog", 450, "-14550 -6650 110 -8 90 50"))
	$Stations = @()
	$Cmds += "Grim.At 15 Grim.Creature.Time 0.02"   # 검은 개는 밤에만 나온다(이 맵의 빛은 시각과 상관없이 고정)
	$T = $Start
	foreach ($L in $LiveSet) {
		# 불러낸 바로 뒤 시간을 거의 멈춘다(겁 많은 재칼로프는 달아나고 검은 개는 플레이어에게 온다) — 그림은 실제 초로 기다린다
		$Cmds += "Grim.At $T Grim.Creature.Spawn $($L[0]) 1 0 $($L[1])"
		$Cmds += "Grim.At $T.3 slomo 0.01"
		$Cmds += "Grim.At $T.5 Grim.Cam $($L[2])"
		$T += 6
		$Cmds += "Grim.At $T shot"
		$Cmds += "Grim.At $($T + 1) slomo 1"
		$Cmds += "Grim.At $($T + 1).5 Grim.Creature.Kill 0 $($L[0])"
		$T += 4
		$Shots += "live-$($L[0])"
	}
	# 죽은 생물(눕는 자세 — 진짜 메시 몸이 떠 보이지 않고 땅에 눕는지. 앞 장면들에서 죽인 검은 개 · 켈피)
	$Cmds += "Grim.At $T Grim.Cam -14400 -7300 140 -10 90 55"
	$T += 3
	$Cmds += "Grim.At $T shot"
	$T += 2
	$Shots += "live-dead"
}
foreach ($S in $Stations) {
	# 종마다 둘: 사람 크기 비교(cam) · 가까이(close — 돌린 넷만)
	foreach ($Kind in @("cam", "close")) {
		$C = $S.$Kind
		if (-not $C) { continue }
		$Cmds += ("Grim.At {0} Grim.Cam {1:F0} {2:F0} {3:F0} {4:F1} {5:F1} {6:F0}" -f $T, $C.x, $C.y, $C.z, $C.pitch, $C.yaw, $C.fov)
		$T += 6   # 스트리밍 · 나나이트가 가라앉게
		$Cmds += "Grim.At $T shot"
		$T += 2
		$Shots += if ($Kind -eq "cam") { $S.species } else { "$($S.species)-close" }
	}
}
$Cmds += "Grim.At $($T + 2) quit"
$Cmds = $Cmds -join ","

$Before = Get-Date
$GameArgs = @("`"$Project`"", "/Game/Grimoire/Maps/L_CreatureCheck", "-game", "-nosound", "-unattended", "-nosplash", "-nop4", "-log",
	"-windowed", "-ResX=$ResX", "-ResY=$ResY", "-RenderOffscreen", "-abslog=`"$Log`"", "-ExecCmds=`"$Cmds`"")
$Game = Start-Process -FilePath $Exe -PassThru -ArgumentList $GameArgs
Write-Output "[생물 확인 맵] $($Shots.Count) 장면, 약 $($T + 10) 초 뒤 끝남(PID $($Game.Id))"
$Deadline = (Get-Date).AddSeconds($T + 240)
while (-not $Game.HasExited -and (Get-Date) -lt $Deadline) { Start-Sleep -Seconds 2 }
if (-not $Game.HasExited) { Stop-Process -Id $Game.Id -Force }

$Pngs = @(Get-ChildItem -Path $ShotRoot -Recurse -Filter *.png -ErrorAction SilentlyContinue | Where-Object { $_.LastWriteTime -gt $Before } | Sort-Object LastWriteTime)
Add-Type -AssemblyName System.Drawing
$Codec = [System.Drawing.Imaging.ImageCodecInfo]::GetImageEncoders() | Where-Object { $_.MimeType -eq "image/jpeg" }
$Params = New-Object System.Drawing.Imaging.EncoderParameters(1)
$Params.Param[0] = New-Object System.Drawing.Imaging.EncoderParameter([System.Drawing.Imaging.Encoder]::Quality, [long]84)
$Failed = 0
for ($i = 0; $i -lt $Shots.Count; $i++) {
	$Name = $Shots[$i]
	if ($i -ge $Pngs.Count) { Write-Output "[FAIL] $Name — 스크린숏 없음"; $Failed++; continue }
	$Image = [System.Drawing.Image]::FromFile($Pngs[$i].FullName)
	$W = [Math]::Min(1280, $Image.Width); $H = [int]($Image.Height * $W / $Image.Width)
	$Small = New-Object System.Drawing.Bitmap($Image, $W, $H)
	$Jpg = Join-Path $ArtDir "check-$Name.jpg"
	$Small.Save($Jpg, $Codec, $Params)
	$Small.Dispose(); $Image.Dispose()
	Write-Output "[OK]   $Jpg"
}
if ($Failed -eq 0) { Write-Output "PASS"; exit 0 } else { Write-Output "FAIL ($Failed)"; exit 1 }
