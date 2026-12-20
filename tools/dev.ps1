$ErrorActionPreference = 'Stop'
$python = Join-Path $PSScriptRoot '../.venv/Scripts/python.exe'
if (!(Test-Path -LiteralPath $python)) { throw 'Follow docs/build.md to create .venv' }
& $python -X utf8 -E -s "$PSScriptRoot/../tools/dev.py" @args
exit $LASTEXITCODE
