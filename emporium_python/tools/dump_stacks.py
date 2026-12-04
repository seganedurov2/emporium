import sys, faulthandler, traceback
sys.argv = ["main.py"]
sys.path.insert(0, r"d:\emporium\emporium_python")
import os
os.chdir(r"d:\emporium\emporium_python")
faulthandler.dump_traceback_later(30, exit=False)
from emporium_core.project.desktop.service import CampaignService
from emporium_core.project.ui.app import EmporiumApp
try:
    service = CampaignService()
    app = EmporiumApp(service)
    print("APP CREATED", flush=True)
    app.mainloop()
except Exception:
    traceback.print_exc()
    input("press enter")
