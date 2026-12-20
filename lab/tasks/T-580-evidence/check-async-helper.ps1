$ErrorActionPreference='Stop'
Add-Type -AssemblyName System.Runtime.WindowsRuntime
[System.Reflection.Assembly]::Load('System.Runtime.WindowsRuntime').FullName
$t=[System.WindowsRuntimeSystemExtensions]
$t.GetMethods() | Where-Object Name -Match 'AsTask' | Select-Object -First 5 | ForEach-Object {$_.ToString()}
$null=[Windows.Foundation.IAsyncOperation`1,Windows.Foundation,ContentType=WindowsRuntime]
$null=[Windows.Storage.IStorageFile,Windows.Storage,ContentType=WindowsRuntime]
$null=[Windows.Graphics.Imaging.BitmapDecoder,Windows.Foundation,ContentType=WindowsRuntime]
$null=[Windows.Media.Ocr.OcrEngine,Windows.Foundation,ContentType=WindowsRuntime]
[Windows.Media.Ocr.OcrEngine]::TryCreateFromUserProfileLanguages()
[Windows.Media.Ocr.OcrEngine]::AvailableRecognizerLanguages | ForEach-Object {$_.LanguageTag}
