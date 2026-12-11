# 옛 마법사 유적 — 별빛 신전 화면 확인과 퍼즐 확인(docs/qa/dungeon.md QA-DGN-011 · 050~058 · docs/dev/ruin-temple.md).
# 단독 게임 하나로 L_M1_Sandbox 를 열어 던전(OldRuin_Sandbox — 같은 유적)에 들어가
#   ① 섬마다 고정 카메라와 플레이어 눈높이 그림(드러나는 순간)을 찍고
#   ② 1서클 주문(Grim.Magic.Cast — 플라미스 Ember · 아쿠엘 WaterJet · 벤투스 Breeze)으로 회랑 → 불 → 물 → 바람 인장을 켜
#      솟는 다리 셋 · 물 빠짐을 연 뒤 나왔다가(30 초 뒤 던전이 내려감) 다 닫혔는지 본다. 단계마다 Grim.Dungeon.Dump 로 문 · 등잔 상태를 로그에.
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
# 플레이어를 (x, y) 바닥 높이 z 에 세우고 (tx, ty, tz) 쪽을 보게 — 조준은 시점 방향(대상 고정 없음, 가까운 것은 소프트 락온)
function Stand([double]$x, [double]$y, [double]$tx, [double]$ty, [double]$tz = 60, [double]$z = 0) {
	$yaw = [math]::Atan2($ty - $y, $tx - $x) * 180 / [math]::PI
	$flat = [math]::Sqrt(($tx - $x) * ($tx - $x) + ($ty - $y) * ($ty - $y))
	$pitch = [math]::Atan2($tz - ($z + 160), $flat) * 180 / [math]::PI
	"Grim.Perf.Goto $(W $x $y) $(F $yaw) $(F $pitch) 0 $(WZ $z)"
}

# 차례표: @(앞 일과의 간격(초), 명령) — "SHOT <이름>" 이면 그때 찍는다
$Enter = @(
	@(0, "GrimSuperCheat 1"),
	@(0, "Grim.Appearance.Randomize 3"),  # 늘 같은 사람(물결 머리 — play_temple.ps1 · 흥미지점 둘러보기와 같음)
	@(1, "Grim.Dungeon.Enter"),
	@(9, "Grim.Dungeon.Dump")
)

# 별빛 신전(docs/dev/ruin-temple) — 높이: 테라스 · 성소 · 수호자 0, 불 섬 · 바람 섬 -400, 물 섬 -600(웅덩이 바닥 -1100), 탑 꼭대기 +1400
$RoomSteps = @(
	# 방 그림은 깨끗하게 — 사냥꾼 시전 효과(예고 고리 · 불 · 바람 빛)가 벽에 번져 방 빛을 못 봤다(12-10 메인 e1-eye 검토). 싸움은 play_temple.ps1 에서 본다
	@(0.5, "Grim.Hunters.Damage 9999 All"),
	@(0.5, "SHOT r1-arrival"),
	@(0.5, (Cam 850 -620 430 -300 150 60 90)),
	@(2, "SHOT r1-overview"),
	@(0.5, (Cam 1080 0 260 3500 0 60 75)),
	@(2, "SHOT r2-overview"),
	@(0.5, (Cam 2000 -7500 3800 8000 0 -600 75)),
	@(3, "SHOT temple-overview"),
	@(0.5, (Cam 3800 -950 650 8600 0 0 85)),
	@(2, "SHOT b-overview"),
	@(0.5, (Cam 5000 2600 0 4200 4100 -350 85)),
	@(2, "SHOT c1-overview"),
	@(0.5, (Cam 4700 2900 350 6800 3500 -300 85)),
	@(2, "SHOT c-colonnade"),
	@(0.5, (Cam 4600 -2500 600 6000 -3500 -900 85)),
	@(2, "SHOT d-overview"),
	@(0.5, (Cam 7300 1700 900 9300 3400 500 85)),
	@(2, "SHOT e-overview"),
	@(0.5, (Cam 7500 -1000 600 8600 0 100 85)),
	@(2, "SHOT f-overview"),
	@(0.5, (Cam 10650 -500 950 12600 0 150 85)),
	@(3, "SHOT g-overview"),
	@(0.5, "Grim.Cam"),
	# 플레이어 눈높이 — 드러나는 순간들(QA-DGN-051)
	@(0.5, (Stand 3300 0 8600 0 300)),
	@(2.5, "SHOT b-gate-eye"),
	@(0.5, (Stand 4100 0 8600 0 300)),
	@(2.5, "SHOT b-eye"),
	@(0.5, (Stand 4700 900 4700 3400 -300)),
	@(2.5, "SHOT c-ramp-eye"),
	@(0.5, (Stand 5000 3400 6800 3400 -250 -400)),
	@(2.5, "SHOT c-eye"),
	@(0.5, (Stand 4700 -2600 6400 -3450 -900 -600)),
	@(2.5, "SHOT d-eye"),
	@(0.5, (Stand 4200 -3000 4200 0 -800 -1064)),
	@(2.5, "SHOT w-eye"),
	@(0.5, (Stand 8200 3400 9300 3400 0 -400)),
	@(2.5, "SHOT e1-eye"),
	@(0.5, (Stand 8800 2800 8600 0 0 1400)),
	@(2.5, "SHOT e-top-eye"),
	@(0.5, (Stand 9400 0 12300 0 250)),
	@(3, "SHOT f-eye"),
	@(0.5, (Stand 0 0 900 0 150)),
	@(1, "Grim.Dungeon.Dump")
)

