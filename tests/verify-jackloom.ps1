[CmdletBinding()]
param()

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

$repositoryRoot = Split-Path -Parent $PSScriptRoot

function Assert-True {
    param(
        [Parameter(Mandatory)]
        [bool]$Condition,

        [Parameter(Mandatory)]
        [string]$Message
    )

    if (-not $Condition) {
        throw "Assertion failed: $Message"
    }
}

function Get-Text {
    param([Parameter(Mandatory)][string]$RelativePath)

    return Get-Content -Raw -LiteralPath (Join-Path $repositoryRoot $RelativePath)
}

$skillPath = Join-Path $repositoryRoot '.agents/skills/jackloom/SKILL.md'
$legacySkillPath = Join-Path $repositoryRoot '.agents/skills/astra-orchestrator/SKILL.md'

Assert-True (Test-Path -LiteralPath $skillPath -PathType Leaf) 'JackLoom skill must exist.'
Assert-True (-not (Test-Path -LiteralPath $legacySkillPath)) 'Legacy Astra skill must not remain in the source package.'

$skill = Get-Content -Raw -LiteralPath $skillPath
Assert-True ($skill -match '(?m)^name:\s*jackloom\s*$') 'Skill frontmatter must expose $jackloom.'
Assert-True ($skill -match 'Mode:\s*auto\s*\|\s*solo\s*\|\s*analyze\s*\|\s*fast\s*\|\s*vertical\s*\|\s*parallel') 'Skill must document all six modes.'
Assert-True ($skill -match 'Routing Card') 'Skill must define the Scout output contract.'

Assert-True ($skill.Contains('Start with zero subagents')) 'Default routing must start without delegates.'
Assert-True ($skill.Contains('for the entire task')) 'Explicit Solo must cover the entire task.'
Assert-True ($skill.Contains('Root prepares the Routing Card directly')) 'Analysis must not force a Scout.'
Assert-True ($skill.Contains('require independent read-only Astra review')) 'High-risk review must be retained.'
Assert-True ($skill.Contains('SPECIFY -> PLAN -> TASKS -> IMPLEMENT')) 'Solo must respect approval stages.'

$agents = Get-Text 'AGENTS.md'
Assert-True ($agents.Contains('Start with zero subagents')) 'Project instructions must default to Solo.'
Assert-True ($agents -match 'jackloom') 'Project instructions must reference JackLoom.'
Assert-True (Test-Path -LiteralPath (Join-Path $repositoryRoot 'tests/verify-jackloom-installer.sh') -PathType Leaf) 'A POSIX installer integration test must be present.'

foreach ($installer in @('setup.ps1', 'setup.sh')) {
    $content = Get-Text $installer
    Assert-True ($content -match 'jackloom') "$installer must install or report the JackLoom migration."
    Assert-True ($content -match 'astra-orchestrator') "$installer must detect the legacy skill for an opt-in migration."
}

$tokens = $null
$parseErrors = $null
[System.Management.Automation.Language.Parser]::ParseFile(
    (Join-Path $repositoryRoot 'setup.ps1'),
    [ref]$tokens,
    [ref]$parseErrors
) | Out-Null
Assert-True ($parseErrors.Count -eq 0) 'setup.ps1 must parse without syntax errors.'

Write-Output 'JackLoom static checks passed.'
