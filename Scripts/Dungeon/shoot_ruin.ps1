# 옛 마법사 유적의 방 여섯 — 화면 확인과 퍼즐 확인(docs/qa/dungeon.md QA-DGN-011 · docs/dev/ruin-rooms.md).
# 단독 게임 하나로 L_M1_Sandbox 를 열어 던전(OldRuin_Sandbox — 같은 유적)에 들어가
#   ① 방마다 고정 카메라(위에서 비스듬히)와 플레이어 눈높이 그림을 찍고
#   ② 1서클 주문(Grim.Magic.Cast — 플라미스 Ember · 아쿠엘 WaterJet · 벤투스 Breeze)으로 문을 연다. 방법 A 로 연 뒤
#      나왔다가(30 초 뒤 던전이 내려감) 다시 들어가 방법 B 로 연다. 단계마다 Grim.Dungeon.Dump 로 문 · 등잔 상태를 로그에.
#
#   powershell -File Scripts\Dungeon\shoot_ruin.ps1                 # 전부
#   powershell -File Scripts\Dungeon\shoot_ruin.ps1 -Set rooms       # 그림만
#   powershell -File Scripts\Dungeon\shoot_ruin.ps1 -Set puzzle      # 퍼즐만
#   powershell -File Scripts\Dungeon\shoot_ruin.ps1 -Set guardian    # 수호자의 방(QA-DGN-031 과 같은 자리 — 표가 진짜 방을 가리킨 뒤)
#
# 그림 Saved\QA\ruin\<이름>.jpg, 로그 Saved\QA\ruin.log. 끝에 [DOOR] 줄(단계마다 문 셋이 열렸나)과 PASS/FAIL.
param(
	[string]$Map = "/Game/Grimoire/Maps/L_M1_Sandbox",
	# 던전 원점 = 입구 - 2 km(Dungeons.csv 의 OldRuin_Sandbox · GrimDungeonSettings.BelowDistance). 회전 없음
	[double[]]$Origin = @(-1500, 1500, -200000),
	[double]$Start = 40,
	[int]$ResX = 1600,
	[int]$ResY = 900,
	[switch]$Windowed,
	[int]$RunSeconds = 600,
	[string[]]$Set = @("all")
)
. "$PSScriptRoot\..\QA\unreal_gate.ps1"

$UE = "C:\Program Files\Epic Games\UE_5.8"
$Exe = "$UE\Engine\Binaries\Win64\UnrealEditor-Cmd.exe"
$Root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$Project = Join-Path $Root "Grimoire.uproject"
$OutDir = Join-Path $Root "Saved\QA\ruin"
$ShotRoot = Join-Path $Root "Saved\Screenshots"
New-Item -ItemType Directory -Force $OutDir | Out-Null
$Log = Join-Path $Root "Saved\QA\ruin.log"
Remove-Item $Log -ErrorAction SilentlyContinue
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$Inv = [Globalization.CultureInfo]::InvariantCulture
function F([double]$v) { [string]::Format($Inv, "{0:0.##}", $v) }

# 던전 안 자리(cm) → 바깥 좌표
function W([double]$x, [double]$y) { "$(F ($x + $Origin[0])) $(F ($y + $Origin[1]))" }
function WZ([double]$z) { F ($z + $Origin[2]) }
# 고정 카메라: 안 자리 (x, y, z) 에서 (tx, ty, tz) 를 본다
function Cam([double]$x, [double]$y, [double]$z, [double]$tx, [double]$ty, [double]$tz, [double]$fov = 80) {
	$yaw = [math]::Atan2($ty - $y, $tx - $x) * 180 / [math]::PI
	$flat = [math]::Sqrt(($tx - $x) * ($tx - $x) + ($ty - $y) * ($ty - $y))
	$pitch = [math]::Atan2($tz - $z, $flat) * 180 / [math]::PI
	"Grim.Cam $(W $x $y) $(WZ $z) $(F $pitch) $(F $yaw) $(F $fov)"
}
# 플레이어를 (x, y) 에 세우고 (tx, ty, tz) 쪽을 보게 — 조준은 시점 방향(대상 고정 없음, 가까운 것은 소프트 락온)
function Stand([double]$x, [double]$y, [double]$tx, [double]$ty, [double]$tz = 60) {
	$yaw = [math]::Atan2($ty - $y, $tx - $x) * 180 / [math]::PI
	$flat = [math]::Sqrt(($tx - $x) * ($tx - $x) + ($ty - $y) * ($ty - $y))
	$pitch = [math]::Atan2($tz - 160, $flat) * 180 / [math]::PI
	"Grim.Perf.Goto $(W $x $y) $(F $yaw) $(F $pitch) 0 $(WZ 0)"
}

