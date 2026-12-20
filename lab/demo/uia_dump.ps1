# Dump all interactive/text elements of a window to compact JSON (one UIA traversal).
# Usage: uia_dump.ps1 -Title "substring" [-Hwnd N] [-MaxDepth 30]
param(
  [string]$Title = "",
  [long]$Hwnd = 0,
  [int]$MaxDepth = 40
)
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
Add-Type -AssemblyName UIAutomationClient
Add-Type -AssemblyName UIAutomationTypes

$root = [System.Windows.Automation.AutomationElement]::RootElement
$target = $null
if ($Hwnd -ne 0) {
  $target = [System.Windows.Automation.AutomationElement]::FromHandle([IntPtr]$Hwnd)
} else {
  $cond = New-Object System.Windows.Automation.PropertyCondition(
    [System.Windows.Automation.AutomationElement]::ControlTypeProperty,
    [System.Windows.Automation.ControlType]::Window)
  foreach ($w in $root.FindAll([System.Windows.Automation.TreeScope]::Children, $cond)) {
    if ($Title -eq "" -or $w.Current.Name -like "*$Title*") { $target = $w; break }
  }
}
if (-not $target) { Write-Output '{"error":"no window"}'; exit 1 }

$walker = [System.Windows.Automation.TreeWalker]::ControlViewWalker
$items = New-Object System.Collections.ArrayList
$queue = New-Object System.Collections.Queue
$queue.Enqueue(@($target, 0))
$count = 0
while ($queue.Count -gt 0 -and $count -lt 4000) {
  $pair = $queue.Dequeue(); $el = $pair[0]; $depth = $pair[1]
  if ($depth -gt $MaxDepth) { continue }
  $count++
  try {
    $ct = $el.Current.ControlType.ProgrammaticName
    $nm = $el.Current.Name
    $aid = $el.Current.AutomationId
    $r = $el.Current.BoundingRectangle
    $keep = $false
    if ($ct -match 'Button|Edit|Hyperlink|CheckBox|RadioButton|ComboBox|ListItem|MenuItem|TabItem|DataItem|Text|Document') { $keep = $true }
    if ($aid -ne '' -and $nm -ne '') { $keep = $true }
    if ($keep -and $r.Width -gt 0 -and $r.Height -gt 0) {
      [void]$items.Add([pscustomobject]@{
        ct = $ct.Replace('ControlType.','')
        name = $nm; aid = $aid
        rect = @([int]$r.X,[int]$r.Y,[int]$r.Width,[int]$r.Height)
        cx = [int]($r.X + $r.Width/2); cy = [int]($r.Y + $r.Height/2)
      })
    }
    $child = $walker.GetFirstChild($el)
    while ($null -ne $child) {
      $queue.Enqueue(@($child, $depth+1)); $child = $walker.GetNextSibling($child)
    }
  } catch {}
}
@{ hwnd = $target.Current.NativeWindowHandle; window = $target.Current.Name; count = $items.Count; items = $items } |
  ConvertTo-Json -Depth 6 -Compress
