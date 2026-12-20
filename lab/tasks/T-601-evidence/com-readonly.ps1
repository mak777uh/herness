# Readonly activation comparison in a dedicated STA. No registry changes or input.
$ErrorActionPreference='Stop'
$type='[DllImport("oleaut32.dll",PreserveSig=true)] public static extern int CLSIDFromProgID([MarshalAs(UnmanagedType.LPWStr)]string progID, out Guid clsid);'
Add-Type -MemberDefinition $type -Name OLE32 -Namespace Local
function Instantiate([string]$id,[bool]$wow) {
  $bytes=[Convert]::FromBase64String($id.Replace('-','').Replace('{','').Replace('}',''))
  $guid=[guid]::new([byte[]]($bytes[3],$bytes[2],$bytes[1],$bytes[0],$bytes[5],$bytes[4],$bytes[7],$bytes[6],$bytes[8],$bytes[9],$bytes[10],$bytes[11],$bytes[12],$bytes[13],$bytes[14],$bytes[15]))
  $clsid=[guid]::Empty; $named=0
  if(-not $wow){$named=[Local.OLE32]::CLSIDFromProgID($id,[ref]$clsid); if($named -eq 0 -and $clsid -ne [guid]::Empty){$guid=$clsid}}
  $t=[type]::GetTypeFromCLSID($guid,$wow);$obj=$null;$err=$null
  try { $obj=[Activator]::CreateInstance($t) } catch { $err=$_.Exception.GetBaseException() }
  if($null -eq $err){"id=$id wow=$wow fromProgIDHr=0x$('{0:X8}' -f $named) CLSID=$guid instance=$($obj -ne $null)"}else{"id=$id wow=$wow fromProgIDHr=0x$('{0:X8}' -f $named) CLSID=$guid FAIL=$($err.GetType().FullName) HRESULT=0x$([int64]$err.HResult.ToString('X8')) $($err.Message)"}
}
foreach($id in @('CUIAutomation','CUIAutomation8','{E22AD333-B25F-460C-83D0-0581107395C9}','{FF48DBA4-60EF-4201-AA87-54103EEF594E}','{27F73E6C-E72E-4B5B-A894-A8F455A4BB16}')){foreach($wow in @($false,$true)){Instantiate $id $wow}}
