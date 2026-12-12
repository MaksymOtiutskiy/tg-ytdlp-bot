# Run a Python script from stdin with .env.local loaded, from the repo root, without log noise.
#   @'
#   print("hi")
#   '@ | .\dev\py.ps1
$root = Split-Path $PSScriptRoot -Parent
Set-Location $root
$env:PYTHONIOENCODING = 'utf-8'
if (Test-Path .env.local) {
    Get-Content .env.local | Where-Object { $_ -match '^\s*[A-Za-z_]+=' } | ForEach-Object {
        $k, $v = $_ -split '=', 2
        [Environment]::SetEnvironmentVariable($k.Trim(), $v.Trim().Trim('"'))
    }
}
$input | & "$root\.venv\Scripts\python.exe" - 2>&1 | Select-String -NotMatch 'Watchdog|httpx|HTTP Request'
