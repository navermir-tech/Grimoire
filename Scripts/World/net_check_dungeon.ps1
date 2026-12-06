# 던전 2인 점검 — 헤드리스 리슨 서버 + 참가자(docs/systems/dungeon 「확인」).
#
#   powershell -File Scripts\World\net_check_dungeon.ps1                 # 끝에 NETCHECK_RESULT fail=0
#   powershell -File Scripts\World\net_check_dungeon.ps1 -Package <폴더>  # 패키지 실행 파일로(Grimoire.exe 가 있는 폴더)
#   powershell -File Scripts\World\net_check_dungeon.ps1 -Boss           # 유적 수호자(보스) 두 사람 점검 — 끝에 NETCHECK_RESULT fail=0
#
# 순서: 호스트만 문에서 F 로 들어감(바깥 참가자에게 던전 액터가 안 보이는지) → 나옴 → 참가자가 F 로 들어가 죽음 → 밖에서 일어남 → 같은 던전에 다시 F
#       → 안에서 접속 끊김 → 다시 접속하면 문 앞 → Grim.Dungeon.Test.
param(
	[int]$Rounds = 10,
	[int]$Port = 17801,
	[string]$Map = "/Game/Grimoire/Maps/L_M1_Sandbox",
	[string]$Package = "",
	[int]$TimeoutSeconds = 900,
	# 보스(docs/systems/ruin-guardian 「확인」): 둘이 들어감 → 잠듦 · 깨어남 · 성남 · 약한 곳 · 쓰러뜨림 · 상자 · 다시 열기 · 되돌아감(Grim.Boss.Test)
	[switch]$Boss
)

$Root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$OutDir = Join-Path $Root "Saved\NetCheck"
New-Item -ItemType Directory -Force $OutDir | Out-Null
$ServerLog = Join-Path $OutDir "dungeon_server.log"
$ClientLog = Join-Path $OutDir "dungeon_client.log"
$BackLog = Join-Path $OutDir "dungeon_client_back.log"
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
if ($Boss) {
	$BossServerLog = Join-Path $OutDir "boss_server.log"
	$BossClientLog = Join-Path $OutDir "boss_client.log"
	Enter-UnrealGate -Map $Map
	try {
		Remove-Item $BossServerLog, $BossClientLog -ErrorAction SilentlyContinue
		# 새 세이브(쿠라 책을 처음 받는지 보려고)
		Remove-Item -Recurse -Force (Join-Path $Root "Saved\SaveGames\Grimoire\BossNetCheck") -ErrorAction SilentlyContinue
		$Server = Start-Game "$Map`?listen?SaveSlot=BossNetCheck" $BossServerLog "Grim.Save.AtLogins 1 15 Grim.Boss.Test" @("-port=$Port", "-GrimPlayerId=BossHost")
		$null = Wait-Log $BossServerLog "Bringing up level for play|LogLoad: Took .* seconds to LoadMap" 300
		Start-Sleep -Seconds 5
		$Client = Start-Game "127.0.0.1:$Port" $BossClientLog "Grim.Save.At 30 Grim.Boss.Dump" @("-GrimPlayerId=BossGuest")
		$null = Wait-Log $BossServerLog "BOSSTEST_RESULT" $TimeoutSeconds
		Start-Sleep -Seconds 2
	} finally { Exit-UnrealGate $Client, $Server }
	foreach ($Log in @($BossServerLog, $BossClientLog)) {
		"===== $(Split-Path -Leaf $Log)"
		Select-String -Encoding UTF8 -Path $Log -Pattern "LogGrimBoss|Welcomed by server|Error: " | ForEach-Object { $_.Line }
	}
	$Fail = 0
	$Lines = @(Select-String -Encoding UTF8 -Path $BossServerLog -Pattern "BOSSTEST (PASS|FAIL) (.*)")
	foreach ($Line in $Lines) {
		if ($Line.Matches[0].Groups[1].Value -eq "FAIL") { $Fail++ }
		"$($Line.Matches[0].Groups[1].Value) $($Line.Matches[0].Groups[2].Value)"
	}
	$Result = Select-String -Encoding UTF8 -Path $BossServerLog -Pattern "BOSSTEST_RESULT done=(\d) fail=(\d+) checks=(\d+) same=(\d+)/(\d+)" | Select-Object -Last 1
	if (-not $Result) { $Fail++; "FAIL 시험이 끝나지 않음(BOSSTEST_RESULT 없음)" }
	else {
		$G = $Result.Matches[0].Groups
		if ($G[1].Value -ne "1") { $Fail++; "FAIL 시험이 끝까지 못 감" }
		if ($G[4].Value -ne $G[5].Value -or $G[5].Value -eq "0") { $Fail++; "FAIL 두 컴퓨터가 보는 보스가 다름 same=$($G[4].Value)/$($G[5].Value)" }
		else { "PASS 두 컴퓨터가 보는 보스 · 상자가 같음 same=$($G[4].Value)/$($G[5].Value)" }
		if ($Lines.Count -eq 0) { $Fail++ }
	}
	"NETCHECK_RESULT fail=$Fail"
	return
}
Enter-UnrealGate -Map $Map
try {
	Remove-Item $ServerLog, $ClientLog, $BackLog -ErrorAction SilentlyContinue
	Remove-Item -Recurse -Force (Join-Path $Root "Saved\SaveGames\Grimoire\DungeonNetCheck") -ErrorAction SilentlyContinue
	# 참가자를 기다리는 시간이 들쭉날쭉해서, 서버 명령은 「원격 접속 N 번 뒤 M 초」 로 건다
	$ServerCmds = @(
		"Grim.Save.AtLogins 1 8 Grim.Dungeon.Go host", "Grim.Save.AtLogins 1 10 Grim.Meadow Interact",
		"Grim.Save.AtLogins 1 24 Grim.Dungeon.Dump", "Grim.Save.AtLogins 1 26 Grim.Dungeon.Leave host",
		"Grim.Save.AtLogins 1 32 Grim.Dungeon.Go guests", "Grim.Save.AtLogins 1 50 Grim.Dungeon.Go guests",
		"Grim.Save.AtLogins 2 20 Grim.Dungeon.Test $Rounds") -join ","
	$Server = Start-Game "$Map`?listen?SaveSlot=DungeonNetCheck" $ServerLog $ServerCmds @("-port=$Port", "-GrimPlayerId=DungeonHost")
	$null = Wait-Log $ServerLog "Bringing up level for play|LogLoad: Took .* seconds to LoadMap" 300
	Start-Sleep -Seconds 5
	$ClientCmds = @(
		"Grim.Save.At 18 Grim.Dungeon.Dump", # 호스트만 던전에 있을 때
		"Grim.Save.At 35 Grim.Meadow Interact", "Grim.Save.At 42 Grim.Dungeon.Dump", "Grim.Save.At 44 grim.Survival.Die",
		"Grim.Save.At 53 Grim.Meadow Interact", "Grim.Save.At 60 Grim.Dungeon.Dump", "Grim.Save.At 62 Grim.Save.Quit") -join ","
	$Client = Start-Game "127.0.0.1:$Port" $ClientLog $ClientCmds @("-GrimPlayerId=DungeonGuest")
	$null = $Client.WaitForExit(240000)
	Start-Sleep -Seconds 5
	$Back = Start-Game "127.0.0.1:$Port" $BackLog "Grim.Save.At 10 Grim.Dungeon.Dump" @("-GrimPlayerId=DungeonGuest")
	$null = Wait-Log $ServerLog "DUNGEONTEST_RESULT" $TimeoutSeconds
	Start-Sleep -Seconds 2
} finally { Exit-UnrealGate $Back, $Client, $Server }

