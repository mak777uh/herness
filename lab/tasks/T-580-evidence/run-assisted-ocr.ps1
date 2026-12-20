$ErrorActionPreference='Stop'
$null=[Windows.Foundation.IAsyncOperation`1,Windows.Foundation,ContentType=WindowsRuntime]
$null=[Windows.Storage.Streams.IRandomAccessStream,Windows.Storage.Streams,ContentType=WindowsRuntime]
$asm=[System.Reflection.Assembly]::LoadWithPartialName('System.Runtime.WindowsRuntime')
Add-Type -ReferencedAssemblies @($asm.Location) -TypeDefinition 'public static class T580Invoke { public static System.Threading.Tasks.Task<Windows.Media.Ocr.OcrResult> Ocr(Windows.Media.Ocr.OcrEngine e,Windows.Graphics.Imaging.SoftwareBitmap b) { return System.WindowsRuntimeSystemExtensions.AsTask(e.RecognizeAsync(b)); } public static System.Threading.Tasks.Task<Windows.Graphics.Imaging.BitmapDecoder> Decode(Windows.Storage.Streams.IRandomAccessStream s) { return System.WindowsRuntimeSystemExtensions.AsTask(Windows.Graphics.Imaging.BitmapDecoder.CreateAsync(s)); } public static System.Threading.Tasks.Task<Windows.Graphics.Imaging.SoftwareBitmap> Bitmap(Windows.Graphics.Imaging.BitmapDecoder d) { return d.GetSoftwareBitmapAsync().AsTask(); } }'
try {
 $null=[Windows.Media.Ocr.OcrEngine,Windows.Foundation,ContentType=WindowsRuntime]
 $null=[Windows.Graphics.Imaging.BitmapDecoder,Windows.Foundation,ContentType=WindowsRuntime]
 $null=[Windows.Graphics.Imaging.SoftwareBitmap,Windows.Foundation,ContentType=WindowsRuntime]
 $e=[Windows.Media.Ocr.OcrEngine]::TryCreateFromUserProfileLanguages()
 $p='C:\111\herness\lab\tasks\T-580-evidence\synthetic-invoice.png'
 $f=[System.IO.File]::OpenRead($p)
 $stream=[System.IO.WindowsRuntimeStreamExtensions]::AsRandomAccessStream($f)
 $f.Dispose()
 $taskDec=[T580Invoke]::Decode($stream);$d=$taskDec.GetAwaiter().GetResult()
 $taskB=[T580Invoke]::Bitmap($d);$bmp=$taskB.GetAwaiter().GetResult()
 $taskOcr=[T580Invoke]::Ocr($e,$bmp);$r=$taskOcr.GetAwaiter().GetResult()
 Write-Output @{status='OK';text=$r.Text;lines=@($r.Lines|ForEach-Object{$_.Text});lang=$e.RecognizerLanguage.LanguageTag;width=$bmp.PixelWidth;height=$bmp.PixelHeight}|ConvertTo-Json -Depth 8 -Compress
} catch { Write-Output @{status='OCR_UNAVAILABLE';reason=$_.Exception.Message;detail=$_.Exception.ToString()}|ConvertTo-Json -Compress;exit 20 }
