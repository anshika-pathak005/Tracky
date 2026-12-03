import io
import sqlite3
from PIL import Image
from tracky.services import icons


def png():
    out = io.BytesIO()
    Image.new('RGBA', (16,16), 'red').save(out, 'PNG')
    return out.getvalue()


def test_cache_persists(tmp_path, monkeypatch):
    monkeypatch.setattr(icons, 'application_icon', lambda path: png())
    cache = icons.IconCache(tmp_path / 'cache', tmp_path)
    first = cache.get('code.exe')
    assert first.startswith('data:image/png;base64,')
    monkeypatch.setattr(icons, 'application_icon', lambda path: None)
    assert icons.IconCache(tmp_path / 'cache', tmp_path).get('code.exe') == first


def test_browser_profiles(tmp_path):
    root = tmp_path / 'Google/Chrome/User Data'
    profile = root / 'Profile 4'; profile.mkdir(parents=True)
    with sqlite3.connect(profile / 'Favicons') as db:
        db.executescript('CREATE TABLE icon_mapping(page_url,icon_id); CREATE TABLE favicon_bitmaps(icon_id,image_data,width);')
        db.execute('INSERT INTO icon_mapping VALUES (?,1)', ('https://www.github.com/user',))
        db.execute('INSERT INTO favicon_bitmaps VALUES (1,?,16)', (png(),))
    cache = icons.IconCache(tmp_path / 'cache', tmp_path)
    assert cache.get('chrome.exe', 'github.com')
    assert cache.get('chrome.exe', 'github.co') is None
    assert cache.get('chrome.exe', 'Unknown website') is None


def test_extraction_failure(tmp_path, monkeypatch):
    def fail(path):
        raise OSError('unavailable')
    monkeypatch.setattr(icons, 'application_icon', fail)
    cache = icons.IconCache(tmp_path / 'cache', tmp_path)
    assert cache.get('missing.exe') is None
    assert cache.get('missing.exe') is None
