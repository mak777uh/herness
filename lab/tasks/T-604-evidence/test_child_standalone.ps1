# diagnostic: does the child print its handshake when stdout is redirected?
param([switch]$Child)
Add-Type -AssemblyName System.Windows.Forms
$form = New-Object System.Windows.Forms.Form
$form.Text = "diag"
$form.Add_Shown({
    [Console]::Out.WriteLine('{"hwnd": 1, "pid": 2}')
    [Console]::Out.Flush()
    [Console]::Error.WriteLine("handshake written")
    $form.Close()
})
[System.Windows.Forms.Application]::Run($form)