# 차례표: @(앞 일과의 간격(초), 명령) — "SHOT <이름>" 이면 그때 찍는다
$Enter = @(
	@(0, "GrimSuperCheat 1"),
	@(1, "Grim.Dungeon.Enter"),
	@(9, "Grim.Dungeon.Dump")
)

$RoomSteps = @(
	@(0.5, "SHOT r1-arrival"),
	@(0.5, (Cam 850 -620 430 -300 150 60 90)),
	@(2, "SHOT r1-overview"),
	@(0.5, (Cam 1080 0 260 3500 0 60 75)),
	@(2, "SHOT r2-overview"),
	@(0.5, (Cam 3800 -1000 620 4900 200 60 85)),
	@(2, "SHOT r3-overview"),
	@(0.5, (Cam 6000 1000 620 5100 -500 60 85)),
	@(2, "SHOT r3b-overview"),
	@(0.5, (Cam 4150 1350 250 5700 1350 60 75)),
	@(2, "SHOT t3-overview"),
	@(0.5, (Cam 6300 -900 520 7700 400 -20 85)),
	@(2, "SHOT r4-overview"),
	@(0.5, (Cam 8600 -820 470 9900 400 60 85)),
	@(2, "SHOT r5-overview"),
	@(0.5, (Cam 10650 -500 950 12600 0 150 85)),
	@(3, "SHOT r6-overview"),
	@(0.5, "Grim.Cam"),
	# 플레이어 눈높이 — 들어선 자리에서 다음 방 쪽을
	@(0.5, (Stand 1150 0 3600 0 150)),
	@(2.5, "SHOT r2-eye"),
	@(0.5, (Stand 3850 0 4950 0 150)),
	@(2.5, "SHOT r3-eye"),
	@(0.5, (Stand 6350 0 8400 0 150)),
	@(2.5, "SHOT r4-eye"),
	@(0.5, (Stand 8650 0 10300 0 150)),
	@(2.5, "SHOT r5-eye"),
	@(0.5, (Stand 10700 0 12300 0 250)),
	@(3, "SHOT r6-eye"),
	@(0.5, (Stand 0 0 900 0 150)),
	@(1, "Grim.Dungeon.Dump")
)

# 방법 A — 플라미스만: 등잔마다 쏜다(회랑 둘 · 덩굴 · 젖은 등잔은 셋씩)
$PuzzleA = @(
	@(1, "Grim.Dungeon.Dump"),
	@(0.5, (Stand 1750 -175 2150 -175 110)),
	@(1.5, "Grim.Magic.Cast Ember None 0.2"),
	@(3, (Stand 2500 40 2850 175 110)),
	@(1.5, "Grim.Magic.Cast Ember None 0.2"),
	@(3, (Stand 2500 -40 2850 -175 110)),
	@(1.5, "Grim.Magic.Cast Ember None 0.2"),
	@(4, "Grim.Dungeon.Dump"),
	@(0.5, "SHOT pa-corridor"),
	@(0.5, (Stand 4400 0 4820 0 20)),
	@(1.5, "Grim.Magic.Cast Ember None 0.2"),
	@(4, "Grim.Dungeon.Dump"),
	@(0.5, "SHOT pa-vines"),
	@(0.5, (Stand 7300 0 7300 550 110)),
	@(1.5, "Grim.Magic.Cast Ember None 0.2"),
	@(3, "Grim.Magic.Cast Ember None 0.2"),
	@(3, "Grim.Magic.Cast Ember None 0.2"),
	@(3, (Stand 7900 300 8150 750 110)),
	@(1.5, "Grim.Magic.Cast Ember None 0.2"),
	@(3, "Grim.Magic.Cast Ember None 0.2"),
	@(3, "Grim.Magic.Cast Ember None 0.2"),
	@(3, (Stand 7900 -300 8150 -750 110)),
	@(1.5, "Grim.Magic.Cast Ember None 0.2"),
	@(3, "Grim.Magic.Cast Ember None 0.2"),
	@(3, "Grim.Magic.Cast Ember None 0.2"),
	@(4, "Grim.Dungeon.Dump"),
	@(0.5, "SHOT pa-flooded"),
	@(0.5, "Grim.Dungeon.Leave"),
	@(45, "Grim.Dungeon.Dump")
)

