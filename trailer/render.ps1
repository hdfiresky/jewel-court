# Render the trailer with Godot's Movie Maker at 1920x1080 / 24 fps.
#
#   pwsh trailer/render.ps1                  # the whole reel
#   pwsh trailer/render.ps1 -Only reveal     # one shot, for review
#
# The project itself stays at 1600x900 for play; the viewport is widened here and
# put back afterwards, even if the render fails.

param(
    [string]$Only = "",
    [string]$Out = "trailer/out/reel.avi"
)

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$project = Join-Path $root "project.godot"
$backup = Get-Content $project -Raw

# The winget shim detaches, so PowerShell would restore project.godot before Godot
# has read it. Use the real console binary instead.
$godot = Get-ChildItem (Join-Path $env:LOCALAPPDATA "Microsoft/WinGet/Packages") `
    -Recurse -Filter "Godot*_console.exe" -ErrorAction SilentlyContinue |
    Select-Object -First 1 -ExpandProperty FullName
if (-not $godot) { $godot = (Get-Command godot).Source }

try {
    $patched = $backup `
        -replace 'viewport_width=1600', 'viewport_width=1920' `
        -replace 'viewport_height=900', 'viewport_height=1080' `
        -replace 'window_width_override=1600', 'window_width_override=1920' `
        -replace 'window_height_override=900', 'window_height_override=1080'
    Set-Content -Path $project -Value $patched -NoNewline

    # A hard frame cap: if the director fails to run, movie mode would otherwise
    # record an idle game until the disk fills.
    $story = Get-Content (Join-Path $root "trailer/story.json") -Raw | ConvertFrom-Json
    $seconds = 0.0
    foreach ($shot in $story.shots) {
        if ($Only -eq "" -or $shot.id -eq $Only) { $seconds += [double]$shot.dur }
    }
    $frames = [int]($seconds * 24) + 240

    $movie = Join-Path $root $Out
    New-Item -ItemType Directory -Force (Split-Path $movie) | Out-Null
    $godotArgs = @("--path", $root, "--fixed-fps", "24", "--write-movie", $movie,
                   "--quit-after", "$frames", "res://trailer/studio.tscn")
    if ($Only -ne "") {
        $godotArgs += @("--", "--only=$Only")
    }
    Write-Host "rendering '$Only' at 1920x1080 24 fps, max $frames frames -> $movie"

    $log = Join-Path $root "trailer/out/render.log"
    $proc = Start-Process -FilePath $godot -ArgumentList $godotArgs -Wait -PassThru `
        -NoNewWindow -RedirectStandardOutput $log -RedirectStandardError "$log.err"
    Get-Content $log -ErrorAction SilentlyContinue |
        Select-String -Pattern "Movie Maker|Done recording|SCRIPT ERROR|Parse Error" |
        ForEach-Object { Write-Host $_ }
    if ($proc.ExitCode -ne 0) { throw "godot exited $($proc.ExitCode)" }
}
finally {
    Set-Content -Path $project -Value $backup -NoNewline
    Write-Host "project.godot restored"
}
