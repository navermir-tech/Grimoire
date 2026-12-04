# 게임 안 리깅 몸(Q253) · 개체 색 · 성별(Q254) 촬영 — docs/art/creature-3d.md 「게임 안 리깅 몸」 · 「개체 색 · 성별」, docs/qa/creatures.md.
# 확인 맵 L_CreatureCheck(빛 고정)에서 진짜 생물(AGrimCreature)을 불러내 한 번 실행으로 열다섯 장:
#   검은 개 하나씩 셋 — 개체 색 · 성별 끔(Grim.Creature.MeshVariation 0) → 같은 개체에 켬(1) → 다섯이 제멋대로 걷기 → 다가오며 달리기
#   → 죽은 자세(죽기 애님 — Q340) → 재칼로프 넷 개체 색 끔 → 켬 → 재칼로프 하나 수컷 · 암컷 뿔(Q342) → 재칼로프 셋(낮) — 겁먹고 달아나며 뛰기(hop)
# 그림은 docs/public/art/creatures-3d/rig-<장면>.jpg, 로그(성별 · 색)는 Saved/QA/shoot-creature-rig.log 의 「생물 나타남」 줄.
#
#   powershell -File Scripts\Creatures\shoot_creature_rig.ps1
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
$ArtDir = if ($OutDir) { $OutDir } else { Join-Path $Root "docs\public\art\creatures-3d" }
New-Item -ItemType Directory -Force $LogDir, $ArtDir | Out-Null
$Log = Join-Path $LogDir "shoot-creature-rig.log"
Remove-Item $Log -ErrorAction SilentlyContinue
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8

# 플레이어는 확인 맵의 (-15000, -6000) 에서 +X 를 본다(shoot_creature_check.ps1 과 같다)
$PX = -15000; $PY = -6000
$Cmds = @("r.ScreenPercentage 100", "DisableAllScreenMessages", "r.Streaming.PoolSize 3000", "r.MotionBlurQuality 0", "GrimSuperCheat 1", "EnableCheats")
$Shots = @()
$T = $Start

function Add-Shot([string]$Name, [double]$Wait) {
	$script:T += $Wait
	$script:Cmds += "Grim.At $($script:T) shot"
	$script:Shots += $Name
	$script:T += 2
}

# 1 ~ 6. 검은 개 하나씩 셋 — 플레이어에게서 26 m(검은 개가 알아채는 15 m 밖 — 다가오거나 그림자 걸음으로 숨지 않는다).
#   시간을 거의 멈추고 옆에서 낮게, 개체 색 · 성별 끔(Grim.Creature.MeshVariation 0) → 같은 개체에 켬(1). 성별 · 색은 로그 「생물 나타남」
$Cmds += "Grim.At 15 Grim.Creature.Time 0.02"
$D = 2600
foreach ($i in 1..3) {
	# 죽인 몸이 겹치지 않게 하나씩 6 m 더 멀리(26 · 32 · 38 m), 카메라는 옆 6.5 m
	$Di = $D + ($i - 1) * 600
	$Cmds += "Grim.At $T slomo 0.01"
	$Cmds += "Grim.At $($T + 0.1) Grim.Creature.MeshVariation 0"
	$Cmds += "Grim.At $($T + 0.3) Grim.Creature.Spawn BlackDog 1 0 $Di"
	$Cmds += "Grim.At $($T + 0.6) Grim.Cam $($PX + $Di) $($PY - 650) 70 -4 90 40"
	Add-Shot "rig-blackdog-$i-before" 5
	$Cmds += "Grim.At $T Grim.Creature.MeshVariation 1"
	Add-Shot "rig-blackdog-$i-after" 1.5
	$Cmds += "Grim.At $T Grim.Creature.Dump"
	$Cmds += "Grim.At $($T + 0.5) Grim.Creature.Kill 0 BlackDog"
	$T += 2
}
# 7. 다섯 마리를 26 m 앞에 풀어 두면 제멋대로 걷는다(걷기 애님 — 이동 속도에 맞춘 재생 속도). 옆에서 낮게
$Cmds += "Grim.At $T slomo 1"
$Cmds += "Grim.At $($T + 0.2) Grim.Creature.Spawn BlackDog 5 0 $D"
$Cmds += "Grim.At $($T + 0.5) Grim.Cam $($PX + $D - 200) $($PY - 900) 80 -5 70 70"
Add-Shot "rig-blackdog-wander" 6
# 8. 달리기(갤럽 — Q340 공용 동작, 800 cm/s 에서 1.5 배). 화나게 하면 곧 그림자 걸음으로 숨어 안 보여서, 크게 다치게 해(체력 15 % 아래)
#    플레이어 반대쪽으로 달아나게 한다 — 무리가 있던 자리 뒤쪽(26 ~ 40 m)을 옆에서
$Cmds += "Grim.At $T Grim.Creature.Damage 62 0 BlackDog"
$Cmds += "Grim.At $($T + 0.1) Grim.Cam $($PX + $D + 600) $($PY - 1500) 90 -4 90 70"
Add-Shot "rig-blackdog-move" 1.0
# 9. 죽기(Q340 — 다리가 꺾여 주저앉고 옆으로 쓰러짐, 1 초 뒤 마지막 프레임에 멈춤) — 같은 카메라에서
$Cmds += "Grim.At $T Grim.Creature.Kill 0 BlackDog"
Add-Shot "rig-blackdog-dead" 2.5
$Cmds += "Grim.At $T slomo 1"
$T += 2

