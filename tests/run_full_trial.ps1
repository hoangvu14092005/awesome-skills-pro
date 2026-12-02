param(
    [Parameter(Mandatory)][string]$TrialRoot,
    [Parameter(Mandatory)][string]$CodexExe,
    [Parameter(Mandatory)][string]$Evidence,
    [ValidateSet('engineering','research','hybrid','debt')]
    [string[]]$Cases = @('engineering','research','hybrid','debt')
)
# Windows authenticated trial. The package and installed cache are supplied by check_full_plugin.
$ErrorActionPreference = 'Stop'
$base = (Resolve-Path -LiteralPath $TrialRoot).Path
$evidenceRoot = [IO.Path]::GetFullPath($Evidence)
$package = Join-Path $base 'pkg'
$manifest = Get-Content -Raw -LiteralPath (Join-Path $package 'plugin.json') | ConvertFrom-Json
$originalMarket = 'codex-engineering-research-full'
$name = 'cer-trial-' + [guid]::NewGuid().ToString('N')
$market = Join-Path $base $name
$userCodex = if ($env:CODEX_HOME) { $env:CODEX_HOME } else { Join-Path $env:USERPROFILE '.codex' }
$alias = Join-Path $userCodex "plugins/cache/$name"
$installed = Join-Path $base "home/plugins/cache/$originalMarket"
if (!(Test-Path -LiteralPath (Join-Path $installed "$($manifest.name)/$($manifest.version)/skills/engineering-research/index.json"))) { throw 'Install and verify the candidate first.' }
$metaDir = New-Item -ItemType Directory -Path (Join-Path $market '.agents/plugins') -Force
$definition = Get-Content -Raw -LiteralPath (Join-Path $package '.agents/plugins/marketplace.json') | ConvertFrom-Json
$definition.name = $name
$definition.plugins[0].source.path = './package'
$definition | ConvertTo-Json -Depth 12 | Set-Content -Encoding utf8 (Join-Path $metaDir.FullName 'marketplace.json')
New-Item -ItemType Junction -Path (Join-Path $market 'package') -Target $package | Out-Null
$plugins = 'plugins={"' + $manifest.name + '@' + $name + '"={enabled=true},"' + $manifest.name + '@' + $originalMarket + '"={enabled=false}}'
$markets = 'marketplaces={' + $name + '={source_type="local",source="' + $market.Replace('\','/') + '"}}'
New-Item -ItemType Junction -Path $alias -Target $installed | Out-Null
try {
    $failed = @()
    foreach ($mode in $Cases) {
        python -B (Join-Path $PSScriptRoot 'run_full_live.py') $mode --codex $CodexExe --config $plugins --config $markets --work (Join-Path $base "$name-$mode") --evidence (Join-Path $evidenceRoot "$mode.json")
        if ($LASTEXITCODE) { $failed += $mode }
    }
    if ($failed.Count) { throw "Acceptance incomplete: $failed" }
} finally {
    $link = Get-Item -LiteralPath $alias
    if ($link.LinkType -eq 'Junction' -and $link.Target -eq $installed) { [IO.Directory]::Delete($alias) }
}
