# 젬냥 첫 만남 · 이름 · 컷신 중 말 막기 · 세이브 왕복(헤드리스 단독 L_Tower 두 번) — docs/systems/companion 「확인」.
#   1회: 튜토리얼을 Skip 으로 20 단계(첫 밤 모닥불 — 나타나 웅크림) → 22 단계(아침 — 따라옴 · 「…뭘 봐. 아침이야.」) → 이름 Nabi
#        → 시네마틱 모드에서 말 → 막힘 → 끄고 말 → 자막 → 세이브
#   2회: 다시 켜면 세이브에서 젬냥(이름 Nabi · 따라옴)이 다시 나타난다
#   powershell -File Scripts\Companion\check_gemew_meet.ps1      # 결과: Saved\CheckGemewMeet\run1.log · run2.log + CHECK_RESULT fail=n
param([string]$Map = "/Game/Grimoire/Maps/L_Tower")
. "$PSScriptRoot\..\QA\unreal_gate.ps1"

$Exe = "C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe"
$Root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$Project = Join-Path $Root "Grimoire.uproject"
$OutDir = Join-Path $Root "Saved\CheckGemewMeet"
New-Item -ItemType Directory -Force $OutDir | Out-Null
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$Common = @("-game", "-nullrhi", "-nosound", "-unattended", "-nosplash", "-nop4", "-log")

function Run([string]$Name, [string[]]$Cmds, [int]$Seconds) {
	$Log = Join-Path $OutDir "$Name.log"
	Remove-Item $Log -ErrorAction SilentlyContinue
	$P = Start-GrimUnreal -FilePath $Exe -PassThru -ArgumentList (@("`"$Project`"", "$Map`?SaveSlot=GemewMeetCheck", "-abslog=`"$Log`"", "-ExecCmds=`"$($Cmds -join ",")`"") + $Common)
	$Deadline = (Get-Date).AddSeconds($Seconds + 180)
	while (-not $P.HasExited -and (Get-Date) -lt $Deadline) { Start-Sleep -Seconds 2 }
	if (-not $P.HasExited) { Stop-Process -Id $P.Id -Force }
	return (Get-Content -Encoding UTF8 -Raw $Log)
}

# 시험 슬롯을 비우고 시작(다시 돌려도 처음 만남부터)
Remove-Item -Recurse -Force (Join-Path $Root "Saved\SaveGames\Grimoire\GemewMeetCheck") -ErrorAction SilentlyContinue
$Cmds1 = @()
$T = 8.0
for ($i = 0; $i -lt 20; $i++) { $Cmds1 += ("Grim.At {0:F1} Grim.Quest.Run Skip Tutorial" -f $T); $T += 0.6 }
$Cmds1 += ("Grim.At {0:F1} Grim.Gemew.Dump" -f ($T + 1))
$T += 3
for ($i = 0; $i -lt 2; $i++) { $Cmds1 += ("Grim.At {0:F1} Grim.Quest.Run Skip Tutorial" -f $T); $T += 0.8 }
$Cmds1 += ("Grim.At {0:F1} Grim.Gemew.Dump" -f ($T + 1))
$Cmds1 += ("Grim.At {0:F1} Grim.Gemew.Act Name Nabi" -f ($T + 2))
$Cmds1 += ("Grim.At {0:F1} Grim.Gemew.Cinematic 1" -f ($T + 3))
$Cmds1 += ("Grim.At {0:F1} Grim.Gemew.Say Gift" -f ($T + 3.5))
$Cmds1 += ("Grim.At {0:F1} Grim.Gemew.Cinematic 0" -f ($T + 4.5))
$Cmds1 += ("Grim.At {0:F1} Grim.Gemew.Say Pet" -f ($T + 5))
$Cmds1 += ("Grim.At {0:F1} Grim.Gemew.Dump" -f ($T + 6))
$Cmds1 += ("Grim.At {0:F1} Grim.Save.Now" -f ($T + 7))
$Cmds1 += ("Grim.At {0:F1} quit" -f ($T + 9))
$R1 = Run "run1" $Cmds1 ([int]($T + 10))
$R2 = Run "run2" @("Grim.At 14 Grim.Gemew.Dump", "Grim.At 15 quit") 16

$Fail = 0
function Need([string]$Text, [string]$Pattern, [string]$What) {
	if ($Text -notmatch $Pattern) { $script:Fail++; "실패: $What  ($Pattern)" } else { "통과: $What" }
}
Need $R1 "튜토리얼 20 단계\(첫 밤 모닥불\) 나타남" "20 단계 — 나타남"
Need $R1 "젬냥 나타남 — 주인 \S+ · 상태 FirstNight" "첫 밤 — 모닥불 곁에 웅크림(FirstNight)"
Need $R1 "튜토리얼 22 단계\(아침\) 따라오기 시작" "22 단계 — 따라오기 시작"
Need $R1 "말 Meet/Meet_0" "첫마디 「…뭘 봐. 아침이야.」"
Need $R1 "이름 「Nabi」" "이름 짓기"
Need $R1 "젬냥 말 막힘\(대화 · 컷신\) Gift_" "컷신 중엔 말하지 않음"
Need $R1 "젬냥 자막\(주인 기기\) Pet_" "컷신이 끝나면 다시 말함"
Need $R2 "젬냥 세이브 읽음 — \S+ 만남 1 · 따라옴 1 · 이름 「Nabi」" "세이브 읽음"
Need $R2 "gemew owner=\S+ pawn=\S+ state=Follow .*name=Nabi" "다시 켜면 이름 그대로 따라옴"
"CHECK_RESULT fail=$Fail"
