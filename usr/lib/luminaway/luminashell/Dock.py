from xdg.DesktopEntry import DesktopEntry 
from subprocess import run, PIPE
from gi.repository import Gtk, GdkPixbuf
from gi.repository import Gio

gms = "python3 /usr/lib/lib9osforpc/webappframework/main.py http://guadaware-ms.rf.gd/"
webapp = "python3 /usr/lib/lib9osforpc/webappframework/main.py http://localhost:8000/apps/"
icons_dir = "../../../share/icons/hicolor/128x128/apps/"

class Dock:
    def __init__(self):
        self.dock_files = {
            "Launchpad": {
                "path": f"apps/launchpad/View.py",
                "icon": f"{icons_dir}9os-launchpad.png",
            },
            "Nautilus": {
                "path": "nautilus",
                "icon": f"{icons_dir}9os-fmlegacy.png",
            },
            "Safari": {
                "path": f"{webapp}safari",
                "icon": f"{icons_dir}safari.png",
            },
            
        }
    def returndock(self):
        return self.dock_files
    
    def _getDefault(self, mime_type):
        app_info = Gio.AppInfo.get_default_for_type(mime_type, False)
        if app_info:
            return app_info.get_executable()
        return None