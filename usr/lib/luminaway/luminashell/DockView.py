import gi
gi.require_version("Gtk", "3.0")
from gi.repository import Gtk, Gdk, GdkPixbuf, GLib
from datetime import datetime
from Dock import Dock
from subprocess import Popen, PIPE


dock_object = Dock()
DAYS = ("mon", "tue", "wed", "thu", "fri", "sat", "sun")
MONTHS = ("jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec")

def run(path):
    if path.endswith(".py"):
        com = Popen(f"python3 {path}", shell=True)
    else:
        Popen(path, shell=True)

class DockView(Gtk.Box):
    def __init__(self):
        super().__init__(
            orientation=Gtk.Orientation.HORIZONTAL,
            spacing=12
        )

        self.set_name("dock")
        css_provider = Gtk.CssProvider()
        css_provider.load_from_path("css/dockviewStylesheet.css")

        Gtk.StyleContext.add_provider_for_screen(
            Gdk.Screen.get_default(),
            css_provider,
            Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION
        )

        self.set_halign(Gtk.Align.FILL)
        self.set_valign(Gtk.Align.CENTER)

        self.apps_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        self.apps_box.set_halign(Gtk.Align.START)
        self.pack_start(self.apps_box, True, True, 0)

        status_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        status_box.set_halign(Gtk.Align.END)

        self.clock = Gtk.Label()
        self.clock.set_name("dock-clock")
        self.clock.set_justify(Gtk.Justification.RIGHT)
        status_box.pack_start(self.clock, False, False, 0)

        power = Gtk.Button()
        power.set_name("dock-power")
        power.set_image(Gtk.Image.new_from_icon_name("system-shutdown-symbolic", Gtk.IconSize.BUTTON))
        power.set_tooltip_text("Power off")
        power.connect("clicked", self._power_off)
        status_box.pack_start(power, False, False, 0)

        self.pack_end(status_box, False, False, 0)

        apps = dock_object.returndock()

        for app in apps:
            try:
                path = apps[app]["path"]
                btn = Gtk.Button()
                btn.set_name("dock-button")
                pixbuf = GdkPixbuf.Pixbuf.new_from_file_at_size(apps[app]["icon"], 32, 32)
                btn.set_image(Gtk.Image.new_from_pixbuf(pixbuf))
                btn.connect(
                    "clicked",
                    lambda *_ , p=path: run(p)
                )
                self.apps_box.pack_start(btn, False, False, 0)
            except: pass

        self._update_clock()
        GLib.timeout_add_seconds(1, self._update_clock)

    def _update_clock(self):
        now = datetime.now()
        self.clock.set_label(
            f"{now:%H:%M}\n{DAYS[now.weekday()]} {now.day} {MONTHS[now.month - 1]}"
        )
        return True

    def _power_off(self, button):
        Popen(["systemctl", "poweroff"])