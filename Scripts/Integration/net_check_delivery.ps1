# M1.5 전달 방식 2인 확인(헤드리스): net_check.ps1 과 같은 방식(리슨 서버 + 클라이언트, -game -nullrhi)으로
# 원격 클라이언트가 불씨(Bolt) · 미풍(Cone) · 물줄기(Stream)를 실제로 시전하고, 양쪽이 본 양초 상태를 로그로 남긴다.
#
#   powershell -File Scripts\Integration\net_check_delivery.ps1     # 결과: Saved\NetCheck\delivery_server.log · delivery_client.log 의 요약
#
# 대상 = 원점에 가장 가까운 양초(L_M1_Sandbox 의 Candle_1, (500,0)). 서버가 Grim.Magic.Place 로 클라이언트 폰을 양초 −X 쪽에 두고,
# 클라이언트가 Grim.Magic.Cast 로 그 양초를 고정 조준해 시전한다(0.5초 뒤 누름).
# 시간표(서버 시작 기준 초, 클라이언트는 12초 뒤 시작):
#   43 6m 에 둠 → 45 불씨      → 49 덤프  기대: Candle_1 Burning=1
#              → 51 미풍(6m)   → 55 덤프  기대: Burning=2 (먼 미풍 = 키움)
#   57 1.2m 에 둠 → 60 미풍     → 63 덤프  기대: Burning 없음 (가까운 미풍 = 돌풍)
#   65 6m 에 둠 → 67 불씨      (다시 켬)
#   71 4m 에 둠 → 73 물줄기 1.5초 누름 → 79 덤프  기대: Burning 없음, Wet ≥ 1
# 서버 · 클라이언트 덤프 줄의 states 가 같아야 한다.
#
# M6 갈래 C — 스킬북 주문 셋(라피스 · 풀멘 · 마쿨라). 대상 = 서버가 세운 유니콘(HP 1500 — 세 주문을 다 맞아도 산다):
#   클라이언트 시계는 서버보다 2.5 ~ 3.5초 이르게 돈다(12-07 두 번 잼 — 접속 시각에 따라 다르다). 그래서 서버 일(책 · 자극 · 제자리)을
#   그것을 쓰는 클라이언트 일보다 5초 넉넉히 앞에 둔다. 아래 클라이언트 시각은 「계획」이고 실제로는 3초쯤 앞당겨진다.
#   82 유니콘 · 클라이언트 GrimSuperCheat(받아치는 뿔에 쓰러지지 않게) → 83 · 84.5 · 86 책 셋을 앞에(같은 자리에 쌓임)
#   93 · 94.5 · 96 읽기(가장 가까운 책부터 — 3서클 둘은 봉인) → 97.5 · 99 서클 강제 승급(1 → 3, 봉인이 풀린다) → 100.5 숙련도 덤프
#   101 유니콘 8m 앞에 둠 · 101.5 / 107.5 / 115.5 제자리 6초 → 106 마쿨라 → 서버 108 · 클라 110 대상 덤프  기대: 양쪽 cursed=1, hp 같음
#             → 112 라피스 → 서버 113 · 클라 115.5 덤프  기대: 양쪽 hp 같음(저주 중 ×1.15)
#   113.5 서버가 유니콘을 적심(물 자극 1.0) → 120 풀멘 → 서버 124 · 클라 123.5 덤프  기대: 양쪽 hp 같음, 서버 로그 「감전(젖음) 피해 ×1.50」
# MagicTarget 줄(Grim.Magic.DumpTargets)의 hp · cursed 가 서버 · 클라이언트에서 같아야 한다. 감전(0.5초)은 덤프 사이에 풀려 hp 와 서버 로그로 본다.
param(
	[int]$Port = 17778,
	[int]$RunSeconds = 126,
	[string]$LogCmds = ""
)

$UE = "C:\Program Files\Epic Games\UE_5.8"
$Exe = "$UE\Engine\Binaries\Win64\UnrealEditor-Cmd.exe"
$Root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$Project = Join-Path $Root "Grimoire.uproject"
$OutDir = Join-Path $Root "Saved\NetCheck"
New-Item -ItemType Directory -Force $OutDir | Out-Null
$ServerLog = Join-Path $OutDir "delivery_server.log"
$ClientLog = Join-Path $OutDir "delivery_client.log"

