# 사냥꾼 2인 점검 — 헤드리스 리슨 서버 + 참가자(docs/systems/hunters 「확인」, QA-HUN-002 · 003).
#
#   powershell -File Scripts\Factions\net_check_hunters.ps1      # 끝에 NETCHECK_RESULT fail=0
#   powershell -File Scripts\Factions\net_check_hunters.ps1 -Set Camps   # 야영지 · 퀘스트 줄기 · 폐허 상자(M6 갈래 Q, 아래 -Set Camps)
#
# 순서(서버 시계 = 참가자 접속 뒤 초):
#   ① 추적자 하나를 호스트 앞 15 m 에 세우고 싸움 → 맞음(호스트 체력이 준다)
#   ② 방어막(State.Shielded) 폄 → 볼트가 막힘(막은 수가 늘고 체력 그대로)
#   ③ 방어막 걷고 시험 피하기(grim.Hunters.AutoDodge — 쏜 뒤 옆으로 4 m, 왼쪽 · 오른쪽 번갈아) → 빗나감(체력 그대로)
#   ④ 추적자를 쓰러뜨림 → 순간이동처럼 사라지고 전리품(솔 등)이 두 쪽 바닥에 같게, 한 번만
#   ⑤ 대장을 세우고 반까지 깎음 → 폭주 · 추적자 둘을 부름(두 쪽 같게) → 모두 쓰러뜨림
#   ⑥ 감전(QA-HUN-017 ③) — 대장 하나를 워터젯으로 적시고 풀멘: 감전 → 6 초 면역 안 번개는 막힘 → 다시 감전
# 덤프([HunterDump])는 사냥꾼 체력이 바뀌지 않는 틈에 찍어 두 쪽을 견준다.
param(
	[int]$Port = 17811,
	[string]$Map = "/Game/Grimoire/Maps/L_M1_Sandbox",
	[int]$TimeoutSeconds = 400,
	# 띄우지 않고 남은 로그만 다시 판정(-LogDir 로 다른 폴더)
	[switch]$AnalyzeOnly,
	[string]$LogDir = "",
	# Fight = 사냥꾼 싸움(L_M1_Sandbox, 위 ① ~ ⑤) · Camps = 야영지 · 퀘스트 줄기 · 폐허 상자(L_OpenBeta, 아래 -Set Camps)
	[ValidateSet("Fight", "Camps")][string]$Set = "Fight"
)