# 10 · 11. 재칼로프 셋(낮, 26 m — 알아채기 전) 개체 색 끔 → 켬. 털 팔레트 폭이 넓어 색조 곱 차이가 잘 보인다
$Cmds += "Grim.At $T Grim.Creature.Time 0.45"
$Cmds += "Grim.At $($T + 0.5) slomo 0.01"
$Cmds += "Grim.At $($T + 0.6) Grim.Creature.MeshVariation 0"
$Cmds += "Grim.At $($T + 0.8) Grim.Creature.Spawn Jackalope 4 0 $D"
$Cmds += "Grim.At $($T + 1.1) Grim.Cam $($PX + $D - 250) $($PY) 170 -22 0 55"
Add-Shot "rig-jackalope-variation-before" 6
$Cmds += "Grim.At $T Grim.Creature.MeshVariation 1"
Add-Shot "rig-jackalope-variation-after" 1.5
$Cmds += "Grim.At $T Grim.Creature.Dump"
$Cmds += "Grim.At $($T + 0.3) Grim.Creature.Kill 0 Jackalope"
$Cmds += "Grim.At $($T + 0.6) slomo 1"
$T += 2

# 12 · 13. 재칼로프 하나(낮, 26 m) — 같은 개체를 수컷 · 암컷 겉모습으로(Grim.Creature.MeshSexOverride 1 · 2 — 암컷 뿔 절반 모프, Q342). 머리 가까이
# 성별 겉모습은 불러내기 전에 정한다 — 그려진 뒤 모프를 바꾸면 깊이 패스가 옛 모양(큰 뿔)으로 남아 작은 뿔이 검고 큰 뿔 자국이 보였다(12-01).
# 게임에선 성별이 나타날 때 정해지므로 같은 경우. 같은 씨앗을 두 번 불러낼 수 없어 암컷 · 수컷은 같은 자리에 차례로(다른 개체 — 뿔 모양 · 크기 차이만 볼 것)
$Cmds += "Grim.At $T slomo 0.01"
$Cmds += "Grim.At $($T + 0.1) Grim.Creature.MeshSexOverride 2"
$Cmds += "Grim.At $($T + 0.2) Grim.Creature.Spawn Jackalope 1 0 $D"
$Cmds += "Grim.At $($T + 0.6) Grim.Cam $($PX + $D) $($PY - 170) 50 -4 90 32"
Add-Shot "rig-jackalope-antler-female" 5
$Cmds += "Grim.At $T Grim.Creature.Kill 0 Jackalope"
$Cmds += "Grim.At $($T + 0.2) Grim.Creature.MeshSexOverride 1"
$Cmds += "Grim.At $($T + 0.4) Grim.Creature.Spawn Jackalope 1 0 $($D + 400)"
$Cmds += "Grim.At $($T + 0.7) Grim.Cam $($PX + $D + 400) $($PY - 170) 50 -4 90 32"
Add-Shot "rig-jackalope-antler-male" 5
$Cmds += "Grim.At $T Grim.Creature.MeshSexOverride 0"
$Cmds += "Grim.At $($T + 0.3) Grim.Creature.Kill 0 Jackalope"
$Cmds += "Grim.At $($T + 0.6) slomo 1"
$T += 2

