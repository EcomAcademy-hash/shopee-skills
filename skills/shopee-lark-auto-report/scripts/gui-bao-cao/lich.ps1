# Dat lich gui bao cao (gio = send_time trong config.json) bang Task Scheduler. Che do: KiemTra (khong dang ky gi) | Bat | Tat | Xem
param([ValidateSet('KiemTra','Bat','Tat','Xem')][string]$CheDo = 'KiemTra')
$ErrorActionPreference = 'Stop'
$Thu = $PSScriptRoot
$Cfg = Get-Content -LiteralPath (Join-Path (Split-Path $Thu) 'config.json') -Raw -Encoding UTF8 | ConvertFrom-Json
$Gio = if ($Cfg.send_time) { [string]$Cfg.send_time } else { '09:00' }
$Phut = [TimeSpan]::ParseExact($Gio, 'hh\:mm', [Globalization.CultureInfo]::InvariantCulture)
$Ten = "WIN - $($Cfg.shop_user) - gui bao cao ngay"
$Pyw = Get-ChildItem -Path (Join-Path $env:LOCALAPPDATA 'Programs\Python\Python3*') -Filter pythonw.exe -Recurse -Depth 1 -ErrorAction SilentlyContinue | Select-Object -Last 1 -ExpandProperty FullName
$Run = Join-Path $Thu 'gui_bao_cao.py'
function Xem {
  $t = Get-ScheduledTask -TaskName $Ten -ErrorAction SilentlyContinue
  if (-not $t) { Write-Output '[--] Chua co lich nay tren may'; return }
  $i = $t | Get-ScheduledTaskInfo
  Write-Output "[OK] Trang thai: $($t.State) | Lan toi: $($i.NextRunTime) | Lan gan nhat: $($i.LastRunTime) ma $($i.LastTaskResult)"
  Write-Output "[OK] Chay song song: $($t.Settings.MultipleInstances) | Chay bu: $($t.Settings.StartWhenAvailable)"
}
try {
  if ($CheDo -eq 'Xem') { Xem; exit 0 }
  if ($CheDo -eq 'Tat') { Disable-ScheduledTask -TaskName $Ten | Out-Null; Write-Output '[OK] Da TAT lich (khong xoa)'; Xem; exit 0 }
  if (-not $Pyw) { throw 'Khong thay pythonw.exe. Cai Python truoc.' }
  foreach ($f in $Pyw, $Run) { if (-not (Test-Path -LiteralPath $f)) { throw "Khong thay file: $f" } }
  # Bat dau tu ngay mai, de khong chay bu ngay khi vua dang ky
  $act = New-ScheduledTaskAction -Execute $Pyw -Argument "-B `"$Run`" --tu-dong" -WorkingDirectory $Thu
  $trg = New-ScheduledTaskTrigger -Daily -At ((Get-Date).Date.AddDays(1).Add($Phut))
  $set = New-ScheduledTaskSettingsSet -MultipleInstances IgnoreNew -StartWhenAvailable -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -ExecutionTimeLimit (New-TimeSpan -Hours 1)
  $usr = New-ScheduledTaskPrincipal -UserId ([Security.Principal.WindowsIdentity]::GetCurrent().Name) -LogonType Interactive -RunLevel Limited
  $task = New-ScheduledTask -Action $act -Trigger $trg -Settings $set -Principal $usr -Description "Gui bao cao ngay $($Cfg.shop_user), khong can Claude. Tat: tat_lich.bat"
  if ($CheDo -eq 'KiemTra') {
    Write-Output "[OK] Cau hinh lich hop le, CHUA dang ky. Lan dau neu bat hom nay: $($trg.StartBoundary)"
    Xem; exit 0
  }
  if (-not (Test-Path -LiteralPath (Join-Path $Thu 'DA_DUYET.txt'))) { throw 'Chua co DA_DUYET.txt (chua duyet / chua tat tac vu Claude cu). Khong dat lich.' }
  Register-ScheduledTask -TaskName $Ten -InputObject $task -Force | Out-Null
  Write-Output '[OK] Da BAT lich'; Xem; exit 0
} catch { Write-Output "[LOI] $($_.Exception.Message)"; exit 1 }
