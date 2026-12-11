param([string]$Blender = "")
$ErrorActionPreference = "Stop"
# the repo root is two levels up from this script (tools/skyrim)
$root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)

# blender is not always on PATH: take the first hit from a few usual homes
$blender = $Blender
if (-not $blender) {
    $blender = (Get-Command blender -ErrorAction SilentlyContinue).Source
}
if (-not $blender) {
    $candidates = @()
    foreach ($dir in @("$env:LOCALAPPDATA\Programs\Blender", "$env:ProgramFiles\Blender Foundation")) {
        if (Test-Path $dir) {
            $candidates += Get-ChildItem $dir -Directory | Sort-Object Name -Descending |
                ForEach-Object { Join-Path $_.FullName "blender.exe" }
        }
    }
    $blender = $candidates | Where-Object { Test-Path $_ } | Select-Object -First 1
}
if (-not $blender) {
    throw "blender.exe not found; put it on PATH or run with -Blender <path>"
}
Write-Output "blender: $blender"
Write-Output "root:    $root"
$specs = Get-ChildItem "$root\tools\skyrim\cast\*.json" | Sort-Object Name
New-Item -ItemType Directory -Force "$root\tools\skyrim\logs" | Out-Null
$queue = [System.Collections.Generic.Queue[object]]::new()
foreach ($s in $specs) { $queue.Enqueue($s) }
$done = 0
while ($queue.Count -gt 0) {
    $batch = @()
    while ($batch.Count -lt 4 -and $queue.Count -gt 0) { $batch += $queue.Dequeue() }
    $procs = @()
    foreach ($spec in $batch) {
        $name = $spec.BaseName
        $procs += Start-Process -FilePath $blender -PassThru -NoNewWindow `
            -ArgumentList @("-b", "--factory-startup", "--python-exit-code", "1",
                            "-P", "$root\tools\skyrim\build_actor.py", "--", $spec.FullName) `
            -RedirectStandardOutput "$root\tools\skyrim\logs\$name.log" `
            -RedirectStandardError "$root\tools\skyrim\logs\$name.err"
    }
    foreach ($p in $procs) { $p.WaitForExit() }
    $done += $batch.Count
    Write-Output "batch done, $done of $($specs.Count)"
}
Write-Output "ALL BUILDS DONE"
