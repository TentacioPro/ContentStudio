[CmdletBinding()]
param (
    [Parameter(Mandatory)]
    [ValidateNotNullOrEmpty()]
    [string] $Revision,

    [ValidatePattern('^[0-9]+\.[0-9]+\.[0-9]+$')]
    [string] $Version = '0.1.0',

    [ValidateNotNullOrEmpty()]
    [string] $OutputDirectory = 'dist'
)

$ErrorActionPreference = 'Stop'
$repoRoot = Split-Path -Parent $PSScriptRoot
$commit = & git -C $repoRoot rev-parse --verify --end-of-options "$Revision^{commit}"
if ($LASTEXITCODE -ne 0) {
    throw 'Provide a revision that resolves to a commit.'
}

$destination = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($OutputDirectory)
[System.IO.Directory]::CreateDirectory($destination) | Out-Null
$name = "ContentStudio-v$Version"
$archive = Join-Path $destination "$name.zip"
if (Test-Path -LiteralPath $archive) {
    throw "Archive already exists at $archive"
}

$staging = Join-Path $destination ".$name-$([guid]::NewGuid()).tmp"
try {
    & git -C $repoRoot archive --format=zip "--prefix=$name/" "--output=$staging" $commit
    if ($LASTEXITCODE -ne 0) {
        throw "Could not archive commit $commit"
    }
    [System.IO.File]::Move($staging, $archive)
}
finally {
    if (Test-Path -LiteralPath $staging) {
        Remove-Item -LiteralPath $staging
    }
}

Write-Output $archive
