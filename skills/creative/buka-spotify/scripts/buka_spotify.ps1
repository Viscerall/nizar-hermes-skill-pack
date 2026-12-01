# buka_spotify.ps1 - open Spotify (Store app) and recover it to a loaded state.
# Handles: black window, "Reload" error page, no process.
# Prints one JSON object; exit 0 only when content is verified.
param(
    [switch]$Verbose,
    [int]$MaxRestarts = 2,
    [int]$MaxReloads = 2,
    [int]$WaitSeconds = 40,
    [int]$WarmSeconds = 60
)

$ErrorActionPreference = "Continue"
Add-Type -AssemblyName UIAutomationClient
Add-Type -AssemblyName UIAutomationTypes

$PackageFamily = "SpotifyAB.SpotifyMusic_zpdnekdrzrea0!Spotify"
$ReloadNames = @('Reload page', 'Reload page.', 'Reload', 'Muat ulang halaman',
                 'Muat ulang', 'Muat Ulang', 'Refresh', 'Coba lagi', 'Try again')
# Text that only appears on Spotify's WebView2 error page.
$ErrorTexts = @('Something went wrong', 'Try reloading the page',
                'Ada yang salah', 'Coba muat ulang halaman')
$ContentSignals = @('Home', 'Search', 'Browse', 'Beranda', 'Telusuri')

$script:log = New-Object System.Collections.ArrayList

function Say([string]$msg) {
    if ($Verbose) { [Console]::Error.WriteLine("[buka-spotify] $msg") }
    [void]$script:log.Add($msg)
}

function Get-SpotifyProcs {
    Get-Process Spotify -ErrorAction SilentlyContinue
}

