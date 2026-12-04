# QA 화면 확인 — docs/dev/qa.md 「검증 수단」 ③. RHI 를 켠 단독 게임으로 L_OpenBeta 를 열어 장면마다 UI 까지 찍고(shot showui),
# docs/public/qa/<이름>.jpg 로 줄여 둔다. 한 프로세스에서 Grim.At 시간표로 장면을 차례로 만든다.
#
#   powershell -File Scripts\QA\shoot_qa.ps1                 # 창 없이(-RenderOffscreen)
#   powershell -File Scripts\QA\shoot_qa.ps1 -Windowed       # 창을 띄워(오프스크린에서 UI 가 안 찍히면)
#
# 장면 = 이름, 찍는 초, 앞서 칠 명령(쉼표 없이 ; 로 — 1초 간격으로 차례로). 맵 로드(10~40초)를 넉넉히 둔다.
param(
	# Main = 기본 장면들, Pose = 시작 자리 앞 고정 카메라로 완드 · 그리모어 앞모습과 시전 순간(R21)
	[ValidateSet("Main", "Pose", "Fizzle", "Circle", "Creator", "Bag", "Zones", "MenuCredits", "Map", "MapTower")]
	[string]$Set = "Main",
	[int]$Start = 45,
	[int]$ResX = 1600,
	[int]$ResY = 900,
	[switch]$Windowed,
	[int]$RunSeconds = 300
)
. "$PSScriptRoot\..\QA\unreal_gate.ps1"

$UE = "C:\Program Files\Epic Games\UE_5.8"
$Exe = "$UE\Engine\Binaries\Win64\UnrealEditor-Cmd.exe"
$Root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$Project = Join-Path $Root "Grimoire.uproject"
$OutDir = Join-Path $Root "Saved\QA"
$ShotRoot = Join-Path $Root "Saved\Screenshots"
$ArtDir = Join-Path $Root "docs\public\qa"
New-Item -ItemType Directory -Force $OutDir, $ArtDir | Out-Null
$Log = Join-Path $OutDir "shoot.log"
Remove-Item $Log -ErrorAction SilentlyContinue
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8

