# 유적 수호자(보스) 화면 확인 — docs/qa/dungeon.md QA-DGN-020 · 023 · 025 · 027. 단독 게임 하나로 L_M1_Sandbox 를 열어
# 던전(OldRuin_Sandbox)에 들어가 보스를 고정 카메라(Grim.Boss.Cam)로 찍는다: 잠듦 · 다리 세기(옆 · 앞 · 뒤 · 위) · 뿔 빛(평소 · 지침 · 성남) ·
# 공격 셋의 예고(판단을 멈추고 Grim.Boss.Attack) · 진짜 돌진(찢어짐 보기) · 체력 막대 · 3서클 파크툼 · 쓰러짐.
#
#   powershell -File Scripts\World\shoot_boss.ps1              # 창 없이(-RenderOffscreen)
#   powershell -File Scripts\World\shoot_boss.ps1 -Windowed    # 창을 띄워(오프스크린에서 UI 가 안 찍히면)
#
# 그림은 Saved\QA\boss\<이름>.jpg, 로그는 Saved\QA\boss.log. 판정은 사람이(그림을 열어) 하고, 로그의 [Server] 공격 · 서클 줄을 함께 본다.
param(
	[string]$Map = "/Game/Grimoire/Maps/L_M1_Sandbox",
	[double]$Start = 40,
	[int]$ResX = 1600,
	[int]$ResY = 900,
	[switch]$Windowed,
	[int]$RunSeconds = 360
)
. "$PSScriptRoot\..\QA\unreal_gate.ps1"

$UE = "C:\Program Files\Epic Games\UE_5.8"
$Exe = "$UE\Engine\Binaries\Win64\UnrealEditor-Cmd.exe"
$Root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$Project = Join-Path $Root "Grimoire.uproject"
$OutDir = Join-Path $Root "Saved\QA\boss"
$ShotRoot = Join-Path $Root "Saved\Screenshots"
New-Item -ItemType Directory -Force $OutDir | Out-Null
$Log = Join-Path $Root "Saved\QA\boss.log"
Remove-Item $Log -ErrorAction SilentlyContinue
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8

# 차례표: @(앞 일과의 간격(초), 명령) — 명령이 "SHOT <이름>" 이면 그때 찍는다(UI 까지)
$Steps = @(
	@(0, "GrimSuperCheat 1"),
	@(1, "Grim.Dungeon.Enter"),
	@(9, "Grim.Boss.Go"),
	@(1, "Grim.Boss.Hold 1"),
	# 잠듦 — 선 채 잠든 몸, 뿔 빛(Q435 를 기다리는 동안 기본 그대로)
	@(1, "Grim.Boss.Cam 1000 25 260 140 55"),
	@(3, "SHOT boss-sleep"),
	@(1, "Grim.Boss.Cam 420 30 230 190 40"),
	@(2, "SHOT boss-sleep-horn"),
	# 깨워서 준비(서 있음)에서 판단을 멈춘다
	@(1, "Grim.Boss.Hold 0"),
	@(0, "Grim.Boss.Wake"),
	@(2.3, "Grim.Boss.Hold 1"),
	@(2, "Grim.Boss.Dump"),
	# 다리 세기 — 옆 · 앞 · 뒤 · 위(뿔 1 · 다리 4 · 귀 2 · 꼬리 1)
	@(0, "Grim.Boss.Cam 900 90 180 140 55"),
	@(2, "SHOT boss-limbs-side"),
	@(1, "Grim.Boss.Cam 900 0 200 150 55"),
	@(2, "SHOT boss-limbs-front"),
	@(1, "Grim.Boss.Cam 900 180 200 150 55"),
	@(2, "SHOT boss-limbs-back"),
	@(1, "Grim.Boss.Cam 500 45 900 100 60"),
	@(2, "SHOT boss-limbs-top"),
	# 뿔 빛 — 평소 · 지침(청백색, 고개 숙임) — 입이 빛나지 않는가
	@(1, "Grim.Boss.Cam 420 30 260 240 40"),
	@(2, "SHOT boss-glow-ready"),
	@(0, "Grim.Boss.Tire"),
	@(0, "Grim.Boss.Cam 420 30 200 90 45"),
	@(2.5, "SHOT boss-glow-tired"),
	# 공격 예고(판단을 멈춘 채 — 맞지 않고 움직이지 않는다)
	@(1, "Grim.Boss.Cam 1500 60 350 180 60"),
	@(1, "Grim.Boss.Attack Beam"),
	@(0.6, "SHOT boss-beam-windup"),
	@(1, "Grim.Boss.Attack Beam"),
	@(1.6, "SHOT boss-beam-active"),
	@(1, "Grim.Boss.Attack Charge"),
	@(1.0, "SHOT boss-charge-windup"),
	@(1, "Grim.Boss.Attack Stomp"),
	@(1.0, "SHOT boss-stomp-windup"),
	@(1, "Grim.Boss.Attack Stomp"),
	@(1.7, "SHOT boss-stomp-pillar"),
	# 진짜 돌진 — 달리는 몸(엉덩이 위 찢어짐 · 뒷다리 늘어남 — 다듬을 것 19)
	@(1, "Grim.Boss.Hold 0"),
	@(0, "Grim.Boss.Cam 1800 90 300 150 65"),
	@(0.5, "Grim.Boss.Attack Charge"),
	@(1.8, "SHOT boss-charge-run1"),
	@(0.35, "SHOT boss-charge-run2"),
	@(0.35, "SHOT boss-charge-run3"),
	@(3, "Grim.Boss.Hold 1"),
	@(0, "Grim.Boss.Reset"),
	@(1, "Grim.Boss.Go"),
	@(0, "Grim.Boss.Hold 0"),
	@(0, "Grim.Boss.Wake"),
	@(2.3, "Grim.Boss.Hold 1"),
	# 체력 막대 — 플레이어 카메라
	@(0.5, "Grim.Boss.Cam"),
	@(2, "SHOT boss-bar"),
	# 성남 — 체력 반 아래(막대 색 · 뿔 빛)
	@(1, "Grim.Boss.Damage 800"),
	@(2, "SHOT boss-bar-enraged"),
	@(0, "Grim.Boss.Cam 420 30 260 240 40"),
	@(2, "SHOT boss-glow-enraged"),
	# 3서클 파크툼(QA-DGN-025) — 굴리지 않고 「서클이 너무 모자람」
	@(1, "Grim.Boss.Cam"),
	@(0, "Grim.Taming.Grant 3"),
	@(3, "Grim.Taming.Cast DA_Spell_Pactum Unicorn"),
	@(1.5, "SHOT boss-pactum"),
	# 쓰러짐
	@(3, "Grim.Boss.Kill"),
	@(0, "Grim.Boss.Cam 1100 40 350 80 55"),
	@(3, "SHOT boss-dead"),
	@(0, "Grim.Boss.Dump")
)

