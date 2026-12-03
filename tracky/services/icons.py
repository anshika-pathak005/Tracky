"""Local-only icon cache. No network requests or writes to browser databases."""
import base64
from contextlib import closing
import hashlib
import io
import os
import sqlite3
import threading
import time
from pathlib import Path
from urllib.parse import urlsplit
from PIL import Image

BROWSER_DIRS = {'chrome.exe': 'Google/Chrome/User Data', 'msedge.exe': 'Microsoft/Edge/User Data', 'brave.exe': 'BraveSoftware/Brave-Browser/User Data'}


def browser_icon(root, domain):
    if not domain or ' ' in domain:
        return None
    for profile in sorted(root.glob('*')):
        db = profile / 'Favicons'
        if not db.is_file():
            continue
        try:
            with closing(sqlite3.connect(db.resolve().as_uri() + '?mode=ro', uri=True, timeout=0.2)) as conn:
                rows = conn.execute('''SELECT m.page_url, b.image_data FROM icon_mapping m
                    JOIN favicon_bitmaps b ON b.icon_id=m.icon_id
                    WHERE m.page_url LIKE ? OR m.page_url LIKE ?
                    ORDER BY b.width DESC LIMIT 64''', ('%://' + domain + '%', '%://www.' + domain + '%'))
                for url, data in rows:
                    parsed = urlsplit(url)
                    host = (parsed.hostname or '').removeprefix('www.')
                    if host in ('localhost', '127.0.0.1') and parsed.port:
                        host += ':' + str(parsed.port)
                    if host == domain and data:
                        return data
        except (sqlite3.Error, OSError, ValueError):
            continue
    return None


def application_icon(path):
    import win32gui, win32ui, win32con
    large, small = win32gui.ExtractIconEx(path, 0, 1)
    handles = large + small
    if not handles:
        return None
    screen = dc = memory = bitmap = previous = None
    try:
        screen = win32gui.GetDC(0)
        dc = win32ui.CreateDCFromHandle(screen)
        memory = dc.CreateCompatibleDC()
        bitmap = win32ui.CreateBitmap()
        bitmap.CreateCompatibleBitmap(dc, 32, 32)
        previous = memory.SelectObject(bitmap)
        # Draw twice to recover transparency even for legacy mask-based icons.
        images = []
        for color in (0, 0xffffff):
            memory.FillSolidRect((0, 0, 32, 32), color)
            win32gui.DrawIconEx(memory.GetSafeHdc(), 0, 0, handles[0], 32, 32, 0, None, win32con.DI_NORMAL)
            images.append(Image.frombuffer('RGB', (32, 32), bitmap.GetBitmapBits(True), 'raw', 'BGRX', 0, 1).copy())
        result = Image.new('RGBA', (32, 32))
        pixels = []
        for black, white in zip(images[0].getdata(), images[1].getdata()):
            alpha = max(0, min(255, 255 - max(w-b for b,w in zip(black,white))))
            pixels.append(tuple(min(255, round(c*255/alpha)) if alpha else 0 for c in black) + (alpha,))
        result.putdata(pixels)
        out = io.BytesIO(); result.save(out, 'PNG'); return out.getvalue()
    finally:
        if memory and previous: memory.SelectObject(previous)
        if bitmap: win32gui.DeleteObject(bitmap.GetHandle())
        if memory: memory.DeleteDC()
        if screen: win32gui.ReleaseDC(0, screen)
        for handle in set(handles): win32gui.DestroyIcon(handle)


class IconCache:
    def __init__(self, root, local):
        self.root, self.local = Path(root), Path(local)
        self.lock = threading.Lock()
        self.misses = {}

    def get(self, path, domain=None):
        kind = 'websites' if domain is not None else 'applications'
        key = hashlib.sha256((path.lower() + '\0' + (domain or '')).encode()).hexdigest()
        target = self.root / kind / (key + '.png')
        with self.lock:
            try:
                if target.is_file():
                    return self.uri(target.read_bytes())
                if time.monotonic() < self.misses.get(key, 0):
                    return None
                browser = BROWSER_DIRS.get(path.replace('\\', '/').split('/')[-1].lower())
                raw = (browser_icon(self.local / browser, domain) if browser else None) if domain is not None else application_icon(path)
                if raw:
                    with Image.open(io.BytesIO(raw)) as img:
                        img = img.convert('RGBA'); img.thumbnail((64, 64))
                        out = io.BytesIO(); img.save(out, 'PNG')
                    data = out.getvalue()
                    target.parent.mkdir(parents=True, exist_ok=True)
                    target.write_bytes(data)
                    return self.uri(data)
            except Exception:
                pass  # Icons must never interrupt usage tracking.
            self.misses[key] = time.monotonic() + 300
            return None

    @staticmethod
    def uri(data):
        return 'data:image/png;base64,' + base64.b64encode(data).decode('ascii')
