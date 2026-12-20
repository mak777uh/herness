<#
T-604 AV-UIA-WIN32 — read-only managed .NET UI Automation probe of our OWN native WinForms window.

Run:  powershell.exe -NoProfile -STA -ExecutionPolicy Bypass -File tools\av_uia_native_probe.ps1 [-OutDir <temp dir>]
(or pwsh -NoProfile -STA ...).  The script runs a CHILD Windows PowerShell process (-STA) that creates a
disposable WinForms Form (Button "Save", Label "Export saved. Invoice 2026.", TextBox "typed-value"),
announces {"hwnd":N,"pid":N} on stdout and then — IN THE SAME PROCESS (the only place UIA client calls on
WinForms controls were observed to return; cross-process ControlViewWalker hangs on this host) — opens
AutomationElement.FromHandle(hwnd) and walks the CONTROL VIEW (ControlViewWalker) up to a bounded depth.
For every element it reports: Name, ControlType (programmatic + short), AutomationId, ClassName,
IsEnabled, IsOffscreen, IsKeyboardFocusable, BoundingRectangle (physical px), and the supported patterns
(Invoke: available flag; Value: IsReadOnly + current Value).  NO pattern action is ever invoked (no
Invoke(), no SetValue(), no SetFocus, no input, no external window touched); values are READ via
ValuePattern.Current.Value only.  The window is closed after the read; the parent waits for the child to
finish and prints ONE JSON document (see -OutDir for a copy):
{schema:"agentview.uia-native-probe.v1", ok, state:"READY"|"UIA_UNAVAILABLE"|"PROBE_FAILED",
 source_layer:"uia", method, nodes[...], window{...}, counts{...}, timings{...}, error?}.
Exit: 0 when the read succeeded, 2 when UIA is unavailable / probe failed.  The parent NEVER calls UIA
on the child window itself.
#>
[CmdletBinding()]
param(
    [string]$OutDir = "",
    [switch]$Child
)

$ErrorActionPreference = "Stop"
$schema = "agentview.uia-native-probe.v1"

function Rect-ToArray($r) {
    if ($null -eq $r) { return $null }
    return @([int][Math]::Round($r.X), [int][Math]::Round($r.Y), [int][Math]::Round($r.Width), [int][Math]::Round($r.Height))
}
function Control-Type($el) {
    try { $ct = $el.Current.ControlType; $pn = [string]$ct.ProgrammaticName; return @{ programmatic = $pn; type = ($pn -replace "^ControlType\.", "") } } catch { return @{ programmatic = ""; type = "" } }
}
function Patterns-Of($el) {
    $pat = @()
    try {
        $ip = $el.GetCurrentPattern([System.Windows.Automation.InvokePattern]::Pattern)
        if ($ip -is [System.Windows.Automation.InvokePattern]) { $pat += [ordered]@{ kind = "Invoke"; available = $true } }
    } catch { }
    try {
        $vp = $el.GetCurrentPattern([System.Windows.Automation.ValuePattern]::Pattern)
        if ($vp -is [System.Windows.Automation.ValuePattern]) { $pat += [ordered]@{ kind = "Value"; available = $true; is_read_only = [bool]$vp.Current.IsReadOnly } }
    } catch { }
    return $pat
}
function Value-Of($el) {
    try {
        $vp = $el.GetCurrentPattern([System.Windows.Automation.ValuePattern]::Pattern)
        if ($vp -is [System.Windows.Automation.ValuePattern]) { return [string]$vp.Current.Value }
    } catch { }
    return $null
}