# 방법 B — 불을 옮긴다: 회랑은 마른 풀 한 번(곁의 등잔 둘) + 등잔 하나, 젖은 등잔은 벤투스로 말린 뒤 플라미스 한 번씩. 덩굴 대신 옆굴로 돌아감(걷기 점검이 본다)
$PuzzleB = @(
	@(0, "Grim.Dungeon.Enter"),
	@(9, "Grim.Dungeon.Dump"),
	@(0.5, (Stand 1750 -175 2150 -175 110)),
	@(1.5, "Grim.Magic.Cast Ember None 0.2"),
	@(3, (Stand 2300 0 2700 0 0)),
	@(1.5, "Grim.Magic.Cast Ember None 0.2"),
	@(6, "Grim.Dungeon.Dump"),
	@(0.5, "SHOT pb-corridor"),
	@(0.5, (Stand 7300 0 7300 550 110)),
	@(1.5, "Grim.Magic.Cast Breeze None 0.3"),
	@(3, "Grim.Magic.Cast Breeze None 0.3"),
	@(3, "Grim.Magic.Cast Ember None 0.2"),
	@(3, (Stand 7900 300 8150 750 110)),
	@(1.5, "Grim.Magic.Cast Breeze None 0.3"),
	@(3, "Grim.Magic.Cast Breeze None 0.3"),
	@(3, "Grim.Magic.Cast Ember None 0.2"),
	@(3, (Stand 7900 -300 8150 -750 110)),
	@(1.5, "Grim.Magic.Cast Breeze None 0.3"),
	@(3, "Grim.Magic.Cast Breeze None 0.3"),
	@(3, "Grim.Dungeon.Dump"),
	@(0.5, "Grim.Magic.Cast Ember None 0.2"),
	@(4, "Grim.Dungeon.Dump"),
	@(0.5, "SHOT pb-flooded")
)

# 수호자의 방(표 bTempArena False 뒤) — QA-DGN-031 의 check2 와 같은 자리 · 카메라(shoot_boss.ps1). 노출은 맵의 DgnLookGuardian(표 −1 · −99) 그대로
$GuardianSteps = @(
	@(1, "Grim.Boss.Go"),
	@(1, "Grim.Boss.Hold 1"),
	@(4, "SHOT g-entry"),
	@(0.5, "Grim.Boss.Cam 1100 25 300 200 55"),
	@(4, "SHOT g-wide"),
	@(0, "Grim.Boss.Hold 0"),
	@(0.2, "Grim.Boss.Wake"),
	@(2.6, "Grim.Boss.Hold 1"),
	@(0.5, "Grim.Boss.Cam 1500 150 900 150 70 600"),
	@(4, "Grim.Boss.Attack Stomp"),
	@(1.72, "SHOT g-pillar"),
	@(4, "Grim.Boss.Attack Beam"),
	@(1.5, "SHOT g-beam"),
	@(1, "Grim.Boss.Cam"),
	@(0.5, (Cam 10650 -500 950 12600 0 150 85)),
	@(3, "SHOT g-overview"),
	@(0.5, "Grim.Boss.Dump")
)

# 방마다 무게(QA-DGN-012) — 눈높이 자리에서 안정 6 초 뒤 8 초 표본(GrimPerf| 줄). 예산은 docs/systems/performance.md(1080p Epic: GPU 7 · 게임 7 · 렌더 10 ms, 드로 콜 2,000)
# -Set weight -ResX 1920 -ResY 1080 으로 돌린다. 셰이더 예열 몫을 버리려고 첫 자리를 한 번 더 잰다
$WeightSpots = @(
	@("warm", 0, 0, 900, 0, 150),
	@("r1", 0, 0, 900, 0, 150),
	@("r2", 1150, 0, 3600, 0, 150),
	@("r3", 3850, 0, 4950, 0, 150),
	@("r3b", 5100, -800, 6100, 600, 150),
	@("r4", 6350, 0, 8400, 0, 150),
	@("r5", 8650, 0, 10300, 0, 150),
	@("r6", 10700, 0, 12300, 0, 250)
)
$WeightSteps = @()
foreach ($S in $WeightSpots) {
	$WeightSteps += ,@(0.5, (Stand $S[1] $S[2] $S[3] $S[4] $S[5]))
	$WeightSteps += ,@(6, "Grim.Perf.Sample ruin-$($S[0]) 8")
	$WeightSteps += ,@(8.5, "SHOT w-$($S[0])")
}

