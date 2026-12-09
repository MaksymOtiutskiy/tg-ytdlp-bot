# Runs the bot on this Windows PC without Docker (primary; Render stays standby).
# Settings come from .env.local (git-ignored). Restarts the bot if it exits.
#   powershell -ExecutionPolicy Bypass -File start-home.ps1
#   install-autostart.ps1 starts it hidden at every Windows logon.
$ErrorActionPreference = "Continue"
Set-Location $PSScriptRoot

# One copy only: autostart at logon and a manual start must not run two bots
$mutex = New-Object Threading.Mutex($false, "tg-ytdlp-bot-home")
if (-not $mutex.WaitOne(0)) { exit 0 }

foreach ($line in Get-Content ".env.local" -Encoding UTF8) {  # UTF8: Cyrillic names would arrive garbled
    if ($line -match '^\s*([A-Za-z_][A-Za-z0-9_]*)\s*=(.*)$') {
        [Environment]::SetEnvironmentVariable($Matches[1], $Matches[2].Trim().Trim('"'), "Process")
    }
}
[Console]::OutputEncoding = [Text.UTF8Encoding]::new()  # Cyrillic in logs\home.log
$env:PYTHONUNBUFFERED = "1"
$env:PYTHONIOENCODING = "utf-8"
if (Test-Path "google_service_account.json") {
    $env:GOOGLE_SERVICE_ACCOUNT_FILE = (Resolve-Path "google_service_account.json").Path
}

# ffmpeg from winget, if it is not on PATH yet
if (-not (Get-Command ffmpeg -ErrorAction SilentlyContinue)) {
    $ff = Get-ChildItem "$env:LOCALAPPDATA\Microsoft\WinGet\Packages" -Recurse -Filter ffmpeg.exe -ErrorAction SilentlyContinue | Select-Object -First 1
    if ($ff) { $env:PATH = "$($ff.DirectoryName);$env:PATH" }
}

$py = Join-Path $PSScriptRoot ".venv\Scripts\python.exe"
New-Item -ItemType Directory -Force logs | Out-Null
$log = Join-Path $PSScriptRoot "logs\home.log"

function Write-HomeLog($text) { [IO.File]::AppendAllText($log, "[$(Get-Date -Format s)] $text`r`n") }

# cmd writes Python's UTF-8 output to the log byte for byte (PowerShell 5 would re-encode it)
cmd /c "`"$py`" -m HELPERS.state_store restore >> `"$log`" 2>&1"
cmd /c "`"$py`" -m HELPERS.agent_sandbox >> `"$log`" 2>&1"  # agent sandbox runtime, once
while ($true) {
    Write-HomeLog "starting bot"
    cmd /c "`"$py`" magic.py >> `"$log`" 2>&1"
    Write-HomeLog "bot exited ($LASTEXITCODE), restart in 15 s"
    Start-Sleep 15
}
