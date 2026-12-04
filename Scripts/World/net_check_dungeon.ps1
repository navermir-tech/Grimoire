# 던전 시험(P1) 2인 점검 — 헤드리스 리슨 서버 + 참가자가 던전을 드나들며 문 · 상자 · 양초를 견준다(docs/systems/dungeon 「확인」).
#
#   powershell -File Scripts\World\net_check_dungeon.ps1                 # 자리 「나」 10번 → 끝에 NETCHECK_RESULT fail=0
#   powershell -File Scripts\World\net_check_dungeon.ps1 -Place far
#   powershell -File Scripts\World\net_check_dungeon.ps1 -Package <폴더>  # 패키지 실행 파일로(Grimoire.exe 가 있는 폴더)
#
# 순서: 참가자가 들어온 뒤 호스트만 들어감(참가자에게 던전 액터가 안 보이는지) → 나옴 → Grim.Dungeon.Test.
param(
	[ValidateSet("below", "far")][string]$Place = "below",
	[int]$Rounds = 10,
	[int]$Port = 17801,
	[string]$Map = "/Game/Grimoire/Maps/L_M1_Sandbox",
	[string]$Package = "",
	[string]$Wild = "", # "X Y"(월드 cm) — 그 땅을 입구로. 맵을 조각내 읽는 L_OpenBeta 에서 나오는 시간을 제대로 잰다
	[int]$TimeoutSeconds = 900
)

$Root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$OutDir = Join-Path $Root "Saved\NetCheck"
New-Item -ItemType Directory -Force $OutDir | Out-Null
$ServerLog = Join-Path $OutDir "dungeon_server.log"
$ClientLog = Join-Path $OutDir "dungeon_client.log"
$Common = @("-GrimStartingSpells", "-nullrhi", "-nosound", "-unattended", "-nosplash", "-log", "-windowed", "-ResX=320", "-ResY=240")
if ($Package) {
	$Exe = (Get-ChildItem $Package -Recurse -Filter "Grimoire*.exe" | Where-Object { $_.FullName -like "*\Binaries\Win64\*" } | Select-Object -First 1).FullName
	$Head = @()
} else {
	$Exe = "C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe"
	$Head = @("`"$(Join-Path $Root "Grimoire.uproject")`"")
	$Common += @("-game", "-nop4")
}

function Start-Game([string]$Url, [string]$Log, [string]$Cmds, [string[]]$More) {
	Start-Process -FilePath $Exe -PassThru -ArgumentList ($Head + @($Url, "-abslog=`"$Log`"", "-ExecCmds=`"$Cmds`"") + $More + $Common)
}

function Wait-Log([string]$Log, [string]$Pattern, [int]$Seconds) {
	$Until = (Get-Date).AddSeconds($Seconds)
	while ((Get-Date) -lt $Until) {
		if ((Test-Path $Log) -and (Select-String -Encoding UTF8 -Path $Log -Pattern $Pattern -Quiet)) { return $true }
		if ($Server.HasExited) { break }
		Start-Sleep -Seconds 1
	}
	Write-Host "  (로그에서 '$Pattern' 을 못 봄)"
	$false
}

. "$PSScriptRoot\..\QA\unreal_gate.ps1"
Enter-UnrealGate -Map $Map
try {
	Remove-Item $ServerLog, $ClientLog -ErrorAction SilentlyContinue
	# 참가자를 기다리는 시간이 들쭉날쭉해서, 서버 명령은 「원격 접속 1 명 뒤 N 초」 로 건다
	$ServerCmds = @(
		$(if ($Wild) { "Grim.Save.AtLogins 1 2 Grim.Perf.Goto $Wild 0"; "Grim.Save.AtLogins 1 6 Grim.Dungeon.Entrance" })
		"Grim.Save.AtLogins 1 8 Grim.Dungeon.Dump", "Grim.Save.AtLogins 1 23 Grim.Weather.Dump",
		"Grim.Save.AtLogins 1 10 Grim.Dungeon.Enter host $Place",
		"Grim.Save.AtLogins 1 24 Grim.Dungeon.Dump",
		"Grim.Save.AtLogins 1 26 Grim.Dungeon.Leave host",
		"Grim.Save.AtLogins 1 34 Grim.Dungeon.Test $Rounds $Place") | Where-Object { $_ }
	$ServerCmds = $ServerCmds -join ","
	$Server = Start-Game "$Map`?listen" $ServerLog $ServerCmds @("-port=$Port")
	$null = Wait-Log $ServerLog "Bringing up level for play|LogLoad: Took .* seconds to LoadMap" 300
	Start-Sleep -Seconds 5
	# 참가자: 호스트가 혼자 던전에 있는 동안(접속 뒤 10 ~ 26 초) 무엇이 보이는지
	$Client = Start-Game "127.0.0.1:$Port" $ClientLog "Grim.Save.At 18 Grim.Dungeon.Dump,Grim.Save.At 18 Grim.Weather.Dump" @()
	$null = Wait-Log $ServerLog "DUNGEONTEST_RESULT" $TimeoutSeconds
	Start-Sleep -Seconds 2
} finally { Exit-UnrealGate $Client, $Server }

foreach ($Log in @($ServerLog, $ClientLog)) {
	"===== $(Split-Path -Leaf $Log)"
	Select-String -Encoding UTF8 -Path $Log -Pattern "LogGrimDungeon|로컬 플레이어|Welcomed by server|level is not visible on server|Error: " | ForEach-Object { $_.Line }
}
$Result = Select-String -Encoding UTF8 -Path $ServerLog -Pattern "DUNGEONTEST_RESULT done=1 same=(\d+)/(\d+)" | Select-Object -Last 1
$Outside = Select-String -Encoding UTF8 -Path $ClientLog -Pattern "\[Dump\].*\{\}" -Quiet
$Fail = 0
if (-not $Result -or $Result.Matches[0].Groups[1].Value -ne $Result.Matches[0].Groups[2].Value) { $Fail++; "FAIL 문 · 상자 · 양초가 같지 않거나 끝까지 못 감" } else { "PASS 문 · 상자 · 양초 $($Result.Matches[0].Value)" }
if ($Outside) { "PASS 바깥에 남은 참가자에게 던전 액터가 안 보임" } else { $Fail++; "FAIL 바깥에 남은 참가자에게 던전 액터가 보이거나 덤프가 없음" }
"NETCHECK_RESULT fail=$Fail"
