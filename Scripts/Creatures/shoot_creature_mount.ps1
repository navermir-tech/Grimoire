# 탈것 탄 채 촬영(docs/qa/creatures.md — 켈피 리깅 몸): 확인 맵에 그 종을 불러내 길들이고(Grim.Creature.Act Tame) 타서(Grim.Taming.Act Mount)
# 선 채 → 천천히(이동 입력 -Slow, 걷기 칸 동작) → 끝까지(이동 입력 1, 달리기 동작) → 내리기를, 생물을 따라가는 카메라로 옆 · 앞 · 3/4 에서 잇달아 찍는다.
# 안장 자리(탄 사람이 등 위에 앉는가 · 몸에 파묻히거나 뜨지 않는가)와 탄 사람이 걸음마다 깨지지 않는지를 그림으로 본다.
# 그림은 -OutDir/<Tag>_<장면>_<보기>_<번호>.png, 로그는 Saved/QA/shoot-creature-mount.log. 한 번 실행.
# 언리얼을 강제로 끊지 않는다(wait_unreal.ps1 — 평소의 세 배를 넘기면 죽이지 않고 알린 뒤 exit 3). 다른 언리얼이 돌면 시작하지 않는다.
# 이동 입력은 플레이어 시선(처음 그대로 +X) 기준이고 카메라(Grim.Creature.Cam)는 시선을 바꾸지 않는다 — 탈것은 +X 로 곧게 간다.
#
#   powershell -File Scripts\Creatures\shoot_creature_mount.ps1 -OutDir <폴더> [-Species Kelpie] [-Tag mount] [-Slow 0.3] [-Pre "<콘솔 명령>"]
#   -ViewList "side:90,back:180,front:0,q34:45" 로 보기(이름:카메라 방위)를 바꾼다 — 앉은 자세(다리 벌림)는 뒤 · 앞에서 본다. -Distance 600 이면 탄 사람이 크게 담긴다.
param(
	[Parameter(Mandatory = $true)][string]$OutDir,
	[string]$Species = "Kelpie",
	[string]$Tag = "mount",
	[string]$Map = "L_CreatureCheck",
	[int]$Dist = 300,        # 불러낼 때 플레이어 앞 거리(cm) — 타기는 곁에 있어야 된다
	[int]$Distance = 1150,   # 카메라 ↔ 생물(cm) — 카메라는 생물 캡슐 가운데를 본다. 탄 사람 머리(땅에서 3 m 쯤)까지 담기는 거리
	[int]$Height = 160,
	[int]$Fov = 40,
	[int]$Stand = 2,         # 보기마다 선 채 장 수
	[int]$Shots = 5,         # 보기마다 움직이는 장면 장 수
	[double]$Every = 0.45,   # 장면 간격. 0.45 아래로 주지 않는다(shoot_creature_ground.ps1 의 같은 까닭)
	[double]$Slow = 0.3,     # 천천히 장면의 이동 입력(탑승 속도 × 이 값 — 켈피 900 × 0.3 = 270 cm/s, 걷기 칸 동작)
	[string]$Pre = "",
	[string]$ViewList = "",   # 비면 옆 · 앞 · 3/4. "이름:방위,…"
	[int]$Seed = 0,           # 0 이 아니면 그 씨앗의 개체(크기 · 색 · 성별이 같다)를 부른다 — 작은 · 큰 개체에서 안장 높이를 볼 때
	[switch]$StartingSpells,  # 시작 마법을 쥔 채로(-GrimStartingSpells) — 탄 채 시전을 찍을 때: -Pre "Grim.At 32 Grim.Magic.Cast Ember None 3"
	[int]$Start = 25,
	[int]$ResX = 1280,
	[int]$ResY = 720,
	[double]$Time = 0.45
)

$Exe = "C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe"
$Root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$Project = Join-Path $Root "Grimoire.uproject"
$LogDir = Join-Path $Root "Saved\QA"
$ShotRoot = Join-Path $Root "Saved\Screenshots"
New-Item -ItemType Directory -Force $LogDir, $OutDir | Out-Null
$Log = Join-Path $LogDir "shoot-creature-mount.log"
Remove-Item $Log -ErrorAction SilentlyContinue
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$Busy = @(Get-Process | Where-Object { $_.ProcessName -match '^UnrealEditor' })
if ($Busy.Count) { Write-Output "[탄 채] 언리얼이 돈다(PID $($Busy.Id -join ', ')) — 멈춤"; exit 2 }

