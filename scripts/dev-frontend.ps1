Set-Location -LiteralPath (Join-Path (Split-Path -Parent $PSScriptRoot) 'frontend')
& 'C:\Program Files\nodejs\npm.ps1' run dev -- --host 127.0.0.1 --port 5173
