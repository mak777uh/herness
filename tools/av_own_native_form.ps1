#requires -Version 5.1
# T-606 own-launched WinForms fixture only. STA, no foreign app, no input or click dispatch.
$ErrorActionPreference='Stop'
Add-Type -AssemblyName System.Windows.Forms
Add-Type -AssemblyName System.Drawing
[System.Windows.Forms.Application]::EnableVisualStyles()
$form=[System.Windows.Forms.Form]::new()
$form.Text='AV Own Invoice';$form.StartPosition=[System.Windows.Forms.FormStartPosition]::Manual;$form.Location=[System.Drawing.Point]::new(32,32)
$form.ClientSize=[System.Drawing.Size]::new(600,178);$form.BackColor=[System.Drawing.Color]::FromArgb(238,243,248)
$form.FormBorderStyle=[System.Windows.Forms.FormBorderStyle]::FixedSingle;$form.MaximizeBox=$false;$form.MinimizeBox=$false
$label=[System.Windows.Forms.Label]::new();$label.Name='invoice_caption';$label.Text='Export saved. Invoice 2026.';$label.Font=[System.Drawing.Font]::new('Segoe UI',17);$label.Location=[System.Drawing.Point]::new(24,18);$label.Size=[System.Drawing.Size]::new(545,38);$label.BackColor=$form.BackColor
$edit=[System.Windows.Forms.TextBox]::new();$edit.Name='order_reference';$edit.Text='Reference INV-0420. Total $27.00';$edit.Font=$label.Font;$edit.Location=[System.Drawing.Point]::new(24,65);$edit.Size=[System.Drawing.Size]::new(455,34)
$button=[System.Windows.Forms.Button]::new();$button.Name='save_control';$button.Text='Save';$button.Font=$label.Font;$button.Location=[System.Drawing.Point]::new(24,113);$button.Size=[System.Drawing.Size]::new(102,36)
$form.Controls.AddRange([System.Windows.Forms.Control[]]@($label,$edit,$button))
$form.Show();[System.Windows.Forms.Application]::DoEvents();Start-Sleep -Milliseconds 60;[System.Windows.Forms.Application]::DoEvents()
try {
  [Console]::WriteLine('OWN_WINFORMS='+([ordered]@{pid=$PID;hwnd=$form.Handle.ToInt64();title=$form.Text;client=[int[]]@($form.ClientSize.Width,$form.ClientSize.Height);dpi=$form.DeviceDpi;controls=@(@{kind=$label.GetType().FullName;name=$label.Name;text=$label.Text},@{kind=$edit.GetType().FullName;name=$edit.Name;text=$edit.Text},@{kind=$button.GetType().FullName;name=$button.Name;text=$button.Text})}|ConvertTo-Json -Compress -Depth 5))
  [Console]::Out.Flush()
  Start-Sleep -Seconds 25
} finally {
  $form.Close();$form.Dispose()
}
