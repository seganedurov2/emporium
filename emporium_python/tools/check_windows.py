import ctypes
from ctypes import wintypes

user32 = ctypes.windll.user32
procs = set()
import subprocess
out = subprocess.run(["tasklist", "/FI", "IMAGENAME eq Emporium.exe", "/FO", "CSV"], capture_output=True, text=True).stdout
for line in out.splitlines()[1:]:
    parts = line.strip('"').split('","')
    if parts and parts[0] == "Emporium.exe":
        procs.add(int(parts[1]))

results = []
WNDENUMPROC = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
def cb(hwnd, lparam):
    pid = wintypes.DWORD()
    user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    if pid.value in procs:
        buf = ctypes.create_unicode_buffer(256)
        user32.GetWindowTextW(hwnd, buf, 256)
        if buf.value:
            results.append((pid.value, bool(user32.IsWindowVisible(hwnd)), buf.value))
    return True
user32.EnumWindows(WNDENUMPROC(cb), 0)
for r in results:
    print(r)
print("procs:", procs)
