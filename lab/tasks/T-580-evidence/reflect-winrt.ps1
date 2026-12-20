$ErrorActionPreference='Stop'
Add-Type -AssemblyName mscorlib,System,System.Core
$asm=[System.Reflection.Assembly]::LoadWithPartialName('System.Runtime.WindowsRuntime')
$t=$asm.GetType('System.WindowsRuntimeSystemExtensions'); Write-Output ('TYPE='+$t.FullName)
$t.GetMethods() | Where-Object Name -eq 'AsTask' | Select-Object -First 5 | ForEach-Object {$_.ToString()}
$null=[Windows.Media.Ocr.OcrEngine,Windows.Foundation,ContentType=WindowsRuntime]
$e=[Windows.Media.Ocr.OcrEngine]::TryCreateFromUserProfileLanguages()
if ($e) { Write-Output ('ENGINE='+$e.RecognizerLanguage.LanguageTag) } else {Write-Output 'ENGINE=NULL'}
# Capture WinRT BitmapDecoder metadata construction signature without invoking it.
$bt=[Windows.Graphics.Imaging.BitmapDecoder,Windows.Foundation,ContentType=WindowsRuntime]
$bt.GetMethods() | Where-Object Name -Match 'CreateAsync' | ForEach-Object {$_.ToString()}
