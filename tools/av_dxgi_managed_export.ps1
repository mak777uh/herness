# T-624 experimental read-only DXGI numeric acquisition. Uses existing Windows SDK metadata + Reflection.Emit dynamic valid COM interface (not hand-written vtable).
$ErrorActionPreference='Stop'
$root=$PSScriptRoot
$need=$false;$meta=[System.Reflection.Metadata.MetadataReader]$null;$path=[string]$null
$refs=@{}
foreach($d in @('System.Runtime','System.Runtime.InteropServices','WindowsBase','PresentationCore','Windows.Foundation'))
{$p=(Get-ChildItem ([Runtime.InteropServices.RuntimeEnvironment]::GetRuntimeDirectory()) -Filter ($d+'.dll') -ErrorAction SilentlyContinue | Where-Object {$_.Length -gt 1000} | Select-Object -First 1).FullName;if($p){$refs[$d]=$p}}
function Find-Type([string]$ns){$sql=false;foreach($a in [AppDomain]::CurrentDomain.GetAssemblies()){foreach($t in $a.GetTypes()){$x=$t.Namespace+'.'+$t.Name;if($x -match $ns){Write-Output $x;break}}}}
$ts=[System.Collections.Generic.List[string]]::new();$sigs=[System.Collections.Generic.List[string]]::new();$imports=@()
function Add-I([string]$ns){foreach($dir in @('C:\Program Files (x86)\Windows Kits\10\Include','C:\Program Files\Windows Kits\10\Include')){if(Test-Path $dir){$hit=Get-ChildItem $dir -Recurse -Filter '*win32metadata.Projection.*.dll' -ErrorAction SilentlyContinue|Where-Object {$_.Name -like '*winmd*'} | Select-Object -First 1;if($hit){return $hit.FullName}}}}
$ref=[System.Collections.Generic.List[string]]::new();$names=[System.Collections.Generic.List[string]]::new();$types=[System.Collections.Generic.List[string]]::new()
function Read-Text([string]$p){return [IO.File]::ReadAllText($p,[Text.Encoding]::UTF8)}
function Export-ManagedProjection {
 # Try Microsoft Win32metadata projection (if present); projection simply interfaces otherwise portable C# struct layout would be separate work.
 $winmd=@('C:\ProgramFiles\Windows Kits\10\UnionMetadata','C:\Program Files (x86)\Windows Kits\10\UnionMetadata')|ForEach-Object {if(Test-Path $_){Get-ChildItem $_ -Recurse -Filter 'Windows.Win32.winmd' -ErrorAction SilentlyContinue|Select-Object -First 1}}|Select-Object -First 1
 if(!$winmd){throw 'Windows.Win32.winmd missing: package Windows SDK .NET/Win32 projection required'}
 Add-Type -TypeDefinition 'using System; [System.Runtime.InteropServices.Guid("202abd59-d844-4f47-b5fd-403ba9697b18")] public interface E {void X();}' # placeholder to load types not usable for real COM; exported projection loaded below
 $native=Read-Text (Join-Path $root 'av_dxgi_projection.cs');Add-Type -Path $winmd.FullName;Add-Type -TypeDefinition $native
 $inst=[NativeDuplicationCapture624.Capture]::new();return $inst
}