# 이름, 준비 명령(;로 나눔), 준비 뒤 기다릴 초
$Scenes = @(
	@("qa-start-hud", "Grim.Creature.Time 0.45", 4),
	@("qa-grimoire-ui", "Grim.UI.Grimoire 1", 3),
	@("qa-supercheat", "Grim.UI.Grimoire 0;GrimSuperCheat 1", 3),
	@("qa-creature-mark", "Grim.Go Jackalope;Grim.Spawn Jack 3;Grim.Creature.Mark 1", 5),
	@("qa-night", "Grim.Creature.Mark 0;Grim.Creature.Time 0.02", 5),
	# 같은 밤을 자동 노출 없이 — 밤이 낮처럼 밝게 보이면 자동 노출이 끌어올린 것인지 가린다
	@("qa-night-fixed-exposure", "r.EyeAdaptationQuality 0", 3),
	@("qa-rain", "r.EyeAdaptationQuality 2;Grim.Creature.Time 0.45;Grim.Weather.Set All Rain 0", 8),
	# 줄 세우기 · 상자는 트인 초원에서(탑 방 안은 카메라가 벽에 붙고, 상자가 위층에 놓인다)
	@("qa-lineup", "Grim.Weather.Set All Clear 0;Grim.Appearance.Lineup Tower_Examiner 3", 5),
	@("qa-creature-box", "Grim.Taming.StorageLearn 1;Grim.Taming.SpawnBox 250;Grim.Taming.Box Open", 4),
	@("qa-tower-room", "Grim.Taming.Box Close;Grim.Go Tut_", 4),
	@("qa-creator", "GrimCreator", 4)
)
# 시작 자리(탑 안, 폰 (-150, 800, 4598) · +X 를 봄 — net_check_cheats 덤프)의 3 m 앞에서 뒤돌아본다
$PoseScenes = @(
	@("qa-pose-front", "Grim.Cam 160 800 4700 -12 180 60", 3),
	# 느린 시간(1/20)에서 불씨를 누르고 1초(게임 0.05초) 뒤 — 휘두름 · 책장 넘김 · 섬광
	@("qa-pose-cast", "slomo 0.05;Grim.Input.Press Slot1 None", 0)
)
if ($Set -eq "Pose") { $Scenes = $PoseScenes }
# 마법 실패 알림 · 피식 연출(Q64) — 같은 앞모습 카메라, 느린 시간(1/10)에서 누르고 1초(게임 0.1초) 뒤: HUD 위쪽 까닭 한 줄 + 완드 끝(손) 회색 터짐
$FizzleScenes = @(
	@("qa-castfail-mana", "Grim.Cam 160 800 4700 -12 180 60;Grim.Save.SetAttr Mana 0;slomo 0.1;Grim.Input.Press Slot1 None", 0),
	@("qa-castfail-nowand", "slomo 1;Grim.Base.Unequip 0;slomo 0.1;Grim.Input.Press Slot2 None", 0)
)
if ($Set -eq "Fizzle") { $Scenes = $FizzleScenes }
# 서클(Q122) — 2서클 책을 가방에서 읽어 봉인된 책으로 만든 뒤 그리모어 「서클」 탭(지금 · 다음 서클 보상 · 승급 자격 · 봉인된 책),
# 「마법」 탭(1서클이라 슬롯 세트 2~4 가 흐림), 숙련도를 채워 승급한 뒤 다시 「서클」 탭
$CircleScenes = @(
	@("qa-grimoire-circle", "Grim.Items.Give Skillbook_Fireball 1;Grim.Items.Eat Skillbook_Fireball;Grim.UI.GrimoireTab 3", 2),
	@("qa-grimoire-slotsets", "Grim.UI.GrimoireTab 0", 2),
	@("qa-grimoire-circle2", "Grim.Magic.AddXP Ember 100000;Grim.Magic.AddXP WaterJet 100000;Grim.Magic.CircleUp 0;Grim.UI.GrimoireTab 3", 2)
)
if ($Set -eq "Circle") { $Scenes = $CircleScenes }
# 생성 화면 카메라(Q102) — 정면 전신 · 얼굴 칸(얼굴 가까이) · 마우스 끌기 대신 돌림(옆 45°) · 닫으면 평소 카메라
$CreatorScenes = @(
	@("qa-creator", "Grim.Weather.Set All Clear 0;Grim.Creature.Time 0.45;GrimCreator", 4),
	@("qa-creator-face", "Grim.Appearance.CreatorFocus Face", 3),
	@("qa-creator-orbit", "Grim.Appearance.CreatorOrbit 45 -5", 3),
	@("qa-creator-body-orbit", "Grim.Appearance.CreatorFocus Body", 3)
)
if ($Set -eq "Creator") { $Scenes = $CreatorScenes }
# 가방 더블클릭 — 슬레이트 라우팅으로 진짜 칸 단추에 입력을 흘린다(Grim.Items.BagMouse). 고른 뒤 · 음식 더블클릭 · 재료 더블클릭. 판정은 shoot.log 의 [BagInput] · [ItemsDump] 줄
$BagScenes = @(
	@("qa-bag-selected", "Grim.Items.Clear;Grim.Items.Give RoastedJackalopeMeat 3;Grim.Items.Give JackalopeFur 3;Grim.Items.Hunger 30;Grim.Items.BagClick 0 1;Grim.Items.Dump", 1),
	@("qa-bag-doubleclick-food", "Grim.Items.BagMouse 0;Grim.Items.Dump", 0),
	@("qa-bag-doubleclick-material", "Grim.Items.BagMouse 1;Grim.Items.Dump", 0)
)
if ($Set -eq "Bag") { $Scenes = $BagScenes }
# 구역 이름 표시(Q130) · 크레딧 탭(Q137) — 본 구역을 잊으면(Grim.Zones Reset) 시작 자리(마탑 곶 · 마탑 앞마당)의 「처음」 배너가 차례로 뜬다:
# 큰 구역은 들어선 뒤 약 1.2~6 초, 소구역은 그 뒤 약 1~3.5 초가 다 보이는 때. 이어서 Esc 메뉴의 설정 → 설정 탭 · 크레딧 확인 탭
$ZoneScenes = @(
	@("qa-zone-region-first", "Grim.Weather.Set All Clear 0;Grim.Creature.Time 0.45;Grim.Zones Reset", 3),
	@("qa-zone-sector-first", "Grim.Zones Dump", 2),
	@("qa-settings-tab", "Grim.Online.Settings 0", 2),
	@("qa-credits-tab", "Grim.Online.Settings 1", 2)
)
if ($Set -eq "Zones") { $Scenes = $ZoneScenes }
# 메인 메뉴(L_MainMenu)의 설정 → 크레딧 확인 탭
# 장면이 하나뿐이면 PowerShell 이 바깥 배열을 펴 버린다 — 앞에 쉼표(,)를 붙여 배열의 배열로 둔다
$MenuCreditScenes = @(
	,@("qa-menu-credits-tab", "Grim.Online.Settings 1", 2)
)
if ($Set -eq "MenuCredits") { $Scenes = $MenuCreditScenes }
# 지도 · 미니맵(Q167 ~ Q169 — docs/qa/map.md): 탑 1층 층 지도(미니맵 · 큰 지도) → 4층 층 지도 → 앞마당에서 미니맵(NPC · 적 · 마법 생물)
# (마법 생물 표시를 비교용으로 켬 — Q290 기본은 끔) → 기본(끔) → 고목에 다녀온 뒤 큰 지도(가 본 곳 · 안 가 본 곳) → 가까이. 적(사냥꾼)은 아직 없어 시험 표식(Grim.Map Spawn)으로
$MapScenes = @(
	@("qa-minimap-day", "Grim.Weather.Set All Clear 0;Grim.Creature.Time 0.45;GrimSuperCheat 1;Grim.Map Creatures 1;Grim.Go Tut_Yard;Grim.Spawn Jack 3 22;Grim.Spawn BlackDog 2 40;Grim.Map Spawn Enemy 70 -35 사냥꾼;Grim.Map Spawn Enemy 88 25 사냥꾼;Grim.Map Spawn Npc 30 28 상인;Grim.Map Where", 4),
	@("qa-minimap-creatures-off", "Grim.Map Creatures 0;Grim.Map Where", 2),
	@("qa-minimap-north", "Grim.Map North 1", 2),
	@("qa-map-world", "Grim.Map North -1;Grim.Go GiantTree;Grim.At 4 Grim.Go Tut_Yard;Grim.At 7 Grim.Map Pin 1180 1500;Grim.At 8 Grim.UI.Map 1;Grim.At 9 Grim.Map Span 4300;Grim.At 10 Grim.Map Where", 13),
	@("qa-map-world-near", "Grim.Map Span 900", 2)
)
if ($Set -eq "Map") { $Scenes = $MapScenes }
# 마법탑 층 지도(tower3_plan) — 미니맵: 기숙사 · 거실 · 회랑 · 대홀 · 지하 1층(발 높이까지 정해 선다), 큰 지도: 지하 1층 · 대홀 · 기숙사(바깥 틀만 — Q385)
$MapTowerScenes = @(
	@("qa-map-tower-dorm", "Grim.Weather.Set All Clear 0;Grim.Creature.Time 0.45;GrimSuperCheat 1;Grim.Perf.Goto 0 900 -90 -10 0 7100;Grim.Map Where", 6),
	@("qa-map-tower-lounge", "Grim.Perf.Goto 0 1050 -90 -10 0 6600;Grim.Map Where", 5),
	@("qa-map-tower-gallery", "Grim.Perf.Goto 1700 1280 40 -10 0 5700;Grim.Map Where", 5),
	@("qa-map-tower-hall", "Grim.Perf.Goto -700 0 0 -10 0 4800;Grim.Map Where", 5),
	@("qa-map-tower-b1", "Grim.Perf.Goto -250 -1420 180 -10 0 4200;Grim.Map Where", 5),
	@("qa-map-tower-big-b1", "Grim.UI.Map 1", 2),
	@("qa-map-tower-big-hall", "Grim.Map Floor 0 1", 2),
	@("qa-map-tower-big-dorm", "Grim.Map Floor 0 4", 2),
	# 튜토리얼 5 단계(회랑 양초) — 양초 자리를 알려 주는 표시: 대홀에서 · 회랑에서 · 큰 지도
	@("qa-map-candle-hall", "Grim.UI.Map 0;Grim.Quest.Run Skip;Grim.Quest.Run Skip;Grim.Quest.Run Skip;Grim.Quest.Run Skip;Grim.Perf.Goto 900 900 45 -5 0 4800;Grim.Quest.Dump", 5),
	@("qa-map-candle-gallery", "Grim.Perf.Goto 1550 1500 -42 -10 0 5700", 5),
	@("qa-map-candle-big", "Grim.UI.Map 1", 2)
)
if ($Set -eq "MapTower") { $Scenes = $MapTowerScenes }

