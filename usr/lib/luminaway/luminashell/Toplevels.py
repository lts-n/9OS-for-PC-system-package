from gi.repository import GLib
from pywayland.client import Display
from protocols.wayland import WlSeat
from protocols.wlr_foreign_toplevel_management_unstable_v1 import (
    ZwlrForeignToplevelHandleV1,
    ZwlrForeignToplevelManagerV1,
)


class Toplevel:
    def __init__(self, handle, owner):
        self.handle = handle
        self.owner = owner
        self.title = ""
        self.app_id = ""
        self.states = set()
        handle.dispatcher["title"] = self._title
        handle.dispatcher["app_id"] = self._app_id
        handle.dispatcher["state"] = self._state
        handle.dispatcher["done"] = self._changed
        handle.dispatcher["closed"] = self._closed

    @property
    def minimized(self):
        return "minimized" in self.states

    @property
    def maximized(self):
        return "maximized" in self.states

    @property
    def activated(self):
        return "activated" in self.states

    def toggle(self):
        if self.minimized:
            self.handle.unset_minimized()
            if self.owner.seat is not None:
                self.handle.activate(self.owner.seat)
        elif self.activated:
            self.handle.set_minimized()
        elif self.owner.seat is not None:
            self.handle.activate(self.owner.seat)
        self.owner.display.flush()

    def toggle_maximized(self):
        if self.maximized:
            self.handle.unset_maximized()
        else:
            self.handle.set_maximized()
        self.owner.display.flush()

    def _title(self, proxy, title):
        self.title = title

    def _app_id(self, proxy, app_id):
        self.app_id = app_id

    def _state(self, proxy, values):
        if isinstance(values, (bytes, bytearray)):
            values = [
                int.from_bytes(values[i:i + 4], "little")
                for i in range(0, len(values), 4)
            ]
        states = set()
        for value in values:
            try:
                states.add(ZwlrForeignToplevelHandleV1.state(value).name)
            except (ValueError, TypeError):
                pass
        self.states = states

    def _changed(self, proxy):
        self.owner.changed()

    def _closed(self, proxy):
        self.owner.remove(self)


class Toplevels:
    def __init__(self, on_change):
        self.on_change = on_change
        self.toplevels = []
        self.seat = None
        self.manager = None
        self.display = Display()
        self.display.connect()
        self.registry = self.display.get_registry()
        self.registry.dispatcher["global"] = self._global
        self.display.roundtrip()
        self.display.flush()
        GLib.io_add_watch(
            self.display.get_fd(), GLib.IO_IN | GLib.IO_HUP, self._dispatch
        )

    def changed(self):
        self.on_change()

    def remove(self, toplevel):
        if toplevel not in self.toplevels:
            return
        self.toplevels.remove(toplevel)
        toplevel.handle.destroy()
        self.changed()

    def _global(self, registry, name, interface, version):
        if interface == WlSeat.name and self.seat is None:
            self.seat = registry.bind(name, WlSeat, 1)
        elif interface == ZwlrForeignToplevelManagerV1.name and self.manager is None:
            self.manager = registry.bind(
                name,
                ZwlrForeignToplevelManagerV1,
                min(version, ZwlrForeignToplevelManagerV1.version),
            )
            self.manager.dispatcher["toplevel"] = self._toplevel
            self.manager.dispatcher["finished"] = self._finished

    def _dispatch(self, fd, condition):
        try:
            self.display.read()
            self.display.dispatch()
        except Exception:
            return False
        return True

    def _toplevel(self, manager, handle):
        self.toplevels.append(Toplevel(handle, self))
        self.changed()

    def _finished(self, manager):
        self.manager = None
