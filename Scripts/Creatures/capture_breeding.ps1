# 번식장 화면 찍기(창 모드, L_M1_Sandbox, 갈래 B — docs/systems/creatures 「번식」): 혼자 거점 · 번식장 · 켈피 암수(충성도 60)를 놓고
# 「번식장」 탭을 연 채 → 두 마리 고름(넣을 수 있다) → 충성도 40(까닭) → 60 으로 되돌려 넣기(남은 시간) → 시간 당김(마지막 새끼) →
# 「생물」 탭의 새끼 → 풀어놓은 새끼를 찍는다. 헤드리스 확인(net_check_breeding)이 못 보는 글 · 배치를 사람이 보려고.
#
#   powershell -File Scripts\Creatures\capture_breeding.ps1        # → Saved\BreedingCapture\NN_<이름>.png, 로그 Saved\BreedingCapture\capture.log
#
# 줄 고르기는 Grim.Breed.Pick(화면의 줄을 누른 것과 같은 함수). UI 가 든 장은 「shot showui」.
param(
	[int]$ResX = 1600,
	[int]$ResY = 900,
	[int]$Timeout = 240,
	# 0 보다 크면 다 찍은 뒤 거점 핵 화면(「거점」 탭)을 연 채 이만큼 더 띄워 둔다 — 사람(또는 Claude 의 화면 조작)이 마우스로 「일꾼」 · 「번식장」 탭을 눌러 본다
	[int]$HoldSeconds = 0
)
. "$PSScriptRoot\..\QA\unreal_gate.ps1"
$ErrorActionPreference = "Stop"
$Root = Resolve-Path "$PSScriptRoot\..\.."
$UE = "C:\Program Files\Epic Games\UE_5.8"
$Project = "$Root\Grimoire.uproject"
$Out = "$Root\Saved\BreedingCapture"
$ShotDir = "$Root\Saved\Screenshots\WindowsEditor"
$Log = "$Out\capture.log"
New-Item -ItemType Directory -Force $Out | Out-Null
Remove-Item "$Out\*" -Force -ErrorAction SilentlyContinue

# (초, 명령) — 초는 맵이 뜬 뒤부터(Grim.At)
$Steps = @(
	@(6, "GrimSuperCheat 1"), @(6.2, "grim.Time.Set 11"), @(6.4, "Grim.Weather.Set All Clear 0"),
	@(8, "Grim.Breed.Stage Host Kelpie 60 1"),
	@(11, "Grim.Base.Bag Breeding"), @(12.5, "shot showui"),
	@(13, "Grim.Breed.Pick 0"), @(13.3, "Grim.Breed.Pick 1"), @(14.5, "shot showui"),
	@(15, "Grim.Breed.Loyalty 40 Kelpie"), @(16.5, "Grim.Breed.Check"), @(17, "shot showui"),
	@(17.5, "Grim.Breed.Loyalty 60 Kelpie"), @(19, "Grim.Breed.Pick Start"), @(20.5, "shot showui"),
	@(21, "Grim.Breed.Skip 1200"), @(22.5, "shot showui"),
	@(23, "Grim.Breed.Dump Local"), @(23.5, "Grim.Base.Bag Creatures"), @(25, "shot showui"),
	@(26, "Grim.Base.Bag Close"), @(26.5, "Grim.Breed.Release Host"), @(30, "Grim.Breed.Dump Local"), @(31, "shot showui"),
	# 마우스: 거점 핵 화면을 열고 「일꾼」 탭 버튼을, 번식장 화면에서는 첫 줄을 슬레이트 마우스 누름으로(Grim.Breed.Mouse — OS 커서는 안 움직임)
	@(33, "Grim.Base.Bag Base"), @(34.5, "Grim.Breed.Mouse 일꾼"), @(36, "shot showui"),
	@(37, "Grim.Base.Bag Breeding"), @(38.5, "Grim.Breed.Mouse 충성도"), @(40, "shot showui")
)
if ($HoldSeconds -gt 0) { $Steps += , @(42, "Grim.Base.Bag Base") }
$Names = @("empty", "pair_ok", "low_loyalty", "breeding", "hatched", "creatures_tab", "released", "work_tab_mouse", "breeding_row_mouse")
$exec = ($Steps | ForEach-Object { "Grim.At $($_[0]) $($_[1])" }) -join ","

$p = Start-GrimUnreal -FilePath "$UE\Engine\Binaries\Win64\UnrealEditor.exe" -PassThru -BeforeLaunch { if (Test-Path $ShotDir) { Remove-Item "$ShotDir\*" -Force -ErrorAction SilentlyContinue } } -ArgumentList @(
	"`"$Project`"", "/Game/Grimoire/Maps/L_M1_Sandbox", "-game", "-GrimStartingSpells", "-windowed", "-ResX=$ResX", "-ResY=$ResY", "-nosound", "-nosplash",
	"-unattended", "-nop4", "-log", "-abslog=`"$Log`"", "-ExecCmds=`"$exec`"")
$deadline = (Get-Date).AddSeconds($Timeout)
while (-not $p.HasExited -and (Get-Date) -lt $deadline -and @(Get-ChildItem $ShotDir -Filter *.png -ErrorAction SilentlyContinue).Count -lt $Names.Count) { Start-Sleep 2 }
Start-Sleep 3
if ($HoldSeconds -gt 0) { Write-Host "띄워 둠: $HoldSeconds 초 (PID $($p.Id))"; $p.WaitForExit($HoldSeconds * 1000) | Out-Null }
if (-not $p.HasExited) { Stop-Process -Id $p.Id -Force }

$i = 0
Get-ChildItem $ShotDir -Filter *.png -ErrorAction SilentlyContinue | Sort-Object LastWriteTime | ForEach-Object {
	$Name = if ($i -lt $Names.Count) { $Names[$i] } else { "extra" }
	Copy-Item $_.FullName ("$Out\{0:D2}_{1}.png" -f $i, $Name)
	$i++
}
Write-Host "찍은 장 수: $i → $Out"
Select-String -Encoding UTF8 -Path $Log -Pattern "BreedStage|BreedPick|BreedMouse|BreedCheck|BreedStart|번식 시작|새끼|breedpen|breedchild|breedworld|Grim.Base.Bag|Warning: .*Grim" | ForEach-Object { $_.Line -replace '^\[[^\]]*\]\[[^\]]*\]', '' }
