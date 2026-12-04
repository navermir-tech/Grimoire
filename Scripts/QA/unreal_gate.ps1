# 언리얼 띄우기 문지기 — 2 인 점검(net_check*.ps1)이 언리얼 둘을 띄우기 직전에 부른다(Q383, docs/dev/qa.md 「언리얼 문지기」).
# 이 PC 는 램 31 GB 라 언리얼은 PC 전체에서 한 번에 하나다. 다른 언리얼이 없고, 남은 메모리가 문턱 이상이고, 잠금 파일을 잡았을 때만 지나간다.
# 아니면 이유를 찍고 종료 코드 3 으로 끝난다(아무것도 띄우지 않음 — 점검 실패가 아니다).
#
#   . "$PSScriptRoot\..\QA\unreal_gate.ps1"
#   Enter-UnrealGate -Map $Map
#   try { $Server = Start-Process ...; $Client = Start-Process ... } finally { Exit-UnrealGate $Client, $Server }
#
# 문턱(GB)은 Enter-UnrealGate 한 곳: 화면 없이 L_M1_Sandbox 를 여는 점검만 10, 나머지와 -Map 을 안 넘긴 것은 12(Q390). 한 번만 바꾸려면 환경 변수 GRIM_UNREAL_MIN_FREE_GB 나 -MinFreeGb.
# 점으로 불러 쓰므로 함수 밖에 변수를 두지 않는다 — 부른 스크립트의 변수를 덮는다.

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
		$MinFreeGb = $(if ($env:GRIM_UNREAL_MIN_FREE_GB) { $env:GRIM_UNREAL_MIN_FREE_GB } elseif ($Map -match '(^|/)L_M1_Sandbox$') { 10 } else { 12 }),
		[string]$LockPath = "C:\Dev\Grimoire-local\locks\unreal.lock",
		[int]$StaleMinutes = 30
	)
	$ErrorActionPreference = "Stop" # 살피다 오류가 나면 지나가지 않고 멈춘다
	$MinFreeGb = [double]$MinFreeGb # 인자 자리에서 바꾸면 잘못 적은 값이 문지기를 건너뛴다
	$Refusal = Get-UnrealGateRefusal $MinFreeGb $LockPath
	if (-not $Refusal) {
		New-Item -ItemType Directory -Force (Split-Path -Parent $LockPath) | Out-Null
		$Owner = "$(Split-Path -Leaf $MyInvocation.ScriptName) PID $PID $(Get-Date -Format s)"
		$Before = Get-UnrealLockText $LockPath
		if (Lock-Unreal $LockPath $Owner $StaleMinutes) {
			$script:UnrealGate = @{ LockPath = $LockPath; Owner = $Owner; Since = Get-Date }
			if ($Before -ne "없음") { "[문지기] 남아 있던 잠금 대신 잡음 — $Before" }
		} else {
			$Refusal = "잠금 파일을 잡지 못했다(다른 세션이 쓰는 중) — 잠금 $(Get-UnrealLockText $LockPath)"
		}
		# 살핀 뒤 잠그기 전에 누가 띄웠을 수 있다 — 잠근 채로 한 번 더 본다
		if (-not $Refusal) {
			try {
				$Refusal = Get-UnrealGateRefusal $MinFreeGb $LockPath
				if ($Refusal) { Exit-UnrealGate } else { $script:UnrealGate.Watch = Start-UnrealMemoryWatch }
			} catch { Exit-UnrealGate; throw }
		}
	}
	if ($Refusal) {
		"[문지기] 띄우지 않음: $Refusal"
		exit 3
	}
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
