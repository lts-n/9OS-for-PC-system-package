import gi
gi.require_version("Gtk", "3.0")
from gi.repository import Gtk, Gdk, GdkPixbuf, GLib, Pango
from datetime import datetime
from Dock import Dock
from Toplevels import Toplevels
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
        self.pack_start(self.apps_box, False, False, 0)

        self.running_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        self.running_box.set_name("dock-running-box")
        self.running_buttons = {}
        self.pack_start(self.running_box, False, False, 0)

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
        self.toplevels = Toplevels(self._sync_toplevels)

    def _sync_toplevels(self):
        current = {toplevel.handle for toplevel in self.toplevels.toplevels}
        for handle, button in list(self.running_buttons.items()):
            if handle not in current:
                self.running_box.remove(button)
                del self.running_buttons[handle]

        for toplevel in self.toplevels.toplevels:
            button = self.running_buttons.get(toplevel.handle)
            if button is None:
                button = Gtk.Button()
                button.set_name("dock-running-button")
                label = Gtk.Label()
                label.set_name("dock-running-label")
                label.set_halign(Gtk.Align.START)
                label.set_valign(Gtk.Align.CENTER)
                label.set_ellipsize(Pango.EllipsizeMode.END)
                label.set_max_width_chars(28)
                button.add(label)
                button.connect("clicked", self._running_clicked, toplevel)
                button.connect("button-press-event", self._running_press, toplevel)
                self.running_buttons[toplevel.handle] = button
                self.running_box.pack_start(button, False, False, 0)

            label = toplevel.title or toplevel.app_id or "App"
            button.get_child().set_text(label)
            button.set_tooltip_text(
                f"{label}\nClick: minimize/restore\nRight click: maximize/restore"
            )
            context = button.get_style_context()
            context.remove_class("dock-active")
            context.remove_class("dock-minimized")
            if toplevel.activated:
                context.add_class("dock-active")
            if toplevel.minimized:
                context.add_class("dock-minimized")

        self.running_box.show_all()

    def _running_clicked(self, button, toplevel):
        toplevel.toggle()

    def _running_press(self, button, event, toplevel):
        if event.button != 3:
            return False
        toplevel.toggle_maximized()
        return True

    def _update_clock(self):
        now = datetime.now()
        self.clock.set_label(
            f"{now:%H:%M}\n{DAYS[now.weekday()]} {now.day} {MONTHS[now.month - 1]}"
        )
        return True

    def _power_off(self, button):
        Popen(["systemctl", "poweroff"])