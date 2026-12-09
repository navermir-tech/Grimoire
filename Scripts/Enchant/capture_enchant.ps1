# 각인대 화면 찍기(창 모드, L_M1_Sandbox, 갈래 E — docs/systems/enchant): 혼자 각인대를 앞에 놓고 각인석 · 재료 · 마나를 받은 뒤
# 「불 증폭」이 후보에 나오는 씨앗으로 「각인대」 탭을 연다 → 후보 셋 → 「불 증폭」 줄을 마우스로 누름(슬레이트 마우스 — 실제 입력과 같은 길) →
# 새긴 뒤(알림 · 칸 다 참) → 탭을 닫고 세계의 각인대를 찍는다. 헤드리스 확인(net_check_enchant)이 못 보는 글 · 배치를 사람이 보려고.
#
#   powershell -File Scripts\Enchant\capture_enchant.ps1        # → Saved\EnchantCapture\NN_<이름>.png, 로그 Saved\EnchantCapture\capture.log
param(
	[int]$ResX = 1600,
	[int]$ResY = 900,
	[int]$Timeout = 240
)
. "$PSScriptRoot\..\QA\unreal_gate.ps1"
$ErrorActionPreference = "Stop"
$Root = Resolve-Path "$PSScriptRoot\..\.."
$UE = "C:\Program Files\Epic Games\UE_5.8"
$Project = "$Root\Grimoire.uproject"
$Out = "$Root\Saved\EnchantCapture"
$ShotDir = "$Root\Saved\Screenshots\WindowsEditor"
$Log = "$Out\capture.log"
New-Item -ItemType Directory -Force $Out | Out-Null
Remove-Item "$Out\*" -Force -ErrorAction SilentlyContinue

# (초, 명령) — 초는 맵이 뜬 뒤부터(Grim.At). 슈퍼 치트는 켜지 않는다(마나가 실제로 주는 것을 보이려고).
$Steps = @(
	@(6.2, "grim.Time.Set 11"), @(6.4, "Grim.Weather.Set All Clear 0"),
	@(8, "Grim.Enchant.Stage Host 5"), @(9, "Grim.Enchant.Want Host Amplify.Fire"),
	@(11, "Grim.Base.Bag EnchantTable"), @(12, "Grim.Enchant.Check"), @(13, "shot showui"),
	@(14, "Grim.Breed.Mouse 불 증폭"), @(16, "Grim.Enchant.Dump Local"), @(16.5, "shot showui"),
	@(18, "Grim.Base.Bag Close"), @(19.5, "shot")
)
$Names = @("candidates", "enchanted", "table_world")
$exec = ($Steps | ForEach-Object { "Grim.At $($_[0]) $($_[1])" }) -join ","

$p = Start-GrimUnreal -FilePath "$UE\Engine\Binaries\Win64\UnrealEditor.exe" -PassThru -BeforeLaunch { if (Test-Path $ShotDir) { Remove-Item "$ShotDir\*" -Force -ErrorAction SilentlyContinue } } -ArgumentList @(
	"`"$Project`"", "/Game/Grimoire/Maps/L_M1_Sandbox", "-game", "-GrimStartingSpells", "-windowed", "-ResX=$ResX", "-ResY=$ResY", "-nosound", "-nosplash",
	"-unattended", "-nop4", "-log", "-abslog=`"$Log`"", "-ExecCmds=`"$exec`"")
$deadline = (Get-Date).AddSeconds($Timeout)
while (-not $p.HasExited -and (Get-Date) -lt $deadline -and @(Get-ChildItem $ShotDir -Filter *.png -ErrorAction SilentlyContinue).Count -lt $Names.Count) { Start-Sleep 2 }
Start-Sleep 3
if (-not $p.HasExited) { Stop-Process -Id $p.Id -Force }

$i = 0
Get-ChildItem $ShotDir -Filter *.png -ErrorAction SilentlyContinue | Sort-Object LastWriteTime | ForEach-Object {
	$Name = if ($i -lt $Names.Count) { $Names[$i] } else { "extra" }
	Copy-Item $_.FullName ("$Out\{0:D2}_{1}.png" -f $i, $Name)
	$i++
}
Write-Host "찍은 장 수: $i → $Out"
Select-String -Encoding UTF8 -Path $Log -Pattern "LogGrimEnchant|BreedMouse|Grim.Base.Bag|Warning: .*Grim|Error: " | ForEach-Object { $_.Line -replace '^\[[^\]]*\]\[[^\]]*\]', '' }
