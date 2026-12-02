# 언리얼이 둘 아래로 떠 있을 때까지 기다렸다가 명령 하나를 돌린다(이 머신 규칙: 에디터 · 게임은 동시에 둘까지 — 다른 세션도 띄운다).
# 기다리는 동안 남의 프로세스는 건드리지 않는다. 돌린 명령의 종료 코드를 돌려준다.
#   powershell -File Scripts/MagicFX/run_when_free.ps1 -Run "python Scripts/MagicFX/fx_showcase.py capture --light bright"
param(
    [string]$Run = "",
    [int]$Max = 2,
    [int]$WaitMinutes = 60
)
$deadline = (Get-Date).AddMinutes($WaitMinutes)
$n = 0
while ($true) {
    $n = @(Get-Process UnrealEditor, UnrealEditor-Cmd -ErrorAction SilentlyContinue).Count
    if ($n -lt $Max) { break }
    if ((Get-Date) -ge $deadline) { Write-Output "[run_when_free] 시간 초과 — 언리얼이 계속 $n 개"; exit 3 }
    Start-Sleep -Seconds 5
}
Write-Output ("[run_when_free] " + (Get-Date -Format HH:mm:ss) + " 언리얼 $n 개 → 실행: " + $Run)
cmd /c $Run
exit $LASTEXITCODE
