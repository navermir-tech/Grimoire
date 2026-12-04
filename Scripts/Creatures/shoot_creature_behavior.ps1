# 종 행동 확인 촬영(docs/spec/creature-behaviors · docs/qa/creatures.md QA-CRE-052~) — 확인 맵 L_CreatureCheck 에서 한 번 실행으로 여덟 장.
#   맨드레이크 묻힘(잎 다발) → 맞아서 튀어나오며 비명(연둣빛 소리 고리) → 세이렌 공중 유영(땅과 꼬리 사이 틈) → 노래(청록 고리)
#   → 노래를 들은 플레이어의 혼란(몸 숙임 · 머리 위 점 — Q302 임시) → 거점 방범(마법진 안 기다리는 세이렌이 들어온 검은 개에게 노래 — Q304)
#   → 밤: 켜진 돌 등잔 곁 플레이어, 검은 개가 빛 가장자리에서 서성임 → 등잔을 끄면 다가옴
# 그림은 docs/public/qa/behavior-<장면>.jpg, 로그는 Saved/QA/shoot-creature-behavior.log(비명 · 노래 · 서성임 줄 확인).
#
#   powershell -File Scripts\Creatures\shoot_creature_behavior.ps1
param(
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
$ArtDir = if ($OutDir) { $OutDir } else { Join-Path $Root "docs\public\qa" }
New-Item -ItemType Directory -Force $LogDir, $ArtDir | Out-Null
$Log = Join-Path $LogDir "shoot-creature-behavior.log"
Remove-Item $Log -ErrorAction SilentlyContinue
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8

# 플레이어는 확인 맵의 (-15000, -6000) 에서 +X 를 본다(shoot_creature_check.ps1 과 같다)
$PX = -15000; $PY = -6000
# 움직이는 플레이어(혼란 비틀거림)가 번지지 않게 모션 블러를 끈다
$Cmds = @("r.ScreenPercentage 100", "DisableAllScreenMessages", "r.Streaming.PoolSize 3000", "r.MotionBlurQuality 0", "GrimSuperCheat 0", "EnableCheats")
$Shots = @()
$T = $Start

function Add-Shot([string]$Name, [int]$Wait) {
	$script:T += $Wait
	$script:Cmds += "Grim.At $($script:T) shot"
	$script:Shots += $Name
	$script:T += 2
}

# 1. 맨드레이크 — 낮, 플레이어 앞 3.5 m 에 묻힌 채
$Cmds += "Grim.At $T Grim.Creature.Time 0.45"
$Cmds += "Grim.At $($T + 1) Grim.Creature.Spawn Mandrake 1 0 350"
$Cmds += "Grim.At $($T + 2) Grim.Cam $($PX + 350) $($PY - 260) 30 -6 90 45"
Add-Shot "behavior-mandrake-buried" 6
# 2. 때려서 깨움 — 시간을 느리게 해 튀어나오는 몸 · 비명 고리를 잡는다
$Cmds += "Grim.At $T slomo 0.12"
$Cmds += "Grim.At $($T + 0.2) Grim.Creature.Damage 1 0 Mandrake"
$Cmds += "Grim.At $($T + 0.3) Grim.Cam $($PX + 350) $($PY - 650) 260 -22 90 60"
Add-Shot "behavior-mandrake-scream" 3
$Cmds += "Grim.At $T slomo 1"
$Cmds += "Grim.At $($T + 2) Grim.Creature.Kill 0 Mandrake"
$T += 4

# 3. 세이렌 — 공중 유영(낮게 옆에서: 땅과 몸 사이 틈). 플레이어를 처음 자리 · +X 로 되돌린 뒤 5 m 앞에(경계 종이라 멀리 두면 노래 반경 10 m 밖으로 물러난다)
# BugItGo 는 유령(날기) 모드로 바꾼다 — 바로 Walk 로 되돌려 땅에 선다
$Cmds += "Grim.At $($T - 0.6) BugItGo $PX $PY 120 0 0 0"
$Cmds += "Grim.At $($T - 0.5) Walk"
$Cmds += "Grim.At $T Grim.Creature.Spawn Siren 1 0 500"
$Cmds += "Grim.At $($T + 1) Grim.Cam $($PX + 650) $($PY - 900) 70 0 90 55"
Add-Shot "behavior-siren-hover" 6
# 4. 홀림 노래 — 첫 고리
$Cmds += "Grim.At $T Grim.Creature.Act Sing Siren"
$Cmds += "Grim.At $($T + 0.1) Grim.Cam $($PX + 450) $($PY - 1500) 700 -28 85 70"
Add-Shot "behavior-siren-song" 1
# 5. 노래가 끝나면(노래 시작 + 3초) 10 m 안 플레이어가 혼란 — 비스듬히 위에서(몸 숙임 · 머리 위 점: 비틀거림이 몸을 돌려도 숙임이 보이게).
#    걸린 뒤 0.8초에 찍는다(Grim.At 시각이 게임 시각과 조금 어긋나 너무 이르면 노래가 아직 안 끝났다)
$Cmds += "Grim.At $T Grim.Cam $($PX + 360) $($PY - 360) 280 -20 135 45"
$Cmds += "Grim.At $($T + 0.8) shot"
$Shots += "behavior-siren-confused"
$T += 2.45
$Cmds += "Grim.At $T Grim.Creature.Dump"
$Cmds += "Grim.At $($T + 2) Grim.Creature.Kill 0 Siren"
$T += 4

# 6. 거점 방범(Q304) — 플레이어 앞 3 m 에 거점 핵, 6 m 에 세이렌(길들여 기다리기), 23 m 에 검은 개(세이렌에서 17 m — 방범 반경 15 m 밖이지만 거점 반경 안)
#    혼란 비틀거림이 플레이어 방향을 돌려 두었으니 먼저 처음 자리 · +X 로 되돌린다. 위에서 내려다본다.
$Cmds += "Grim.At $($T - 0.7) BugItGo $PX $PY 120 0 0 0"
$Cmds += "Grim.At $($T - 0.6) Walk"
$Cmds += "Grim.At $T Grim.Items.Give Wood 50"
$Cmds += "Grim.At $($T + 0.2) Grim.Items.Give Stone 40"
$Cmds += "Grim.At $($T + 0.5) Grim.Base.Core 300"
$Cmds += "Grim.At $($T + 1) Grim.Creature.Spawn Siren 1 0 600"
$Cmds += "Grim.At $($T + 3) Grim.Creature.Act Tame Siren"
$Cmds += "Grim.At $($T + 4) Grim.Creature.Spawn BlackDog 1 0 2300"
$Cmds += "Grim.At $($T + 4.2) Grim.Cam $($PX + 1300) $($PY - 1700) 2300 -55 90 60"
Add-Shot "behavior-siren-guard" 6
$Cmds += "Grim.At $T Grim.Creature.Dump"
$Cmds += "Grim.At $($T + 1) Grim.Creature.Kill 0 Siren"
$Cmds += "Grim.At $($T + 1.1) Grim.Creature.Kill 0 BlackDog"
$T += 3

# 7. 검은 개 — 밤, 플레이어 뒤 1.5 m 에 켜진 돌 등잔(플레이어는 빛 안), 개는 12 m 앞에서 화나게 해 다가오게 한다 → 빛 가장자리(등잔에서 약 11 m)에서 서성인다
$Cmds += "Grim.At $T Grim.Creature.Time 0.02"
$Cmds += "Grim.At $($T + 1) Grim.Meadow Spawn D04_StoneLamp -150"
$Cmds += "Grim.At $($T + 2) Grim.Meadow Hit Element.Fire 1 500 D04_StoneLamp"
$Cmds += "Grim.At $($T + 3) Grim.Creature.Spawn BlackDog 1 0 1700"
$Cmds += "Grim.At $($T + 3.5) Grim.Creature.Damage 1 0 BlackDog"
$Cmds += "Grim.At $($T + 4) Grim.Cam $($PX + 500) $($PY - 1900) 1200 -38 90 75"
Add-Shot "behavior-blackdog-lamp" 10
$Cmds += "Grim.At $T Grim.Creature.Dump"
# 8. 등잔을 끄면(아침 처리 — 테스트와 같다) 다가온다. 화남 기억(12초)이 지났으니 다시 화나게 한다
$Cmds += "Grim.At $T Grim.Meadow Dawn"
$Cmds += "Grim.At $($T + 0.3) Grim.Meadow Dump"
$Cmds += "Grim.At $($T + 0.5) Grim.Creature.Damage 1 0 BlackDog"
Add-Shot "behavior-blackdog-unlit" 2
$Cmds += "Grim.At $T Grim.Creature.Dump"
$Cmds += "Grim.At $($T + 2) quit"
$Cmds = $Cmds -join ","

$Before = Get-Date
$GameArgs = @("`"$Project`"", "/Game/Grimoire/Maps/L_CreatureCheck", "-game", "-nosound", "-unattended", "-nosplash", "-nop4", "-log",
	"-windowed", "-ResX=$ResX", "-ResY=$ResY", "-RenderOffscreen", "-abslog=`"$Log`"", "-ExecCmds=`"$Cmds`"")
$Game = Start-Process -FilePath $Exe -PassThru -ArgumentList $GameArgs
Write-Output "[종 행동 촬영] $($Shots.Count) 장면, 약 $($T + 10) 초 뒤 끝남(PID $($Game.Id))"
# 끝날 때까지 기다린다 — 강제로 끊지 않는다. 평소의 세 배를 넘기면 죽이지 않고 알린 뒤 exit 3(wait_unreal.ps1)
. (Join-Path $PSScriptRoot "wait_unreal.ps1")
Wait-GrimUnreal $Game ($T + 60) $Log "종 행동 촬영"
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
	$Jpg = Join-Path $ArtDir "$Name.jpg"
	$Small.Save($Jpg, $Codec, $Params)
	$Small.Dispose(); $Image.Dispose()
	Write-Output "[OK]   $Jpg"
}
# 로그로 동작 확인
$Text = if (Test-Path $Log) { Get-Content $Log -Raw -Encoding UTF8 } else { "" }
foreach ($Want in @("비명 Mandrake", "노래 시작 Siren", "혼란 시작", "방범 Siren", "Wary")) {
	if ($Text -match [regex]::Escape($Want)) { Write-Output "[OK]   로그: $Want" } else { Write-Output "[FAIL] 로그에 없음: $Want"; $Failed++ }
}
if ($Failed -eq 0) { Write-Output "PASS"; exit 0 } else { Write-Output "FAIL ($Failed)"; exit 1 }