# 14 · 15. 재칼로프 셋(낮) — 겁이 많아 플레이어를 보면 달아난다 → 블렌더 키 「hop」(Q253 ②)이 걷기 자리에서 돈다
# 달아나 화면 밖으로 나가지 않게 불러낸 바로 뒤 시간을 늦추고(0.15), 넓게 비스듬히 위에서 두 장(0.6 · 1.4 초 실제 — 게임 0.1 · 0.2 초)
$Cmds += "Grim.At $T Grim.Creature.Time 0.45"
$Cmds += "Grim.At $($T + 1) Grim.Creature.Spawn Jackalope 3 0 500"
$Cmds += "Grim.At $($T + 1.2) Grim.Creature.Damage 1 0 Jackalope"
$Cmds += "Grim.At $($T + 1.5) slomo 0.15"
$Cmds += "Grim.At $($T + 1.6) Grim.Cam $($PX + 500) $($PY - 900) 260 -14 90 75"
Add-Shot "rig-jackalope-hop" 3
Add-Shot "rig-jackalope-hop2" 0.5
$Cmds += "Grim.At $T slomo 1"
$Cmds += "Grim.At $($T + 0.2) Grim.Creature.Dump"
$Cmds += "Grim.At $($T + 2) quit"
$Cmds = $Cmds -join ","

$Before = Get-Date
$GameArgs = @("`"$Project`"", "/Game/Grimoire/Maps/L_CreatureCheck", "-game", "-nosound", "-unattended", "-nosplash", "-nop4", "-log",
	"-windowed", "-ResX=$ResX", "-ResY=$ResY", "-RenderOffscreen", "-abslog=`"$Log`"", "-ExecCmds=`"$Cmds`"")
$Game = Start-Process -FilePath $Exe -PassThru -ArgumentList $GameArgs
Write-Output "[리깅 몸 촬영] $($Shots.Count) 장면, 약 $($T + 10) 초 뒤 끝남(PID $($Game.Id))"
# 끝날 때까지 기다린다 — 강제로 끊지 않는다. 평소의 세 배를 넘기면 죽이지 않고 알린 뒤 exit 3(wait_unreal.ps1)
. (Join-Path $PSScriptRoot "wait_unreal.ps1")
Wait-GrimUnreal $Game ($T + 60) $Log "리깅 몸 촬영"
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
# 로그: 리깅 몸을 못 실은 줄이 없어야 하고, 검은 개 · 재칼로프가 나타나야 한다
$Text = if (Test-Path $Log) { Get-Content $Log -Raw -Encoding UTF8 } else { "" }
if ($Text -match "리깅 몸을 못 실음") { Write-Output "[FAIL] 로그: 리깅 몸을 못 실음"; $Failed++ } else { Write-Output "[OK]   로그: 리깅 몸 실림" }
foreach ($Want in @("생물 나타남 BlackDog", "생물 나타남 Jackalope")) {
	if ($Text -match [regex]::Escape($Want)) { Write-Output "[OK]   로그: $Want" } else { Write-Output "[FAIL] 로그에 없음: $Want"; $Failed++ }
}
Select-String -Path $Log -Pattern "생물 나타남 (BlackDog|Jackalope)" -Encoding UTF8 | ForEach-Object { "       " + ($_.Line -replace "^.*\] ", "") }
Write-Output "SHOOT_RESULT fail=$Failed"
