Add-Type @"
using System;
using System.Text;
using System.Runtime.InteropServices;
public class WinEnum {
  public delegate bool EnumWindowsProc(IntPtr h, IntPtr l);
  [DllImport("user32.dll")] public static extern bool EnumWindows(EnumWindowsProc cb, IntPtr l);
  [DllImport("user32.dll")] public static extern int GetWindowText(IntPtr h, StringBuilder s, int n);
  [DllImport("user32.dll")] public static extern bool IsWindowVisible(IntPtr h);
  [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr h, out uint pid);
}
"@
$cb = [WinEnum+EnumWindowsProc]{
  param($h, $l)
  $sb = New-Object System.Text.StringBuilder 256
  [WinEnum]::GetWindowText($h, $sb, 256) | Out-Null
  $pid2 = [uint32]0
  [WinEnum]::GetWindowThreadProcessId($h, [ref]$pid2) | Out-Null
  $vis = [WinEnum]::IsWindowVisible($h)
  if ($pid2 -in 6232,7316) { Write-Output ("hwnd={0} pid={1} visible={2} title='{3}'" -f $h, $pid2, $vis, $sb.ToString()) }
  return $true
}
[WinEnum]::EnumWindows($cb, [IntPtr]::Zero) | Out-Null
Write-Output "done"
