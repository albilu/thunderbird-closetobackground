"""Lock-aware, bounded recovery from a temporarily missing desktop tray."""

from dataclasses import dataclass
from gi.repository import Gio

RECONNECT_GRACE = 3.0


class TrayRecovery:
    def __init__(self):
        self.armed = False
        self.missing_since = None

    def recovering(self, available, locked, now):
        if available:
            self.armed = True
            self.missing_since = None
            return False
        if not self.armed:
            return False
        if locked:
            self.missing_since = None
            return True
        if self.missing_since is None:
            self.missing_since = now
        if now - self.missing_since >= RECONNECT_GRACE:
            self.armed = False
            return False
        return True

    def reset(self):
        self.armed = False
        self.missing_since = None


@dataclass
class LockState:
    active: bool = False
    revision: int = 0


class SessionLock:
    """Observe existing screensavers asynchronously without activating one."""
    def __init__(self):
        self.states = []
        self.proxies = []
        self.cancellable = Gio.Cancellable()
        for name, path, interface in (
            ("org.gnome.Shell.ScreenShield", "/org/gnome/ScreenSaver", "org.gnome.ScreenSaver"),
            ("org.gnome.ScreenSaver", "/org/gnome/ScreenSaver", "org.gnome.ScreenSaver"),
            ("org.freedesktop.ScreenSaver", "/org/freedesktop/ScreenSaver", "org.freedesktop.ScreenSaver"),
        ):
            state = LockState()
            self.states.append(state)
            Gio.DBusProxy.new_for_bus(
                Gio.BusType.SESSION,
                Gio.DBusProxyFlags.DO_NOT_AUTO_START | Gio.DBusProxyFlags.DO_NOT_LOAD_PROPERTIES,
                None, name, path, interface, self.cancellable, self.ready, state)

    @property
    def locked(self):
        return any(state.active for state in self.states)

    def ready(self, _source, result, state):
        from gi.repository import GLib
        try:
            proxy = Gio.DBusProxy.new_for_bus_finish(result)
        except GLib.Error:
            return
        if self.cancellable.is_cancelled():
            return
        proxy.connect("g-signal", self.signal, state)
        proxy.connect("notify::g-name-owner", self.owner_changed, state)
        self.proxies.append(proxy)
        self.query(proxy, state)

    def signal(self, _proxy, _sender, name, parameters, state):
        if name == "ActiveChanged" and parameters.get_type_string() == "(b)":
            state.revision += 1
            state.active = parameters.unpack()[0]

    def owner_changed(self, proxy, _property, state):
        self.query(proxy, state)

    def query(self, proxy, state):
        state.revision += 1
        if not proxy.get_name_owner():
            state.active = False
            return
        proxy.call("GetActive", None, Gio.DBusCallFlags.NO_AUTO_START, 1000,
                   self.cancellable, self.queried, (state, state.revision))

    def queried(self, proxy, result, request):
        from gi.repository import GLib
        state, revision = request
        try:
            reply = proxy.call_finish(result)
            active = reply.get_type_string() == "(b)" and reply.unpack()[0]
        except GLib.Error:
            active = False
        # A signal or service replacement can overtake GetActive's reply.
        if state.revision == revision:
            state.active = active

    def close(self):
        self.cancellable.cancel()
        self.proxies.clear()