$Cmds = @("r.ScreenPercentage 100")
$T = $Start
foreach ($Scene in $Scenes) {
	foreach ($Prep in ($Scene[1] -split ";")) { $Cmds += "Grim.At $T $Prep"; $T += 1 }
	$T += $Scene[2]
	$Cmds += "Grim.At $T shot showui"
	$T += 3
}
$Cmds += "Grim.At $($T + 3) quit"
$Cmds = $Cmds -join ","

$Map = if ($Set -eq "MenuCredits") { "/Game/Grimoire/Maps/L_MainMenu" } else { "/Game/Grimoire/Maps/L_OpenBeta" }
$GameArgs = @("`"$Project`"", $Map, "-game", "-GrimStartingSpells", "-nosound", "-unattended", "-nosplash", "-nop4", "-log",
	"-windowed", "-ResX=$ResX", "-ResY=$ResY", "-abslog=`"$Log`"", "-ExecCmds=`"$Cmds`"")
if (-not $Windowed) { $GameArgs += "-RenderOffscreen" }
$Game = Start-GrimUnreal -FilePath $Exe -PassThru -BeforeLaunch { $script:Before = Get-Date } -ArgumentList $GameArgs
$Deadline = (Get-Date).AddSeconds($RunSeconds)
while (-not $Game.HasExited -and (Get-Date) -lt $Deadline) { Start-Sleep -Seconds 2 }
if (-not $Game.HasExited) { Stop-Process -Id $Game.Id -Force }

