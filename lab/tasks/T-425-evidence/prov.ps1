param(
    [string]$Dist = "dist",
    [string]$Label = "daily",
    [string]$RepoRoot = ""
)
# T-425: build provenance — ONLY reads git, NEVER runs add/commit/push/pull.
# Writes BUILD_INFO.txt + SOURCE_MANIFEST.json + SOURCE.tar.gz into $Dist.
# Refuses (exit 1) on dirty tree: a release archive must correspond to a clean commit.
$ErrorActionPreference = "Stop"
if (-not $RepoRoot) { $RepoRoot = Join-Path $PSScriptRoot ".." }
$git = { param([string[]]$a) $out = & git -C $RepoRoot @a 2>$null; if ($LASTEXITCODE -ne 0) { throw ("git " + ($a -join " ") + " failed rc=$LASTEXITCODE") }; return ($out -join "`n").Trim() }
$headFull = & $git @("rev-parse","HEAD")
$headShort = & $git @("rev-parse","--short","HEAD")
$branch = & $git @("rev-parse","--abbrev-ref","HEAD")
$dirtyLines = @(& git -C $RepoRoot status --porcelain)
$dirtyLines = @($dirtyLines | Where-Object { $_ -and $_.Trim() -ne "" })
$dirty = ($dirtyLines.Count -gt 0)
$rustc = (& rustc --version) -join " "
$cargo = (& cargo --version) -join " "
if ($dirty) {
    Write-Error ("dirty worktree at build: " + ($dirtyLines -join "; "))
    exit 1
}
New-Item -ItemType Directory -Force -Path $Dist | Out-Null
# source tarball: tracked files only from HEAD (exact committed source, not worktree)
$tar = Join-Path $Dist "SOURCE.tar.gz"
if (Test-Path -LiteralPath $tar) { Remove-Item -LiteralPath $tar -Force }
& git -C $RepoRoot archive --format=tar.gz -o $tar HEAD
if ($LASTEXITCODE -ne 0) { throw "git archive failed" }
$tarSha = (Get-FileHash -LiteralPath $tar -Algorithm SHA256).Hash.ToLower()
$manifest = [ordered]@{
    schema = "herness.provenance.v1"
    label = $Label
    ref = $branch
    commit = $headFull
    commit_short = $headShort
    dirty = $dirty
    dirty_files = $dirtyLines
    rustc = $rustc
    cargo = $cargo
    source_archive = "SOURCE.tar.gz"
    source_sha256 = $tarSha
    built_at_utc = (Get-Date).ToUniversalTime().ToString("yyyy-MM-ddTHH:mm:ssZ")
}
$manifestPath = Join-Path $Dist "SOURCE_MANIFEST.json"
$manifest | ConvertTo-Json -Depth 5 | Set-Content -Path $manifestPath -Encoding utf8
$info = @(
    "herness-ui $Label build",
    "commit: $headFull",
    "ref: $branch",
    "dirty: $dirty",
    "built: $($manifest.built_at_utc)",
    "rustc: $rustc",
    "cargo: $cargo",
    "source: SOURCE.tar.gz sha256 $tarSha",
    "manifest: SOURCE_MANIFEST.json"
)
$info | Set-Content -Path (Join-Path $Dist "BUILD_INFO.txt") -Encoding utf8
Write-Output ("PROVENANCE: ref=$branch commit=$headShort dirty=$dirty source=$tarSha")