if ($Child) {
    $res = [ordered]@{ schema = $schema; source_layer = "uia"; method = "managed .NET UIAutomationClient.FromHandle + ControlViewWalker, own WinForms child, in-process read-only"; nodes = @(); window = @{}; counts = @{}; ok = $false; state = "PROBE_FAILED" }
    try {
        Add-Type -AssemblyName System.Windows.Forms
        Add-Type -AssemblyName System.Drawing
        Add-Type -AssemblyName UIAutomationClient
        Add-Type -AssemblyName UIAutomationTypes
    } catch {
        $res.error = "assembly load failed: " + $_.Exception.Message; $res.state = "UIA_UNAVAILABLE"
        [Console]::Out.WriteLine(($res | ConvertTo-Json -Depth 10 -Compress)); exit 2
    }
    [System.Windows.Forms.Application]::EnableVisualStyles()
    $form = New-Object System.Windows.Forms.Form
    $form.Text = "AV UIA native probe"
    $form.Width = 520; $form.Height = 260
    $form.StartPosition = [System.Windows.Forms.FormStartPosition]::Manual
    $form.Location = New-Object System.Drawing.Point(60, 60)
    $label = New-Object System.Windows.Forms.Label
    $label.Text = "Export saved. Invoice 2026."
    $label.Name = "lblStatus"
    $label.Location = New-Object System.Drawing.Point(20, 24)
    $label.AutoSize = $true
    $label.Font = New-Object System.Drawing.Font("Segoe UI", 14)
    $label.AccessibleName = "Export saved. Invoice 2026."
    $button = New-Object System.Windows.Forms.Button
    $button.Text = "Save"; $button.Name = "btnSave"
    $button.Location = New-Object System.Drawing.Point(20, 70); $button.Width = 120; $button.Height = 34
    $button.AccessibleName = "Save"
    $text = New-Object System.Windows.Forms.TextBox
    $text.Name = "txtValue"; $text.Text = "typed-value"
    $text.Location = New-Object System.Drawing.Point(20, 120); $text.Width = 240
    $text.AccessibleName = "Value"
    $form.Controls.Add($label); $form.Controls.Add($button); $form.Controls.Add($text)

    $form.Add_Shown({
        try {
            # announce our own window first (parent uses it only for bookkeeping/expected values)
            $hello = @{ role = "child"; pid = $PID; hwnd = [int64]$form.Handle; title = $form.Text; label = $label.Text; button = $button.Text; textbox = $text.Text }
            [Console]::Out.WriteLine(($hello | ConvertTo-Json -Compress)); [Console]::Out.Flush()
            $sw = [System.Diagnostics.Stopwatch]::StartNew()
            $hwnd = $form.Handle
            $rootEl = [System.Windows.Automation.AutomationElement]::FromHandle($hwnd)
            if ($null -eq $rootEl) { throw "AutomationElement.FromHandle returned null" }
            $walker = [System.Windows.Automation.TreeWalker]::ControlViewWalker
            $nodes = New-Object System.Collections.ArrayList
            $queue = New-Object System.Collections.Queue
            $queue.Enqueue(@($rootEl, 0, $null))
            $maxDepth = 6
            while ($queue.Count -gt 0 -and $nodes.Count -lt 400) {
                $item = $queue.Dequeue()
                $el = $item[0]; $depth = [int]$item[1]; $parentIdx = $item[2]
                $cur = $null
                try { $cur = $el.Current } catch { $cur = $null }
                if ($null -eq $cur) { continue }
                $idx = $nodes.Count
                $ct = Control-Type $el
                $rect = $null
                try { $rect = Rect-ToArray $cur.BoundingRectangle } catch { }
                $n = [ordered]@{
                    index = $idx; parent_index = $parentIdx; depth = $depth
                    role = $ct.type; control_type = $ct.programmatic
                    name = [string]$cur.Name; automation_id = [string]$cur.AutomationId
                    class_name = [string]$cur.ClassName
                    enabled = [bool]$cur.IsEnabled; offscreen = [bool]$cur.IsOffscreen
                    keyboard_focusable = [bool]$cur.IsKeyboardFocusable
                    bounds = $rect; patterns = @(Patterns-Of $el); source_layer = "uia"
                }
                $val = Value-Of $el
                if ($null -ne $val) { $n.value = $val }
                [void]$nodes.Add([pscustomobject]$n)
                if ($depth -lt $maxDepth) {
                    $child = $null
                    try { $child = $walker.GetFirstChild($el) } catch { $child = $null }
                    while ($null -ne $child) {
                        $queue.Enqueue(@($child, ($depth + 1), $idx))
                        try { $child = $walker.GetNextSibling($child) } catch { $child = $null }
                    }
                }
            }
            $sw.Stop()
            $named = @($nodes | Where-Object { $_.name -ne "" })
            $byRole = @{}
            foreach ($n in $nodes) { $r = [string]$n.role; if (-not $byRole.ContainsKey($r)) { $byRole[$r] = 0 }; $byRole[$r]++ }
            $res.ok = $true; $res.state = "READY"
            $res.nodes = @($nodes)
            $res.counts = @{ total = $nodes.Count; named = $named.Count; by_role = $byRole }
            $res.window = @{ hwnd = [int64]$hwnd; pid = $PID; title = $form.Text; expected = @{ label = $label.Text; button = $button.Text; textbox = $text.Text }; read_in_process = $true }
            $res.timings = @{ read_ms = [Math]::Round($sw.Elapsed.TotalMilliseconds, 2) }
            $res.read_only = $true
        } catch {
            $res.ok = $false; $res.state = "UIA_UNAVAILABLE"; $res.error = $_.Exception.GetType().FullName + ": " + $_.Exception.Message
        } finally {
            try { $form.Close() } catch { }
        }
        $line = ($res | ConvertTo-Json -Depth 12 -Compress)
        [Console]::Out.WriteLine("RESULT_JSON:" + $line); [Console]::Out.Flush()
    })
    Add-Type -AssemblyName System.Windows.Forms
    [System.Windows.Forms.Application]::Run($form)
    exit 0
}

