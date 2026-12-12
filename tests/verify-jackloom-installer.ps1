[CmdletBinding()]
param()

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

$repositoryRoot = Split-Path -Parent $PSScriptRoot
$setupScript = Join-Path $repositoryRoot 'setup.ps1'
$testRoot = Join-Path ([IO.Path]::GetTempPath()) ("jackloom-installer-test-" + [Guid]::NewGuid().ToString('N'))

function Assert-True {
    param([bool]$Condition, [string]$Message)
    if (-not $Condition) {
        throw "Assertion failed: $Message"
    }
}

function Invoke-Setup {
    param(
        [Parameter(Mandatory)][string]$Target,
        [Parameter(Mandatory)][AllowEmptyString()][string[]]$Responses
    )

    $startInfo = [Diagnostics.ProcessStartInfo]::new()
    $startInfo.FileName = 'powershell.exe'
    $startInfo.Arguments = "-NoProfile -ExecutionPolicy Bypass -File `"$setupScript`""
    $startInfo.WorkingDirectory = $repositoryRoot
    $startInfo.UseShellExecute = $false
    $startInfo.RedirectStandardInput = $true
    $startInfo.RedirectStandardOutput = $true
    $startInfo.RedirectStandardError = $true

    $process = [Diagnostics.Process]::new()
    $process.StartInfo = $startInfo
    [void]$process.Start()
    foreach ($response in $Responses) {
        $process.StandardInput.WriteLine($response)
    }
    $process.StandardInput.Close()
    $stdout = $process.StandardOutput.ReadToEnd()
    $stderr = $process.StandardError.ReadToEnd()
    $process.WaitForExit()

    if ($process.ExitCode -ne 0) {
        throw "setup.ps1 failed with exit $($process.ExitCode): $stdout $stderr"
    }
    return "$stdout$stderr"
}

try {
    $target = Join-Path $testRoot 'target-project'
    New-Item -ItemType Directory -Path $target -Force | Out-Null

    $firstRun = Invoke-Setup -Target $target -Responses @($target, '', '', '', '')
    Assert-True ($firstRun -match 'JackLoom skill installed') 'Fresh install must report JackLoom.'
    Assert-True (Test-Path -LiteralPath (Join-Path $target '.agents/skills/jackloom/SKILL.md')) 'Fresh install must add JackLoom.'
    Assert-True (-not (Test-Path -LiteralPath (Join-Path $target '.agents/skills/astra-orchestrator'))) 'Fresh install must not add the legacy skill.'

    foreach ($file in @('config.toml', 'agents/worker.toml', 'agents/reviewer.toml', 'jackloom.py')) {
        $expected = Get-FileHash -LiteralPath (Join-Path $repositoryRoot ".codex/$file")
        $actual = Get-FileHash -LiteralPath (Join-Path $target ".codex/$file")
        Assert-True ($actual.Hash -eq $expected.Hash) "Unexpected installed profile file $file."
    }

    $legacyPath = Join-Path $target '.agents/skills/astra-orchestrator'
    New-Item -ItemType Directory -Path $legacyPath -Force | Out-Null
    Set-Content -LiteralPath (Join-Path $legacyPath 'SKILL.md') -Value 'local legacy content' -NoNewline

    $keepRun = Invoke-Setup -Target $target -Responses @($target, '', 'n', '', 'y', 'n', '')
    Assert-True ($keepRun -match 'Legacy skill kept') 'Default migration response must preserve the legacy skill.'
    Assert-True (Test-Path -LiteralPath $legacyPath) 'Legacy directory must remain after the default response.'

    $removeRun = Invoke-Setup -Target $target -Responses @($target, '', 'n', '', 'y', 'n', 'y')
    Assert-True ($removeRun -match 'Removed legacy astra-orchestrator skill') 'Explicit migration confirmation must remove the legacy skill.'
    Assert-True (-not (Test-Path -LiteralPath $legacyPath)) 'Legacy directory must be removed only after explicit confirmation.'

    Write-Output 'JackLoom PowerShell installer checks passed.'
}
finally {
    if (Test-Path -LiteralPath $testRoot) {
        Remove-Item -LiteralPath $testRoot -Recurse -Force
    }
}
