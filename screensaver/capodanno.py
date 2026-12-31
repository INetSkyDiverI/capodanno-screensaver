#!/usr/bin/env python3
"""Salvaschermo di Capodanno 2026 -> 2027.

capodanno.py            parte subito (mouse o tasti per uscire)
capodanno.py --attesa   resta in ascolto: parte dopo 5 minuti di inattività e alla mezzanotte
"""
import ctypes
import fcntl
import json
import os
import signal
import socket
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

os.environ['GDK_BACKEND'] = 'x11'

import gi
gi.require_version('Gtk', '3.0')
gi.require_version('Gdk', '3.0')
gi.require_version('GdkX11', '3.0')
from gi.repository import Gdk, GdkX11, Gtk

VIDEO = Path(__file__).with_name('capodanno.mp4')
IDLE_START = 300              # secondi di inattività prima di partire
IDLE_STOP = 3600              # dopo un'ora spegne gli schermi
MIDNIGHT = datetime(2027, 1, 1).timestamp()
IN_VIDEO = 18.0               # nel video il 2027 scatta a questo secondo
RUNTIME = Path(os.environ.get('XDG_RUNTIME_DIR', '/tmp'))


class Idle:
    """Millisecondi trascorsi dall'ultimo tasto o movimento del mouse."""

    class Info(ctypes.Structure):
        _fields_ = [('window', ctypes.c_ulong), ('state', ctypes.c_int), ('kind', ctypes.c_int),
                    ('since', ctypes.c_ulong), ('idle', ctypes.c_ulong), ('mask', ctypes.c_ulong)]

    def __init__(self):
        self.x11 = ctypes.CDLL('libX11.so.6')
        self.xss = ctypes.CDLL('libXss.so.1')
        self.x11.XOpenDisplay.restype = ctypes.c_void_p
        self.x11.XDefaultRootWindow.argtypes = [ctypes.c_void_p]
        self.x11.XDefaultRootWindow.restype = ctypes.c_ulong
        self.xss.XScreenSaverQueryInfo.argtypes = [ctypes.c_void_p, ctypes.c_ulong, ctypes.c_void_p]
        self.display = self.x11.XOpenDisplay(None)
        self.root = self.x11.XDefaultRootWindow(self.display)
        self.info = self.Info()

    def seconds(self):
        self.xss.XScreenSaverQueryInfo(self.display, self.root, ctypes.byref(self.info))
        return self.info.idle / 1000


def covers():
    """Una finestra nera grande quanto tutti i monitor insieme, sopra al pannello."""
    display = Gdk.Display.get_default()
    areas = [display.get_monitor(i).get_geometry() for i in range(display.get_n_monitors())]
    left, top = min(a.x for a in areas), min(a.y for a in areas)
    window = Gtk.Window(type=Gtk.WindowType.POPUP)
    window.move(left, top)
    window.set_default_size(max(a.x + a.width for a in areas) - left, max(a.y + a.height for a in areas) - top)
    window.override_background_color(Gtk.StateFlags.NORMAL, Gdk.RGBA(0, 0, 0, 1))
    window.show()
    window.get_window().set_cursor(Gdk.Cursor.new_for_display(display, Gdk.CursorType.BLANK_CURSOR))
    pump()
    return [window]


def pump():
    while Gtk.events_pending():
        Gtk.main_iteration()


def fullscreen_in_use():
    """True se c'è un programma a tutto schermo (un film, un gioco)."""
    def prop(*args):
        return subprocess.run(['xprop', *args], capture_output=True, text=True).stdout
    window = prop('-root', '_NET_ACTIVE_WINDOW').split()[-1:]
    return bool(window) and window[0] != '0x0' and 'FULLSCREEN' in prop('-id', window[0], '_NET_WM_STATE')


def command(path, *words):
    try:
        with socket.socket(socket.AF_UNIX) as s:
            s.settimeout(1)
            s.connect(str(path))
            s.sendall((json.dumps({'command': words}) + '\n').encode())
            s.recv(200)
        return True
    except OSError:
        return False


def video_position(now):
    """Secondo del video allineato all'orologio, se siamo attorno a mezzanotte."""
    delta = now - MIDNIGHT
    return IN_VIDEO + delta if -IN_VIDEO <= delta < 70 else None


def play(idle):
    lock = open(RUNTIME / 'capodanno.lock', 'w')
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        return                                  # sta già girando
    windows = covers()
    sockets = [RUNTIME / f'capodanno-{i}.sock' for i in range(len(windows))]
    for path in sockets:
        path.unlink(missing_ok=True)
    subprocess.run(['xset', 'dpms', 'force', 'on'])          # monitor spenti: si riaccendono
    subprocess.run(['xset', 's', 'off', '-dpms'])
    players = [subprocess.Popen([
        'mpv', '--no-config', '--no-terminal', f'--wid={window.get_window().get_xid()}', '--loop-file=inf', *(['--no-audio'] if n else []), '--hwdec=auto-safe', '--no-osc',
        '--osd-level=0', '--no-input-default-bindings', '--cursor-autohide=always',
        '--stop-screensaver=no', f'--input-ipc-server={path}', str(VIDEO)])
        for n, (window, path) in enumerate(zip(windows, sockets))]      # audio da un solo lettore
    started, synced, expired = time.monotonic(), False, False
    try:
        while all(p.poll() is None for p in players):
            time.sleep(.2)
            pump()
            running = time.monotonic() - started
            if running > 2 and idle.seconds() < .5:          # qualcuno è tornato
                break
            position = video_position(time.time())
            if position is not None and not synced and running > 1:
                synced = all([command(s, 'seek', video_position(time.time()), 'absolute+exact')
                              for s in sockets])
            if idle.seconds() > IDLE_STOP and abs(time.time() - MIDNIGHT) > 600:
                expired = True
                break
    finally:
        for p in players:
            p.terminate()
        for p in players:
            p.wait()
        for window in windows:
            window.destroy()
        pump()
        subprocess.run(['xset', 's', '600', '600'])
        subprocess.run(['xset', '+dpms'])
        if expired:
            subprocess.run(['xset', 'dpms', 'force', 'off'])
        lock.close()


def watch(idle):
    lock = open(RUNTIME / 'capodanno-attesa.lock', 'w')
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        return
    armed, midnight_done = True, False
    while True:
        time.sleep(1)
        seconds = idle.seconds()
        if seconds < IDLE_START:
            armed = True                        # una sola partenza per ogni assenza
        midnight = not midnight_done and -IN_VIDEO - 2 <= time.time() - MIDNIGHT < 30
        if midnight or (armed and seconds >= IDLE_START):
            if fullscreen_in_use():
                continue
            armed, midnight_done = False, midnight_done or midnight
            play(idle)
            # se è stato chiuso a ridosso di mezzanotte, non ripartire
            midnight_done = midnight_done or time.time() >= MIDNIGHT - IN_VIDEO


def main():
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))
    if not VIDEO.exists():
        sys.exit('Manca ' + str(VIDEO))
    if '--attesa' in sys.argv:
        watch(Idle())
    else:
        play(Idle())


if __name__ == '__main__':
    main()
