# 종 행동 2인 확인(헤드리스, docs/qa/creatures.md QA-CRE-057): 리슨 서버 + 클라이언트를 -game -nullrhi 로 띄워
# 맨드레이크 비명(플레이어 기절 · 둘레 생물 기절) · 세이렌 노래(두 플레이어 이끌림 — 클라이언트 쪽 태그 · 끌림) · 울음 복제를 본다.
#
#   powershell -File Scripts\Creatures\net_check_behavior.ps1     # 결과: Saved\NetCheckBehavior\server.log · client.log 요약 + 판정
#
# 시간표(서버 시작 기준 초 — 클라이언트는 15~65초 동안 1초마다 덤프):
#   18 정오 → 20 맨드레이크(호스트 앞 1.5 m) · 27.6 재칼로프(2.5 m — 겁 많아 일찍 놓으면 달아난다) → 26 덤프 ① → 28 맨드레이크 깨움(비명) → 29 덤프 ② →
#   35 세이렌(5 m) → 40 덤프 ③ → 42 세이렌 노래(3초) → 45.6 덤프 ④(이끌림 중) → 47 덤프 ⑤ → 52 울음 → 55 덤프 ⑥
param(
	[int]$Port = 17791,
	[int]$RunSeconds = 70,
	[string]$Map = "/Game/Grimoire/Maps/L_M1_Sandbox"
)

$UE = "C:\Program Files\Epic Games\UE_5.8"
$Exe = "$UE\Engine\Binaries\Win64\UnrealEditor-Cmd.exe"
$Root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$Project = Join-Path $Root "Grimoire.uproject"
$OutDir = Join-Path $Root "Saved\NetCheckBehavior"
New-Item -ItemType Directory -Force $OutDir | Out-Null
$ServerLog = Join-Path $OutDir "server.log"
$ClientLog = Join-Path $OutDir "client.log"
Remove-Item $ServerLog, $ClientLog -ErrorAction SilentlyContinue
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$Common = @("-game", "-nullrhi", "-nosound", "-unattended", "-nosplash", "-nop4", "-log", "-windowed", "-ResX=320", "-ResY=240")

$ServerCmds = @(
	"Grim.Creature.Time 0.5 18",
	"Grim.Creature.Spawn Mandrake 1 20 150",
	"Grim.Creature.Spawn Jackalope 1 27.6 250",
	"Grim.Creature.Dump 26",
	"Grim.Creature.Act Wake Mandrake 28",
	"Grim.Creature.Dump 29",
	"Grim.Creature.Kill 33 Mandrake",
	"Grim.Creature.Kill 33 Jackalope",
	"Grim.Creature.Spawn Siren 1 35 500",
	"Grim.Creature.Dump 40",
	"Grim.Creature.Act Sing Siren 42",
	"Grim.Creature.Dump 45.6",
	"Grim.Creature.Dump 47",
	"Grim.Creature.Act Cry Siren 52",
	"Grim.Creature.Dump 55"
) -join ","
# 클라이언트의 Grim.At 시계는 접속 시점에 따라 서버와 몇 초씩 어긋난다 — 1초마다 덤프해 기절 · 이끌림 순간을 놓치지 않는다
$ClientCmds = @(15..65 | ForEach-Object { "Grim.Creature.Dump $_" }) -join ","

$Server = Start-Process -FilePath $Exe -PassThru -ArgumentList (@("`"$Project`"", "$Map`?listen", "-port=$Port", "-abslog=`"$ServerLog`"", "-ExecCmds=`"$ServerCmds`"") + $Common)
Start-Sleep -Seconds 12
$Client = Start-Process -FilePath $Exe -PassThru -ArgumentList (@("`"$Project`"", "127.0.0.1:$Port", "-abslog=`"$ClientLog`"", "-ExecCmds=`"$ClientCmds`"") + $Common)
Write-Output "[종 행동 2인] 서버 PID $($Server.Id) · 클라이언트 PID $($Client.Id), 약 $($RunSeconds + 12) 초"
Start-Sleep -Seconds $RunSeconds
foreach ($P in @($Client, $Server)) { if (-not $P.HasExited) { Stop-Process -Id $P.Id -Force } }

foreach ($Log in @($ServerLog, $ClientLog)) {
	"===== $(Split-Path -Leaf $Log)"
	Select-String -Path $Log -Pattern "LogGrimCreatures: (Display|Warning|Error)|Welcomed by server" | ForEach-Object { $_.Line -replace '^\[[^\]]*\]\[[^\]]*\]', '' }
}

# 판정: 서버 · 클라이언트 로그에 있어야 할 줄
$S = Get-Content -Raw -Encoding UTF8 $ServerLog
$C = Get-Content -Raw -Encoding UTF8 $ClientLog
$Fail = 0
$Checks = @(
	@("서버: 비명이 호스트를 기절", $S, "비명 Mandrake .* 플레이어 [1-9]"),
	@("서버: 비명이 둘레 생물을 기절", $S, "비명 Mandrake .* 생물 [1-9]"),
	@("서버: 노래 끝에 두 플레이어 이끌림", $S, "노래 끝 Siren .* 걸림 2"),
	@("서버: 호스트 기절 태그", $S, "\[Server\] player .* local=1 stunned=1"),
	@("클라이언트: 생물 상태 복제(튀어나옴 · 노래)", $C, "ai seed=\d+ state=(Emerging|Sing)"),
	@("클라이언트: 내 플레이어 이끌림 태그", $C, "\[Client\] player .* local=1 stunned=\d+ lured=1"),
	@("클라이언트: 울음 받음", $C, "울음 받음 Siren")
)
foreach ($Check in $Checks) {
	if ($Check[1] -match $Check[2]) { "[OK]   $($Check[0])" } else { "[FAIL] $($Check[0])"; $Fail++ }
}
# 이끌림 동안 클라이언트 플레이어가 세이렌 쪽으로 끌려갔나(서버가 본 위치: 덤프 ③ → ⑤)
$Moves = [regex]::Matches($S, "\[Server\] player (\S+) local=0 stunned=\d+ lured=\d+ pos=\((-?\d+),(-?\d+)\)")
if ($Moves.Count -ge 2) {
	$First = $Moves[2]; $Last = $Moves[$Moves.Count - 2]
	"클라이언트 플레이어 위치(서버가 봄): $($First.Groups[2].Value),$($First.Groups[3].Value) → $($Last.Groups[2].Value),$($Last.Groups[3].Value)"
}
"NETCHECK_RESULT fail=$Fail"
