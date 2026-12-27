# Rebind editable packages after moving the workspace. Default is read-only.
[CmdletBinding()]
param([switch]$Rebind)
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '..')).Path
$python = Join-Path $root 'CourseControl\.venv\Scripts\python.exe'
$cli = Join-Path $root 'CourseControl\.venv\Scripts\course-control.exe'
Push-Location -LiteralPath $root
try {
    if (!(Test-Path -LiteralPath $python -PathType Leaf)) {
        throw 'Missing CourseControl Python. Restore the locked CourseControl environment first.'
    }
    if ($Rebind) {
        foreach ($project in 'CourseControl','shared/scene_expr','shared/ai_runtime') {
            if (!(Test-Path -LiteralPath (Join-Path $project 'pyproject.toml'))) {throw $project}
        }
        & uv pip install --python $python --offline --no-deps --reinstall -e CourseControl -e shared/scene_expr -e shared/ai_runtime
        if ($LASTEXITCODE) {throw 'Offline editable installation failed. Check the uv build cache.'}
        foreach ($project in 'ModelingStudio','shared/ai_runtime','ContentQA','KnowledgeStudio','ReviewRunner') {
            $target = Join-Path $root "$project\.venv\Scripts\python.exe"
            if (!(Test-Path -LiteralPath $target -PathType Leaf)) {continue}
            $packages = @('-e', $project)
            if ($project -in 'ModelingStudio','ContentQA','ReviewRunner') {
                $packages += @('-e','shared/ai_runtime')
            }
            & uv pip install --python $target --offline --no-deps --reinstall @packages
            if ($LASTEXITCODE) {throw "Failed to rebind $project"}
        }
    }
    & $cli pipeline doctor
    if ($LASTEXITCODE) {throw 'Workspace diagnostics failed. Check local paths and dependencies.'}
} finally {
    Pop-Location
}
