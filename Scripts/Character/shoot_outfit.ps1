# 옷 확인 촬영(docs/qa/customization.md) — 빛이 고정된 확인 맵 L_CreatureCheck 에서 같은 사람 넷을 앞 · 3/4 · 옆 · 뒤로 세워
# 가만히 · 달리기 둘 · 휘두르기를 전신으로, 가만히를 상반신 가까이로 찍고, 진짜 플레이어(완드 · 그리모어)를 앞 · 뒤 · 시전으로 찍는다.
# 언리얼 차례와 잠금은 run_unreal.ps1 이 본다. 그림은 Saved\QA\outfit\<규칙><씨앗>-<장면>.jpg — 좋은 것만 docs\public\art\characters 로 옮긴다.
#
#   powershell -File Scripts\Character\shoot_outfit.ps1 -Rules Player_Start:1,Npc_Maren:1 [-Player]
#   체형을 정해 찍기: -Rules Player_Start:1:B(그림 이름도 …1B), 플레이어는 -PlayerBody B
param(
	[string[]]$Rules = @("Player_Start:1"),
	[switch]$Player,
	[switch]$Lods, # 먼 거리용 메시를 가까이서 — 조각 사이가 벌어지는지
	[string]$PlayerBody = "",
	[int]$Start = 25,
	[int]$ResX = 1920,
	[int]$ResY = 1080
)
$ErrorActionPreference = "Stop"
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$Root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$OutDir = Join-Path $Root "Saved\QA\outfit"
New-Item -ItemType Directory -Force $OutDir | Out-Null
if ($Rules.Count -eq 1) { $Rules = $Rules[0] -split "," } # -File 로 부르면 쉼표 목록이 글 하나로 온다

