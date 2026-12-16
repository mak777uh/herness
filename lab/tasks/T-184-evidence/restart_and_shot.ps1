$ErrorActionPreference = 'Stop'
$root = 'C:\111\herness'
$ev = 'C:\111\herness\lab\tasks\T-184-evidence'
$out = 'C:\111\herness-lab\results\E2E-PERIODIC\T-184-20261217'
$py = 'C:\Users\Admin\AppData\Local\Programs\Python\Python313\python.exe'
New-Item -ItemType Directory -Force -Path $ev, $out | Out-Null
Set-Location $root

function Assert-Guard {
    $raw = & $py bin\active_guard.py --root $root --json 2>&1
    Write-Output "GUARD: $raw"
    if ($LASTEXITCODE -ne 0) { throw "active guard blocked: $raw" }
}
function Find-HernessWindow([int]$procId) {
    Add-Type @'
using System; using System.Text; using System.Runtime.InteropServices;
public class Win184Find {
  public delegate bool EnumProc(IntPtr h, IntPtr l);
  [DllImport("user32.dll")] public static extern bool EnumWindows(EnumProc p, IntPtr l);
  [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr h, out uint pid);
  [DllImport("user32.dll",CharSet=CharSet.Unicode)] public static extern int GetWindowText(IntPtr h, StringBuilder s, int n);
  [DllImport("user32.dll")] public static extern bool IsWindowVisible(IntPtr h);
  [DllImport("user32.dll")] public static extern bool IsIconic(IntPtr h);
  public static IntPtr ByTitle(uint target, string needle) {
    IntPtr found = IntPtr.Zero;
    EnumWindows((h,l)=>{ uint p; GetWindowThreadProcessId(h,out p); if (p==target) { var sb=new StringBuilder(512); GetWindowText(h,sb,512); if (sb.ToString().Contains(needle)) found=h; } return true; }, IntPtr.Zero);
    return found;
  }
  public static string Describe(IntPtr h) { var sb=new StringBuilder(512); GetWindowText(h,sb,512); return h + "|" + sb + "|visible=" + IsWindowVisible(h) + "|iconic=" + IsIconic(h); }
  [DllImport("user32.dll")] public static extern bool PostMessage(IntPtr h, uint m, IntPtr w, IntPtr l);
  [DllImport("user32.dll")] public static extern bool ShowWindowAsync(IntPtr h, int n);
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
}
'@
    return [Win184Find]::ByTitle([uint32]$procId, 'herness')
}

$restored = $false
try {
    Assert-Guard
    $old = @(Get-Process -Name herness-ui -ErrorAction SilentlyContinue)
    if ($old.Count -ne 1) { throw "expected one herness-ui, got $($old.Count)" }
    $oldPid = $old[0].Id
    Write-Output "OLD_PID=$oldPid"
    $h = Find-HernessWindow $oldPid
    Write-Output ("OLD_WINDOW=" + [Win184Find]::Describe($h))
    if ($h -eq [IntPtr]::Zero) { throw 'active window not found' }
    [Win184Find]::PostMessage($h, 0x0010, [IntPtr]::Zero, [IntPtr]::Zero) | Out-Null
    $closed = $false
    for ($i=0; $i -lt 25; $i++) { Start-Sleep -Milliseconds 400; if (-not (Get-Process -Id $oldPid -ErrorAction SilentlyContinue)) { $closed=$true; break } }
    Write-Output "GRACEFUL_CLOSE=$closed"
    if (-not $closed) { Stop-Process -Id $oldPid -Force; Start-Sleep -Milliseconds 800; Write-Output ("FORCED_STOP_REMAINING=" + [bool](Get-Process -Id $oldPid -ErrorAction SilentlyContinue)) }
    Assert-Guard

    $shot = Join-Path $out 'active-window.png'
    $p = Start-Process -FilePath 'C:\Users\Admin\herness-ui\herness-ui.exe' -ArgumentList @('--screenshot', $shot, '--screenshot-delay-ms', '5000', '--size', '1400x1000') -PassThru -WindowStyle Normal
    if (-not $p.WaitForExit(35000)) { $p.Kill(); throw 'screenshot1 timeout' }
    Write-Output "SHOT1_EXIT=$($p.ExitCode)"
    if (-not (Test-Path $shot)) { throw 'screenshot1 missing' }
    Write-Output ("SHOT1=" + (Get-Item $shot).Length)

    Assert-Guard
    $env:HERNESS_UI_DEMO_SHORTCUTS = '1'
    $shot2 = Join-Path $out 'active-window-focus-trap.png'
    $p2 = Start-Process -FilePath 'C:\Users\Admin\herness-ui\herness-ui.exe' -ArgumentList @('--screenshot', $shot2, '--screenshot-delay-ms', '5000', '--size', '1400x1000') -PassThru -WindowStyle Normal
    if (-not $p2.WaitForExit(35000)) { $p2.Kill(); throw 'screenshot2 timeout' }
    Remove-Item Env:\HERNESS_UI_DEMO_SHORTCUTS -ErrorAction SilentlyContinue
    Write-Output "SHOT2_EXIT=$($p2.ExitCode)"
    if (-not (Test-Path $shot2)) { throw 'screenshot2 missing' }
    Write-Output ("SHOT2=" + (Get-Item $shot2).Length)
} finally {
    Remove-Item Env:\HERNESS_UI_DEMO_SHORTCUTS -ErrorAction SilentlyContinue
    $alive = @(Get-Process -Name herness-ui -ErrorAction SilentlyContinue)
    if ($alive.Count -eq 0) {
        $new = Start-Process -FilePath 'C:\Users\Admin\herness-ui\herness-ui.exe' -PassThru -WindowStyle Normal
        Start-Sleep -Seconds 6
        $new.Refresh()
        Write-Output "RESTORED_PID=$($new.Id) TITLE=$($new.MainWindowTitle) RESPONDING=$($new.Responding)"
        $nh = Find-HernessWindow $new.Id
        Write-Output ("RESTORED_WINDOW=" + [Win184Find]::Describe($nh))
        if ($nh -ne [IntPtr]::Zero) {
            # Only restore visibility if another window took focus during startup.
            [Win184Find]::ShowWindowAsync($nh, 9) | Out-Null
            [Win184Find]::SetForegroundWindow($nh) | Out-Null
            Start-Sleep -Milliseconds 700
            Write-Output ("RESTORED_AFTER_SHOW=" + [Win184Find]::Describe($nh))
        }
        $restored = $true
    } else {
        Write-Output ("NOT_RESTORED_BY_SCRIPT_EXISTING=" + (($alive | ForEach-Object Id) -join ','))
    }
}
Write-Output "RESTORED=$restored"
