# 띄운 언리얼이 스스로 끝나기를 기다린다 — 바깥에서 강제로 끊지 않는다(촬영 스크립트들이 점 불러오기로 쓴다: . (Join-Path $PSScriptRoot "wait_unreal.ps1")).
# 까닭(2026-12-04): 시간을 넘겼다고 맵을 여는 도중의 에디터를 Stop-Process -Force 로 끊었더니 그래픽 드라이버 안의 스레드가 커널에 남아
# 「종료됐다」고 나오는 프로세스가 메모리를 쥔 채 죽지도 않았고, 언리얼은 PC 전체에서 한 번에 하나라 모든 세션이 막혔다.
# 그래서: 끝날 때까지 기다리되 평소 걸리는 시간의 세 배(적어도 10 분)를 넘기면 **죽이지 않고** PID · 지난 시간 · 로그 마지막 줄을 찍고 돌아온다.
# 부른 스크립트는 프로세스가 아직 살아 있으면 0 이 아닌 코드(3)로 끝낸다 — 남은 프로세스를 어떻게 할지는 그 세션이 로그를 보고 정한다
# (맵을 여는 도중이면 더 기다린다). 남아 있는 동안 다른 언리얼을 띄우지 않고, 잠금(unreal.lock)도 놓지 않는다.

function Write-GrimUnrealStuck([System.Diagnostics.Process]$Process, [datetime]$Since, [double]$ExpectedSeconds, [string]$Log, [string]$Label) {
	$Last = "(로그 없음)"
	if ($Log -and (Test-Path $Log)) {
		$Tail = @(Get-Content -Path $Log -Tail 1 -Encoding UTF8 -ErrorAction SilentlyContinue)
		if ($Tail.Count) { $Last = "$($Tail[-1])" }
	}
	Write-Output "[$Label] [FAIL] 언리얼이 안 끝난다 — PID $($Process.Id) · 지난 시간 $([int]((Get-Date) - $Since).TotalSeconds) 초(평소 약 $([int]$ExpectedSeconds) 초) · 로그 마지막 줄: $Last"
	Write-Output "[$Label] 죽이지 않았다 — 프로세스가 남아 있다. 로그($Log)를 보고 정한다(맵을 여는 도중이면 기다린다). 남아 있는 동안 다른 언리얼을 띄우지 않고 잠금도 놓지 않는다"
}

# 평소 걸리는 시간의 세 배(적어도 10 분)까지 기다린다. 그래도 안 끝나면 위 두 줄을 찍고 돌아온다 — 부른 쪽이 $Process.HasExited 를 보고 exit 3
function Wait-GrimUnreal([System.Diagnostics.Process]$Process, [double]$ExpectedSeconds, [string]$Log, [string]$Label) {
	$Since = Get-Date
	$Limit = $Since.AddSeconds([Math]::Max(600, 3 * $ExpectedSeconds))
	while (-not $Process.HasExited -and (Get-Date) -lt $Limit) { Start-Sleep -Seconds 2 }
	if (-not $Process.HasExited) { Write-GrimUnrealStuck $Process $Since $ExpectedSeconds $Log $Label }
}
