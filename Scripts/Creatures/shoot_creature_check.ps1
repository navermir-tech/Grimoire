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
	# -Live 의 게임 시각(0.45 낮 · 0.02 밤)
	[double]$LiveTime = 0.02,
	# 밤 판 맵(L_CreatureCheck_Night — build_creature_check_map.py 를 GRIM_CHECK_NIGHT=1 로)에서 찍는다 → 이름 끝 -night
	[switch]$Night,
	# 그림 이름 끝에 붙일 꼬리표(전후 비교 — 예: -Tag before)
	[string]$Tag = "",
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
	# 게임 안 생물을 플레이어 앞(+X)에 불러내 **낮게 옆에서** 찍는다 — 발굽 · 발이 땅(그림자)에 닿는지(2026-11-30 메인 검수 「켈피가 떠 보임」).
	# -LiveTime 0.45 = 낮(깨어 있음), 0.02 = 밤(재칼로프 · 켈피는 잠든 자세 — 떠 보이던 경우, 검은 개는 밤에만 나온다). 이 맵의 빛은 시각과 상관없이 고정.
	$Phase = if ($LiveTime -gt 0.25 -and $LiveTime -lt 0.75) { "day" } else { "night" }
	# 종, 앞 거리 cm, 옆 카메라 거리 cm, 카메라 높이 cm, 화각 — 플레이어는 (-15000, -6000) 에서 +X 를 본다
	$LiveSet = @(@("Jackalope", 300, 230, 10, 40), @("Kelpie", 650, 820, 20, 55), @("BlackDog", 450, 420, 14, 50))
	if ($Phase -eq "day") { $LiveSet = @($LiveSet | Where-Object { $_[0] -ne "BlackDog" }) }
	$Stations = @()
	$Cmds += "Grim.At 15 Grim.Creature.Time $LiveTime"
	$T = $Start
	foreach ($L in $LiveSet) {
		# 시간을 먼저 거의 멈추고 불러낸다(겁 많은 재칼로프는 달아나고 검은 개는 플레이어에게 온다) → 산 채로 → 그 종만 죽여 같은 자리에서 누운 자세
		# — 그림은 실제 초로 기다린다. 죽이면 전리품 상자(아이템 줍기 자리표시)가 함께 떨어진다
		$X = -15000 + $L[1]; $Y = -6000 - $L[2]
		$Cmds += "Grim.At $T slomo 0.01"
		$Cmds += "Grim.At $T.3 Grim.Creature.Spawn $($L[0]) 1 0 $($L[1])"
		$Cmds += "Grim.At $T.5 Grim.Cam $X $Y $($L[3]) 0 90 $($L[4])"
		$T += 6
		$Cmds += "Grim.At $T shot"
		$Cmds += "Grim.At $($T + 1) Grim.Creature.Kill 0 $($L[0])"
		$T += 4
		$Cmds += "Grim.At $T shot"
		$Cmds += "Grim.At $($T + 1) slomo 1"
		$T += 2
		$Shots += "live-$($L[0])-$Phase"
		$Shots += "live-$($L[0])-$Phase-dead"
	}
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
$GameArgs = @("`"$Project`"", $(if ($Night) { "/Game/Grimoire/Maps/L_CreatureCheck_Night" } else { "/Game/Grimoire/Maps/L_CreatureCheck" }), "-game", "-nosound", "-unattended", "-nosplash", "-nop4", "-log",
	"-windowed", "-ResX=$ResX", "-ResY=$ResY", "-RenderOffscreen", "-abslog=`"$Log`"", "-ExecCmds=`"$Cmds`"")
$Game = Start-Process -FilePath $Exe -PassThru -ArgumentList $GameArgs
Write-Output "[생물 확인 맵] $($Shots.Count) 장면, 약 $($T + 10) 초 뒤 끝남(PID $($Game.Id))"
# 끝날 때까지 기다린다 — 강제로 끊지 않는다. 평소의 세 배를 넘기면 죽이지 않고 알린 뒤 exit 3(wait_unreal.ps1)
. (Join-Path $PSScriptRoot "wait_unreal.ps1")
Wait-GrimUnreal $Game ($T + 60) $Log "생물 확인 맵"
if (-not $Game.HasExited) { exit 3 }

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
	$Suffix = $(if ($Night) { "-night" } else { "" }) + $(if ($Tag) { "-$Tag" } else { "" })
	$Jpg = Join-Path $ArtDir "check-$Name$Suffix.jpg"
	$Small.Save($Jpg, $Codec, $Params)
	$Small.Dispose(); $Image.Dispose()
	Write-Output "[OK]   $Jpg"
}
if ($Failed -eq 0) { Write-Output "PASS"; exit 0 } else { Write-Output "FAIL ($Failed)"; exit 1 }
