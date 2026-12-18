param([string]$Kernel = 'vmlinuz-lts', [int]$Seconds = 25, [string]$Initrd = '')
$ErrorActionPreference = 'Stop'
$root = 'C:\111\herness'
$qemu = 'C:\Program Files\qemu\qemu-system-x86_64.exe'
$out = Join-Path $root ('lab\tasks\T-348-evidence\guest-' + $Kernel + '.out.txt')
$err = $out + '.err'
Remove-Item $out, $err -ErrorAction SilentlyContinue
$initrdPath = if ($Initrd) { $Initrd } else { Join-Path $root 'core-rs\boot\initramfs.cpio.gz' }
$args = @('-m','256','-smp','1','-kernel',(Join-Path $root ('core-rs\boot\' + $Kernel)),'-initrd',$initrdPath,'-append','"console=ttyS0 panic=-1"','-nographic','-no-reboot')
$p = Start-Process -FilePath $qemu -ArgumentList $args -RedirectStandardOutput $out -RedirectStandardError $err -PassThru
Start-Sleep -Seconds $Seconds
if (-not $p.HasExited) { try { $p.Kill() } catch {} }
Start-Sleep -Milliseconds 500
Write-Output ('QEMU_RC=' + $p.ExitCode)
if (Test-Path $out) { Select-String -Path $out -Pattern 'sandbox-allowlist|sandbox:|ядро:|паника|Kernel panic|hs-core' | ForEach-Object { $_.Line } | Select-Object -Last 15 }
if (Test-Path $err) { Get-Content $err -ErrorAction SilentlyContinue | Select-Object -Last 3 }
