# Restart the home bot and report whether it became the leader (or the last error).
$root = Split-Path $PSScriptRoot -Parent
& "$root\restart-home.ps1"
Start-Sleep 35
Get-Content "$root\logs\home.log" -Tail 300 | Select-String 'is the leader now|Traceback|ERROR' | Select-Object -Last 3
