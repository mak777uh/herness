Add-Type -AssemblyName System.Windows.Forms
Add-Type -AssemblyName System.Drawing
$f=[Windows.Forms.Form]::new();$f.Text='Own geometry test';$f.StartPosition='Manual';$f.Location=[Drawing.Point]::new(32,32);$f.ClientSize=[Drawing.Size]::new(490,190);$f.MinimizeBox=$false
$l=[Windows.Forms.Label]::new();$l.Text='Own geometry test only';$l.Location=[Drawing.Point]::new(15,20);$l.Size=[Drawing.Size]::new(430,35);$f.Controls.Add($l);$f.Show();[Windows.Forms.Application]::DoEvents();Start-Sleep -Milliseconds 60
Add-Type -TypeDefinition @'
using System;using System.Runtime.InteropServices;using System.Text;
public static class OwnGeom {
  [StructLayout(LayoutKind.Sequential)] public struct RECT { public int Left,Top,Right,Bottom; }
  [StructLayout(LayoutKind.Sequential)] public struct POINT { public int X,Y; }
  [DllImport("user32.dll",SetLastError=true)] public static extern bool GetWindowRect(IntPtr h,out RECT r);
  [DllImport("user32.dll",SetLastError=true)] public static extern bool GetClientRect(IntPtr h,out RECT r);
  [DllImport("user32.dll",SetLastError=true)] public static extern bool ClientToScreen(IntPtr h,ref POINT p);
  [DllImport("user32.dll",SetLastError=true)] public static extern bool IsWindowVisible(IntPtr h);
  [DllImport("user32.dll",SetLastError=true)] public static extern IntPtr GetParent(IntPtr h);
  [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr h,out uint p);
}
'@
try {
  $wr=[OwnGeom+RECT]::new();$cr=[OwnGeom+RECT]::new();$pt=[OwnGeom+POINT]::new();$p=0
  $a=[OwnGeom]::GetWindowRect($f.Handle,[ref]$wr);$b=[OwnGeom]::GetClientRect($f.Handle,[ref]$cr);$c=[OwnGeom]::ClientToScreen($f.Handle,[ref]$pt);$pid2=[OwnGeom]::GetWindowThreadProcessId($f.Handle,[ref]$p)
  [ordered]@{pid=$PID;isWin10=([Environment]::OSVersion.VersionString);winFormsVersion=$f.GetType().Assembly.FullName;outer=[int[]]@($wr.Left,$wr.Top,$wr.Right,$wr.Bottom);client=[int[]]@($cr.Right,$cr.Bottom);clientOrigin=[int[]]@($pt.X,$pt.Y);visible=[OwnGeom]::IsWindowVisible($f.Handle);topLevelParent=[IntPtr]::Zero -eq [OwnGeom]::GetParent($f.Handle);parentPid=$p;handle=$f.Handle.ToInt64();title=$f.Text;osEnv=$env:OS;framework=[System.Environment]::Version.ToString()}|ConvertTo-Json -Depth 6
} finally {$f.Close();$f.Dispose()}