$Root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$OutDir = if ($LogDir) { $LogDir } else { Join-Path $Root "Saved\NetCheck" }
New-Item -ItemType Directory -Force $OutDir | Out-Null
$ServerLog = Join-Path $OutDir "hunters_server.log"
$ClientLog = Join-Path $OutDir "hunters_client.log"
$Exe = "C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe"
$Head = @("`"$(Join-Path $Root "Grimoire.uproject")`"")
$Common = @("-game", "-nop4", "-nullrhi", "-nosound", "-unattended", "-nosplash", "-log", "-windowed", "-ResX=320", "-ResY=240")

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

# ───────── -Set Camps: 야영지 · 퀘스트 줄기 · 폐허 상자(M6 갈래 Q — QA-HUN-011 · 012 · 014 · 016 · QA-DGN-070) ─────────
# L_OpenBeta 를 리슨 서버로 띄우고 참가자 하나. 서버 시계 = 참가자 접속 뒤 초.
#   0 ~ 180  새로 시작한 둘이 탑 앞에 3 분 — 야영지가 하나도 안 펴지고 사냥꾼 0 (QA-HUN-011)
#   튜토리얼 · 「사냥꾼의 흔적」 을 건너뛰어 「사냥꾼 야영지」 부터
#   동쪽 둑(소형) 폄 → 참가자가 모두 쓰러뜨림 → 둘 다 다음 단계(함께 싸운 사람) → 스승
#   고목 길목(중형) 폄 → 유적 입구로 옮기면 고목 길목은 접히고(QA-HUN-014) 유적 입구(대형) 폄 → 대장을 쓰러뜨림
#   던전에 들어감(미니맵 띠 = 유적, QA-DGN-070) → 수호자 쓰러뜨림 → 나와서 스승 → 둘 다 줄기 끝, 퀘스트마다 완료 한 번(QA-HUN-012)
#   폐허 상자(비탈의 돌집 터) 앞에서 호스트가 F → 파크툼 이그니스
#   둘을 동쪽 둑 남쪽 150 m 로(참가자 화면에 꾸밈) → 호스트가 고목 길목 · 유적 입구 둘레 150 m 의 길을 6 m/s 로 걸음 — 펼쳐 둔 사냥꾼에게 들킴 0(QA-HUN-016)
if ($Set -eq "Camps") {
	$Map = "/Game/Grimoire/Maps/L_OpenBeta"
	$ServerLog = Join-Path $OutDir "camps_server.log"
	$ClientLog = Join-Path $OutDir "camps_client.log"
	$P = [System.Collections.Generic.List[object]]::new()
	function Add-At([double]$T, [string]$Cmd) { $P.Add(@($T, $Cmd)) }
	foreach ($T in @(5, 60, 120, 178)) { Add-At $T "Grim.Hunters.Camp.Dump"; Add-At $T "Grim.Hunters.Dump" }   # 탑 앞
	for ($i = 0; $i -lt 26; $i++) { Add-At (10 + $i * 0.5) "Grim.Quest.Run Skip Tutorial" }
	Add-At 25 "Grim.Quest.Run Start Hunter_FirstEncounter"; Add-At 26 "Grim.Quest.Run Skip Hunter_FirstEncounter"; Add-At 27 "Grim.Quest.Run Skip Hunter_FirstEncounter"
	Add-At 30 "Grim.Quest.Dump"
	Add-At 150 "Grim.Quest.Run Teleport Hunter_Camp 0"                              # 흔적 야영지의 실제 자리(탑에서 130 m 인지)
	Add-At 165 "Grim.Quest.Run Teleport Master 150"
	Add-At 181 "GrimSuperCheat 1"
	Add-At 182 "Grim.Hunters.Camp.Go EastBank 40 all"
	Add-At 194 "Grim.Hunters.Camp.Dump"; Add-At 194 "Grim.Hunters.Dump"            # 동쪽 둑 폄
	Add-At 196 "Grim.Hunters.Camp.Kill EastBank 1"                                    # 참가자가 친 것으로
	Add-At 200 "Grim.Hunters.Camp.Dump"; Add-At 200 "Grim.Quest.Dump"
	Add-At 202 "Grim.Quest.Run Teleport Master 150"; Add-At 206 "Grim.Quest.Run Talk Master"
	Add-At 210 "Grim.Quest.Dump"
	Add-At 212 "Grim.Hunters.Camp.Go GiantTreePass 40 all"
	Add-At 224 "Grim.Hunters.Camp.Dump"
	Add-At 226 "Grim.Hunters.Camp.Go RuinGate 40 all"
	Add-At 240 "Grim.Hunters.Camp.Dump"; Add-At 240 "Grim.Hunters.Dump"            # 고목 길목 접힘 · 유적 입구 폄
	Add-At 242 "Grim.Hunters.Camp.Kill RuinGate 0"; Add-At 245 "Grim.Hunters.Camp.Kill RuinGate 0"; Add-At 248 "Grim.Hunters.Camp.Kill RuinGate 0"
	Add-At 252 "Grim.Hunters.Camp.Dump"; Add-At 252 "Grim.Quest.Dump"
	Add-At 254 "Grim.Dungeon.Enter all"
	Add-At 266 "Grim.Quest.Dump"; Add-At 266 "Grim.Map Where"
	Add-At 268 "Grim.Boss.Go all"; Add-At 274 "Grim.Boss.Kill"
	Add-At 280 "Grim.Quest.Dump"
	Add-At 282 "Grim.Dungeon.Leave all"
	Add-At 292 "Grim.Quest.Run Teleport Master 150"; Add-At 296 "Grim.Quest.Run Talk Master"
	Add-At 300 "Grim.Quest.Dump"
	Add-At 302 "Grim.Ruins.Chests.Go RuinChest_Beacon 3"; Add-At 314 "Grim.Ruins.Chests.Go RuinChest_Beacon 1.2"; Add-At 317 "Grim.Meadow Interact"
	Add-At 320 "Grim.Ruins.Chests.Dump"; Add-At 320 "Grim.Items.Dump"
	Add-At 322 "Grim.Hunters.Camp.Go EastBank 150 all"
	Add-At 326 "Grim.Hunters.Camp.Walk GiantTreePass 6 150 0"                         # 큰길 · 고목 길목(약 270 m · 45 초)
	Add-At 378 "Grim.Hunters.Camp.Dump"
	Add-At 380 "Grim.Hunters.Camp.Walk RuinGate 6 150 0"                              # 큰길 · 유적 입구 길(약 240 m · 40 초)
	Add-At 428 "Grim.Hunters.Camp.Dump"; Add-At 428 "Grim.Hunters.Camp.Dressing"
	# 마루 싸움 → 절벽 아래 길(메인 12-11): 호스트만 벼랑 위 야영지 가운데에서 싸움을 걸고, 절벽 바로 아래 큰길 굽이(1010, 3056 — 가운데에서 52 m ·
	# 26 m 아래, 60° 벽)로 옮긴다. 사냥꾼이 걸어 내려오나 · 절벽에서 떨어지나 · 마루 끝에 걸려 있나를 덤프의 자리(map · z)로 본다
	Add-At 430 "Grim.Hunters.Camp.Go RuinGate 0"
	Add-At 436 "Grim.Hunters.Engage"; Add-At 437 "Grim.Hunters.Dump"; Add-At 437 "Grim.Hunters.Camp.Dump"
	Add-At 439 "Grim.Terrain.Teleport 267600 1000"
	foreach ($T in @(445, 455, 465, 475, 485)) { Add-At $T "Grim.Hunters.Dump" }
	Add-At 485 "Grim.Hunters.Camp.Dump"
	Add-At 487 "HUNTERCHECK_DONE"
	$ServerCmds = ($P | Sort-Object { $_[0] } | ForEach-Object { "Grim.Save.AtLogins 1 $($_[0]) $($_[1])" }) -join ","
	# 참가자: 스승과 대화(자기 화면에서 — 서버가 거리를 본다), 사냥꾼 덤프, 던전 안 미니맵 띠
	$ClientCmds = (@("Grim.Save.At 195 Grim.Hunters.Dump", "Grim.Save.At 207 Grim.Quest.Run Talk Master", "Grim.Save.At 241 Grim.Hunters.Dump",
		"Grim.Save.At 267 Grim.Map Where", "Grim.Save.At 297 Grim.Quest.Run Talk Master", "Grim.Save.At 301 Grim.Quest.Dump",
		"Grim.Save.At 340 Grim.Hunters.Camp.Dressing", "Grim.Save.At 492 Grim.Save.Quit")) -join ","

	if (-not $AnalyzeOnly) {
		. "$PSScriptRoot\..\QA\unreal_gate.ps1"
		Enter-UnrealGate -Map $Map
		try {
			Remove-Item $ServerLog, $ClientLog -ErrorAction SilentlyContinue
			$Server = Start-Game "$Map`?listen" $ServerLog $ServerCmds @("-port=$Port", "-GrimPlayerId=CampHost")
			$null = Wait-Log $ServerLog "Bringing up level for play|LogLoad: Took .* seconds to LoadMap" 400
			Start-Sleep -Seconds 5
			$Client = Start-Game "127.0.0.1:$Port" $ClientLog $ClientCmds @("-GrimPlayerId=CampGuest")
			$null = Wait-Log $ServerLog "AtLogins → HUNTERCHECK_DONE" ($TimeoutSeconds + 400)
			$null = $Client.WaitForExit(30000)
			Start-Sleep -Seconds 2
		} finally { Exit-UnrealGate $Client, $Server }
	}
	foreach ($Log in @($ServerLog, $ClientLog)) {
		"===== $(Split-Path -Leaf $Log)"
		Select-String -Encoding UTF8 -Path $Log -Pattern "야영지|퀘스트 이벤트|퀘스트 완료|CampDump|CampWalk|QuestDump|폐허 상자|상자 Ruin_|띠 「|감전|Cast |\[Teleport\]|Welcomed by server|Error: " | ForEach-Object { $_.Line }
	}
	$Fail = 0
	function Test-That([string]$What, $Ok) { if ($Ok) { "PASS $What" } else { $script:Fail++; "FAIL $What" } }
	function Get-CampTotals([string]$Log) {
		@(Select-String -Encoding UTF8 -Path $Log -Pattern "\[CampDump\] camps=(\d+) campAlive=(\d+) huntersInWorld=(\d+)" -ErrorAction SilentlyContinue |
			ForEach-Object { [pscustomobject]@{ Camps = [int]$_.Matches[0].Groups[1].Value; Alive = [int]$_.Matches[0].Groups[2].Value; World = [int]$_.Matches[0].Groups[3].Value; LineNo = $_.LineNumber } })
	}
	function Get-CampLines([string]$Log, [string]$Id) {
		@(Select-String -Encoding UTF8 -Path $Log -Pattern "\[CampDump\] $Id size=\w+ unfolded=(\d) cleared=(\d) alive=(\d+)" -ErrorAction SilentlyContinue |
			ForEach-Object { [pscustomobject]@{ Unfolded = $_.Matches[0].Groups[1].Value; Cleared = $_.Matches[0].Groups[2].Value; Alive = [int]$_.Matches[0].Groups[3].Value; LineNo = $_.LineNumber } })
	}
	$Totals = Get-CampTotals $ServerLog
	Test-That "야영지 덤프가 찍힘($($Totals.Count))" ($Totals.Count -ge 10)
	if ($Totals.Count -ge 10) {
		# QA-HUN-011 — 탑 앞 3 분
		$Tower = $Totals[0..3]
		Test-That "QA-HUN-011 탑 앞 3 분 동안 야영지 셋 · 사냥꾼 0($(($Tower | ForEach-Object { "$($_.Camps)/$($_.World)" }) -join ' '))" (($Tower | Where-Object { $_.Camps -ne 3 -or $_.World -ne 0 }).Count -eq 0)
		$FirstUnfold = Select-String -Encoding UTF8 -Path $ServerLog -Pattern "야영지 \w+ 폄" | Select-Object -First 1
		Test-That "첫 폄은 옮긴 뒤(줄 $($FirstUnfold.LineNumber) > $($Tower[3].LineNo))" ($FirstUnfold -and $FirstUnfold.LineNumber -gt $Tower[3].LineNo)
		$Hits = @(Select-String -Encoding UTF8 -Path $ServerLog -Pattern "사냥꾼 #\d+ .*(맞힘|명중)" | Where-Object { $_.LineNumber -lt $Tower[3].LineNo }).Count
		Test-That "QA-HUN-011 탑 앞에서 맞음 0($Hits)" ($Hits -eq 0)
		# 동쪽 둑
		$East = Get-CampLines $ServerLog "EastBank"
		Test-That "동쪽 둑 폄 — 셋(소형 추적자 2 · 도살자 1): $(($East | ForEach-Object { "u$($_.Unfolded)c$($_.Cleared)a$($_.Alive)" }) -join ' ')" (@($East | Where-Object { $_.Unfolded -eq "1" -and $_.Alive -eq 3 }).Count -ge 1)
		Test-That "동쪽 둑 다 잡힘" (@($East | Where-Object { $_.Cleared -eq "1" }).Count -ge 1)
		$ClientHunters = Select-String -Encoding UTF8 -Path $ClientLog -Pattern "\[HunterDump\] Client count=(\d+)" | Select-Object -First 1
		Test-That "참가자도 야영지 사냥꾼을 봄(count=$(if ($ClientHunters) { $ClientHunters.Matches[0].Groups[1].Value } else { '없음' }))" ($ClientHunters -and [int]$ClientHunters.Matches[0].Groups[1].Value -ge 3)
		$Shared = @(Select-String -Encoding UTF8 -Path $ServerLog -Pattern "퀘스트 이벤트 HunterCamp\.Cleared\.EastBank")
		"  다 잡힘 이벤트 줄: $($Shared.Count)"
		# 중형 · 접힘 · 대형
		$Tree = Get-CampLines $ServerLog "GiantTreePass"
		Test-That "고목 길목 폄 — 5 ~ 6: $(($Tree | ForEach-Object { "u$($_.Unfolded)a$($_.Alive)" }) -join ' ')" (@($Tree | Where-Object { $_.Unfolded -eq "1" -and $_.Alive -ge 5 -and $_.Alive -le 6 }).Count -ge 1)
		$Folded = Select-String -Encoding UTF8 -Path $ServerLog -Pattern "야영지 GiantTreePass 접음 — 지운 사냥꾼 (\d+)" | Select-Object -First 1
		Test-That "QA-HUN-014 멀어지면 고목 길목 접힘(지운 사냥꾼 $(if ($Folded) { $Folded.Matches[0].Groups[1].Value } else { '없음' }))" ($Folded -and [int]$Folded.Matches[0].Groups[1].Value -ge 5)
		Test-That "QA-HUN-014 접힌 뒤 고목 길목 산 사냥꾼 0" (($Tree | Select-Object -Last 1).Alive -eq 0 -and ($Tree | Select-Object -Last 1).Unfolded -eq "0")
		$Ruin = Get-CampLines $ServerLog "RuinGate"
		Test-That "유적 입구 폄 — 다섯(대장 + 추적자 2 + 도살자 2): $(($Ruin | ForEach-Object { "u$($_.Unfolded)c$($_.Cleared)a$($_.Alive)" }) -join ' ')" (@($Ruin | Where-Object { $_.Unfolded -eq "1" -and $_.Alive -eq 5 }).Count -ge 1)
		Test-That "유적 입구 다 잡힘(부른 부하까지)" (@($Ruin | Where-Object { $_.Cleared -eq "1" }).Count -ge 1)
	}
	# 퀘스트 줄기 — 둘 다, 퀘스트마다 완료 한 번
	foreach ($Quest in @("Hunter_CampRaid", "Hunter_FindRuin", "Hunter_RuinGuardian")) {
		$Done = @(Select-String -Encoding UTF8 -Path $ServerLog -Pattern "퀘스트 완료: $Quest$")
		Test-That "QA-HUN-012 $Quest — 둘 다 끝, 한 번씩($($Done.Count))" ($Done.Count -eq 2)
	}
	# 미니맵 위젯은 그려질 때만 살펴 헤드리스에선 띠가 빈다 — 같은 판정(FindDungeonAt)을 Grim.Map Where 가 「던전 판정」으로 적는다. 화면 띠는 그림으로 본다
	$Band = Select-String -Encoding UTF8 -Path $ClientLog -Pattern "\[Client\] 지도 .*던전 판정 「([^」]*)」" | Select-Object -First 1
	Test-That "QA-DGN-070 던전 안 참가자 — 미니맵 띠 판정 = 「$(if ($Band) { $Band.Matches[0].Groups[1].Value } else { '없음' })」(헤드리스라 그린 띠는 아님)" ($Band -and $Band.Matches[0].Groups[1].Value -like "*유적*")
	$Chest = Select-String -Encoding UTF8 -Path $ServerLog -Pattern "상자 Ruin_Beacon — .* 가 엶" | Select-Object -First 1
	Test-That "폐허 상자(비탈의 돌집 터)를 호스트가 엶" ($Chest)
	$Book = Select-String -Encoding UTF8 -Path $ServerLog -Pattern "Skillbook_Pactum_Ignis" | Where-Object { $Chest -and $_.LineNumber -gt $Chest.LineNumber } | Select-Object -First 1
	Test-That "파크툼 이그니스가 가방에(Grim.Items.Dump)" ($Book)
	# QA-HUN-016 — 길에서 들키지 않음(펼쳐 둔 채 둘레 길을 걸음)
	foreach ($Id in @("GiantTreePass", "RuinGate")) {
		$Walk = Select-String -Encoding UTF8 -Path $ServerLog -Pattern "\[CampWalk\] $Id done legs=(\d+) walked=(\d+)m nearest=([\d.-]+)m detected=(\d+)" | Select-Object -Last 1
		if ($Walk) {
			$G = $Walk.Matches[0].Groups
			Test-That "QA-HUN-016 $Id 둘레 길 $($G[2].Value) m 걸음 · 가장 가까운 사냥꾼 $($G[3].Value) m · 들킴 $($G[4].Value)" ([int]$G[2].Value -ge 100 -and [int]$G[4].Value -eq 0)
		} else { Test-That "QA-HUN-016 $Id 길 걷기 끝 줄" $false }
	}
	# 꾸밈(길에서 보이는 단서) — 서버 화면은 세 곳, 참가자 화면은 동쪽 둑
	foreach ($Id in @("EastBank", "GiantTreePass", "RuinGate")) {
		$Dressed = Select-String -Encoding UTF8 -Path $ServerLog -Pattern "\[Server\] 야영지 $Id 꾸밈 띄움 — 조각 (\d+)" | Select-Object -First 1
		Test-That "$Id 꾸밈 띄움(서버 화면, 조각 $(if ($Dressed) { $Dressed.Matches[0].Groups[1].Value } else { '없음' }))" ($Dressed -and [int]$Dressed.Matches[0].Groups[1].Value -ge 6)
	}
	$ClientDressed = Select-String -Encoding UTF8 -Path $ClientLog -Pattern "\[Client\] 야영지 EastBank 꾸밈 띄움 — 조각 (\d+)" | Select-Object -First 1
	Test-That "참가자 화면에도 동쪽 둑 꾸밈(조각 $(if ($ClientDressed) { $ClientDressed.Matches[0].Groups[1].Value } else { '없음' }))" ($ClientDressed -and [int]$ClientDressed.Matches[0].Groups[1].Value -ge 6)
	$Trace = Select-String -Encoding UTF8 -Path $ServerLog -Pattern "\[Server\] Teleport \S+ → \S+ 곁 V\(X=([\d.-]+), Y=([\d.-]+)" | Select-Object -First 1   # 첫 Teleport = 150 초의 Hunter_Camp
	"  흔적 야영지(Hunter_Camp) 자리: $(if ($Trace) { $X = [double]$Trace.Matches[0].Groups[1].Value; $Y = [double]$Trace.Matches[0].Groups[2].Value; "X=$X Y=$Y — 탑에서 $([math]::Round([math]::Sqrt($X * $X + $Y * $Y) / 100)) m" } else { '못 찾음' })"
	# 땅 기울기(알림만 — 자리를 고를 때 본다)
	foreach ($Id in @("EastBank", "GiantTreePass", "RuinGate")) {
		$Slope = Select-String -Encoding UTF8 -Path $ServerLog -Pattern "\[CampDump\] $Id .* at=(\([^)]*\)) slope=([\d.-]+)/([\d.-]+)deg" | Where-Object { $_.Matches[0].Groups[2].Value -ne "-1.0" } | Select-Object -Last 1
		"  기울기 $Id : $(if ($Slope) { "가장 큼 $($Slope.Matches[0].Groups[2].Value)° · 평균 $($Slope.Matches[0].Groups[3].Value)° · 땅 $($Slope.Matches[0].Groups[1].Value)" } else { '안 잼' })"
	}
	# 마루 싸움 → 절벽 아래 길: 옮긴 뒤 덤프마다 사냥꾼 자리 · 높이(알림 — 떨어짐 · 걸림은 판정하지 않고 한 줄로 적는다)
	$Moved = Select-String -Encoding UTF8 -Path $ServerLog -Pattern "AtLogins → Grim.Terrain.Teleport" | Select-Object -First 1
	if ($Moved) {
		$Ridge = @(Select-String -Encoding UTF8 -Path $ServerLog -Pattern "\[HunterDump\] Server #(\d+) kind=(\w+) state=(\w+) hp=([\d.]+)/[\d.]+ .* dist=([\d.-]+) map=\(([\d.-]+),([\d.-]+)\) z=([\d.-]+)" |
			Where-Object { $_.LineNumber -gt $Moved.LineNumber })
		$Clear = Select-String -Encoding UTF8 -Path $ServerLog -Pattern "AtLogins → Grim.Hunters.Clear" | Select-Object -First 1
		if ($Clear) { $Ridge = @($Ridge | Where-Object { $_.LineNumber -lt $Clear.LineNumber }) }
		$Ridge | Group-Object { $_.Matches[0].Groups[1].Value } | ForEach-Object {
			$Track = ($_.Group | ForEach-Object { $G = $_.Matches[0].Groups; "($($G[6].Value),$($G[7].Value)) $($G[8].Value)m $($G[3].Value) $($G[5].Value)m" }) -join " → "
			"  마루 싸움 #$($_.Name) $($_.Group[0].Matches[0].Groups[2].Value): $Track"
		}
		Test-That "마루 싸움 덤프가 찍힘($($Ridge.Count) 줄)" ($Ridge.Count -ge 5)
	} else { Test-That "마루 싸움 — 굽이로 옮김" $false }
	"NETCHECK_RESULT fail=$Fail"
	exit
}

