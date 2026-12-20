#requires -Version 5.1
$ErrorActionPreference='Stop'
'STA='+[Threading.Thread]::CurrentThread.ApartmentState.ToString();'PSVersion='+$PSVersionTable.PSVersion.ToString()
Add-Type -AssemblyName UIAutomationClient
Add-Type -AssemblyName UIAutomationTypes
'UIAutomationClient='+[System.Windows.Automation.AutomationElement].Assembly.FullName
'UIAutomationTypes='+[System.Windows.Automation.ControlType].Assembly.FullName
$argv2=@('-B','tools/av_uia_own_tk.py')
$python='C:\Users\Admin\AppData\Local\Programs\Python\Python313\python.exe'
$sep=[IO.Path]::DirectorySeparatorChar
$psi=[System.Diagnostics.ProcessStartInfo]::new($python,[string]::Join(' ',[string[]]@('-B','tools/av_uia_own_tk.py')))
$psi.UseShellExecute=$false;$psi.RedirectStandardOutput=$true;$psi.RedirectStandardError=$true
# Redirected pipes plus CreateNoWindow false: yes Tk can still display. No console input read.
$proc=[System.Diagnostics.Process]::Start($psi)
try {
    $line=$proc.StandardOutput.ReadLine();if([string]::IsNullOrEmpty($line)){throw ('Own Tk missing stdout '+$proc.StandardError.ReadToEnd())}
    '$INIT='+$line
    $info=$line|ConvertFrom-Json
    $walker=[System.Windows.Automation.TreeWalker]::ControlViewWalker
    $raw=[System.Windows.Automation.AutomationElement]::FromHandle([IntPtr]$info.hwnd)
    'CONTROL_VIEW=' + $(if($null -eq $raw){'none'}else{$walker.GetFirstChild($raw).Current.ControlType.ProgrammaticName})
    try {
        $root=[System.Windows.Automation.AutomationElement]::FromHandle([IntPtr]$info.hwnd)
        'FROM_HANDLE_RETURNED='+($null -ne $root)
        if($null -ne $root){
            'ROOT='+$root.Current.Name+' type='+$root.Current.ControlType.ProgrammaticName
            if($info.pid -ne $proc.Id){throw 'OWN_HANDLE_EXIT_GUARD'}
            $all=$root.FindAll([System.Windows.Automation.TreeScope]::Children,[System.Windows.Automation.Condition]::TrueCondition)
            'DESCENDANT_COUNT='+$all.Count
            for($i=0;$i -lt $all.Count;$i++){$d=$all.Item($i);'CHILD name=[' + $d.Current.Name + '] type=' + $d.Current.ControlType.ProgrammaticName}
        }
    } catch {
        $ex=$_.Exception;while($null -ne $ex){'UIA_EXCEPTION='+$ex.GetType().FullName+' HRESULT=0x'+([int64]$ex.HResult).ToString('X8')+' MESSAGE='+$ex.Message;$ex=$ex.InnerException}
        exit 32
    }
} finally {
    if(-not $proc.WaitForExit(19000)){$proc.Kill();$proc.WaitForExit(3000)}
    'OWN_TK_EXIT='+$proc.ExitCode
    $e=$proc.StandardError.ReadToEnd();if($e){'TK_STDERR='+$e.Substring(0,[Math]::Min($e.Length,900))}
}
