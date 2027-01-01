param([string]$SourceRoot, [string]$ExpectedCommit, [switch]$Build, [switch]$RunTests)
$ErrorActionPreference = 'Stop'
if (-not $SourceRoot -or $ExpectedCommit -notmatch '^[0-9a-f]{40}$') { throw 'Provide a separately authorized compatible Agent Web Browser source checkout and exact reviewed commit. No automatic external clone.' }
$SourceRoot = (Resolve-Path -LiteralPath $SourceRoot).Path
$current = (& git -C $SourceRoot rev-parse HEAD).Trim()
if ($LASTEXITCODE -ne 0 -or $current -ne $ExpectedCommit) { throw 'Source revision differs from reviewed commit.' }
Write-Host 'Source identity verified. Public Expedient does not distribute the optional browser provider or its private development patch.'
if ($Build -or $RunTests) { throw 'Use the independently reviewed provider build procedure; this application does not build unreviewed provider source.' }
