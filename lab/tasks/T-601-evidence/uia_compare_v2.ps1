# T-601 isolated STA readonly check. Existing native provider vs managed .NET client; no actual automation action.
$ErrorActionPreference='Stop'
[Console]::WriteLine('STA=' + [Threading.Thread]::CurrentThread.ApartmentState.ToString())
Add-Type -AssemblyName UIAutomationClient
Add-Type -AssemblyName UIAutomationTypes
$dotnet=[System.Windows.Automation.AutomationElement].Assembly.FullName
[Console]::WriteLine('CLIENT_PRESENT=' + $dotnet)
$native=$null;$nativeError='native only failed to instantiate at all';$type=$null
foreach($g in @('E22AD333-B25F-460C-83D0-0581107395C9','FF48DBA4-60EF-4201-AA87-54103EEF594E')){
  try { $type=[type]::GetTypeFromCLSID([guid]$g,$false);$native=[Activator]::CreateInstance($type);$nativeError=$null;[Console]::WriteLine('NATIVE_ACTIVATION_OK=' + $g) }
  catch { [Console]::WriteLine('NATIVE_ACTIVATION_FAIL=' + $g + ' HRESULT=0x' + ([int64]$_.Exception.GetBaseException().HResult).ToString('X8')+' ' + $_.Exception.GetBaseException().Message) }
}
if($null -eq $native){$nativeTypeName='unavailable'}
if($null -ne $native){$nativeInterface=($native.GetType().GetInterfaces() | Where-Object {$_.GUID -eq ([guid]'E22AD333-B25F-460C-83D0-0581107395C9') -or $_.GUID -eq ([guid]'FF48DBA4-60EF-4201-AA87-54103EEF594E')} | Select-Object -First 1);'NATIVE_CAST_OK='+($null -ne $nativeInterface)}
$psi=[System.Diagnostics.ProcessStartInfo]::new('C:\Users\Admin\AppData\Local\Programs\Python\Python313\python.exe','-B tools/av_uia_own_tk.py')
$psi.UseShellExecute=$false;$psi.RedirectStandardOutput=$true;$psi.RedirectStandardError=$true
$proc=[System.Diagnostics.Process]::Start($psi)
try {
  $line=$proc.StandardOutput.ReadLine()
  if([string]::IsNullOrEmpty($line)){throw ('Own Tk missing stdout '+$proc.StandardError.ReadToEnd())}
  '<INIT>'+$line+'</INIT>'
  $info=$line|ConvertFrom-Json
  if($info.pid -ne $proc.Id){throw 'OWN_HANDLE_EXIT_GUARD'}
  try {
    $t=$native.GetType();$v=$native.GetType().GetMethod('ElementFromHandle');'NATIVE_ELEMENT_HANDLE_DISPATCH='+($null -ne $v)
    if($null -ne $v){$nativeElement=$v.Invoke($native,@([IntPtr]$info.hwnd));'RAW_VIEW_ELEMENT='+$nativeElement.Current.ControlType.ProgrammaticName;'RAW_VIEW_NAME=['+$nativeElement.Current.Name+']'}
  } catch { [Console]::WriteLine('NATIVE_READ_FAIL=' + $_.Exception.GetBaseException().GetType().FullName + ' HRESULT=0x' + ([int64]$_.Exception.GetBaseException().HResult).ToString('X8') + ' ' + $_.Exception.GetBaseException().Message) }
  try {
    $root=[System.Windows.Automation.AutomationElement]::FromHandle([IntPtr]$info.hwnd)
    'ROOT='+$root.Current.ControlType.ProgrammaticName+' name=['+$root.Current.Name+']'
    foreach($walker in @([System.Windows.Automation.TreeWalker]::RawViewWalker,[System.Windows.Automation.TreeWalker]::ControlViewWalker,[System.Windows.Automation.TreeWalker]::ContentViewWalker)){
      $node=$walker.GetFirstChild($root);$d=0
      while($null -ne $node){$d++;"VIEW="+$walker.ToString()+" CHILD=$d type="+$node.Current.ControlType.ProgrammaticName+' name=['+$node.Current.Name+']';$node=$walker.GetNextSibling($node)}
      'VIEW='+$walker.ToString()+' CHILDCOUNT='+$d
    }
  } catch {
    $ex=$_.Exception;while($null -ne $ex){'MANAGED_READ_ERROR='+$ex.GetType().FullName+' HRESULT=0x'+([int64]$ex.HResult).ToString('X8')+' '+$ex.Message;$ex=$ex.InnerException}
  }
} finally {
  if(-not $proc.WaitForExit(19000)){[Console]::WriteLine('KILLING_TIMEOUT_OWN_FIXTURE');$proc.Kill();$proc.WaitForExit(3000)}
  'OWN_TK_EXIT='+$proc.ExitCode
  $e=$proc.StandardError.ReadToEnd();if($e){'TK_STDERR='+$e.Substring(0,[Math]::Min($e.Length,700))}
}