# 신전 퍼즐 한 바퀴 — 1서클 주문만(Ember · WaterJet · Breeze). 회랑 등잔 → 불(덩굴 · 화로) → 물(젖은 촛불 셋 → 물 빠짐 → 바닥 화로) → 바람(젖은 돌 등잔 셋)
# 한 걸음짜리 묶음은 ,@( … ) 로 — @( @( … ) ) 는 풀려서 걸음이 사라진다. 젖은 촛불은 플라미스 세 번(불이 말린다), 젖은 돌 등잔은 벤투스 둘로 말린 뒤 플라미스. 끝 Dump 에 다리 셋 · 물 · 수문 · 덩굴 문이 다 열려야 한다
$Ember3 = @(@(1.5, "Grim.Magic.Cast Ember None 0.2"), @(3, "Grim.Magic.Cast Ember None 0.2"), @(3, "Grim.Magic.Cast Ember None 0.2"))
$Wind = @(@(1.5, "Grim.Magic.Cast Breeze None 0.3"), @(3, "Grim.Magic.Cast Breeze None 0.3"), @(3, "Grim.Magic.Cast Ember None 0.2"), @(3, "Grim.Magic.Cast Ember None 0.2"))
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
	# 불 — 덩굴 문을 태우고 감실 화로(불의 인장). 사냥꾼(표지로 섬 — 12-10 합침)을 먼저 치운다: 소프트 락온이 덩굴 대신 사냥꾼을 잡는다(싸움은 재미 판에서)
	@(0.5, "Grim.Hunters.Damage 9999 All"),
	@(0.5, (Stand 5800 3400 6220 3400 -380 -400)),
	@(1.5, "Grim.Magic.Cast Ember None 0.2"),
	@(6, "Grim.Dungeon.Dump"),
	@(0.5, (Stand 6450 3400 6650 3400 -330 -400)),
	@(1.5, "Grim.Magic.Cast Ember None 0.2"),
	@(3, "Grim.Magic.Cast Ember None 0.2"),
	@(7, "Grim.Dungeon.Dump"),
	@(0.5, (Cam 6500 2700 300 7400 3400 -450 85)),
	@(1, "SHOT pa-fire-bridge"),
	@(0.5, "Grim.Cam"),
	# 물 — 둑을 지키는 검은 개를 먼저 치운다(소프트 락온이 개를 잡는다 — 싸움 자체는 재미 판에서 본다). 젖은 촛불 셋, 물이 빠지면 굴 어귀 화로
	@(0.5, "Grim.Creature.Kill 0 *"),
	@(0.5, (Stand 4800 -3100 4800 -3450 -480 -600))
) + $Ember3 + @(
	,@(3, (Stand 6650 -3050 6650 -2700 -480 -600))
) + $Ember3 + @(
	,@(3, (Stand 6650 -3800 6650 -4150 -480 -600))
) + $Ember3 + @(
	@(10, "Grim.Dungeon.Dump"),
	@(0.5, (Cam 4800 -2600 400 5700 -3450 -1100 85)),
	@(1, "SHOT pa-drained"),
	@(0.5, "Grim.Cam"),
	@(0.5, (Stand 4900 -3200 4650 -3340 -1050 -1100)),
	@(1.5, "Grim.Magic.Cast Ember None 0.2"),
	@(3, "Grim.Magic.Cast Ember None 0.2"),
	@(4, "Grim.Dungeon.Dump"),
	# 바람 — 탑 꼭대기 젖은 돌 등잔 셋
	@(0.5, (Stand 9300 3150 9150 2950 1500 1400))
) + $Wind + @(
	,@(3, (Stand 9150 3250 9400 3400 1500 1400))
) + $Wind + @(
	,@(3, (Stand 9350 3200 9150 3550 1500 1400))
) + $Wind + @(
	@(8, "Grim.Dungeon.Dump"),
	@(0.5, (Cam 4200 -900 700 8600 0 0 85)),
	@(1, "SHOT pa-center-bridge"),
	@(0.5, (Cam 9600 1800 1900 6500 800 0 85)),
	@(1, "SHOT pa-return-bridge"),
	@(0.5, "Grim.Cam"),
	@(0.5, "Grim.Dungeon.Leave"),
	@(45, "Grim.Dungeon.Dump")
)
$PuzzleB = @()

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
# 신전 선(docs/dev/ruin-temple 「무게」): 드로 1,000 · GPU 6.5 ms. 하늘 · 섬이 한눈에 드는 자리(테라스 · 탑 꼭대기)가 가장 무겁다
$WeightSpots = @(
	@("warm", 0, 0, 900, 0, 150, 0),
	@("r1", 0, 0, 900, 0, 150, 0),
	@("r2", 1150, 0, 3600, 0, 150, 0),
	@("b", 4100, 0, 8600, 0, 300, 0),
	@("b-north", 4700, 900, 4700, 3400, -300, 0),
	@("c", 5000, 3400, 6800, 3400, -250, -400),
	@("d", 4700, -2600, 6400, -3450, -900, -600),
	@("w", 4200, -3000, 4200, 0, -800, -1064),
	@("e-top", 8800, 2800, 8600, 0, 0, 1400),
	@("f", 9400, 0, 12300, 0, 250, 0),
	@("g", 10700, 0, 12300, 0, 250, 0)
)
$WeightSteps = @()
foreach ($S in $WeightSpots) {
	$WeightSteps += ,@(0.5, (Stand $S[1] $S[2] $S[3] $S[4] $S[5] $S[6]))
	$WeightSteps += ,@(6, "Grim.Perf.Sample ruin-$($S[0]) 8")
	$WeightSteps += ,@(8.5, "SHOT w-$($S[0])")
}

