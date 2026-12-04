# 던전 안에서 저장 → 다시 켜기(P1, docs/systems/dungeon 「세이브」). 세이브 코드는 그대로 두고 재기만 한다.
#
#   powershell -File Scripts\World\check_dungeon_save.ps1      # 끝에 PASS / FAIL 두 줄
param([string]$Map = "/Game/Grimoire/Maps/L_M1_Sandbox", [ValidateSet("below", "far")][string]$Place = "below")

$Root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$OutDir = Join-Path $Root "Saved\NetCheck"
New-Item -ItemType Directory -Force $OutDir | Out-Null
$Logs = @((Join-Path $OutDir "dungeon_save1.log"), (Join-Path $OutDir "dungeon_save2.log"))
$Runs = @(
	# 안에서 저장하고 끈다
	"Grim.Save.At 3 Grim.Dungeon.Enter host $Place,Grim.Save.At 12 Grim.Interaction.Stimulus Element.Fire 1 0 Candle,Grim.Save.At 14 Grim.Save.Now,Grim.Save.At 15 Grim.Dungeon.Dump,Grim.Save.At 15 Grim.Save.Dump,Grim.Save.At 17 Grim.Save.Quit",
	# 다시 켠다
	"Grim.Save.At 8 Grim.Dungeon.Dump,Grim.Save.At 8 Grim.Save.Dump,Grim.Save.At 10 Grim.Save.Quit")

. "$PSScriptRoot\..\QA\unreal_gate.ps1"
Enter-UnrealGate -Map $Map
$Game = $null
try {
	Remove-Item $Logs -ErrorAction SilentlyContinue
	Remove-Item -Recurse -Force (Join-Path $Root "Saved\SaveGames\Grimoire\DungeonCheck") -ErrorAction SilentlyContinue
	foreach ($I in 0, 1) {
		$Game = Start-Process -FilePath "C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe" -PassThru -ArgumentList @(
			"`"$(Join-Path $Root "Grimoire.uproject")`"", "$Map`?listen?SaveSlot=DungeonCheck", "-game", "-GrimPlayerId=DungeonHost", "-GrimStartingSpells", "-port=17803",
			"-abslog=`"$($Logs[$I])`"", "-ExecCmds=`"$($Runs[$I])`"", "-nullrhi", "-nosound", "-unattended", "-nosplash", "-nop4", "-log")
		$Game.WaitForExit()
	}
} finally { Exit-UnrealGate $Game }

foreach ($Log in $Logs) {
	"===== $(Split-Path -Leaf $Log)"
	Select-String -Encoding UTF8 -Path $Log -Pattern "LogGrimDungeon|겹친다|세계 저장|불러옴|Dgn|Error: " | ForEach-Object { $_.Line }
}
$Records = @(Select-String -Encoding UTF8 -Path $Logs[0] -Pattern "\[Save\]   세계 \S*Dgn\S* v").Count
$Clash = @(Select-String -Encoding UTF8 -Path $Logs[0] -Pattern "겹친다").Count
$Back = Select-String -Encoding UTF8 -Path $Logs[1] -Pattern "\[Dump\].*떨어진 거리 (\d+) cm" | Select-Object -Last 1
if ($Back -and [int]$Back.Matches[0].Groups[1].Value -lt 1000) { "PASS 다시 켜면 입구 앞($($Back.Matches[0].Groups[1].Value) cm)" } else { "FAIL 다시 켜면 입구 앞이 아님" }
if ($Records + $Clash -eq 0) { "PASS 세이브에 던전 기록 0줄" } else { "FAIL 세이브에 던전 기록 $Records 줄 · 이름 부딪힘 경고 $Clash 번" }
