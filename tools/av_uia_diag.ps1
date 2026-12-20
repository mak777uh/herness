#requires -Version 5.1
# T-601 read-only UIA diagnostics: registry/file metadata, then managed client on explicit own HWND only.
$ErrorActionPreference = 'Stop'
$PSVersionTable.PSVersion.ToString()
[Threading.Thread]::CurrentThread.ApartmentState.ToString()
$paths = @('C:\Windows\System32\UIAutomationCore.dll','C:\Windows\SysWOW64\UIAutomationCore.dll','C:\Windows\System32\UIAutomationClient.dll','C:\Windows\Microsoft.NET\assembly\GAC_MSIL\UIAutomationClient\v4.0_4.0.0.0__31bf3856ad364e35\UIAutomationClient.dll','C:\Windows\Microsoft.NET\assembly\GAC_MSIL\UIAutomationTypes\v4.0_4.0.0.0__31bf3856ad364e35\UIAutomationTypes.dll')
foreach ($f in $paths) {
  if (Test-Path -LiteralPath $f) {
    $fi = Get-Item -LiteralPath $f
    '{0} size={1} version={2} hash={3}' -f $fi.FullName, $fi.Length, $fi.VersionInfo.FileVersion, (Get-FileHash -Algorithm SHA256 $f).Hash.ToLower()
  } else { 'missing=' + $f }
}
foreach ($id in @('{FF48DBA4-60EF-4201-AA87-54103EEF594E}','{E22AD333-B25F-460C-83D0-0581107395C9}','{27F73E6C-E72E-4B5B-A894-A8F455A4BB16}')) {
  foreach ($wow in @('','WOW6432Node\')) {
    $key = 'Registry::HKEY_CLASSES_ROOT\' + $wow + 'CLSID\' + $id
    'class=' + $wow + $id + ' exists=' + (Test-Path -LiteralPath $key)
    if (Test-Path -LiteralPath $key) {
      Get-ChildItem -LiteralPath $key | ForEach-Object {
        ' subkey=' + $_.PSChildName
        if ($_.PSChildName -match 'In[pP]rocServer32') {
          foreach ($sub in @('','*')) {
            $leaf = $key + '\' + $_.PSChildName + '\' + $sub
            if (Test-Path -LiteralPath $leaf) { Get-ItemProperty -LiteralPath $leaf | Format-List * }
          }
        }
      }
    }
  }
}
try {
  Add-Type -AssemblyName UIAutomationClient
  'assemblies=' + [System.Windows.Automation.AutomationElement].Assembly.FullName
  'types=' + [System.Windows.Automation.ControlType].Assembly.FullName
  # Handle is a fixed synthetic probe for error-path proof (not a claimed live window and not a desktop lookup).
  $x = [System.Windows.Automation.AutomationElement]::FromHandle([IntPtr]::new(1047296))
  'FROM_HANDLE_RETURNED=' + ($null -ne $x)
  if ($x) { 'type=' + $x.Current.ControlType.ProgrammaticName }
} catch {
  'DOTNET_UIA_ERROR: ' + $_.Exception.GetBaseException().GetType().FullName + ' ' + $_.Exception.GetBaseException().Message
  if ($_.Exception.GetBaseException().InnerException) { 'INNER: ' + $_.Exception.GetBaseException().InnerException.GetType().FullName + ' ' + $_.Exception.GetBaseException().InnerException.Message }
  if ($_.ScriptStackTrace) { $_.ScriptStackTrace }
  exit 31
}