# 서버 명령: 「원격 접속 1 번 뒤 N 초」
$Plan = @(
	@(6, "Grim.Hunters.Spawn Tracker 15"), @(8, "Grim.Hunters.Engage"),
	@(22, "Grim.Hunters.Dump"),                                   # ① 끝
	@(23, "Grim.Hunters.Shield 1"), @(24, "Grim.Hunters.Dump"),   # ② 시작
	@(38, "Grim.Hunters.Dump"),                                   # ② 끝
	@(39, "Grim.Hunters.Shield 0"), @(39, "grim.Hunters.AutoDodge 400"), @(40, "Grim.Hunters.Dump"), # ③ 시작
	@(54, "Grim.Hunters.Dump"),                                   # ③ 끝
	@(56, "Grim.Hunters.Damage 1000 Tracker"),   # 피하기는 끝까지 켜 둔다(셋이 쏘는 ⑤ 에서 호스트가 쓰러지지 않게)
	@(62, "Grim.Hunters.Dump"),                                   # ④ 전리품
	@(63, "GrimSuperCheat 1"), @(64, "Grim.Hunters.Spawn Officer 15"), @(66, "Grim.Hunters.Engage"), @(70, "Grim.Hunters.Damage 160 Officer"),
	@(76, "Grim.Hunters.Dump"),                                   # ⑤ 폭주 · 부하
	@(78, "Grim.Hunters.Damage 10000 All"),
	@(86, "Grim.Hunters.Dump"),                                   # ⑤ 모두 쓰러짐
	@(88, "Grim.Hunters.Loot Tracker 2000"), @(88, "Grim.Hunters.Loot Butcher 2000"), @(88, "Grim.Hunters.Loot Officer 2000"),
	# ⑥ 감전(QA-HUN-017 ③): 사냥꾼을 비우고 대장 하나 — 워터젯으로 적시고 풀멘. 첫 번개 = 감전(예고 끊김 · 시전 멈춤), 풀린 뒤 6 초 안 번개 = 면역으로 막힘,
	# 다시 적신 뒤 번개 = 감전 2. 시험 피하기는 끄고(③ 부터 켜져 있으면 호스트가 밀려 벽이 사이에 낀다) 대장은 8 m 앞에. 번개는 3.3 초마다(풀멘 재사용 대기 — 1.5 초 뒤는 「발동=0」) 셋씩 두 번: 한 번 겨눠 곧게 쏘므로 움직이는 대장에게 빗나갈 때가 있다(2인 판 5 · 6). 풀멘은 스킬북을 읽고 서클을 3 으로 올려 쥔다. 대상은 Grim.Magic.Cast 의 GrimHunter(사냥꾼이 하나뿐이라 그 대장)
	@(92, "Grim.Hunters.Clear"), @(92, "grim.Hunters.AutoDodge 0"), @(93, "Grim.Magic.SpawnSkillbook Fulmen 150"), @(95, "Grim.Magic.ReadSkillbook"), @(96, "Grim.Magic.CircleUp 1"), @(97, "Grim.Magic.CircleUp 1"),
	@(98, "Grim.Magic.Proficiency"), @(99, "Grim.Hunters.Spawn Officer 8"), @(100, "Grim.Hunters.Engage"),
	@(102, "Grim.Magic.Cast WaterJet GrimHunter 1.5"), @(105, "Grim.Magic.Cast Fulmen GrimHunter 0"), @(108.3, "Grim.Magic.Cast Fulmen GrimHunter 0"), @(111.6, "Grim.Magic.Cast Fulmen GrimHunter 0"),
	@(114, "Grim.Magic.Cast WaterJet GrimHunter 1.5"), @(117.5, "Grim.Magic.Cast Fulmen GrimHunter 0"), @(120.8, "Grim.Magic.Cast Fulmen GrimHunter 0"), @(124.1, "Grim.Magic.Cast Fulmen GrimHunter 0"),
	@(126, "Grim.Hunters.Dump"),
	@(128, "HUNTERCHECK_DONE"))
