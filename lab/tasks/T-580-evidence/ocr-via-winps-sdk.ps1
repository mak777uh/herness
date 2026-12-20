$ErrorActionPreference='Stop'
try {
 $null=[Windows.Storage.StorageFile,Windows.Storage,ContentType=WindowsRuntime]
 $null=[Windows.Graphics.Imaging.BitmapDecoder,Windows.Foundation,ContentType=WindowsRuntime]
 $null=[Windows.Media.Ocr.OcrEngine,Windows.Foundation,ContentType=WindowsRuntime]
 $null=[Windows.Globalization.Language,Windows.Foundation,ContentType=WindowsRuntime]
 $f=Get-Item -LiteralPath 'C:\111\herness\lab\tasks\T-580-evidence\synthetic-invoice.png'
 $sf=[System.WindowsRuntimeSystemExtensions]::AsTask([Windows.Storage.StorageFile]::GetFileFromPathAsync, [string]$f.FullName).GetAwaiter().GetResult()
 'file-loaded'
} catch { $_.Exception.ToString(); 'kind='+$_.Exception.GetType().FullName; exit 20 }