$Set = @($Set | ForEach-Object { $_ -split "," })
$Steps = @() + $Enter
if ($Set -contains "all" -or $Set -contains "rooms") { $Steps += $RoomSteps }
if ($Set -contains "all" -or $Set -contains "puzzle") { $Steps += $PuzzleA; $Steps += $PuzzleB }
if ($Set -contains "guardian") { $Steps += $GuardianSteps }
if ($Set -contains "weight") { $Steps += $WeightSteps }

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

# 문 상태 — Dump 줄마다 문 셋
$Dumps = @(Select-String -Encoding UTF8 -Path $Log -Pattern "\[Dump\] .*\{(.*)\}" | ForEach-Object { $_.Matches[0].Groups[1].Value })
$i = 0
foreach ($D in $Dumps) {
	$i++
	$Doors = @([regex]::Matches($D, "Door\w+=\d") | ForEach-Object { $_.Value }) -join " "
	$Lamps = @([regex]::Matches($D, "(Lamp\w+|VineGrass\d|Grass\w+)=[\d.]+/\d") | ForEach-Object { $_.Value }) -join " "
	Write-Output "[DOOR] $i  $Doors  |  $Lamps"
}
# 퍼즐 판정 — 처음 Dump 에 LampC1 켜짐, 방법 A 에서 문 셋이 다 열림, 다시 들어가 모두 닫힌 뒤 방법 B 에서 회랑 · 물 문이 열림(덩굴 문은 닫힌 채 — 옆굴로 돌아감)
if ($Set -contains "all" -or $Set -contains "puzzle") {
	$Open = { param($D, $Name) $D -match "$Name=1" }
	if ($Dumps.Count -eq 0 -or $Dumps[0] -notmatch "LampC1=[\d.]+/1") { Write-Output "[FAIL] 처음 Dump 에 LampC1 이 안 켜짐"; $Failed++ }
	$Phase = "A"
	foreach ($D in $Dumps) {
		if ($Phase -eq "A" -and (& $Open $D "DoorCorridor") -and (& $Open $D "DoorVines") -and (& $Open $D "DoorFlooded")) { $Phase = "Reset" }
		elseif ($Phase -eq "Reset" -and $D -match "DoorCorridor=0" -and $D -match "DoorFlooded=0") { $Phase = "B" }
		elseif ($Phase -eq "B" -and (& $Open $D "DoorCorridor") -and (& $Open $D "DoorFlooded")) { $Phase = "Done" }
	}
	if ($Phase -eq "Done") { Write-Output "[PUZZLE] 방법 A 문 셋 · 방법 B 회랑 · 물 문 열림" }
	else { Write-Output "[FAIL] 퍼즐 — 멈춘 단계 $Phase(A = 방법 A 에서 문 셋이 다 안 열림, Reset = 다시 들어가도 닫히지 않음, B = 방법 B 에서 안 열림)"; $Failed++ }
}
Select-String -Encoding UTF8 -Path $Log -Pattern "Cast:|LogGrimDungeon.*(Warning|Error)|LogGrimBoss.*(Warning|Error|Dump)|Error: " | ForEach-Object { $_.Line } | Select-Object -Last 30
# 무게 — 자리마다 한 줄
Select-String -Encoding UTF8 -Path $Log -Pattern "GrimPerf\|name=(ruin-\w+)\|.*" | ForEach-Object {
	$L = $_.Line
	$V = @{}; foreach ($K in "name", "fps", "frame_ms", "p95_ms", "game_ms", "render_ms", "gpu_ms", "draws", "prims") { if ($L -match "\|$K=([^|]+)") { $V[$K] = $Matches[1] } }
	Write-Output ("[WEIGHT] {0,-9} fps {1,6}  frame {2,6}  p95 {3,6}  game {4,5}  render {5,5}  gpu {6,5}  draws {7,5}  prims {8,6}" -f $V.name, $V.fps, $V.frame_ms, $V.p95_ms, $V.game_ms, $V.render_ms, $V.gpu_ms, $V.draws, $V.prims)
}
if ($Failed -eq 0) { Write-Output "PASS(그림 $($Names.Count))"; exit 0 } else { Write-Output "FAIL ($Failed)"; exit 1 }
