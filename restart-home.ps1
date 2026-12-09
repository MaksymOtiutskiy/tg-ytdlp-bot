# Manual control of the bot on this PC (the copy started by start-home.ps1 / autostart).
#   powershell -ExecutionPolicy Bypass -File restart-home.ps1          restart (or start, if not running)
#   powershell -ExecutionPolicy Bypass -File restart-home.ps1 -Stop    stop
#   powershell -ExecutionPolicy Bypass -File restart-home.ps1 -Status  is it running?
param([switch]$Stop, [switch]$Status)
$root = $PSScriptRoot
$name = "tg-ytdlp-bot home"

function Get-BotProcesses {
    Get-CimInstance Win32_Process | Where-Object {
        ($_.Name -eq "powershell.exe" -and $_.ProcessId -ne $PID -and $_.CommandLine -match '[\\/ "]start-home\.ps1') -or
        ($_.Name -eq "python.exe" -and $_.CommandLine -like "*magic.py*" -and $_.ExecutablePath -like "$root*")
    }
}

$running = @(Get-BotProcesses)
if ($Status) {
    if ($running) { $running | ForEach-Object { "{0,-15} {1}" -f $_.Name, $_.ProcessId } } else { "not running" }
    exit 0
}

# The loop first, so it does not start the bot again; then the bot itself
$running | Sort-Object { $_.Name -ne "powershell.exe" } | ForEach-Object {
    Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue
}
if ($running) { "stopped" ; Start-Sleep 2 }
if ($Stop) { exit 0 }

if (Get-ScheduledTask -TaskName $name -ErrorAction SilentlyContinue) {
    Start-ScheduledTask -TaskName $name
} else {
    Start-Process powershell.exe -WindowStyle Hidden -WorkingDirectory $root `
        -ArgumentList "-NoProfile -ExecutionPolicy Bypass -File `"$root\start-home.ps1`""
}
"started, log: $root\logs\home.log"