$Cmds = @("r.ScreenPercentage 100")
$Names = @()
$T = $Start
foreach ($Step in $Steps) {
	$T += [double]$Step[0]
	$Time = [string]::Format([Globalization.CultureInfo]::InvariantCulture, "{0:0.##}", $T)
	if ($Step[1] -like "SHOT *") { $Cmds += "Grim.At $Time shot showui"; $Names += $Step[1].Substring(5) }
	else { $Cmds += "Grim.At $Time $($Step[1])" }
}
$Cmds += "Grim.At $([int]$T + 5) quit"
$Cmds = $Cmds -join ","

$GameArgs = @("`"$Project`"", $Map, "-game", "-nosound", "-unattended", "-nosplash", "-nop4", "-log",
	"-windowed", "-ResX=$ResX", "-ResY=$ResY", "-abslog=`"$Log`"", "-ExecCmds=`"$Cmds`"")
if (-not $Windowed) { $GameArgs += "-RenderOffscreen" }
$Game = Start-GrimUnreal -FilePath $Exe -PassThru -BeforeLaunch { $script:Before = Get-Date } -ArgumentList $GameArgs
$Deadline = (Get-Date).AddSeconds($RunSeconds)
while (-not $Game.HasExited -and (Get-Date) -lt $Deadline) { Start-Sleep -Seconds 2 }
if (-not $Game.HasExited) { Write-Output "[경고] $RunSeconds 초가 지나도 끝나지 않음 — 그대로 둔다(PID $($Game.Id))" }

$Pngs = @(Get-ChildItem -Path $ShotRoot -Recurse -Filter *.png -ErrorAction SilentlyContinue | Where-Object { $_.LastWriteTime -gt $Before } | Sort-Object LastWriteTime)
Add-Type -AssemblyName System.Drawing
$Codec = [System.Drawing.Imaging.ImageCodecInfo]::GetImageEncoders() | Where-Object { $_.MimeType -eq "image/jpeg" }
$Params = New-Object System.Drawing.Imaging.EncoderParameters(1)
$Params.Param[0] = New-Object System.Drawing.Imaging.EncoderParameter([System.Drawing.Imaging.Encoder]::Quality, [long]85)
$Failed = 0
for ($i = 0; $i -lt $Names.Count; $i++) {
	if ($i -ge $Pngs.Count) { Write-Output "[FAIL] $($Names[$i]) — 스크린숏 없음"; $Failed++; continue }
	$Image = [System.Drawing.Image]::FromFile($Pngs[$i].FullName)
	$Jpg = Join-Path $OutDir "$($Names[$i]).jpg"
	$Image.Save($Jpg, $Codec, $Params)
	$Image.Dispose()
	Write-Output "[OK]   $Jpg ← $($Pngs[$i].Name)"
}
Select-String -Encoding UTF8 -Path $Log -Pattern "LogGrimBoss|서클이 너무|TameCircleTooLow|길들이기|Taming" | ForEach-Object { $_.Line } | Select-Object -Last 60
if ($Failed -eq 0) { Write-Output "PASS"; exit 0 } else { Write-Output "FAIL ($Failed)"; exit 1 }
