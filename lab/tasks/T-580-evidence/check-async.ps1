$ErrorActionPreference='Stop'
Add-Type -AssemblyName System.Runtime.WindowsRuntime
[System.Threading.Tasks.WindowsRuntimeSystemExtensions].GetMethods() | Select-Object Name,IsStatic,ToString
$null=[Windows.Foundation.IAsyncOperation`1,Windows.Foundation,ContentType=WindowsRuntime]
[System.AppDomain]::CurrentDomain.GetAssemblies() | Where-Object FullName -Match 'Windows|Runtime' | Select-Object -ExpandProperty FullName
