import ctypes, threading, time, os, logging
from ctypes import wintypes
import psutil
from tracky.core.websites import is_browser, UNKNOWN
from tracky.windows.browser import BrowserReader
from tracky.core.projects import is_editor, project_from_title
import win32gui, win32process, win32con
ctypes.windll.user32.GetShellWindow.restype = wintypes.HWND
EXCLUDED = {'textinputhost.exe', 'searchhost.exe', 'searchapp.exe', 'startmenuexperiencehost.exe', 'shellexperiencehost.exe', 'applicationframehost.exe', 'lockapp.exe', 'dwm.exe', 'systemsettingsbroker.exe', 'screenclippinghost.exe', 'rtkngui64.exe', 'wpscloudsvr.exe', 'wpscenter.exe', 'runtimebroker.exe'}

def identity(hwnd, excluded=()):
    if not hwnd or hwnd == ctypes.windll.user32.GetShellWindow() or win32gui.GetClassName(hwnd) in ('Progman', 'WorkerW', 'Shell_TrayWnd'):
        return None
    try:
        _, pid = win32process.GetWindowThreadProcessId(hwnd)
        if pid == os.getpid() or (getattr(__import__('sys'), 'frozen', False) and os.path.normcase(psutil.Process(pid).exe()) == os.path.normcase(__import__('sys').executable)):
            return None
        p = psutil.Process(pid)
        name = p.name()
        path = os.path.normcase(p.exe())
        if name.lower() in EXCLUDED or path in excluded:
            return None
        return (path, {'code.exe': 'Visual Studio Code', 'chrome.exe': 'Google Chrome', 'explorer.exe': 'File Explorer', 'windowsterminal.exe': 'Windows Terminal', 'msedge.exe': 'Microsoft Edge'}.get(name.lower(), os.path.splitext(name)[0]))
    except (psutil.Error, OSError):
        return None

# Monitor Windows application state and system events.
class Monitor:

    def __init__(self, engine):
        self.engine = engine
        self.stop_event = threading.Event()
        self.changed = threading.Event()
        self.known = {}
        self.excluded = set()
        self.thread = None
        self.hook_thread = None

    def snapshot(self):
        apps = {}

        def visit(hwnd, _):
            if win32gui.IsWindowVisible(hwnd) and win32gui.GetWindowTextLength(hwnd):
                item = identity(hwnd, self.excluded)
                if item:
                    apps[item[0]] = item[1]
            return True
        win32gui.EnumWindows(visit, None)
        running = set()
        for p in psutil.process_iter(['exe']):
            if p.info['exe']:
                running.add(os.path.normcase(p.info['exe']))
        for path, name in self.known.items():
            if path not in self.excluded and os.path.basename(path).lower() not in EXCLUDED and path in running and (not path.endswith('\\explorer.exe')):
                apps.setdefault(path, name)
        self.known = apps
        return apps

    def run(self):
        apps = {}
        reader = BrowserReader()
        last = 0
        while not self.stop_event.is_set():
            try:
                if time.monotonic() - last >= 5:
                    apps = self.snapshot()
                    last = time.monotonic()
                hwnd = win32gui.GetForegroundWindow()
                fg = identity(hwnd, self.excluded)
                current = {p: n for p, n in apps.items() if p not in self.excluded}
                if fg:
                    current[fg[0]] = fg[1]
                website = reader.read(hwnd) if fg and is_browser(fg[0]) and not self.engine.paused and not self.engine.blocked else None
                project = project_from_title(win32gui.GetWindowText(hwnd)) if fg and is_editor(fg[0]) else None
                if hwnd != win32gui.GetForegroundWindow():
                    self.engine.update(current, None)
                    continue
                self.engine.update(current, fg[0] if fg else None, website, project)
                self.engine.error = None
            except Exception as e:
                self.engine.error = str(e)
                logging.exception('Tracking iteration failed')
            self.changed.wait(0.5)
            self.changed.clear()

    def events(self):
        user = ctypes.windll.user32
        callback_type = ctypes.WINFUNCTYPE(None, wintypes.HANDLE, wintypes.DWORD, wintypes.HWND, wintypes.LONG, wintypes.LONG, wintypes.DWORD, wintypes.DWORD)
        callback = callback_type(lambda *args: self.changed.set())
        user.SetWinEventHook.argtypes = [wintypes.DWORD, wintypes.DWORD, wintypes.HMODULE, callback_type, wintypes.DWORD, wintypes.DWORD, wintypes.DWORD]
        user.SetWinEventHook.restype = wintypes.HANDLE
        user.UnhookWinEvent.argtypes = [wintypes.HANDLE]
        hook = user.SetWinEventHook(3, 3, None, callback, 0, 0, 0)
        import win32api, win32ts

        def wndproc(hwnd, msg, wparam, lparam):
            try:
                if msg == 689:
                    if wparam == 7:
                        self.engine.block('locked', True)
                    elif wparam == 8:
                        self.engine.block('locked', False)
                elif msg == 536:
                    if wparam == 4:
                        self.engine.block('sleep', True)
                    elif wparam in (7, 18):
                        self.engine.block('sleep', False)
            except Exception:
                logging.exception('Power event failed')
            return win32gui.DefWindowProc(hwnd, msg, wparam, lparam)
        hwnd = None
        try:
            wc = win32gui.WNDCLASS()
            wc.hInstance = win32api.GetModuleHandle(None)
            wc.lpszClassName = 'TrackyEvents'
            wc.lpfnWndProc = wndproc
            atom = win32gui.RegisterClass(wc)
            hwnd = win32gui.CreateWindow(atom, 'TrackyEvents', 0, 0, 0, 0, 0, 0, 0, wc.hInstance, None)
            win32ts.WTSRegisterSessionNotification(hwnd, 0)
            while not self.stop_event.wait(0.05):
                win32gui.PumpWaitingMessages()
        except Exception:
            logging.exception('Windows event listener failed; foreground polling remains available')
        finally:
            if hwnd:
                try:
                    win32ts.WTSUnRegisterSessionNotification(hwnd)
                    win32gui.DestroyWindow(hwnd)
                except Exception:
                    logging.exception('Event cleanup')
            if hook:
                user.UnhookWinEvent(hook)

    def start(self):
        self.thread = threading.Thread(target=self.run, daemon=True)
        self.hook_thread = threading.Thread(target=self.events, daemon=True)
        self.thread.start()
        self.hook_thread.start()

    def stop(self):
        self.stop_event.set()
        self.changed.set()
        for t in (self.thread, self.hook_thread):
            if t:
                t.join(3)
        self.engine.flush()
