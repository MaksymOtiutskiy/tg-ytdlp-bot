# Starts the bot hidden at every Windows logon of this user (Task Scheduler, no admin rights needed).
#   powershell -ExecutionPolicy Bypass -File install-autostart.ps1            install / update
#   powershell -ExecutionPolicy Bypass -File install-autostart.ps1 -Remove    remove
param([switch]$Remove)
$name = "tg-ytdlp-bot home"
if ($Remove) { Unregister-ScheduledTask -TaskName $name -Confirm:$false -ErrorAction SilentlyContinue; exit 0 }
$script = Join-Path $PSScriptRoot "start-home.ps1"
$action = New-ScheduledTaskAction -Execute "powershell.exe" -WorkingDirectory $PSScriptRoot `
    -Argument "-NoProfile -WindowStyle Hidden -ExecutionPolicy Bypass -File `"$script`""
$trigger = New-ScheduledTaskTrigger -AtLogOn -User "$env:USERDOMAIN\$env:USERNAME"
$settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries `
    -ExecutionTimeLimit ([TimeSpan]::Zero) -RestartCount 3 -RestartInterval (New-TimeSpan -Minutes 1)
Register-ScheduledTask -TaskName $name -Action $action -Trigger $trigger -Settings $settings -Force | Out-Null
Write-Output "Autostart installed: '$name' runs start-home.ps1 at logon."