function Start-Spotify {
    Say "launching $PackageFamily"
    try {
        Start-Process ("shell:AppsFolder\" + $PackageFamily)
        return $true
    } catch {
        Say ("launch failed: " + $_.Exception.Message)
        return $false
    }
}

function Stop-Spotify {
    Say "killing all Spotify.exe"
    Get-Process Spotify -ErrorAction SilentlyContinue | Stop-Process -Force -ErrorAction SilentlyContinue
    Start-Sleep -Seconds 3
}

function Get-SpotifyWindow {
    $root = [System.Windows.Automation.AutomationElement]::RootElement
    $children = $root.FindAll(
        [System.Windows.Automation.TreeScope]::Children,
        [System.Windows.Automation.Condition]::TrueCondition
    )
    $procs = Get-SpotifyProcs
    if (-not $procs) { return $null }
    $ids = @($procs | ForEach-Object { $_.Id })

    # prefer a window literally named Spotify, else any owned by a Spotify pid
    $fallback = $null
    foreach ($w in $children) {
        try {
            $n = $w.Current.Name
            if (-not $n) { continue }
            if ($n -eq 'Spotify') { return $w }
            if ($ids -contains $w.Current.ProcessId -and -not $fallback) { $fallback = $w }
        } catch { }
    }
    return $fallback
}

function Wait-SpotifyWindow([int]$seconds) {
    $deadline = (Get-Date).AddSeconds($seconds)
    while ((Get-Date) -lt $deadline) {
        $w = Get-SpotifyWindow
        if ($w) { return $w }
        Start-Sleep -Milliseconds 800
    }
    return $null
}

function Get-WindowControls($win) {
    $result = @{ buttons = @(); texts = @() }
    if (-not $win) { return $result }
    foreach ($type in @('Button', 'Text')) {
        $ct = if ($type -eq 'Button') {
            [System.Windows.Automation.ControlType]::Button
        } else {
            [System.Windows.Automation.ControlType]::Text
        }
        $cond = New-Object System.Windows.Automation.PropertyCondition(
            [System.Windows.Automation.AutomationElement]::ControlTypeProperty, $ct)
        try {
            $found = $win.FindAll([System.Windows.Automation.TreeScope]::Descendants, $cond)
            foreach ($e in $found) {
                try {
                    $n = $e.Current.Name
                    if ($n) {
                        if ($type -eq 'Button') { $result.buttons += $n } else { $result.texts += $n }
                    }
                } catch { }
            }
        } catch { }
    }
    return $result
}

function Test-Loaded($win) {
    $c = Get-WindowControls $win
    $hasSignal = $false
    foreach ($s in $ContentSignals) {
        if ($c.buttons -contains $s) { $hasSignal = $true; break }
    }

    # "Reload page" is the WebView2 error page button. Match exactly or as a
    # substring: Spotify has shipped it as both "Reload" and "Reload page".
    $hasReload = $false
    foreach ($b in $c.buttons) {
        foreach ($r in $ReloadNames) {
            if ($b -eq $r -or $b -like "*$r*") { $hasReload = $true; break }
        }
        if ($hasReload) { break }
    }

    $hasErrorText = $false
    foreach ($t in $c.texts) {
        foreach ($e in $ErrorTexts) {
            if ($t -like "*$e*") { $hasErrorText = $true; break }
        }
        if ($hasErrorText) { break }
    }

    # An error page is NOT a black window: it renders text and a button.
    $isErrorPage = ($hasReload -or $hasErrorText)

    # Three distinct states, not two:
    #   loaded  - content signals present, no error
    #   error   - error page rendered
    #   warming - window exists but has no signals and no error yet. A cold
    #             WebView2 start looks exactly like this for ~20-60s, so it
    #             must NOT be treated as a black window.
    return @{
        loaded    = ($hasSignal -and -not $isErrorPage)
        black     = ((-not $hasSignal) -and (-not $isErrorPage))
        hasReload = $isErrorPage
        warming   = ((-not $hasSignal) -and (-not $isErrorPage))
        controls  = $c
    }
}

# Poll until Spotify reaches loaded or error. Returns the last state seen.
# A window that stays "warming" for the whole budget is reported as black.
function Wait-Settled($win, [int]$seconds) {
    $deadline = (Get-Date).AddSeconds($seconds)
    $last = Test-Loaded $win
    while ((Get-Date) -lt $deadline) {
        $w = Get-SpotifyWindow
        if (-not $w) { Start-Sleep -Milliseconds 800; continue }
        $last = Test-Loaded $w
        if ($last.loaded -or $last.hasReload) { return $last }
        Start-Sleep -Seconds 2
    }
    return $last
}

function Invoke-ReloadButton($win) {
    $cond = New-Object System.Windows.Automation.PropertyCondition(
        [System.Windows.Automation.AutomationElement]::ControlTypeProperty,
        [System.Windows.Automation.ControlType]::Button)
    $btns = $win.FindAll([System.Windows.Automation.TreeScope]::Descendants, $cond)
    foreach ($b in $btns) {
        try {
            $n = $b.Current.Name
            foreach ($r in $ReloadNames) {
                if ($n -eq $r -or $n -like "*$r*") {
                    Say "invoking Reload button '$n'"
                    $pat = $b.GetCurrentPattern([System.Windows.Automation.InvokePattern]::Pattern)
                    $pat.Invoke()
                    return $true
                }
            }
        } catch { }
    }
    return $false
}

function Wait-Loaded($win, [int]$seconds) {
    $deadline = (Get-Date).AddSeconds($seconds)
    while ((Get-Date) -lt $deadline) {
        $w = Get-SpotifyWindow
        if ($w) {
            $st = Test-Loaded $w
            if ($st.loaded) { return $st }
        }
        Start-Sleep -Seconds 2
    }
    return $null
}

# ----------------------------------------------------------------- main flow

$restarts = 0
$reloads = 0

if (-not (Get-SpotifyProcs)) {
    Say "no Spotify process; starting"
    if (-not (Start-Spotify)) {
        Write-Output (@{ ok = $false; phase = "no_process"; restarts = 0; reloadClicked = $false } | ConvertTo-Json -Compress)
        exit 1
    }
} else {
    Say "Spotify already running"
}

$win = Wait-SpotifyWindow $WaitSeconds
if (-not $win) {
    Say "no window after $WaitSeconds s; restarting"
    Stop-Spotify
    Start-Spotify | Out-Null
    $restarts++
    $win = Wait-SpotifyWindow $WaitSeconds
}
if (-not $win) {
    Write-Output (@{ ok = $false; phase = "no_window"; restarts = $restarts; reloadClicked = $false } | ConvertTo-Json -Compress)
    exit 1
}

# black-window loop
$state = Wait-Settled $win $WarmSeconds
while ($state.black -and $restarts -lt $MaxRestarts) {
    Say "window still empty after $WarmSeconds s of warmup; restart $($restarts + 1)/$MaxRestarts"
    Stop-Spotify
    Start-Spotify | Out-Null
    $restarts++
    $win = Wait-SpotifyWindow $WaitSeconds
    if (-not $win) { break }
    $state = Wait-Settled $win $WarmSeconds
}

if (-not $win) {
    Write-Output (@{ ok = $false; phase = "no_window_after_restart"; restarts = $restarts; reloadClicked = $false } | ConvertTo-Json -Compress)
    exit 1
}
if ($state.black) {
    Write-Output (@{ ok = $false; phase = "still_empty_n_times"; restarts = $restarts; reloadClicked = ($reloads -gt 0) } | ConvertTo-Json -Compress)
    exit 1
}

# reload loop
while ($state.hasReload -and $reloads -lt $MaxReloads) {
    Say "reload page detected; clicking Reload $($reloads + 1)/$MaxReloads"
    if (-not (Invoke-ReloadButton $win)) { Say "reload button vanished before click" }
    $reloads++
    Start-Sleep -Seconds 5
    $loadedState = Wait-Loaded $win 30
    if ($loadedState) { $state = $loadedState; break }
    $win = Get-SpotifyWindow
    if (-not $win) { break }
    $state = Test-Loaded $win
}

if (-not $win) {
    Write-Output (@{ ok = $false; phase = "no_window_after_reload"; restarts = $restarts; reloadClicked = ($reloads -gt 0) } | ConvertTo-Json -Compress)
    exit 1
}
if ($state.hasReload) {
    Write-Output (@{ ok = $false; phase = "reload_stuck"; restarts = $restarts; reloadClicked = ($reloads -gt 0) } | ConvertTo-Json -Compress)
    exit 1
}

# final verification
$final = Test-Loaded $win
$title = ""
try { $title = $win.Current.Name } catch { }
$signals = @()
foreach ($s in $ContentSignals) {
    if ($final.controls.buttons -contains $s) { $signals += $s }
}

if ($final.loaded) {
    Say "verified: content loaded"
    @{
        ok            = $true
        phase         = "loaded"
        restarts      = $restarts
        reloadClicked = ($reloads -gt 0)
        windowTitle   = $title
        signals       = $signals
    } | ConvertTo-Json -Compress
    exit 0
}

@{
    ok            = $false
    phase         = "unverified"
    restarts      = $restarts
    reloadClicked = ($reloads -gt 0)
    windowTitle   = $title
    signals       = $signals
} | ConvertTo-Json -Compress
exit 1
