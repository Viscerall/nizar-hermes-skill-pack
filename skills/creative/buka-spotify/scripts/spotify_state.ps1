# spotify_state.ps1 - read-only probe of the Spotify window via UI Automation.
# Prints JSON: window info, all button names, all text names. Changes nothing.
param([switch]$Full)

Add-Type -AssemblyName UIAutomationClient
Add-Type -AssemblyName UIAutomationTypes

$out = @{
    processes   = @()
    windowFound = $false
    windowName  = ""
    processId   = 0
    class       = ""
    offscreen   = $false
    buttons     = @()
    texts       = @()
}

$procs = Get-Process Spotify -ErrorAction SilentlyContinue
if ($procs) { $out.processes = @($procs | ForEach-Object { $_.Id }) }
$ids = $out.processes

$root = [System.Windows.Automation.AutomationElement]::RootElement
$children = $root.FindAll(
    [System.Windows.Automation.TreeScope]::Children,
    [System.Windows.Automation.Condition]::TrueCondition
)

$win = $null
$fallback = $null
foreach ($w in $children) {
    try {
        $n = $w.Current.Name
        if (-not $n) { continue }
        if ($n -eq 'Spotify') { $win = $w; break }
        if ($ids -contains $w.Current.ProcessId -and -not $fallback) { $fallback = $w }
    } catch { }
}
if (-not $win) { $win = $fallback }

if ($win) {
    $out.windowFound = $true
    try {
        $n = $win.Current.Name
        if ($n) { $out.windowName = [System.Text.RegularExpressions.Regex]::Replace($n, "[\x00-\x1F\x7F]", "") }
    } catch { }
    try { $out.processId = $win.Current.ProcessId } catch { }
    try { $out.class = $win.Current.ClassName } catch { }
    try { $out.offscreen = $win.Current.IsOffscreen } catch { }

    foreach ($type in @('Button', 'Text', 'Hyperlink', 'Edit', 'Image', 'Document')) {
        $ct = switch ($type) {
            'Button'    { [System.Windows.Automation.ControlType]::Button }
            'Text'      { [System.Windows.Automation.ControlType]::Text }
            'Hyperlink' { [System.Windows.Automation.ControlType]::Hyperlink }
            'Edit'      { [System.Windows.Automation.ControlType]::Edit }
            'Image'     { [System.Windows.Automation.ControlType]::Image }
            'Document'  { [System.Windows.Automation.ControlType]::Document }
        }
        $cond = New-Object System.Windows.Automation.PropertyCondition(
            [System.Windows.Automation.AutomationElement]::ControlTypeProperty, $ct)
        try {
            $found = $win.FindAll([System.Windows.Automation.TreeScope]::Descendants, $cond)
            foreach ($e in $found) {
                try {
                    $n = $e.Current.Name
                    if (-not $n) { continue }
                    $n = [System.Text.RegularExpressions.Regex]::Replace($n, "[\x00-\x1F\x7F]", "")
                    switch ($type) {
                        'Button'    { $out.buttons += $n }
                        'Text'      { $out.texts += $n }
                        'Edit'      { $out.texts += ("[EDIT] " + $n) }
                        'Document'  { $out.texts += ("[DOC] " + $n) }
                        default     { $out.texts += ("[" + $type.ToUpper() + "] " + $n) }
                    }
                } catch { }
            }
        } catch { }
    }
}

if (-not $Full -and $out.texts.Count -gt 40) {
    $out.texts = $out.texts[0..39] + "...[truncated, use -Full]"
}

$json = $out | ConvertTo-Json -Depth 4
# Spotify labels embed emoji. ConvertTo-Json emits orphan surrogates as raw
# control chars (e.g. \x07), which breaks strict JSON parsers. Post-process:
# turn every C0 control char into a space, then re-validate.
$json = [System.Text.RegularExpressions.Regex]::Replace($json, "[\x00-\x1F]", " ")
Write-Output $json