foreach ($Log in @($ServerLog, $ClientLog, $BackLog)) {
	"===== $(Split-Path -Leaf $Log)"
	Select-String -Encoding UTF8 -Path $Log -Pattern "LogGrimDungeon|로컬 플레이어|Welcomed by server|level is not visible on server|Error: " | ForEach-Object { $_.Line }
}
$Fail = 0
function Test-That([string]$What, $Ok) { if ($Ok) { "PASS $What" } else { $script:Fail++; "FAIL $What" } }
function Get-Away([string]$Log, [int]$Index) { # N 번째 덤프에서 문 앞까지 남은 거리(cm)
	$Dumps = @(Select-String -Encoding UTF8 -Path $Log -Pattern "\[Dump\].*떨어진 거리 (\d+) cm.*\{(.*)\}" -ErrorAction SilentlyContinue)
	if ($Dumps.Count -gt $Index) { [int]$Dumps[$Index].Matches[0].Groups[1].Value } else { -1 }
}
$Result = Select-String -Encoding UTF8 -Path $ServerLog -Pattern "DUNGEONTEST_RESULT done=1 same=(\d+)/(\d+)" | Select-Object -Last 1
Test-That "호스트가 문에서 F 로 들어감" ((Get-Away $ServerLog 0) -gt 100000)
Test-That "바깥에 남은 참가자에게 던전 액터가 안 보임" (Select-String -Encoding UTF8 -Path $ClientLog -Pattern "\[Dump\].*\{\}" -Quiet)
Test-That "참가자가 문에서 F 로 들어감" ((Get-Away $ClientLog 1) -gt 100000)
Test-That "쓰러진 뒤 밖에서 일어남" (Select-String -Encoding UTF8 -Path $ServerLog -Pattern "던전 밖에서 일어났다" -Quiet)
Test-That "같은 던전에 다시 들어감" ((Get-Away $ClientLog 2) -gt 100000)
$Away = Get-Away $BackLog 0
Test-That "안에서 끊겼다 다시 접속하면 문 앞($Away cm)" ($Away -ge 0 -and $Away -lt 1000)
Test-That "문 · 상자 · 양초가 두 컴퓨터에서 같음 $(if ($Result) { $Result.Matches[0].Value })" ($Result -and $Result.Matches[0].Groups[1].Value -eq $Result.Matches[0].Groups[2].Value)
"NETCHECK_RESULT fail=$Fail"