$Set = @($Set | ForEach-Object { $_ -split "," })
$Steps = @() + $Enter
if ($Set -contains "all" -or $Set -contains "rooms") { $Steps += $RoomSteps }
if ($Set -contains "all" -or $Set -contains "puzzle") { $Steps += $PuzzleA }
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
	$Lamps = @([regex]::Matches($D, "(Lamp\w+|Vine\w+|Grass\w+)=[\d.]+/\d") | ForEach-Object { $_.Value }) -join " "
	Write-Output "[DOOR] $i  $Doors  |  $Lamps"
}
# 퍼즐 판정 — 처음 Dump 에 LampC1 켜짐, 한 바퀴 안에 회랑 · 덩굴 · 불 다리 · 물 · 수문 · 가운데 다리 · 탑 다리가 다 열림, 나왔다 다시 보면 다 닫힘
$TempleDoors = @("DoorCorridor", "DoorVineC", "DoorBridgeFire", "DoorDrain", "DoorSluice", "DoorTunnelC", "DoorBridgeCenter", "DoorBridgeReturnE")
if ($Set -contains "all" -or $Set -contains "puzzle") {
	if ($Dumps.Count -eq 0 -or $Dumps[0] -notmatch "LampC1=[\d.]+/1") { Write-Output "[FAIL] 처음 Dump 에 LampC1 이 안 켜짐"; $Failed++ }
	$Seen = @{}
	foreach ($D in $Dumps) { foreach ($Name in $TempleDoors) { if ($D -match "$Name=1") { $Seen[$Name] = $true } } }
	$Missing = @($TempleDoors | Where-Object { -not $Seen[$_] })
	if ($Missing.Count -eq 0) { Write-Output "[PUZZLE] 문 · 다리 $($TempleDoors.Count) 다 열림" }
	else { Write-Output "[FAIL] 퍼즐 — 안 열린 것 $($Missing -join ', ')"; $Failed++ }
	if ($Dumps.Count -gt 0) {
		$Last = $Dumps[$Dumps.Count - 1]
		$StillOpen = @($TempleDoors | Where-Object { $Last -match "$_=1" })
		if ($StillOpen.Count -gt 0) { Write-Output "[FAIL] 나왔다 다시 봐도 열린 채: $($StillOpen -join ', ')"; $Failed++ }
	}
}
Select-String -Encoding UTF8 -Path $Log -Pattern "Cast:|LogGrimDungeon.*(Warning|Error)|LogGrimBoss.*(Warning|Error|Dump)|Error: " | ForEach-Object { $_.Line } | Select-Object -Last 30
# 무게 — 자리마다 한 줄
Select-String -Encoding UTF8 -Path $Log -Pattern "GrimPerf\|name=(ruin-\w+)\|.*" | ForEach-Object {
	$L = $_.Line
	$V = @{}; foreach ($K in "name", "fps", "frame_ms", "p95_ms", "game_ms", "render_ms", "gpu_ms", "draws", "prims") { if ($L -match "\|$K=([^|]+)") { $V[$K] = $Matches[1] } }
	Write-Output ("[WEIGHT] {0,-9} fps {1,6}  frame {2,6}  p95 {3,6}  game {4,5}  render {5,5}  gpu {6,5}  draws {7,5}  prims {8,6}" -f $V.name, $V.fps, $V.frame_ms, $V.p95_ms, $V.game_ms, $V.render_ms, $V.gpu_ms, $V.draws, $V.prims)
}
if ($Failed -eq 0) { Write-Output "PASS(그림 $($Names.Count))"; exit 0 } else { Write-Output "FAIL ($Failed)"; exit 1 }
