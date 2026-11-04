"""Private GDM/logind services: exercise GNOME locks without changing host lock hints."""

from gi.repository import Gio, GLib
import sys

bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
xml = Gio.DBusNodeInfo.new_for_xml('''<node>
<interface name="org.gnome.DisplayManager.Manager">
 <property name="Version" type="s" access="read"/>
 <method name="RegisterSession"/><method name="RegisterDisplay"/>
</interface>
<interface name="org.freedesktop.login1.Manager">
 <method name="GetSession"><arg type="s" direction="in"/><arg type="o" direction="out"/></method>
</interface>
<interface name="org.freedesktop.login1.Session">
 <property name="Id" type="s" access="read"/>
 <property name="Active" type="b" access="read"/>
 <property name="IdleHint" type="b" access="read"/>
 <property name="LockedHint" type="b" access="read"/>
 <method name="SetLockedHint"><arg type="b" direction="in"/></method>
 <signal name="Lock"/><signal name="Unlock"/>
</interface></node>''')

def method(_bus, _sender, _path, _iface, method, _args, call):
    call.return_value(GLib.Variant('(o)', ('/org/freedesktop/login1/session/private',)) if method == 'GetSession' else None)

def prop(_bus, _sender, _path, _iface, name):
    return {'Version': GLib.Variant('s', '50.0'), 'Id': GLib.Variant('s', 'private'),
            'Active': GLib.Variant('b', False), 'IdleHint': GLib.Variant('b', False),
            'LockedHint': GLib.Variant('b', False)}[name]

for path, info in zip(('/org/gnome/DisplayManager/Manager', '/org/freedesktop/login1',
                       '/org/freedesktop/login1/session/private'), xml.interfaces):
    bus.register_object(path, info, method, prop, None)
for name in ('org.gnome.DisplayManager', 'org.freedesktop.login1'):
    bus.call_sync('org.freedesktop.DBus', '/org/freedesktop/DBus', 'org.freedesktop.DBus', 'RequestName',
                  GLib.Variant('(su)', (name, 4)), None, Gio.DBusCallFlags.NONE, 1000, None)
from pathlib import Path
Path(sys.argv[1]).touch()
GLib.MainLoop().run()
