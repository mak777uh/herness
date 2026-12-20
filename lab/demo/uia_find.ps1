# UIA element locator — real UI Automation API, returns bounding rect of a control.
# Usage: uia_find.ps1 -Title "substring" -Name "exact or substring" [-ControlType Button] [-AutomationId id]
param(
  [string]$Title = "",
  [string]$Name = "",
  [string]$ControlType = "",
  [string]$AutomationId = "",
  [string]$TopName = ""   # optional: only search inside window whose title contains this
)
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
Add-Type -AssemblyName UIAutomationClient
Add-Type -AssemblyName UIAutomationTypes

$root = [System.Windows.Automation.AutomationElement]::RootElement
$cond = New-Object System.Windows.Automation.PropertyCondition(
  [System.Windows.Automation.AutomationElement]::ControlTypeProperty,
  [System.Windows.Automation.ControlType]::Window)
$wins = $root.FindAll([System.Windows.Automation.TreeScope]::Children, $cond)

$target = $null
foreach ($w in $wins) {
  $t = $w.Current.Name
  if ($TopName -eq "" -or $t -like "*$TopName*") {
    if ($Title -eq "" -or $t -like "*$Title*") { $target = $w; break }
  }
}
if (-not $target) { Write-Output '{"error":"no window"}'; exit 1 }

# descendants: buttons/text matching Name or AutomationId
$all = $target.FindAll([System.Windows.Automation.TreeScope]::Descendants,
  [System.Windows.Automation.Condition]::TrueCondition)
$found = @()
foreach ($el in $all) {
  $nm = $el.Current.Name
  $aid = $el.Current.AutomationId
  $ct = $el.Current.ControlType.ProgrammaticName
  if ($ControlType -and $ct -notlike "*$ControlType*") { continue }
  $nameOk = ($Name -eq "") -or ($nm -eq $Name) -or ($nm -like "*$Name*")
  $idOk = ($AutomationId -eq "") -or ($aid -eq $AutomationId)
  if (-not ($nameOk -and $idOk)) { continue }
  $r = $el.Current.BoundingRectangle
  if ($r.Width -le 0 -or $r.Height -le 0) { continue }
  $found += [pscustomobject]@{
    name = $nm; automationId = $aid; controlType = $ct
    rect = @([int]$r.X, [int]$r.Y, [int]$r.Width, [int]$r.Height)
    center = @([int]($r.X + $r.Width/2), [int]($r.Y + $r.Height/2))
  }
}
@{ window = $target.Current.Name; hwnd = $target.Current.NativeWindowHandle; matches = $found } |
  ConvertTo-Json -Depth 5 -Compress
