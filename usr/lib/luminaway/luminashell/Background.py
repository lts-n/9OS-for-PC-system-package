import os
import gi
gi.require_version("Gtk", "3.0")
gi.require_version("GtkLayerShell", "0.1")
gi.require_version("WebKit2", "4.1")
from gi.repository import Gio, Gtk, GtkLayerShell, WebKit2
from subprocess import Popen
from Screen import Screen

screen_object = Screen(0)



class Background(Gtk.Window):
    def __init__(self):
        super().__init__(title="focus_disabled_window")

        GtkLayerShell.init_for_window(self)
        GtkLayerShell.set_layer(self, GtkLayerShell.Layer.BACKGROUND)
        GtkLayerShell.set_anchor(self, GtkLayerShell.Edge.TOP, True)
        GtkLayerShell.set_anchor(self, GtkLayerShell.Edge.BOTTOM, True)
        GtkLayerShell.set_anchor(self, GtkLayerShell.Edge.LEFT, True)
        GtkLayerShell.set_anchor(self, GtkLayerShell.Edge.RIGHT, True)

        self.set_default_size(screen_object.width(), screen_object.height())

        self.set_decorated(False)
        self.set_resizable(False)

        self.webview = WebKit2.WebView()
        self.webview.connect("context-menu", self._on_context_menu)
        base_uri = Gio.File.new_for_path(os.path.abspath(".")).get_uri() + "/"
        with open("Background.html", "r") as f:
            WALLPAPER_HTML = f.read()
        self.webview.load_html(WALLPAPER_HTML, base_uri)
        self.add(self.webview)

    def _on_context_menu(self, webview, context_menu, event, hit_test_result):
        context_menu.remove_all()

        settings_action = Gtk.Action("open_settings", "Open 9OS System Settings", None, None)
        settings_action.connect("activate", lambda *_: Popen([
            "python3",
            "/usr/lib/lib9osforpc/webappframework/main.py",
            "http://localhost:8000/apps/settings",
        ]))
        context_menu.append(WebKit2.ContextMenuItem.new(settings_action))

        terminal_action = Gtk.Action("open_alacritty", "Alacritty", None, None)
        terminal_action.connect("activate", lambda *_: Popen(["alacritty"]))
        context_menu.append(WebKit2.ContextMenuItem.new(terminal_action))

        return False