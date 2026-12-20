#requires -Version 5.1
$ErrorActionPreference='Stop'
[Console]::WriteLine('STA=' + [Threading.Thread]::CurrentThread.ApartmentState.ToString())
[Console]::WriteLine('PSVersion=' + $PSVersionTable.PSVersion.ToString())
Add-Type -AssemblyName UIAutomationClient
Add-Type -AssemblyName UIAutomationTypes
[Console]::WriteLine('UIAutomationClient=' + [System.Windows.Automation.AutomationElement].Assembly.FullName)
[Console]::WriteLine('UIAutomationTypes=' + [System.Windows.Automation.ControlType].Assembly.FullName)
$helper = @'
import tkinter as t, json, time, os
r=t.Tk(); r.withdraw(); r.title('AV UIA diagnostic own window'); r.geometry('520x150+32+32')
t.Label(r,text='Export saved. Invoice 2026.').pack(); t.Button(r,text='Save',command=lambda:None).pack()
r.update(); r.deiconify(); r.lift(); r.update(); r.update_idletasks(); r.update()
print(json.dumps({'pid':os.getpid(),'hwnd':r.winfo_id(),'title':r.title(),'size':[r.winfo_width(),r.winfo_height()]}),flush=True)
try: r.after(14000,r.quit);r.mainloop()
finally: r.destroy()
'@
# One fresh helper process, solely our Tk window; UIA reads handle from this process output, no stranger window.
$psi=[System.Diagnostics.ProcessStartInfo]::new()
$psi.FileName='C:\Users\Admin\AppData\Local\Programs\Python\Python313\python.exe'
$psi.Arguments='-B -u -c "' + ($helper -replace "`n",' ; ') + '"'
$psi.UseShellExecute=$false;$psi.RedirectStandardOutput=$true;$psi.RedirectStandardError=$true;$psi.CreateNoWindow=$false
$proc=[System.Diagnostics.Process]::Start($psi)
try {
    $line=$proc.StandardOutput.ReadLine();if([string]::IsNullOrEmpty($line)){throw ('Own Tk missing stdout '+$proc.StandardError.ReadToEnd())}
    '$INIT='+$line
    $info=$line|ConvertFrom-Json
    try {
        $root=[System.Windows.Automation.AutomationElement]::FromHandle([IntPtr]$info.hwnd)
        'FROM_HANDLE_RETURNED='+($null -ne $root)
        if($null -ne $root){
            'ROOT='+$root.Current.Name+' type='+$root.Current.ControlType.ProgrammaticName
            $all=$root.FindAll([System.Windows.Automation.TreeScope]::Descendants,[System.Windows.Automation.Condition]::TrueCondition)
            'DESCENDANT_COUNT='+$all.Count
            for($i=0;$i -lt $all.Count;$i++){$d=$all.Item($i);'CHILD name=[' + $d.Current.Name + '] type=' + $d.Current.ControlType.ProgrammaticName}
        }
    } catch {
        $ex=$_.Exception;while($null -ne $ex){'UIA_EXCEPTION='+$ex.GetType().FullName+' HRESULT=0x'+([int64]$ex.HResult).ToString('X8')+' MESSAGE='+$ex.Message;$ex=$ex.InnerException}
        exit 32
    }
} finally {
    if(-not $proc.WaitForExit(7000)){$proc.Kill();$proc.WaitForExit(3000)}
    'OWN_TK_EXIT='+$proc.ExitCode
    $e=$proc.StandardError.ReadToEnd();if($e){'TK_STDERR='+$e.Substring(0,[Math]::Min($e.Length,900))}
}
