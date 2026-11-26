# Keeps Windows awake while AI Royale matches/exports run. No power settings are changed;
# sleep returns to normal as soon as this process exits.
$sig = '[DllImport("kernel32.dll", SetLastError = true)] public static extern uint SetThreadExecutionState(uint esFlags);'
Add-Type -MemberDefinition $sig -Name Power -Namespace Win32
[System.IO.File]::WriteAllText((Join-Path $PSScriptRoot 'keep-awake.pid'), $PID)
# ES_CONTINUOUS (0x80000000) | ES_SYSTEM_REQUIRED (0x1) | ES_DISPLAY_REQUIRED (0x2)
while ($true) {
  [Win32.Power]::SetThreadExecutionState(0x80000003) | Out-Null
  Start-Sleep -Seconds 30
}