$Common = @()
if ($LogCmds) { $Common += "-LogCmds=`"$LogCmds`"" }
$Common += @("-game", "-GrimStartingSpells", "-nullrhi", "-nosound", "-unattended", "-nosplash", "-nop4", "-log", "-windowed", "-ResX=320", "-ResY=240")

$ClientStart = 12
function ClientAt([double]$ServerTime) { return $ServerTime - $ClientStart }

$ServerCmds = @(
	"Grim.Magic.Place Candle 600 43",
	"Grim.Interaction.Dump 49",
	"Grim.Interaction.Dump 55",
	"Grim.Magic.Place Candle 120 57",
	"Grim.Interaction.Dump 63",
	"Grim.Magic.Place Candle 600 65",
	"Grim.Magic.Place Candle 400 71",
	"Grim.Interaction.Dump 79",
	"Grim.Creature.Spawn Unicorn 1 82 1500",
	"Grim.Magic.SpawnSkillbook Lapis 150 83",
	"Grim.Magic.SpawnSkillbook Fulmen 150 84.5",
	"Grim.Magic.SpawnSkillbook Macula 150 86",
	"Grim.Magic.Place Creature 800 101",
	"Grim.Taming.Hold Unicorn 6 101.5 Client",
	"Grim.Taming.Hold Unicorn 6 107.5 Client",
	"Grim.Taming.Hold Unicorn 6 115.5 Client",
	"Grim.Magic.DumpTargets Creature 108",
	"Grim.Magic.DumpTargets Creature 113",
	"Grim.Creature.Stimulus Element.Water 1.0 113.5 Unicorn",
	"Grim.Magic.DumpTargets Creature 124"
) -join ","
$ClientCmds = @(
	"Grim.Magic.Cast Ember Candle 0 $(ClientAt 45)",
	"Grim.Interaction.Dump $(ClientAt 49)",
	"Grim.Magic.Cast Breeze Candle 0 $(ClientAt 51)",
	"Grim.Interaction.Dump $(ClientAt 55)",
	"Grim.Magic.Cast Breeze Candle 0 $(ClientAt 60)",
	"Grim.Interaction.Dump $(ClientAt 63)",
	"Grim.Magic.Cast Ember Candle 0 $(ClientAt 67)",
	"Grim.Magic.Cast WaterJet Candle 1.5 $(ClientAt 73)",
	"Grim.Interaction.Dump $(ClientAt 79)",
	"Grim.At $(ClientAt 82) GrimSuperCheat 1",
	"Grim.Magic.ReadSkillbook $(ClientAt 93)",
	"Grim.Magic.ReadSkillbook $(ClientAt 94.5)",
	"Grim.Magic.ReadSkillbook $(ClientAt 96)",
	"Grim.Magic.CircleUp 1 $(ClientAt 97.5)",
	"Grim.Magic.CircleUp 1 $(ClientAt 99)",
	"Grim.Magic.Proficiency $(ClientAt 100.5)",
	"Grim.Magic.Cast Macula Creature 0 $(ClientAt 106)",
	"Grim.Magic.DumpTargets Creature $(ClientAt 110)",
	"Grim.Magic.Cast Lapis Creature 0 $(ClientAt 112)",
	"Grim.Magic.DumpTargets Creature $(ClientAt 115.5)",
	"Grim.Magic.Cast Fulmen Creature 0 $(ClientAt 120)",
	"Grim.Magic.DumpTargets Creature $(ClientAt 123.5)"
) -join ","

. "$PSScriptRoot\..\QA\unreal_gate.ps1"
Enter-UnrealGate -Map L_M1_Sandbox
try {
	Remove-Item $ServerLog, $ClientLog -ErrorAction SilentlyContinue
	$Server = Start-Process -FilePath $Exe -PassThru -ArgumentList (@("`"$Project`"", "/Game/Grimoire/Maps/L_M1_Sandbox?listen", "-port=$Port", "-abslog=`"$ServerLog`"", "-ExecCmds=`"$ServerCmds`"") + $Common)
	Start-Sleep -Seconds $ClientStart
	$Client = Start-Process -FilePath $Exe -PassThru -ArgumentList (@("`"$Project`"", "127.0.0.1:$Port", "-abslog=`"$ClientLog`"", "-ExecCmds=`"$ClientCmds`"") + $Common)

	Start-Sleep -Seconds $RunSeconds
} finally { Exit-UnrealGate $Client, $Server }

foreach ($Log in @($ServerLog, $ClientLog)) {
	"===== $(Split-Path -Leaf $Log)"
	Select-String -Path $Log -Pattern "LogGrimInteraction: Display: \[.*\] GrimCandle|LogGrimMagic:|LogGrimMagicDebug|LogGrimCreatures: .*Spawn|LogNet: Join|Welcomed by server|Error: " | ForEach-Object { $_.Line }
}
