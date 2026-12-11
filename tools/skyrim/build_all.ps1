$ErrorActionPreference = "Stop"
$blender = "C:\Users\hdhyd\AppData\Local\Programs\Blender\blender-5.3.0-windows-x64\blender.exe"
$root = "C:\Users\hdhyd\opencode\ludo"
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
