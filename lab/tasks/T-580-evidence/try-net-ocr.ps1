$ErrorActionPreference='Stop'
# Bounded in-process .NET Framework/WinRT adapters, not an installation or profile change.
Add-Type -AssemblyName mscorlib,System,System.Core
$asm=[System.Reflection.Assembly]::LoadWithPartialName('System.Runtime.WindowsRuntime')
Write-Output ('FRAMEWORK_RUNTIME='+$asm.Location)
try {
 Add-Type -ReferencedAssemblies @('System.Runtime.WindowsRuntime', 'System.Runtime.dll', 'System.Threading.Tasks.dll') -TypeDefinition @'
using System; using System.IO; using System.Threading.Tasks; using Windows.Media.Ocr; using Windows.Graphics.Imaging; using System.IO.WindowsRuntimeStreamExtensions;
public static class T580Bridge {
 public static T Await<T>(IAsyncOperation<T> x) { return x.AsTask().GetAwaiter().GetResult(); }
 public static T Await<T>(IAsyncOperationWithProgress<T,uint> x){return x.AsTask().GetAwaiter().GetResult();}
}
'@
 'COMPILER_OK'
} catch {Write-Output ('ADAPTER_ERR='+$_.Exception.Message); exit 20}
try {
 $null=[Windows.Media.Ocr.OcrEngine,Windows.Foundation,ContentType=WindowsRuntime]
 $e=[Windows.Media.Ocr.OcrEngine]::TryCreateFromUserProfileLanguages()
 $e.RecognizerLanguage.LanguageTag
 'ENGINE_OK'
 $fs=[System.IO.File]::OpenRead('C:\111\herness\lab\tasks\T-580-evidence\synthetic-invoice.png')
 try{$random=[System.IO.WindowsRuntimeStreamExtensions]::AsRandomAccessStream($fs)}finally{$fs.Dispose()}
 Write-Output ('STREAM='+$random)
}catch{Write-Output ('WINRT_ERR='+$_.Exception.ToString()); exit 20}