$Views = @(@("side", 90), @("front", 0), @("q34", 45))
if ($ViewList.Trim()) {
	$Views = @($ViewList.Split(",") | Where-Object { $_.Trim() } | ForEach-Object { $P = $_.Trim().Split(":"); , @($P[0], [int]$P[1]) })
}
$PX = -15000; $PY = -6000
$Cmds = @()
foreach ($X in ($Pre.Split(";") | Where-Object { $_.Trim() })) { $Cmds += $X.Trim() }
$Cmds += @("r.ScreenPercentage 100", "DisableAllScreenMessages", "r.Streaming.PoolSize 3000", "r.MotionBlurQuality 0", "GrimSuperCheat 1", "EnableCheats")
$script:T = [double]$Start
$script:Names = @()
function Add-At([string]$Command) { $script:Cmds += "Grim.At $([math]::Round($script:T, 2)) $Command" }
function Add-View([string]$Scene, [object[]]$View, [int]$N, [double]$Step) {
	Add-At "Grim.Creature.Cam $Species $Distance $Height $Fov $($View[1])"
	$script:T += 0.3
	Add-At "Grim.Creature.Dump"
	$script:T += 0.1
	for ($i = 0; $i -lt $N; $i++) {
		Add-At "shot"
		$script:Names += "${Tag}_${Scene}_$($View[0])_$('{0:D2}' -f $i)"
		$script:T += $Step
	}
}
function Add-Ride([string]$Scene, [double]$Forward) {
	# 세 보기를 한 번의 이동 입력으로 — 속도가 붙는 1 초 뒤부터 찍는다
	$Seconds = 1.0 + $Views.Count * (0.4 + $Shots * $Every) + 0.5
	Add-At "Grim.Taming.Move $Forward 0 $([math]::Round($Seconds, 1))"
	$script:T += 1.0
	foreach ($V in $Views) { Add-View $Scene $V $Shots $Every }
	$script:T += 1.5  # 입력이 끝나고 멈출 때까지
}
Add-At "Grim.Creature.Time $Time"
$script:T += 0.5
Add-At "Grim.UI.HUD 0"
Add-At "Grim.Targeting.SoftLock 0"
Add-At "BugItGo $PX $PY 120 0 0 0"
$script:T += 0.5
if ($Seed -gt 0) { Add-At "Grim.Creature.Spawn $Species 1 0 $Dist $Seed" } else { Add-At "Grim.Creature.Spawn $Species 1 0 $Dist" }
# 불러낸 야생 개체는 돌아다닌다 — 2 초 두면 상호작용 거리 밖(7 m)까지 가서 타기가 말없이 무시된 판이 있었다(12-04). 바로 길들여 세운다(길들면 「기다려」 로 선다).
$script:T += 0.3
Add-At "Grim.Creature.Act Tame $Species"
$script:T += 2.2
Add-At "Grim.Taming.Loyalty Set 100 $Species"  # 충성도가 낮으면 타기를 거부한다
$script:T += 0.5
Add-At "Grim.Taming.Act Mount $Species"
$script:T += 2.0
Add-At "Grim.Taming.Dump"
foreach ($V in $Views) { Add-View "stand" $V $Stand $Every }
Add-Ride "slow" $Slow
Add-Ride "run" 1.0
Add-At "Grim.Taming.Dump"
$script:T += 0.3
Add-At "Grim.Taming.Act Dismount"
$script:T += 1.5
Add-At "Grim.Creature.Cam $Species $Distance $Height $Fov 90"
$script:T += 0.3
Add-At "shot"
$script:Names += "${Tag}_off_side_00"
$script:T += 0.5
Add-At "Grim.Taming.Dump"
$script:T += 1.0
Add-At "quit"

$Before = Get-Date
$GameArgs = @("`"$Project`"", "/Game/Grimoire/Maps/$Map", "-game", "-nosound", "-unattended", "-nosplash", "-nop4", "-log",
	"-windowed", "-ResX=$ResX", "-ResY=$ResY", "-RenderOffscreen", "-abslog=`"$Log`"", "-ExecCmds=`"$($Cmds -join ',')`"")
if ($StartingSpells) { $GameArgs += "-GrimStartingSpells" }
$Game = Start-Process -FilePath $Exe -PassThru -ArgumentList $GameArgs
Write-Output "[탄 채] $Species($Map) — $($Names.Count) 장, 약 $([int]($T + 15)) 초(PID $($Game.Id))"
. (Join-Path $PSScriptRoot "wait_unreal.ps1")
Wait-GrimUnreal $Game ($T + 60) $Log "탄 채"
if (-not $Game.HasExited) { exit 3 }

if (Test-Path $Log) {
	Select-String -Path $Log -Pattern "리깅 몸 = |Taming\.Act|Taming\.Move|LogGrimTaming.*(탑승|탔다|내렸다|타기 거부|떨어뜨)|LogGrimCreatures.*$Species.*anim=" -Encoding UTF8 |
		ForEach-Object { "  " + $_.Line.Substring([Math]::Max(0, $_.Line.IndexOf("Log"))) } | Select-Object -First 60
}
$Pngs = @(Get-ChildItem -Path $ShotRoot -Recurse -Filter *.png -ErrorAction SilentlyContinue | Where-Object { $_.LastWriteTime -gt $Before } | Sort-Object LastWriteTime)
# 타지 못한 판(멀어서 무시 · 거부)은 장 수가 맞아도 실패다 — 빈 등만 찍힌다.
if (-not (Test-Path $Log) -or -not (Select-String -Path $Log -Pattern "LogGrimTaming.*탔다" -Encoding UTF8 -Quiet)) { Write-Output "[FAIL] 로그에 「탔다」 가 없다 — 타지 못했다(거리 · 거부)"; exit 1 }
if ($Pngs.Count -ne $Names.Count) { Write-Output "[FAIL] 스크린숏 $($Pngs.Count) 장 ≠ 바란 $($Names.Count) 장"; exit 1 }
for ($i = 0; $i -lt $Names.Count; $i++) { Copy-Item $Pngs[$i].FullName (Join-Path $OutDir "$($Names[$i]).png") -Force }
Write-Output "[탄 채] 프레임 $($Names.Count) → $OutDir"
Write-Output "PASS"
