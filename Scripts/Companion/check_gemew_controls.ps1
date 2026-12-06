# 젬냥 조작(Q356) 확인 — 헤드리스 혼자(-game -nullrhi, L_M1_Sandbox). docs/systems/companion 「조작」 · docs/qa/creatures.
#   ① 가방 위젯의 F 길(Server_Interact)은 주인 젬냥을 건너뛴다(길게 눌러도 쓰다듬어지지 않게)
#   ② F 짧게 = 쓰다듬기 ③ F 길게 → 동행 메뉴: 기다려 → 따라와 · 먹이(가방의 좋아하는 음식) · 이름(창 → 정하기) ④ 메뉴를 고르지 않고 떼면 닫힘
#   ⑤ 이름 창 「나중에」 → 안내 한 줄
#
#   powershell -File Scripts\Companion\check_gemew_controls.ps1      # 결과: Saved\QA\check-gemew-controls.log + CONTROLS_RESULT fail=n
param([string]$Map = "/Game/Grimoire/Maps/L_M1_Sandbox")
. "$PSScriptRoot\..\QA\unreal_gate.ps1"

$UE = "C:\Program Files\Epic Games\UE_5.8"
$Exe = "$UE\Engine\Binaries\Win64\UnrealEditor-Cmd.exe"
$Root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$Project = Join-Path $Root "Grimoire.uproject"
$LogDir = Join-Path $Root "Saved\QA"
New-Item -ItemType Directory -Force $LogDir | Out-Null
$Log = Join-Path $LogDir "check-gemew-controls.log"
Remove-Item $Log -ErrorAction SilentlyContinue
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8

$Steps = @(
	"2 Grim.Creature.Time 0.45 0",
	"3 Grim.Gemew.Meet Follow",
	"5 Grim.Gemew.NameWindow Later",
	"6 Grim.Items.Give Apple 2",
	"8 Grim.Gemew.Teleport",
	"9 Grim.Gemew.Act Interact",
	"11 Grim.Gemew.Teleport",
	"11.5 Grim.Gemew.Hold 0.15",
	"14 Grim.Gemew.Teleport",
	"14.5 Grim.Gemew.Hold 0.8 WaitOrFollow",
	"17 Grim.Gemew.Hold 0.8 WaitOrFollow",
	"20 Grim.Gemew.Teleport",
	"20.5 Grim.Gemew.Hold 0.8 Feed",
	"23 Grim.Gemew.Teleport",
	"23.5 Grim.Gemew.Hold 0.8 Name",
	"25 Grim.Gemew.NameWindow 나비",
	"27 Grim.Gemew.Teleport",
	"27.5 Grim.Gemew.Hold 0.8",
	"30 Grim.Gemew.NameWindow",
	"31 Grim.Gemew.NameWindow Later",
	"33 Grim.Gemew.Dump",
	"35 quit"
)
$Cmds = ($Steps | ForEach-Object { $P = $_ -split ' ', 2; "Grim.Base.AfterJoin 1 $($P[0]) $($P[1])" }) -join ","
$Game = Start-GrimUnreal -FilePath $Exe -PassThru -ArgumentList @("`"$Project`"", $Map, "-game", "-nullrhi", "-nosound", "-unattended", "-nosplash", "-nop4", "-log", "-abslog=`"$Log`"", "-ExecCmds=`"$Cmds`"")
"[젬냥 조작 확인] PID $($Game.Id)"
$Deadline = (Get-Date).AddSeconds(240)
while (-not $Game.HasExited -and (Get-Date) -lt $Deadline) { Start-Sleep -Seconds 2 }
if (-not $Game.HasExited) { Stop-Process -Id $Game.Id -Force; "멈춤(시간 넘김) PID $($Game.Id)" }

Select-String -Path $Log -Encoding UTF8 -Pattern "LogGrimCompanion: Display" | ForEach-Object { $_.Line -replace '^\[[^\]]*\]\[[^\]]*\]', '' }
$T = Get-Content -Encoding UTF8 -Raw $Log
$Fail = 0
function Need([string]$Pattern, [string]$What) { if ($T -notmatch $Pattern) { $script:Fail++; "실패: $What  ($Pattern)" } else { "통과: $What" } }
function Count([string]$Pattern) { @([regex]::Matches($T, $Pattern)).Count }
"===== 판정"
Need "Grim.Gemew.Act Interact → GrimGemew" "① F 대상 = 젬냥(가방 위젯과 같은 길)"
Need "주인의 F — 건너뜀" "① 가방 위젯 F 는 주인 젬냥을 건너뜀"
Need "젬냥 F 짧게\([\d.]+ 초\) → 쓰다듬기" "② F 짧게 → 쓰다듬기"
Need "쓰다듬기 — \S+ 이\(가\) 주인" "② 서버가 주인 쓰다듬기를 받음"
$Menus = Count "젬냥 F 길게 → 동행 메뉴"
if ($Menus -lt 5) { $Fail++; "실패: ③ 동행 메뉴 $Menus 번(5 번이어야)" } else { "통과: ③ 동행 메뉴 $Menus 번" }
Need "상태 Follow → Wait" "③ 기다려"
Need "상태 Wait → Follow" "③ 따라와"
Need "먹이 Apple\(좋아하는 것\)" "③ 먹이 — 가방의 좋아하는 음식(사과)"
Need "젬냥 이름 창 열림" "③ 이름 칸 → 이름 창"
Need "이름 「나비」" "③ 이름 창 → 서버 이름"
Need "젬냥 메뉴 닫음\(고르지 않음\)" "④ 고르지 않고 떼면 닫힘"
Need "이름은 젬냥 곁에서 F 를 길게 눌러" "⑤ 이름 창 나중에 → 안내"
"CONTROLS_RESULT fail=$Fail"
