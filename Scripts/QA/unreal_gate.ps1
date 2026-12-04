# 언리얼 띄우기 문지기 — 2 인 점검(net_check*.ps1)이 언리얼 둘을 띄우기 직전에 부른다(Q383, docs/dev/qa.md 「언리얼 문지기」).
# 이 PC 는 램 31 GB 라 언리얼은 PC 전체에서 한 번에 하나다. 다른 언리얼이 없고, 남은 메모리가 문턱 이상이고, 잠금 파일을 잡았을 때만 지나간다.
# 아니면 이유를 찍고 종료 코드 3 으로 끝난다(아무것도 띄우지 않음 — 점검 실패가 아니다).
#
#   . "$PSScriptRoot\..\QA\unreal_gate.ps1"
#   Enter-UnrealGate -Map $Map
#   try { $Server = Start-Process ...; $Client = Start-Process ... } finally { Exit-UnrealGate $Client, $Server }
#
# 언리얼을 하나만 띄우는 스크립트는 Start-Process 대신 Start-GrimUnreal 을 쓴다 — 거절하지 않고 차례를 기다렸다가 띄우고, 그 언리얼이 끝나면 잠금이 저절로 풀린다.
#
# 문턱(GB)은 Get-UnrealMinFreeGb 한 곳: 화면 없이 L_M1_Sandbox 를 여는 점검만 10, 나머지와 -Map 을 안 넘긴 것은 12(Q390). 한 번만 바꾸려면 환경 변수 GRIM_UNREAL_MIN_FREE_GB 나 -MinFreeGb.
# 이미 잠금을 잡은 세션이 부를 때는 잠금에 적은 글을 환경 변수 GRIM_UNREAL_LOCK 에 넣는다 — 그 잠금으로 지나가고, 풀지도 않는다.
# 점으로 불러 쓰므로 함수 밖에 변수를 두지 않는다 — 부른 스크립트의 변수를 덮는다.

function Get-UnrealMinFreeGb([string]$Map) {
	if ($env:GRIM_UNREAL_MIN_FREE_GB) { $env:GRIM_UNREAL_MIN_FREE_GB } elseif ($Map -match '(^|/)L_M1_Sandbox$') { 10 } else { 12 }
}

