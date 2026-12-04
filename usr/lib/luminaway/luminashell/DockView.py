import gi
gi.require_version("Gtk", "3.0")
from gi.repository import Gtk, Gdk, GdkPixbuf, GLib, Pango
from datetime import datetime
from pathlib import Path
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

        self.running_scroll = Gtk.ScrolledWindow()
        self.running_scroll.set_name("dock-running-scroll")
        self.running_scroll.set_policy(Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.NEVER)
        self.running_scroll.set_propagate_natural_width(False)
        self.running_scroll.set_hexpand(True)
        self.running_scroll.add(self.running_box)
        self.running_scroll.connect("scroll-event", self._on_running_scroll)
        self.pack_start(self.running_scroll, True, True, 0)

        status_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        status_box.set_halign(Gtk.Align.END)

        self.battery = Gtk.Label()
        self.battery.set_name("dock-battery")
        self.battery.set_halign(Gtk.Align.END)
        status_box.pack_start(self.battery, False, False, 0)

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
        self._update_battery()
        GLib.timeout_add_seconds(15, self._update_battery)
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

    def _on_running_scroll(self, widget, event):
        adj = widget.get_hadjustment()
        if adj is None:
            return False
        step = max(adj.get_step_increment() * 3, 40)
        if event.direction == Gdk.ScrollDirection.UP:
            adj.set_value(max(adj.get_lower(), adj.get_value() - step))
            return True
        if event.direction == Gdk.ScrollDirection.DOWN:
            adj.set_value(min(adj.get_upper() - adj.get_page_size(), adj.get_value() + step))
            return True
        if event.direction == Gdk.ScrollDirection.SMOOTH and event.delta_y != 0:
            adj.set_value(max(adj.get_lower(), min(adj.get_upper() - adj.get_page_size(), adj.get_value() + event.delta_y * step)))
            return True
        return False

    def _read_battery_file(self, path):
        try:
            return Path(path).read_text().strip()
        except Exception:
            return ""

    def _update_battery(self):
        base = Path("/sys/class/power_supply")
        batteries = sorted(base.glob("BAT*")) if base.exists() else []
        if not batteries:
            self.battery.set_visible(False)
            return True

        battery = batteries[0]
        capacity = self._read_battery_file(battery / "capacity")
        status = self._read_battery_file(battery / "status").lower()
        if not capacity:
            self.battery.set_visible(False)
            return True

        try:
            level = max(0, min(100, int(capacity)))
        except ValueError:
            self.battery.set_visible(False)
            return True

        if status == "charging":
            icon = "⚡"
        elif level <= 15:
            icon = ""
        elif level <= 35:
            icon = ""
        elif level <= 60:
            icon = ""
        elif level <= 85:
            icon = ""
        else:
            icon = ""

        self.battery.set_text(f"{icon} {level}%")
        self.battery.set_tooltip_text(f"Battery: {level}% ({status or 'unknown'})")
        self.battery.set_visible(True)
        return True

    def _update_clock(self):
        now = datetime.now()
        self.clock.set_label(
            f"{now:%H:%M}\n{DAYS[now.weekday()]} {now.day} {MONTHS[now.month - 1]}"
        )
        return True

    def _power_off(self, button):
        Popen(["systemctl", "poweroff"])