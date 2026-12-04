import sys, faulthandler, os
sys.argv=["main.py"]
sys.path.insert(0, r"d:\emporium\emporium_python")
os.chdir(r"d:\emporium\emporium_python")
faulthandler.dump_traceback_later(25, exit=True)
from emporium_core.project.desktop.service import CampaignService
from emporium_core.project.ui.app import EmporiumApp
service = CampaignService()
app = EmporiumApp(service)
print("APP CREATED", flush=True)
app.mainloop()