function Get-UnrealGateRefusal([double]$MinFreeGb, [string]$LockPath) {
	$Others = @(Get-Process -Name UnrealEditor* -ErrorAction SilentlyContinue)
	$FreeGb = (Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory / 1MB
	$Reason = if ($Others.Count) { "다른 언리얼이 돈다" } elseif ($FreeGb -lt $MinFreeGb) { "남은 메모리가 모자란다" }
	if (-not $Reason) { return }
	$Who = if ($Others.Count) { ($Others | ForEach-Object { "$($_.Name) PID $($_.Id)$(if ($_.HasExited) { '(종료됐는데 남음)' })" }) -join ", " } else { "없음" }
	"$Reason — 언리얼 $Who · 남은 메모리 $([Math]::Round($FreeGb, 1)) GB(문턱 $MinFreeGb GB) · 잠금 $(Get-UnrealLockText $LockPath)"
}

function Get-UnrealLockText([string]$LockPath) {
	$Lock = Get-Item $LockPath -ErrorAction SilentlyContinue
	if (-not $Lock) { return "없음" }
	"$([int]((Get-Date) - $Lock.LastWriteTime).TotalMinutes) 분 전(" + "$(Get-Content $LockPath -Raw -Encoding UTF8 -ErrorAction SilentlyContinue)".Trim() + ")"
}

# 잠금을 잡으면 $true. 없을 때만 만든다. 부르기 전에 언리얼이 하나도 없는지 본다 — 그때 $StaleMinutes 분 넘은 잠금은 주인이 못 지우고 죽은 것이라 물려받는다.
# 「보고 → 지운다」로 하면 그 사이 남이 만든 새 잠금을 지울 수 있어, 남이 못 여는 손잡이를 쥔 채 나이를 다시 보고 그 자리에서 내 것으로 고쳐 쓴다.
function Lock-Unreal([string]$Path, [string]$Owner, [int]$StaleMinutes = 30) {
	$Fresh = { ((Get-Date) - [IO.File]::GetLastWriteTime($Path)).TotalMinutes -le $StaleMinutes }
	for ($Try = 0; $Try -lt 10; $Try++) {
		if ($env:GRIM_UNREAL_LOCK -and "$(Get-Content $Path -Raw -Encoding UTF8 -ErrorAction SilentlyContinue)".Trim() -eq $env:GRIM_UNREAL_LOCK.Trim()) { return $true } # 부른 쪽이 이미 잡았다
		try {
			New-Item -ItemType File -Path $Path -Value $Owner -ErrorAction Stop | Out-Null
			return $true
		} catch {}
		if (& $Fresh) { return $false } # 살아 있는 잠금은 열지 않는다 — 주인이 지우려고 읽는 순간을 막을 수 있다
		try { $File = [IO.File]::Open($Path, "Open", "ReadWrite", "None") } catch { Start-Sleep -Milliseconds 100; continue } # 방금 풀렸거나 남이 읽는 중
		try {
			if (& $Fresh) { return $false }
			$Bytes = [Text.Encoding]::UTF8.GetBytes($Owner)
			$File.SetLength(0)
			$File.Write($Bytes, 0, $Bytes.Length)
			return $true
		} finally { $File.Dispose() }
	}
	$false
}

# 내 잠금일 때만 지운다. 읽은 손잡이를 쥔 채 지워서, 읽고 지우는 사이에 남이 물려받지 못한다. 남이 잠깐 열고 있으면 다시 해 본다.
function Unlock-Unreal([string]$Path, [string]$Owner) {
	for ($Try = 0; $Try -lt 50 -and (Test-Path $Path); $Try++) {
		$File = $null
		try {
			$File = [IO.File]::Open($Path, "Open", "Read", "Read, Delete")
			if ((New-Object IO.StreamReader $File).ReadToEnd().Trim() -eq $Owner) { [IO.File]::Delete($Path) }
			return
		} catch { Start-Sleep -Milliseconds 100 } finally { if ($File) { $File.Dispose() } }
	}
	if (Test-Path $Path) { "[문지기] 잠금을 지우지 못함 — $(Get-UnrealLockText $Path)" }
}

# 한 번 살피고 잠근다. 잡았으면 아무것도 안 돌려주고, 못 잡았으면 이유를 돌려준다.
function Request-UnrealTurn([double]$MinFreeGb, [string]$LockPath, [string]$Owner, [int]$StaleMinutes) {
	$Refusal = Get-UnrealGateRefusal $MinFreeGb $LockPath
	if ($Refusal) { return $Refusal }
	New-Item -ItemType Directory -Force (Split-Path -Parent $LockPath) | Out-Null
	$Before = Get-UnrealLockText $LockPath
	if (-not (Lock-Unreal $LockPath $Owner $StaleMinutes)) { return "잠금 파일을 잡지 못했다(다른 세션이 쓰는 중) — 잠금 $(Get-UnrealLockText $LockPath)" }
	if ($Before -ne "없음") { Write-Host "[문지기] 앞서 있던 잠금으로 지나감(부른 쪽이 잡은 것이거나 낡은 것) — $Before" }
	# 살핀 뒤 잠그기 전에 누가 띄웠을 수 있다 — 잠근 채로 한 번 더 본다
	try { $Refusal = Get-UnrealGateRefusal $MinFreeGb $LockPath } catch { Unlock-Unreal $LockPath $Owner; throw }
	if ($Refusal) { Unlock-Unreal $LockPath $Owner; return $Refusal }
}

# Start-Process 대신 쓴다(인자도 같다). 차례가 올 때까지 기다렸다가 잠금을 잡고 띄운다. 숨은 도우미가 그 언리얼이 끝나기를 기다려 잠금을 푼다 —
# 부른 스크립트가 먼저 죽어도 언리얼이 도는 동안 잠금이 남는다. 언리얼은 끄지 않는다.
# 둘 이상을 함께 띄우는 스크립트는 쓰지 않는다(둘째가 첫째를 기다린다) — Enter-UnrealGate 로 감싼다.
# -BeforeLaunch 는 차례가 온 뒤, 띄우기 바로 앞에 한 번 돈다 — 공용 스크린숏 폴더를 비우거나 「지금부터」 시각을 적는 일처럼 기다리기 전에 하면 남의 그림을 건드리는 것. 변수에 적을 때는 `$script:` 을 붙인다. -TurnMinutes 를 기다려도 차례가 안 오면 종료 코드 3.
function Start-GrimUnreal {
	param(
		[Parameter(Mandatory = $true)][string]$FilePath,
		[string[]]$ArgumentList,
		[string]$WindowStyle = "Normal",
		[switch]$PassThru,
		[switch]$Wait,
		[scriptblock]$BeforeLaunch = {},
		[int]$TurnMinutes = 240,
		[string]$LockPath = "C:\Dev\Grimoire-local\locks\unreal.lock"
	)
	$CallerPreference = $ErrorActionPreference
	$ErrorActionPreference = "Stop" # 살피다 오류가 나면 띄우지 않고 멈춘다
	$Name = Split-Path -Leaf "$($MyInvocation.ScriptName)"
	$MinFreeGb = [double](Get-UnrealMinFreeGb)
	$Until = (Get-Date).AddMinutes($TurnMinutes)
	$Last = ""
	while ($true) {
		$Owner = "$Name PID $PID $(Get-Date -Format s)" # 잡는 순간의 시각
		$Refusal = Request-UnrealTurn $MinFreeGb $LockPath $Owner 30
		if (-not $Refusal) { break }
		$Kind = "$Refusal" -replace "[\d.]+", "" # 메모리 · 시간 숫자만 바뀐 줄은 다시 찍지 않는다
		if ($Kind -ne $Last) { Write-Host "[문지기] 기다림: $Refusal"; $Last = $Kind }
		if ((Get-Date) -gt $Until) { Write-Host "[문지기] 띄우지 않음: $TurnMinutes 분을 기다려도 차례가 안 왔다"; exit 3 }
		Start-Sleep -Seconds 3
	}
	$Launch = @{ FilePath = $FilePath; WindowStyle = $WindowStyle; Wait = $Wait }
	if ($ArgumentList) { $Launch.ArgumentList = $ArgumentList }
	try {
		& { $ErrorActionPreference = $CallerPreference; & $BeforeLaunch } | Out-Null
		$Process = Start-Process @Launch -PassThru
	} catch { Unlock-Unreal $LockPath $Owner; throw }
	if ($Wait) { Unlock-Unreal $LockPath $Owner; if ($PassThru) { $Process }; return } # 이미 끝났다
	$Release = ". '$PSCommandPath'; `$P = Get-Process -Id $($Process.Id) -ErrorAction SilentlyContinue; if (`$P) { `$P.WaitForExit() }; Unlock-Unreal '$LockPath' '$Owner'"
	Start-Process powershell -WindowStyle Hidden -ArgumentList "-NoProfile -ExecutionPolicy Bypass -EncodedCommand $([Convert]::ToBase64String([Text.Encoding]::Unicode.GetBytes($Release)))"
	if ($PassThru) { $Process }
}

# 점검이 도는 동안 1 초마다 PC 의 남은 메모리를 적는다 — 끝날 때 처음 · 최저를 찍으려고.
function Start-UnrealMemoryWatch {
	$Seen = [hashtable]::Synchronized(@{ First = 0; Min = 0; On = $true })
	$Shell = [powershell]::Create().AddScript({
		param($Seen)
		while ($Seen.On) {
			$Free = (Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory / 1MB
			if (-not $Seen.First) { $Seen.First = $Seen.Min = $Free }
			$Seen.Min = [Math]::Min($Seen.Min, $Free)
			Start-Sleep -Seconds 1
		}
	}).AddArgument($Seen)
	$Shell.BeginInvoke() | Out-Null
	@{ Seen = $Seen; Shell = $Shell }
}

function Enter-UnrealGate {
	param(
		[string]$Map = "",
		$MinFreeGb = (Get-UnrealMinFreeGb $Map),
		[string]$LockPath = "C:\Dev\Grimoire-local\locks\unreal.lock",
		[int]$StaleMinutes = 30
	)
	$ErrorActionPreference = "Stop" # 살피다 오류가 나면 지나가지 않고 멈춘다
	$MinFreeGb = [double]$MinFreeGb # 인자 자리에서 바꾸면 잘못 적은 값이 문지기를 건너뛴다
	$Owner = "$(Split-Path -Leaf $MyInvocation.ScriptName) PID $PID $(Get-Date -Format s)"
	$Refusal = Request-UnrealTurn $MinFreeGb $LockPath $Owner $StaleMinutes
	if ($Refusal) {
		"[문지기] 띄우지 않음: $Refusal"
		exit 3
	}
	$script:UnrealGate = @{ LockPath = $LockPath; Owner = $Owner; Since = Get-Date }
	try { $script:UnrealGate.Watch = Start-UnrealMemoryWatch } catch { Exit-UnrealGate; throw }
}

# 이 스크립트가 띄운 프로세스만 끄고(이름으로 끄지 않는다), 다 꺼진 뒤 자기 잠금만 지운다.
function Exit-UnrealGate([object[]]$Started) {
	$Gate = $script:UnrealGate
	if (-not $Gate) { return }
	try {
		# 문을 지난 뒤에 뜬 것만 — 부른 쪽 셸에 남아 있던 같은 이름의 변수를 잡지 않는다
		$Mine = @($Started | Where-Object { $_ -and -not $_.HasExited -and $_.StartTime -ge $Gate.Since })
		$PeakGb = @($Mine | ForEach-Object { $_.Refresh(); [Math]::Round($_.PeakWorkingSet64 / 1GB, 1) })
		foreach ($P in $Mine) { Stop-Process -Id $P.Id -Force -ErrorAction SilentlyContinue }
		foreach ($P in $Mine) { $P.WaitForExit(20000) | Out-Null }
		if ($Gate.Watch) {
			$Seen = $Gate.Watch.Seen
			$Seen.On = $false
			"[문지기] 메모리 — PC 남은 메모리 $([Math]::Round($Seen.First, 1)) → 최저 $([Math]::Round($Seen.Min, 1)) GB · 언리얼 최고 $($PeakGb -join ' + ') GB · $([int]((Get-Date) - $Gate.Since).TotalSeconds) 초"
		}
	} finally {
		Unlock-Unreal $Gate.LockPath $Gate.Owner
		$script:UnrealGate = $null
	}
}