$ServerCmds = ($Plan | ForEach-Object { "Grim.Save.AtLogins 1 $($_[0]) $($_[1])" }) -join ","
# 참가자 시계는 서버 「접속 뒤 N 초」와 0.5 초 안팎만 어긋난다(12-06 2인 확인) — 그래서 서버 명령 바로 뒤가 아니라
# 앞뒤 서버 명령에서 2 초 넘게 떨어진 조용한 틈 가운데에 찍는다: [1] 30(방어막 23~39) · [5] 60(사라짐 끝 ~58 ~ 대장 64) · [6] 75(폭주 70 ~ 모두 쓰러뜨림 78)
$ClientCmds = (@(22, 30, 40, 48, 52, 60, 75, 88) | ForEach-Object { "Grim.Save.At $_ Grim.Hunters.Dump" }) + @("Grim.Save.At 132 Grim.Save.Quit") -join ","

if (-not $AnalyzeOnly) {
. "$PSScriptRoot\..\QA\unreal_gate.ps1"
Enter-UnrealGate -Map $Map
try {
	Remove-Item $ServerLog, $ClientLog -ErrorAction SilentlyContinue
	$Server = Start-Game "$Map`?listen" $ServerLog $ServerCmds @("-port=$Port", "-GrimPlayerId=HunterHost", "-GrimStartingSpells")
	$null = Wait-Log $ServerLog "Bringing up level for play|LogLoad: Took .* seconds to LoadMap" 300
	Start-Sleep -Seconds 5
	$Client = Start-Game "127.0.0.1:$Port" $ClientLog $ClientCmds @("-GrimPlayerId=HunterGuest")
	# 명령줄 · 명령 문자열에도 이름이 찍히므로, 실제로 실행될 때의 줄(「AtLogins → 명령」)로 본다
	$null = Wait-Log $ServerLog "AtLogins → HUNTERCHECK_DONE" $TimeoutSeconds
	$null = $Client.WaitForExit(30000)
	Start-Sleep -Seconds 2
} finally { Exit-UnrealGate $Client, $Server }
}

