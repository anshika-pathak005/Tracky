"""Windows smoke test: switch tabs/profiles; prints domains only. Ctrl+C stops."""
import time


def main():
    import win32gui
    from tracky.windows.monitor import identity
    from tracky.windows.browser import BrowserReader
    from tracky.core.websites import is_browser
    reader = BrowserReader()
    previous = None
    while True:
        hwnd = win32gui.GetForegroundWindow()
        app = identity(hwnd)
        value = reader.read(hwnd) if app and is_browser(app[0]) else 'Non-browser'
        if hwnd == win32gui.GetForegroundWindow() and value != previous:
            print(value, flush=True)
            previous = value
        time.sleep(0.5)


if __name__ == '__main__':
    try:
        main()
    except KeyboardInterrupt:
        pass
