# T-622 host metadata inventory only, no stream capture or writes to devices.
$ErrorActionPreference='Stop'
Add-Type -TypeDefinition ([IO.File]::ReadAllText((Join-Path 'C:\111\herness\tools' 'av_display_inventory_native.cs'),[Text.Encoding]::UTF8))
$display=[DisplayInventory622]::Read()
$cameras=@(Get-PnpDevice -Class Camera -ErrorAction SilentlyContinue | ForEach-Object {[ordered]@{class='Camera';name=$_.FriendlyName;instance=$_.InstanceId;status=$_.Status;present=$_.Present}})
$images=@(Get-PnpDevice -Class Image -ErrorAction SilentlyContinue | ForEach-Object {[ordered]@{class='Image';name=$_.FriendlyName;instance=$_.InstanceId;status=$_.Status;present=$_.Present}})
# Image class can include scanners/fingerprint readers, not all cards; no conclusion by name alone.
$camWmi=@(Get-CimInstance Win32_PnPEntity -Filter "PNPClass='Camera'" -ErrorAction SilentlyContinue | ForEach-Object {[ordered]@{name=$_.Name;status=$_.Status;present=$_.Present}})
$allWia=@(Get-ChildItem 'HKLM:\SYSTEM\CurrentControlSet\Control\DeviceClasses' -ErrorAction SilentlyContinue | Where-Object {$_.PSChildName -in @('{e5323777-f976-4f5b-9b55-b94699c46e44}','{6bdd1fc6-810f-11d0-bec7-08002be2092f}','{4d36e968-e325-11ce-bfc1-08002be10318}')} | ForEach-Object {$_.PSChildName})
$result=[ordered]@{scope='Read-only Windows hardware/device interface metadata, not a verified video capture stream. No capture card device opened, no content read, no admin installations.';session=$env:SESSIONNAME;os=[Environment]::OSVersion.Version.ToString();graphics_interface=$display;camera_class_devices=$cameras;image_class_devices=$images;camera_pnp_entities=$camWmi;device_classes_with_registry_records=$allWia;as_admin=$false
# Print only JSON; PowerShell warnings stderr not parsed.
};[Console]::Out.Write(($result | ConvertTo-Json -Depth 14))
