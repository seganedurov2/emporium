import sys
sys.path.insert(0, r"d:\emporium\emporium_python")
import tkinter as tk
from emporium_core.project.desktop.service import CampaignService
from emporium_core.project.ui.app import EmporiumApp
from emporium_core.project.ui import dialogs

service = CampaignService()
app = EmporiumApp(service, start=False)
app.update_idletasks()
print("root mapped:", app.winfo_viewable(), app.state(), flush=True)
app.deiconify()
app.update_idletasks()
print("after deiconify:", app.winfo_viewable(), app.state(), flush=True)

dialog = dialogs.NewGameDialog(app, app.theme)
app.update_idletasks()
print("dialog exists:", dialog.winfo_exists(), flush=True)
print("dialog viewable:", dialog.winfo_viewable(), flush=True)
print("dialog geometry:", dialog.winfo_geometry(), flush=True)
print("dialog state:", dialog.state(), flush=True)
dialog._cancel()
app.destroy()