foreach ($Log in @($ServerLog, $ClientLog)) {
	"===== $(Split-Path -Leaf $Log)"
	Select-String -Encoding UTF8 -Path $Log -Pattern "LogGrimHunters|Welcomed by server|Error: " | ForEach-Object { $_.Line }
}

# 덤프 읽기: 요약 줄([HunterDump] Server count=...)과 사냥꾼 줄(#serial)
function Get-Summaries([string]$Log, [string]$Side) {
	@(Select-String -Encoding UTF8 -Path $Log -Pattern "\[HunterDump\] $Side count=(\d+) blocked=(\d+) pickups=\{([^}]*)\} players=\{([^}]*)\}" -ErrorAction SilentlyContinue |
		ForEach-Object { [pscustomobject]@{ Count = [int]$_.Matches[0].Groups[1].Value; Blocked = [int]$_.Matches[0].Groups[2].Value; Pickups = $_.Matches[0].Groups[3].Value; Players = $_.Matches[0].Groups[4].Value; LineNo = $_.LineNumber } })
}
function Get-Hunters([string]$Log, [string]$Side) {
	@(Select-String -Encoding UTF8 -Path $Log -Pattern "\[HunterDump\] $Side #(\d+) kind=(\w+) state=(\w+) hp=([\d.]+)/([\d.]+) down=(\d) enraged=(\d) casts=(\d+)" -ErrorAction SilentlyContinue |
		ForEach-Object { $G = $_.Matches[0].Groups; [pscustomobject]@{ Serial = [int]$G[1].Value; Kind = $G[2].Value; State = $G[3].Value; Hp = [double]$G[4].Value; Down = $G[6].Value; Enraged = $G[7].Value; Casts = [int]$G[8].Value; LineNo = $_.LineNumber } })
}
# 덤프의 플레이어는 PlayerId 차례 — 먼저 들어온 호스트가 첫 칸
function Get-HostHp([string]$Players) { if ($Players -match "^p\d+:([\d.]+)") { [double]$Matches[1] } else { -1 } }
# N 번째 요약 바로 앞에 찍힌 사냥꾼 줄들
function Get-HuntersAt([object[]]$Hunters, [object[]]$Summaries, [int]$Index) {
	if ($Summaries.Count -le $Index) { return @() }
	$End = $Summaries[$Index].LineNo
	$Start = if ($Index -gt 0) { $Summaries[$Index - 1].LineNo } else { 0 }
	@($Hunters | Where-Object { $_.LineNo -gt $Start -and $_.LineNo -lt $End })
}
function Format-Hunters([object[]]$List) { ($List | Sort-Object Serial | ForEach-Object { "#$($_.Serial) $($_.Kind) hp=$($_.Hp) down=$($_.Down) enraged=$($_.Enraged)" }) -join " | " }

