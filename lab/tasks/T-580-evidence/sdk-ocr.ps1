$ErrorActionPreference='Stop'
# Windows PowerShell 5.1 projection over WinRT; load System.Runtime.WindowsRuntime from matching .NET Framework cache if available.
$fw=${env:WINDIR}
try {
 Add-Type -AssemblyName mscorlib, System, System.Core, System.Runtime.WindowsRuntime
 $asm=[System.Reflection.Assembly]::LoadWithPartialName('System.Runtime.WindowsRuntime')
 Write-Output ('asmload='+$asm)
 [System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object Name -eq 'AsTask' | ForEach-Object {$_.ToString()}
} catch { Write-Output ('ERR='+$_.Exception.Message) }
try { $null=[Windows.Media.Ocr.OcrEngine,Windows.Foundation,ContentType=WindowsRuntime]; [Windows.Media.Ocr.OcrEngine]::TryCreateFromUserProfileLanguages() | Select-Object RecognizerLanguage; Write-Output 'type-ok' } catch {Write-Output ('WINRT_ERR='+$_.Exception.Message)}
