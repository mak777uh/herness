#requires -Version 5.1
# T-614 own synthetic WinForms frame provider ONLY. Pixels frozen before UI-loop dwell; no input, no external HWNDs.
param([Parameter(Mandatory=$true)][string]$OutputDir)
$ErrorActionPreference='Stop'
Add-Type -AssemblyName System.Windows.Forms;Add-Type -AssemblyName System.Drawing
$dir=Join-Path $PWD.Path $OutputDir;New-Item -ItemType Directory -Force -Path $dir|Out-Null
$form=[Windows.Forms.Form]::new();$form.Text='AV shell OWN WinForms';$form.StartPosition='Manual';$form.Location=[Drawing.Point]::new(32,32);$form.ClientSize=[Drawing.Size]::new(680,245);$form.BackColor=[Drawing.Color]::FromArgb(232,239,247);$form.KeyPreview=$true
$label=[Windows.Forms.Label]::new();$label.Text='Export saved. Invoice 2026.';$label.Font=[Drawing.Font]::new('Segoe UI',18,[Drawing.FontStyle]::Bold);$label.AutoSize=$false;$label.Location=[Drawing.Point]::new(24,20);$label.Size=[Drawing.Size]::new(620,52);$label.BackColor=$form.BackColor;$label.ForeColor=[Drawing.Color]::FromArgb(18,36,58)
$button=[Windows.Forms.Button]::new();$button.Text='Saved';$button.Font=$label.Font;$button.Location=[Drawing.Point]::new(24,93);$button.Size=[Drawing.Size]::new(205,75);$button.UseVisualStyleBackColor=$true
# No editable transient focus/caret; font/label/button synthetic and static between scheduled changes.
$form.Controls.AddRange([Windows.Forms.Control[]]@($label,$button));$form.Show();[Windows.Forms.Application]::DoEvents();Start-Sleep -Milliseconds 100;[Windows.Forms.Application]::DoEvents();Start-Sleep -Milliseconds 100
$rows=[Collections.Generic.List[object]]::new();$prior=$null
# Own synthetic Form client only. PrintWindow(PW_RENDERFULLCONTENT), never full desktop CopyFromScreen/getdesktop bitmap in production path.
Add-Type -ReferencedAssemblies System.Drawing -TypeDefinition @'
using System;using System.Drawing;using System.Runtime.InteropServices;using System.Text;
public static class PythonNorm {
 [DllImport("user32.dll",SetLastError=true)] public static extern bool PrintWindow(IntPtr h,IntPtr dc,uint flags);
 [DllImport("kernel32.dll")] public static extern IntPtr GetCurrentProcess();
 [DllImport("kernel32.dll",SetLastError=true,CharSet=CharSet.Unicode)] public static extern bool QueryFullProcessImageName(IntPtr h,uint opt,StringBuilder name,ref int size);
 public static byte[] Client(IntPtr hwnd,IntPtr dc,int w,int h){if(!PrintWindow(hwnd,dc,2))throw new Exception("OWN_PRINTWINDOW_FAIL");var a=new byte[w*h*4];using(var b=new Bitmap(w,h,System.Drawing.Imaging.PixelFormat.Format32bppRgb)){using(var g=Graphics.FromImage(b)){var sdc=g.GetHdc();try{if(!PrintWindow(hwnd,sdc,2))throw new Exception("OWN_PRINTWINDOW_FAIL");}finally{g.ReleaseHdc(sdc);}}for(int y=0;y<h;y++)for(int x=0;x<w;x++){var c=b.GetPixel(x,y);int o=(y*w+x)*3;a[o]=c.R;a[o+1]=c.G;a[o+2]=c.B;}}return a;}
 public static byte[] ClientDirect(IntPtr hwnd,int w,int h){using(var b=new Bitmap(w,h,System.Drawing.Imaging.PixelFormat.Format32bppRgb)){using(var g=Graphics.FromImage(b)){var sdc=g.GetHdc();try{if(!PrintWindow(hwnd,sdc,2))throw new Exception("OWN_PRINTWINDOW_FAIL");}finally{g.ReleaseHdc(sdc);}}var a=new byte[w*h*3];for(int y=0;y<h;y++)for(int x=0;x<w;x++){var c=b.GetPixel(x,y);int o=(y*w+x)*3;a[o]=c.R;a[o+1]=c.G;a[o+2]=c.B;}b.Save(System.IO.Path.Combine(Gauge.Folder,"view-"+Gauge.I.ToString("00")+".png"),System.Drawing.Imaging.ImageFormat.Png);return a;}}
 public static string Sha(byte[] b){using(var s=System.Security.Cryptography.SHA256.Create()){var x=s.ComputeHash(b);return BitConverter.ToString(x).Replace("-","").ToLowerInvariant();}}
}
public static class Gauge {public static string Folder; public static int I;}
'@
function SaveOwnClient($hwnd,$w,$h,$index) {
  $bitmap=[Drawing.Bitmap]::new($w,$h,[Drawing.Imaging.PixelFormat]::Format32bppRgb);try{$g=[Drawing.Graphics]::FromImage($bitmap);try{$dc=$g.GetHdc();try{if(-not [PythonNorm]::PrintWindow($hwnd,$dc,2)){throw 'OWN_PRINTWINDOW_FAIL'}}finally{$g.ReleaseHdc($dc)}}finally{$g.Dispose()};$path=Join-Path $dir ("view-{0:D2}.png" -f $index);$bitmap.Save($path,[Drawing.Imaging.ImageFormat]::Png);[byte[]]$rgb=New-Object byte[] ($w*$h*3);for($y=0;$y -lt $h;$y++){for($x=0;$x -lt $w;$x++){$px=$bitmap.GetPixel($x,$y);$o=($y*$w+$x)*3;$rgb[$o]=$px.R;$rgb[$o+1]=$px.G;$rgb[$o+2]=$px.B}};return ,$rgb}finally{$bitmap.Dispose()}
}
try {
  for($i=0;$i -lt 8;$i++){
    $mut=''
    if($i -eq 1){$label.Text='Export saved. Invoice 2027.';$mut='label_2027'}
    if($i -eq 3){$button.Text='Save';$mut='button_Save'}
    if($i -eq 6){$label.Text='Export saved. Invoice 2026.';$button.Text='Saved';$mut='return_changed'}
    $ready=0.0
    if($mut -ne ''){[Windows.Forms.Application]::DoEvents();Start-Sleep -Milliseconds 85;[Windows.Forms.Application]::DoEvents();$ready=[double]::Parse(([DateTimeOffset]::UtcNow.ToUnixTimeMilliseconds()/1000.0).ToString('0.000',[Globalization.CultureInfo]::InvariantCulture),[Globalization.CultureInfo]::InvariantCulture)}
    [byte[]]$rgb=SaveOwnClient $form.Handle $form.Width $form.Height $i
    $distinct=($rgb|Group-Object -NoElement).Count;if($distinct -lt 80){throw ('sparse/invalid own capture; distinct raw byte values '+$distinct)}
    $hash=[PythonNorm]::Sha($rgb);$row=[ordered]@{kind='OWN_WINFORMS_CAPTURE';frame=$i;width=$form.Width;height=$form.Height;rgb_path=('view-{0:D2}.png' -f $i);sha256=$hash;observed_caption=$label.Text;observed_button=$button.Text;mutation=$mut;window_handle=$form.Handle.ToInt64();form_process=$PID;capture_diversity=$distinct};$rows.Add($row)
    if($null -ne $prior){$rows.Add([ordered]@{kind='OWN_WINFORMS_PIXEL_CHANGE';from_frame=$i-1;to_frame=$i;from_rgb_path=('view-{0:D2}.png' -f ($i-1));to_rgb_path=('view-{0:D2}.png' -f $i);available_ms=$ready})}
    $prior=$rgb
  }
} finally {$form.Close();$form.Dispose()}
$rows | ConvertTo-Json -Depth 6 | Set-Content -LiteralPath (Join-Path $dir 'bindings.json') -Encoding UTF8
