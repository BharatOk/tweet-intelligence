<#
  Read-only health monitor for the LLM backfill drain.
  Polls Core's /v1/llm/status + /v1/llm/errors, appends one JSON line per run,
  writes a latest-snapshot file, and flags a stall / needs-attention / completion.
  Never touches the archive, Core, or the agy processes.
  Exit codes: 0 OK/needs-attention, 1 drain complete, 2 Core unreachable, 3 stall.
#>
param(
  [string]$Base = 'http://127.0.0.1:3010',
  [int]$StallMinutes = 15
)
$ErrorActionPreference = 'Stop'
$tempDir = Join-Path $env:TEMP 'opencode'
if (-not (Test-Path -LiteralPath $tempDir)) { New-Item -ItemType Directory -Path $tempDir -Force | Out-Null }
$statePath  = Join-Path $tempDir 'backfill-monitor-state.json'
$logPath    = Join-Path $tempDir 'backfill-monitor.jsonl'
$healthPath = Join-Path $tempDir 'BACKFILL-HEALTH.txt'

$now = Get-Date
try {
  $status = (Invoke-RestMethod "$Base/v1/llm/status" -TimeoutSec 30).data
  $errs   = @((Invoke-RestMethod "$Base/v1/llm/errors?limit=5" -TimeoutSec 30).data.items)
} catch {
  $msg = "CORE UNREACHABLE at $Base : $($_.Exception.Message)"
  Add-Content -LiteralPath $logPath -Value (@{ts=$now.ToString('o');verdict='CORE_UNREACHABLE';detail=$msg} | ConvertTo-Json -Compress)
  Set-Content -LiteralPath $healthPath -Value "*** CORE UNREACHABLE ***`n$msg`n$($now.ToString('o'))" -Encoding utf8
  exit 2
}

$boxes       = $status.queue.boxes
$done        = [int]$boxes.done
$pending     = [int]$boxes.pending
$needs       = [int]$boxes.needs_attention
$workerAlive = [bool]$status.worker_alive
$gate        = $status.provider_gate
$paused      = [bool]$gate.paused
$lastErr     = $status.last_error
$jobWorkers  = @(Get-CimInstance Win32_Process -Filter "name='agy.exe'" |
                   Where-Object { $_.CommandLine -match '--model' } |
                   Select-Object ProcessId, @{N='AgeMin';E={[math]::Round(((Get-Date)-$_.CreationDate).TotalMinutes,1)}})
$maxWorkerAge = 0.0
if ($jobWorkers.Count) { $maxWorkerAge = ($jobWorkers | Measure-Object -Property AgeMin -Maximum).Maximum }

# Progress tracking: detect a stall by time since done last increased, not by
# comparing two consecutive samples (a 1.9-min job can span several 5-min ticks).
$doneAtProgress = $done
$lastProgressTs = $now
$prev = $null
if (Test-Path -LiteralPath $statePath) { try { $prev = Get-Content -LiteralPath $statePath -Raw | ConvertFrom-Json } catch {} }
if ($prev) {
  $doneAtProgress = [int]$prev.done_at_last_progress
  $lastProgressTs = [datetime]$prev.last_progress_ts
  if ($done -gt $doneAtProgress) { $doneAtProgress = $done; $lastProgressTs = $now }
}
$sinceProgressMin = [math]::Round(($now - $lastProgressTs).TotalMinutes, 1)

$verdict = 'OK'
$detail  = ''
if ($pending -eq 0) {
  $verdict = 'DRAIN_COMPLETE'
  $detail  = "All boxes done ($done)."
} elseif (-not $workerAlive) {
  $verdict = 'STALL'; $detail = "worker_alive=false with $pending boxes pending."
} elseif ($needs -gt 0) {
  $verdict = 'NEEDS_ATTENTION'; $detail = "$needs row(s) need attention - investigate, not a normal park."
} elseif ($sinceProgressMin -ge $StallMinutes -and $paused) {
  $verdict = 'GATED'
  $detail  = "No progress for $sinceProgressMin min but the provider gate is paused '$($gate.reason)' until $($gate.until) - a visible cooldown, not a silent failure."
} elseif ($sinceProgressMin -ge $StallMinutes) {
  $verdict = 'STALL'
  $detail  = "boxes.done stuck at $done for $sinceProgressMin min (threshold $StallMinutes) with $pending pending, gate open, active job workers=$($jobWorkers.Count), max worker age=$maxWorkerAge min. Silent failure - investigate."
}

$rec = @{
  ts=$now.ToString('o'); verdict=$verdict; done=$done; pending=$pending
  needs_attention=$needs; worker_alive=$workerAlive; gate_paused=$paused
  gate_reason=$gate.reason; last_error_at=$lastErr.at; last_error_status=$lastErr.status
  active_job_workers=$jobWorkers.Count; max_worker_age_min=$maxWorkerAge; since_progress_min=$sinceProgressMin; detail=$detail
}
Add-Content -LiteralPath $logPath -Value ($rec | ConvertTo-Json -Compress)
@{
  ts=$now.ToString('o'); done=$done; done_at_last_progress=$doneAtProgress
  last_progress_ts=$lastProgressTs.ToString('o'); verdict=$verdict
} | ConvertTo-Json | Set-Content -LiteralPath $statePath -Encoding utf8

$head = if ($verdict -in @('STALL','CORE_UNREACHABLE','DRAIN_COMPLETE')) { "*** $verdict ***" } else { "[$verdict]" }
$lines = @(
  $head,
  "as of $($now.ToString('yyyy-MM-dd HH:mm:ss zzz'))",
  "boxes: $done done / $pending pending / $needs needs-attention (no progress for $sinceProgressMin min)",
  "text: short $($status.queue.short_posts.done), long $($status.queue.long_posts.done), threads $($status.queue.threads.done), articles $($status.queue.articles.done)",
  "worker_alive=$workerAlive gate_paused=$paused reason='$($gate.reason)' active_job_workers=$($jobWorkers.Count) max_worker_age_min=$maxWorkerAge",
  "last_error: $($lastErr.at) status=$($lastErr.status) layer=$($lastErr.layer) $($lastErr.message)",
  $detail,
  '--- last 5 errors ---'
) + @($errs | ForEach-Object { "$($_.at) [$($_.status)] $($_.layer) $($_.ref): $($_.message)" })
Set-Content -LiteralPath $healthPath -Value ($lines -join "`n") -Encoding utf8

if ($verdict -eq 'STALL') { exit 3 }
if ($verdict -eq 'DRAIN_COMPLETE') { exit 1 }
exit 0
