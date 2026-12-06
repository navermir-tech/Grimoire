# 연금 솥(Q231) 확인 — 헤드리스 단독 게임(기본 L_Tower)에서 콘솔로: 모닥불 → 그 위 연금 솥 → 약초 넣기 → 물 없이는 안 끓음 → 물 자극으로 채움 → 해독 물약 완성 → 줍기 · 마시기.
#
#   powershell -File Scripts\Items\check_cauldron.ps1     # 결과: Saved\NetCheck\cauldron.log, 끝에 PASS/FAIL
#
# 시간표(엔진 시작 기준 초): 16 모닥불 · 16.5 솥 · 17 허브 1 · 수초 2 → 18 F(넣기) → 19 덤프(물 0, 달궈짐, 진행 0) → 20 물 자극
#   → (세기 1 로 20초) → 45 덤프 · 46 줍기 · 47 마시기 · 48 덤프
param(
	[int]$RunSeconds = 60,
	[string]$Map = "/Game/Grimoire/Maps/L_Tower"
)
. "$PSScriptRoot\..\QA\unreal_gate.ps1"

$UE = "C:\Program Files\Epic Games\UE_5.8"
$Exe = "$UE\Engine\Binaries\Win64\UnrealEditor-Cmd.exe"
$Root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$Project = Join-Path $Root "Grimoire.uproject"
$OutDir = Join-Path $Root "Saved\NetCheck"
New-Item -ItemType Directory -Force $OutDir | Out-Null
$Log = Join-Path $OutDir "cauldron.log"
Remove-Item $Log -ErrorAction SilentlyContinue

$Cmds = @(
	"Grim.Items.At 15 Dump",
	"Grim.Items.At 16 SpawnFire",
	"Grim.Items.At 16.5 SpawnCauldron",
	"Grim.Items.At 17 Give Herb 1",
	"Grim.Items.At 17.2 Give Waterweed 2",
	"Grim.Items.At 18 Pot",
	"Grim.Items.At 19 Dump",
	"Grim.Items.At 20 Water 1",
	"Grim.Items.At 21 Dump",
	"Grim.Items.At 45 Dump",
	"Grim.Items.At 46 PickUp",
	"Grim.Items.At 47 Eat AntidotePotion",
	"Grim.Items.At 48 Dump"
) -join ","

$GameArgs = @("`"$Project`"", $Map, "-game", "-nullrhi", "-nosound", "-unattended", "-nosplash", "-nop4", "-log",
	"-windowed", "-ResX=320", "-ResY=240", "-abslog=`"$Log`"", "-ExecCmds=`"$Cmds`"")
$Game = Start-GrimUnreal -FilePath $Exe -PassThru -ArgumentList $GameArgs
Start-Sleep -Seconds $RunSeconds
if (-not $Game.HasExited) { Stop-Process -Id $Game.Id -Force }

Select-String -Path $Log -Encoding UTF8 -Pattern "LogGrimItems: .*(연금 솥|cauldron|마셨다|AntidotePotion|모닥불)|Error: " | ForEach-Object { $_.Line }

$Text = Get-Content $Log -Raw -Encoding UTF8
$Checks = [ordered]@{
	"솥 놓음" = "\[Server\] 연금 솥 GrimCauldron"
	"약초 넣음(해독 물약 레시피)" = "\(레시피 AntidotePotion\)"
	"물 없이는 진행 없음" = "cauldron GrimCauldron\S* contents=\[[^\]]*\] recipe=AntidotePotion progress=0\.0 heated=1 water=0"
	"물 자극으로 채움" = "에 물이 찼다"
	"해독 물약 완성" = "AntidotePotion 완성 → AntidotePotion × 1"
	"물 한 번 몫 씀" = "물 0번 남음"
	"마심" = "AntidotePotion 을\(를\) 마셨다"
}
$Failed = 0
foreach ($Name in $Checks.Keys) {
	$Ok = $Text -and ($Text -match $Checks[$Name])
	if (-not $Ok) { $Failed++ }
	Write-Output ("{0} {1}" -f ($(if ($Ok) { "[OK]  " } else { "[FAIL]" })), $Name)
}
if ($Failed -eq 0) { Write-Output "PASS"; exit 0 } else { Write-Output "FAIL ($Failed)"; exit 1 }