# ---------------- parent: just launch the child, read its two JSON lines, relay the result ----------------
$root = Split-Path -Parent $PSScriptRoot
if ($OutDir -ne "") { try { New-Item -ItemType Directory -Force -Path $OutDir | Out-Null } catch { } }
$psi = New-Object System.Diagnostics.ProcessStartInfo
$psi.FileName = Join-Path $env:SystemRoot "System32\WindowsPowerShell\v1.0\powershell.exe"
$psi.Arguments = "-NoProfile -STA -ExecutionPolicy Bypass -File `"$($MyInvocation.MyCommand.Path)`" -Child"
$psi.UseShellExecute = $false
$psi.RedirectStandardOutput = $true
$psi.RedirectStandardError = $true
$psi.RedirectStandardInput = $true
$exit = 2
try {
    $proc = [System.Diagnostics.Process]::Start($psi)
    $task = $proc.StandardOutput.ReadLineAsync()
    $hello = $null
    if ($task.Wait(6000)) { try { $hello = $task.Result | ConvertFrom-Json } catch { } }
    $rest = $proc.StandardOutput.ReadToEnd()
    if (-not $proc.WaitForExit(8000)) { try { $proc.Kill() } catch { } ; $rest += "`nTIMEOUT_KILLED" }
    $err = $proc.StandardError.ReadToEnd()
    $marker = "RESULT_JSON:"
    $idxres = $rest.IndexOf($marker)
    $outObj = $null
    if ($idxres -ge 0) {
        $json = $rest.Substring($idxres + $marker.Length).Trim()
        try { $outObj = $json | ConvertFrom-Json } catch { }
    }
    if ($null -eq $outObj) {
        $outObj = [ordered]@{
            schema = $schema; ok = $false; state = "PROBE_FAILED"; source_layer = "uia"
            method = "managed .NET UIAutomationClient.FromHandle + ControlViewWalker, own WinForms child"
            nodes = @(); window = @{}; counts = @{}
            error = "no result from child; hello=" + ($hello | ConvertTo-Json -Compress) + "; stderr=" + (($err -replace "\s+", " ")).Substring(0, [Math]::Min(300, (($err -replace "\s+", " ")).Length))
        }
    }
    if ($outObj.ok) { $exit = 0 } else { $exit = 2 }
}
catch {
    $outObj = [ordered]@{ schema = $schema; ok = $false; state = "PROBE_FAILED"; source_layer = "uia"; nodes = @(); window = @{}; counts = @{}; error = $_.Exception.Message }
}
$jsonOut = $outObj | ConvertTo-Json -Depth 14
if ($OutDir -ne "" -and (Test-Path -LiteralPath $OutDir)) {
    [System.IO.File]::WriteAllText((Join-Path $OutDir "uia-native-findings.json"), $jsonOut, (New-Object System.Text.UTF8Encoding($false)))
}
[Console]::Out.WriteLine($jsonOut)
exit $exit