$Fail = 0
function Test-That([string]$What, $Ok) { if ($Ok) { "PASS $What" } else { $script:Fail++; "FAIL $What" } }
$S = Get-Summaries $ServerLog "Server"
$C = Get-Summaries $ClientLog "Client"
$SH = Get-Hunters $ServerLog "Server"
$CH = Get-Hunters $ClientLog "Client"
"서버 덤프 $($S.Count) · 참가자 덤프 $($C.Count)"
Test-That "덤프가 다 찍힘(서버 8 · 참가자 8)" ($S.Count -ge 8 -and $C.Count -ge 8)
if ($S.Count -ge 8 -and $C.Count -ge 8) {
	# ① 맞음
	$Hp1 = Get-HostHp $S[0].Players
	Test-That "① 추적자가 쏴서 호스트가 맞음(체력 $Hp1)" ($Hp1 -ge 0 -and $Hp1 -lt 100)
	$Tracker = Get-HuntersAt $SH $S 0 | Select-Object -First 1
	Test-That "① 추적자가 싸우며 쏨(state=$($Tracker.State) casts=$($Tracker.Casts))" ($Tracker -and $Tracker.State -eq "Fight" -and $Tracker.Casts -ge 2)
	# ② 막음
	$HpB0 = Get-HostHp $S[1].Players; $HpB1 = Get-HostHp $S[2].Players
	Test-That "② 방어막 동안 막은 수가 늘어남($($S[1].Blocked) → $($S[2].Blocked))" ($S[2].Blocked -ge $S[1].Blocked + 2)
	Test-That "② 막으면 피해 0(체력 $HpB0 → $HpB1)" ($HpB1 -ge $HpB0)
	# 방어막 동안 호스트 체력은 저절로 차오르기만 한다 — 참가자가 본 값이 서버의 그 구간 처음 · 끝 사이면 같은 흐름
	$HpCB = Get-HostHp $C[1].Players
	Test-That "② 참가자 화면의 호스트 체력도 서버 흐름 안($HpB0 ≤ $HpCB ≤ $HpB1)" ($HpCB -ge $HpB0 - 1.0 -and $HpCB -le $HpB1 + 1.0)
	# ③ 피함
	$HpC0 = Get-HostHp $S[3].Players; $HpC1 = Get-HostHp $S[4].Players
	$CastsC0 = (Get-HuntersAt $SH $S 3 | Select-Object -First 1).Casts; $CastsC1 = (Get-HuntersAt $SH $S 4 | Select-Object -First 1).Casts
	Test-That "③ 옆으로 피하면 빗나감(쏜 수 $CastsC0 → $CastsC1, 체력 $HpC0 → $HpC1)" ($CastsC1 -ge $CastsC0 + 2 -and $HpC1 -ge $HpC0)
	# ④ 전리품
	Test-That "④ 쓰러뜨리면 사냥꾼이 없어짐(서버 $($S[5].Count) · 참가자 $($C[5].Count))" ($S[5].Count -eq 0 -and $C[5].Count -eq 0)
	Test-That "④ 전리품이 두 쪽 같게: 서버 {$($S[5].Pickups)} · 참가자 {$($C[5].Pickups)}" ($S[5].Pickups -and $S[5].Pickups -eq $C[5].Pickups)
	$Vanish = @(Select-String -Encoding UTF8 -Path $ServerLog -Pattern "사냥꾼 사라짐 Tracker" | Where-Object { $_.LineNumber -lt $S[5].LineNo }).Count # ⑤ 의 부하 추적자는 빼고
	Test-That "④ 전리품은 한 번만(사라짐 줄 $Vanish)" ($Vanish -eq 1)
	$ClientVanish = Select-String -Encoding UTF8 -Path $ClientLog -Pattern "\[Client\] 사냥꾼 #\d+ 사라짐 ([\d.]+)초" | Select-Object -First 1
	Test-That "④ 참가자 화면에서도 사라지는 연출 — $(if ($ClientVanish) { $ClientVanish.Matches[0].Groups[1].Value } else { '없음' })초(1.2 안)" ($ClientVanish -and [double]$ClientVanish.Matches[0].Groups[1].Value -le 1.25)
	# ⑤ 대장
	$SE = Get-HuntersAt $SH $S 6; $CE = Get-HuntersAt $CH $C 6
	$Officer = $SE | Where-Object { $_.Kind -eq "Officer" } | Select-Object -First 1
	Test-That "⑤ 대장이 반 아래에서 폭주(hp=$($Officer.Hp) enraged=$($Officer.Enraged))" ($Officer -and $Officer.Enraged -eq "1")
	Test-That "⑤ 대장이 추적자 둘을 부름(서버 $($S[6].Count))" ($S[6].Count -eq 3)
	Test-That "⑤ 두 쪽 같음: 서버 [$(Format-Hunters $SE)] · 참가자 [$(Format-Hunters $CE)]" ($SE.Count -gt 0 -and (Format-Hunters $SE) -eq (Format-Hunters $CE))
	# 서버 8 번째 덤프(86 초)와 참가자 마지막 덤프(88 초)
	$SLast = $S[[math]::Min(7, $S.Count - 1)]; $CLast = $C[$C.Count - 1]   # 서버 9 번째 덤프(126 초)는 ⑥ 감전 대장
	Test-That "⑤ 모두 쓰러뜨림(서버 $($SLast.Count) · 참가자 $($CLast.Count)), 전리품 같음 {$($SLast.Pickups)} = {$($CLast.Pickups)}" ($S.Count -ge 8 -and $SLast.Count -eq 0 -and $CLast.Count -eq 0 -and $SLast.Pickups -eq $CLast.Pickups)
	$ClientCast = Select-String -Encoding UTF8 -Path $ClientLog -Pattern "\[Client\] 사냥꾼 #\d+ 완드 빛 ([\d.]+)초" | Select-Object -First 1
	Test-That "참가자에게도 완드 빛이 먼저 보임 — $(if ($ClientCast) { $ClientCast.Matches[0].Groups[1].Value } else { '없음' })초" ($ClientCast -and [double]$ClientCast.Matches[0].Groups[1].Value -ge 0.5)
	# 예고 고리(Q444) — 볼트는 막을 수 있음. 두 화면 모두 노린 사람 머리 둘레에 띄운다
	$RingPattern = "\[(Server|Client)\] 예고 고리 (\S+) (Blockable|Dodge) ([\d.]+)초 ← (\S+)"
	$ServerRings = @(Select-String -Encoding UTF8 -Path $ServerLog -Pattern $RingPattern)
	$ClientRings = @(Select-String -Encoding UTF8 -Path $ClientLog -Pattern $RingPattern)
	$Kinds = @(($ServerRings + $ClientRings) | ForEach-Object { $_.Matches[0].Groups[3].Value } | Sort-Object -Unique)
	Test-That "예고 고리 — 서버 화면 $($ServerRings.Count) · 참가자 화면 $($ClientRings.Count) · 받는 법 [$($Kinds -join ',')]" ($ServerRings.Count -gt 0 -and $ClientRings.Count -gt 0 -and ($Kinds -join ',') -eq "Blockable")
	$Targets = @($ClientRings | ForEach-Object { $_.Matches[0].Groups[2].Value } | Sort-Object -Unique)
	"  참가자 화면에서 고리가 뜬 사람: $($Targets -join ', ')"
}
# ⑥ 감전(QA-HUN-017 ③)
$Shock = @(Select-String -Encoding UTF8 -Path $ServerLog -Pattern "사냥꾼 \S+ 감전 — (예고 끊김|시전 멈춤|면역으로 막힘)" -ErrorAction SilentlyContinue)
"  감전 줄: $(($Shock | ForEach-Object { $_.Matches[0].Groups[1].Value }) -join ' → ')"
$ShockHit = @($Shock | Where-Object { $_.Matches[0].Groups[1].Value -ne "면역으로 막힘" }).Count
$ShockBlocked = @($Shock | Where-Object { $_.Matches[0].Groups[1].Value -eq "면역으로 막힘" }).Count
Test-That "⑥ QA-HUN-017 ③ 젖은 대장에게 풀멘 — 감전 $ShockHit · 면역으로 막힘 $ShockBlocked" ($ShockHit -ge 2 -and $ShockBlocked -ge 1)
"NETCHECK_RESULT fail=$Fail"
