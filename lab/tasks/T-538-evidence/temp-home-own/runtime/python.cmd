@echo off
rem Runtime shim for accept-run on this host.
rem WSL default user mak777uh has no CAP_SYS_ADMIN, so `mount -o loop` inside
rem bin/build_room.py --check and bin/extract_journal.py fails. For those two scripts we
rem put this dir on PYTHONPATH: sitecustomize.py adds `-u root` to their `wsl` calls.
rem Tracked herness files are not modified.
setlocal
set "PY=C:\Users\Admin\AppData\Local\Programs\Python\Python313\python.exe"
if not exist "%PY%" set "PY=python"
set "ARGS=%*"
echo(%ARGS%| findstr /i /c:"build_room.py" /c:"extract_journal.py" >nul
if not errorlevel 1 set "PYTHONPATH=%~dp0."
"%PY%" %*
exit /b %errorlevel%