# 이번 실행에서 생긴 그림을 찍은 차례대로 장면 이름에 맞춘다
$Pngs = @(Get-ChildItem -Path $ShotRoot -Recurse -Filter *.png -ErrorAction SilentlyContinue | Where-Object { $_.LastWriteTime -gt $Before } | Sort-Object LastWriteTime)
Add-Type -AssemblyName System.Drawing
$Codec = [System.Drawing.Imaging.ImageCodecInfo]::GetImageEncoders() | Where-Object { $_.MimeType -eq "image/jpeg" }
$Params = New-Object System.Drawing.Imaging.EncoderParameters(1)
$Params.Param[0] = New-Object System.Drawing.Imaging.EncoderParameter([System.Drawing.Imaging.Encoder]::Quality, [long]80)
$Failed = 0
for ($i = 0; $i -lt $Scenes.Count; $i++) {
	$Name = $Scenes[$i][0]
	if ($i -ge $Pngs.Count) { Write-Output "[FAIL] $Name — 스크린숏 없음"; $Failed++; continue }
	$Image = [System.Drawing.Image]::FromFile($Pngs[$i].FullName)
	# 문서용으로 가로 1280 에 맞춘다
	$W = [Math]::Min(1280, $Image.Width); $H = [int]($Image.Height * $W / $Image.Width)
	$Small = New-Object System.Drawing.Bitmap($Image, $W, $H)
	$Jpg = Join-Path $ArtDir "$Name.jpg"
	$Small.Save($Jpg, $Codec, $Params)
	# 원래 크기도 Saved\QAull 에(검토 보드가 미니맵을 크게 자를 때)
	$FullDir = Join-Path $OutDir "full"
	New-Item -ItemType Directory -Force $FullDir | Out-Null
	$Image.Save((Join-Path $FullDir "$Name.jpg"), $Codec, $Params)
	$Small.Dispose(); $Image.Dispose()
	Write-Output "[OK]   $Jpg ← $($Pngs[$i].Name)"
}
if ($Failed -eq 0) { Write-Output "PASS"; exit 0 } else { Write-Output "FAIL ($Failed)"; exit 1 }
