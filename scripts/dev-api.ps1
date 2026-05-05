Set-Location -LiteralPath (Split-Path -Parent $PSScriptRoot)
& 'D:\anaconda\python.exe' -m ai_watch_agent.server --host 127.0.0.1 --port 8765
