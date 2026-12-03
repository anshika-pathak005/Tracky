import os, sys, logging, threading, ctypes, json
from pathlib import Path
from datetime import date
from tracky.database.store import Store
from tracky.core.engine import Engine
ROOT = Path(__file__).resolve().parent
DATA = Path(os.environ.get('LOCALAPPDATA', str(Path.home()))) / 'Tracky'

# Initialize the desktop application and its background services.
def main():
    if sys.platform != 'win32':
        raise SystemExit('Tracky requires Windows.')
    import winreg, webview, pystray
    from PIL import Image
    from tracky.windows.monitor import Monitor, EXCLUDED
    # A second launch signals the running instance to show its dashboard.
    kernel = ctypes.WinDLL('kernel32', use_last_error=True)
    kernel.CreateMutexW.restype = ctypes.c_void_p
    kernel.CreateEventW.restype = ctypes.c_void_p
    kernel.SetEvent.argtypes = [ctypes.c_void_p]
    kernel.WaitForSingleObject.argtypes = [ctypes.c_void_p, ctypes.c_uint32]
    kernel.CloseHandle.argtypes = [ctypes.c_void_p]
    activation = kernel.CreateEventW(None, False, False, 'Local\\TrackyShowDashboard')
    mutex = kernel.CreateMutexW(None, False, 'Local\\TrackySingleInstance')
    already_running = ctypes.get_last_error() == 183
    if not activation or not mutex:
        raise OSError('Unable to initialize Tracky instance handles')
    if already_running:
        if '--hidden' not in sys.argv:
            kernel.SetEvent(activation)
        kernel.CloseHandle(activation)
        kernel.CloseHandle(mutex)
        return
    DATA.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(filename=DATA / 'tracky.log', level=logging.WARNING)
    store = Store(DATA / 'tracky.db')
    # Recover pending sessions before starting a new hourly interval.
    store.aggregate(date.today().isoformat(), include_today=True)
    from tracky.services.icons import IconCache
    icons = IconCache(DATA / "icons", DATA.parent)
    engine = Engine(store)
    monitor = Monitor(engine)
    monitor.excluded = set(json.loads(store.settings().get("excluded", "[]")))
    engine.excluded = set(monitor.excluded)
    quitting = False
    window = None
    tray = None
    maximized = True

    # Expose desktop and tracking operations to the frontend.
    class API:

        def window_action(self, command):
            nonlocal maximized
            if command == 'minimize':
                window.minimize()
            elif command == 'maximize':
                if maximized:
                    window.restore()
                else:
                    window.maximize()
                maximized = not maximized
            elif command == 'close':
                if self.settings()['minimize'] == 'true':
                    window.hide()
                else:
                    threading.Thread(target=shutdown, daemon=True).start()
            else:
                raise ValueError('Invalid window action')
            return maximized

        def usage(self, start, end):
            start = date.fromisoformat(start)
            end = date.fromisoformat(end)
            if start > end or end > date.today() or (end - start).days > 366:
                raise ValueError('Invalid date range')
            return store.usage(start.isoformat(), end.isoformat())

        def websites(self, start, end):
            start, end = date.fromisoformat(start), date.fromisoformat(end)
            if start > end or end > date.today() or (end-start).days > 366:
                raise ValueError("Invalid date range")
            return store.websites(start.isoformat(), end.isoformat())

        def projects(self, start, end):
            start, end = date.fromisoformat(start), date.fromisoformat(end)
            if start > end or end > date.today() or (end-start).days > 366:
                raise ValueError("Invalid date range")
            return store.projects(start.isoformat(), end.isoformat())

        def icon(self, path, domain=None):
            # Only resolve executable paths already known to Tracky.
            if not any(a["path"] == path for a in store.applications()):
                return None
            return icons.get(path, domain)

        def hourly(self, day):
            return store.hourly(date.fromisoformat(day).isoformat())

        def applications(self):
            known = {a['path']: a['name'] for a in store.applications()}
            with engine.lock:
                known.update(engine.apps)
                excluded = set(monitor.excluded)
            for path in excluded:
                known.setdefault(path, os.path.basename(path))
            result = []
            for path, name in known.items():
                system = os.path.basename(path).lower() in EXCLUDED
                result.append({'name': name, 'path': path, 'system': system,
                               'included': not system and path not in excluded})
            return sorted(result, key=lambda a: a['name'].lower())

        def exclusions(self):
            return sorted(monitor.excluded)

        def exclude(self, path, value):
            with engine.lock:
                engine.flush()
                updated = set(monitor.excluded)
                if value:
                    updated.add(path)
                else:
                    updated.discard(path)
                store.setting('excluded', json.dumps(sorted(updated)))
                monitor.excluded = updated
                engine.excluded = updated
                engine.apps = {p:n for p,n in engine.apps.items() if p not in updated}
                if engine.foreground in updated:
                    engine.foreground = None
                    engine.website = None
                    engine.project = None
                monitor.changed.set()
            return sorted(updated)

        def status(self):
            return engine.status()

        def pause(self, value):
            engine.pause(bool(value))
            return engine.status()

        def settings(self):
            return {'startup': 'false', 'minimize': 'true', 'theme': 'Dark', **store.settings(), 'size': (DATA / 'tracky.db').stat().st_size, 'path': str(DATA / 'tracky.db')}

        def setting(self, key, value):
            if key not in ('startup', 'minimize', 'theme') or value not in (('Dark', 'Light', 'System') if key == 'theme' else ('true', 'false')):
                raise ValueError('Invalid preference')
            if key == 'startup':
                with winreg.OpenKey(winreg.HKEY_CURRENT_USER, 'Software\\Microsoft\\Windows\\CurrentVersion\\Run', 0, winreg.KEY_SET_VALUE) as reg:
                    if value == 'true':
                        cmd = f'"{sys.executable}"' if getattr(sys, 'frozen', False) else f'''"{sys.executable}" "{ROOT / 'main.py'}"'''
                        winreg.SetValueEx(reg, 'Tracky', 0, winreg.REG_SZ, cmd + ' --hidden')
                    else:
                        try:
                            winreg.DeleteValue(reg, 'Tracky')
                        except FileNotFoundError:
                            pass
            store.setting(key, value)
            return self.settings()

        def exit(self):
            threading.Thread(target=shutdown, daemon=True).start()
            return True
    api = API()

    def shutdown(*args):
        nonlocal quitting
        if quitting:
            return
        quitting = True
        try:
            monitor.stop()
        except Exception:
            logging.exception('Final save failed')
        if tray:
            tray.stop()
        if window:
            window.destroy()

    def closing():
        if quitting:
            return True
        if api.settings()['minimize'] == 'true':
            window.hide()
            return False
        threading.Thread(target=shutdown, daemon=True).start()
        return False
    html = ROOT / 'frontend' / 'dist' / 'index.html'
    if not html.exists():
        raise SystemExit('Build frontend first: cd frontend; npm install; npm run build')
    window = webview.create_window('Tracky', str(html), js_api=api, width=1080, height=740, x=0, y=0, min_size=(760, 540), hidden='--hidden' in sys.argv, maximized=True, frameless=True, easy_drag=False, background_color='#111214')
    window.events.closing += closing

    def fit_work_area():
        # Frameless windows must respect the taskbar work area.
        native = window.native
        if native is None:
            return
        def apply():
            from System.Windows.Forms import Screen, FormWindowState
            native.ShowInTaskbar = True
            area = Screen.FromControl(native).WorkingArea
            native.MaximizedBounds = area
            if native.WindowState == FormWindowState.Maximized:
                native.WindowState = FormWindowState.Normal
                native.WindowState = FormWindowState.Maximized
        try:
            from System import Action
            native.Invoke(Action(apply)) if native.InvokeRequired else apply()
        except Exception:
            logging.exception('Unable to set maximized work area')
    window.events.shown += fit_work_area
    icon_path = ROOT / 'assets' / 'Tracky.ico'
    with Image.open(icon_path) as icon:
        img = icon.convert('RGBA')

    def open_dashboard(*args):
        window.show()

    def watch_activation():
        while not quitting:
            if kernel.WaitForSingleObject(activation, 500) == 0 and not quitting:
                open_dashboard()


    tray = pystray.Icon('Tracky', img, 'Tracky', menu=pystray.Menu(pystray.MenuItem('Open dashboard', open_dashboard, default=True), pystray.MenuItem(lambda item: 'Resume tracking' if engine.paused else 'Pause tracking', lambda: engine.pause(not engine.paused)), pystray.MenuItem('Exit Tracky', shutdown)))
    monitor.start()
    threading.Thread(target=tray.run, daemon=True).start()
    try:
        webview.start(watch_activation, gui='edgechromium')
    finally:
        if not quitting:
            shutdown()
if __name__ == '__main__':
    main()
