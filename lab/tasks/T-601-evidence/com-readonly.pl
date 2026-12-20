# Readonly COM probe: only explicit classic UIA class names and CLSIDs. Do not change registry.
$ErrorActionPreference='Stop'
'STA=' + [Threading.Thread]::CurrentThread.ApartmentState.ToString()
function Instantiate([string]$id,[bool]$wow) {
  $named=[guid]::Empty;$clsid=$id
  if(-not $wow){try { $named=[type]::GetTypeFromProgID($id,$false).GUID; $clsid=$named } catch { } }
  $err=$null;$obj=$null
  try { $obj=[System.Runtime.InteropServices.Marshal]::GetActiveObject($id) } catch {}
  try { $t=[type]::GetTypeFromCLSID([guid]$clsid,$wow); $obj=[Activator]::CreateInstance($t) }
  catch { $err=$_.Exception.GetBaseException() }
  if($null -ne $err){"id=$id wow=$wow classid=$clsid FAIL=$($err.GetType().FullName) HRESULT=0x$([int64]$err.HResult.ToString('X8')) $($err.Message)"}
  else {"id=$id wow=$wow classid=$clsid instance=$($null -ne $obj)"}
}
foreach($id in @('CUIAutomation','CUIAutomation8','{E22AD333-B25F-460C-83D0-0581107395C9}','{FF48DBA4-60EF-4201-AA87-54103EEF594E}','{27F73E6C-E72E-4B5B-A894-A8F455A4BB16}')){foreach($wow in @($false,$true)){Instantiate $id $wow}}