$Anims = "/Game/Characters/Mannequins/Anims/Unarmed"
$Poses = @(
	@("idle", "$Anims/MM_Idle.MM_Idle", 0.5),
	@("run1", "$Anims/Jog/MF_Unarmed_Jog_Fwd.MF_Unarmed_Jog_Fwd", 0.15),
	@("run2", "$Anims/Jog/MF_Unarmed_Jog_Fwd.MF_Unarmed_Jog_Fwd", 0.42),
	@("cast", "$Anims/Attack/MM_Attack_01.MM_Attack_01", 0.35)
)
# 플레이어는 확인 맵의 (-15000, -6000) 에서 +X 를 본다(shoot_creature_check.ps1). 사람 넷은 6 m 앞, 카메라는 그 5.4 m 앞
$PX = -15000; $PY = -6000
$Cmds = @("r.ScreenPercentage 100", "DisableAllScreenMessages", "r.Streaming.PoolSize 3000", "r.MotionBlurQuality 0", "GrimSuperCheat 1")
$Cmds += "Grim.At 15 Grim.Creature.Time 0.45"
$Shots = @()
$T = $Start
function Add-Shot([string]$Name, [double]$Wait) {
	$script:T += $Wait
	$script:Cmds += "Grim.At $($script:T) HighResShot ${ResX}x$ResY" # 창 크기와 상관없이 이 크기로
	$script:Shots += $Name
	$script:T += 1.5
}
function Get-BodyIndex([string]$Body) { if ($Body) { "AB".IndexOf($Body) } else { -1 } }
foreach ($Rule in $Rules) {
	$Id, $Seed, $Body = $Rule -split ":"
	if (-not $Seed) { $Seed = 1 }
	$Cmds += "Grim.At $T Grim.Appearance.Body $(Get-BodyIndex $Body)"
	foreach ($Pose in $Poses) {
		$Cmds += "Grim.At $T Grim.Appearance.Turn $Id $Seed $($Pose[1]) $($Pose[2])"
		$Cmds += "Grim.At $($T + 0.3) Grim.Cam $($PX + 60) $PY 105 -2 0 49"
		Add-Shot "$Id$Seed$Body-$($Pose[0])" 2.5
	}
	# 같은 가만히를 건너편에서 — 본인 오른쪽(망토 쪽)
	$Cmds += "Grim.At $T Grim.Appearance.Turn $Id $Seed $($Poses[0][1]) 0.5"
	$Cmds += "Grim.At $($T + 0.3) Grim.Cam $($PX + 1140) $PY 105 -2 180 49"
	Add-Shot "$Id$Seed$Body-other" 2.5
	# 상반신 가까이 — 앞 · 3/4 와 옆 · 뒤
	$Cmds += "Grim.At $T Grim.Appearance.Turn $Id $Seed $($Poses[0][1]) 0.5 80"
	$Cmds += "Grim.At $($T + 0.3) Grim.Cam $($PX + 330) $PY 150 -2 0 57"
	Add-Shot "$Id$Seed$Body-close" 2.5
	# 얼굴 · 깃
	$Cmds += "Grim.At $T Grim.Appearance.Turn $Id $Seed $($Poses[0][1]) 0.5 55"
	$Cmds += "Grim.At $($T + 0.3) Grim.Cam $($PX + 440) $PY 158 -2 0 72"
	Add-Shot "$Id$Seed$Body-head" 2.5
	if ($Lods) {
		foreach ($Bias in 1, 2, 3) {
			$Cmds += "Grim.At $T Grim.Appearance.Turn $Id $Seed $($Poses[1][1]) 0.15"
			$Cmds += "Grim.At $T r.SkeletalMeshLODBias $Bias"
			$Cmds += "Grim.At $($T + 0.3) Grim.Cam $($PX + 60) $PY 105 -2 0 49"
			Add-Shot "$Id$Seed$Body-lod$Bias" 2.5
		}
		$Cmds += "Grim.At $T r.SkeletalMeshLODBias 0"
	}
	$Cmds += "Grim.At $T Grim.Appearance.Dump"
}
if ($Player) {
	$Cmds += "Grim.At $T Grim.Appearance.Turn None"
	$Cmds += "Grim.At $T Grim.Appearance.Body $(Get-BodyIndex $PlayerBody)"
	$Cmds += "Grim.At $T Grim.Appearance.Randomize 8" # 늘 같은 사람
	$Cmds += "Grim.At $($T + 0.3) Grim.Cam $($PX + 420) $($PY + 170) 130 -4 202 45"
	Add-Shot "player-front" 2
	$Cmds += "Grim.At $T slomo 0.05"
	$Cmds += "Grim.At $($T + 0.1) Grim.Input.Press Slot1 None"
	Add-Shot "player-cast" 1.2
	$Cmds += "Grim.At $T slomo 1"
	$Cmds += "Grim.At $($T + 0.3) Grim.Cam"
	Add-Shot "player-back" 2
	# 그리모리: 떠 있는 책과 허리의 빈 걸이 → 거둬서 허리에 맨 닫힌 책
	$Cmds += "Grim.At $T Grim.Cam $($PX + 115) $($PY - 120) 140 -12 134 50"
	Add-Shot "player-book" 1.5
	$Cmds += "Grim.At $T Grim.Cam $($PX + 38) $($PY - 85) 200 -38 90 50"
	Add-Shot "player-book-top" 1.5
	$Cmds += "Grim.At $T Grim.Book.Stow 1"
	$Cmds += "Grim.At $($T + 0.1) Grim.Cam $($PX + 115) $($PY - 120) 120 -10 134 50"
	Add-Shot "player-stow" 2
	$Cmds += "Grim.At $T Grim.Cam"
	Add-Shot "player-stow-back" 2
	# 사냥꾼 출신의 책 — 허리 · 손 위
	$Cmds += "Grim.At $T Grim.Book.Origin Hunter"
	$Cmds += "Grim.At $($T + 0.1) Grim.Cam $($PX + 115) $($PY - 120) 120 -10 134 50"
	Add-Shot "hunter-stow" 2
	$Cmds += "Grim.At $T Grim.Book.Stow 0"
	$Cmds += "Grim.At $($T + 0.1) Grim.Cam $($PX + 115) $($PY - 120) 140 -12 134 50"
	Add-Shot "hunter-book" 2
	$Cmds += "Grim.At $($T + 0.1) Grim.Cam $($PX + 38) $($PY - 85) 200 -38 90 50"
	Add-Shot "hunter-book-top" 1.5
}
$Cmds += "Grim.At $($T + 1) quit"
$Cmds = $Cmds -join ","
$Before = Get-Date
$Shot = Join-Path $Root "Saved\Screenshots"
& "$PSScriptRoot\run_unreal.ps1" -Tag shoot -GameArgs "/Game/Grimoire/Maps/L_CreatureCheck -game -GrimStartingSpells -nosound -windowed -ResX=$ResX -ResY=$ResY -RenderOffscreen -ExecCmds=`"$Cmds`""

$Pngs = @(Get-ChildItem -Path $Shot -Recurse -Filter *.png -ErrorAction SilentlyContinue | Where-Object { $_.LastWriteTime -gt $Before } | Sort-Object LastWriteTime)
Add-Type -AssemblyName System.Drawing
$Codec = [System.Drawing.Imaging.ImageCodecInfo]::GetImageEncoders() | Where-Object { $_.MimeType -eq "image/jpeg" }
$Params = New-Object System.Drawing.Imaging.EncoderParameters(1)
$Params.Param[0] = New-Object System.Drawing.Imaging.EncoderParameter([System.Drawing.Imaging.Encoder]::Quality, [long]88)
for ($i = 0; $i -lt $Shots.Count; $i++) {
	if ($i -ge $Pngs.Count) { "[FAIL] $($Shots[$i]) — 스크린숏 없음"; continue }
	$Image = [System.Drawing.Image]::FromFile($Pngs[$i].FullName)
	$Image.Save((Join-Path $OutDir "$($Shots[$i]).jpg"), $Codec, $Params)
	$Image.Dispose()
	"[OK] $($Shots[$i])"
}
