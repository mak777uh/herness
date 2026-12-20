$ErrorActionPreference='Stop'
$out=Join-Path $PSScriptRoot 'winocr-availability.json'
try {
  $null=[Windows.Media.Ocr.OcrEngine,Windows.Foundation,ContentType=WindowsRuntime]
  $null=[Windows.Globalization.Language,Windows.Foundation,ContentType=WindowsRuntime]
  $null=[Windows.Graphics.Imaging.BitmapDecoder,Windows.Foundation,ContentType=WindowsRuntime]
  $null=[Windows.Storage.StorageFile,Windows.Foundation,ContentType=WindowsRuntime]
  $avail=([Windows.Media.Ocr.OcrEngine]::AvailableRecognizerLanguages | ForEach-Object {$_.LanguageTag})
  $res=@{status='AVAILABLE_API';available_languages=@($avail);max_image_dimension=[Windows.Media.Ocr.OcrEngine]::MaxImageDimension;psversion=$PSVersionTable.PSVersion.ToString();profile=$PSVersionTable.PSEdition}
} catch {
  $res=@{status='OCR_UNAVAILABLE';exception_type=$_.Exception.GetType().FullName;message=$_.Exception.Message;psversion=$PSVersionTable.PSVersion.ToString()}
}
$res | ConvertTo-Json -Depth 6 | Set-Content -LiteralPath $out -Encoding utf8
$res | ConvertTo-Json -Depth 6
