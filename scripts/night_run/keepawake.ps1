Add-Type -Name P -Namespace W -MemberDefinition '[DllImport("kernel32.dll")] public static extern uint SetThreadExecutionState(uint f);'
$flags = [uint32]2147483649   # ES_CONTINUOUS | ES_SYSTEM_REQUIRED: no sleep while this runs
$prev = [W.P]::SetThreadExecutionState($flags)
"keep-awake on, previous state $prev"
Start-Sleep -Seconds 28800
