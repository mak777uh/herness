$ErrorActionPreference='Stop'
# Read one synthetic PNG in-process with WinRT. Reflection invokes installed framework async bridge only; no installation/persistence.
Add-Type -AssemblyName mscorlib,System,System.Core
$asm=[System.Reflection.Assembly]::LoadWithPartialName('System.Runtime.WindowsRuntime')
$null=[Windows.Foundation.IAsyncOperation`1,Windows.Foundation,ContentType=WindowsRuntime]
$null=[Windows.Foundation.IAsyncOperation`1,Windows.Foundation,ContentType=WindowsRuntime]
Add-Type -ReferencedAssemblies @($asm.Location) -TypeDefinition 'public static class T580Invoke { public static System.Threading.Tasks.Task<Windows.Media.Ocr.OcrResult> Ocr(Windows.Media.Ocr.OcrEngine e,Windows.Graphics.Imaging.SoftwareBitmap b) { return System.WindowsRuntimeSystemExtensions.AsTask(e.RecognizeAsync(b)); } public static System.Threading.Tasks.Task<Windows.Graphics.Imaging.BitmapDecoder> Decode(Windows.Storage.Streams.IRandomAccessStream s) { return System.WindowsRuntimeSystemExtensions.AsTask(Windows.Graphics.Imaging.BitmapDecoder.CreateAsync(s)); } public static System.Threading.Tasks.Task<Windows.Graphics.Imaging.SoftwareBitmap> Bitmap(Windows.Graphics.Imaging.BitmapDecoder d) { return d.GetSoftwareBitmapAsync().AsTask(); } }'
$get=[System.WindowsRuntimeSystemExtensions].GetMethod('AsTask',[type[]]@([Windows.Foundation.IAsyncOperation`1]).MakeGenericType([Windows.Media.Ocr.OcrResult]))
$getB=$get.MakeGenericMethod([Windows.Media.Ocr.OcrResult])
$win=[Windows.Media.Ocr.OcrResult]
try {
 $null=[Windows.Media.Ocr.OcrEngine,Windows.Foundation,ContentType=WindowsRuntime]
 $null=[Windows.Graphics.Imaging.BitmapDecoder,Windows.Foundation,ContentType=WindowsRuntime]
 $null=[Windows.Graphics.Imaging.SoftwareBitmap,Windows.Foundation,ContentType=WindowsRuntime]
 $null=[Windows.Storage.Streams.IRandomAccessStream,Windows.Storage.Streams,ContentType=WindowsRuntime]
 $null=[Windows.Storage.Streams.RandomAccessStreamReference,Windows.Storage.Streams,ContentType=WindowsRuntime]
 $e=[Windows.Media.Ocr.OcrEngine]::TryCreateFromUserProfileLanguages()
 $p='C:\111\herness\lab\tasks\T-580-evidence\synthetic-invoice.png'
 $f=[System.IO.File]::OpenRead($p)
 $stream=[System.IO.WindowsRuntimeStreamExtensions]::AsRandomAccessStream($f)
 $f.Dispose()
 $decoderType=[Windows.Graphics.Imaging.BitmapDecoder,Windows.Foundation,ContentType=WindowsRuntime]
 $getB0=$getB
 $decodeResultType=$getB0.ReturnType.GetGenericArguments()[0]
 $getDec0=[System.WindowsRuntimeSystemExtensions].GetMethod('AsTask',[type[]]@([Windows.Foundation.IAsyncOperation`1]).MakeGenericType($decoderType))
 $bt=$decoderType.GetMethod('CreateAsync',[type[]]@([Windows.Storage.Streams.IRandomAccessStream]))
 $asyncDec=$bt.Invoke($null,@($stream))
 $taskDec=$getDec0.MakeGenericMethod($decoderType).Invoke($null,@($asyncDec))
 $d=$taskDec.GetAwaiter().GetResult()
 $null=[Windows.Graphics.Imaging.BitmapDecoder,Windows.Foundation,ContentType=WindowsRuntime]
 $null=[Windows.Graphics.Imaging.SoftwareBitmap,Windows.Foundation,ContentType=WindowsRuntime]
 $taskB=$d.GetSoftwareBitmapAsync().AsTask()
 $bmp=$taskB.GetAwaiter().GetResult()
 $null=[Windows.Media.Ocr.OcrResult,Windows.Foundation,ContentType=WindowsRuntime]
 $times=@()
 for($i=0;$i -lt 7;$i++) {
   $sw=[Diagnostics.Stopwatch]::StartNew()
   $asyncOcr=$e.RecognizeAsync($bmp)
   $taskOcr=$getB0.MakeGenericMethod([Windows.Media.Ocr.OcrResult]).Invoke($null,@($asyncOcr))
   $r=$taskOcr.GetAwaiter().GetResult()
   $sw.Stop();$times+=($sw.Elapsed.TotalMilliseconds)
 }
 Write-Output @{status='OK';text=$r.Text;lines=@($r.Lines|ForEach-Object{$_.Text});ms=@($times);lang=$e.RecognizerLanguage.LanguageTag;width=$bmp.PixelWidth;height=$bmp.PixelHeight}|ConvertTo-Json -Depth 8 -Compress
} catch { Write-Output @{status='OCR_UNAVAILABLE';message=$_.Exception.Message;detail=$_.Exception.ToString()}|ConvertTo-Json -Compress; exit 20 }
