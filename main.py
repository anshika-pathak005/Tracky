import os, sys, logging, threading, ctypes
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
    from tracky.windows.monitor import Monitor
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
    engine = Engine(store)
    monitor = Monitor(engine)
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
    window = webview.create_window('Tracky', str(html), js_api=api, width=1080, height=740, min_size=(760, 540), hidden='--hidden' in sys.argv, maximized=True, frameless=True, easy_drag=False, background_color='#111214',x=0,y=0)
    window.events.closing += closing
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
