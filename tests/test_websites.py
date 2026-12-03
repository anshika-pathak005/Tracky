from datetime import datetime, timedelta
from unittest.mock import patch
import pytest
from tracky.core.engine import Engine
from tracky.core.websites import domain_from_address, UNKNOWN
from tracky.database.store import Store
from tracky.windows.browser import BrowserReader

@pytest.mark.parametrize('url,expected', [
 ('https://www.youtube.com/watch?v=secret','youtube.com'),
 ('mail.google.com/mail/u/0','mail.google.com'),
 ('http://localhost:3000/dashboard','localhost:3000'),
 ('chrome://settings',UNKNOWN), ('search words',UNKNOWN), ('',UNKNOWN),
 ('https://user:password@example.com',UNKNOWN), ('https://github.com/a','github.com')])
def test_domain(url, expected):
    assert domain_from_address(url) == expected


def test_tracking(tmp_path):
    store = Store(tmp_path/'test.db')
    engine = Engine(store)
    browser = r'C:\Chrome\chrome.exe'
    code = 'code.exe'
    apps = {browser:'Chrome', code:'Code'}
    base = datetime(2026,12,2,23,59,50)
    engine.wall = base
    engine.tick = 100
    engine.aggregation_day = base.date()
    engine.last_aggregation = 100
    def at(seconds, fn):
        with patch('tracky.core.engine.datetime') as dt, patch('tracky.core.engine.time.monotonic',return_value=100+seconds):
            dt.now.return_value = base + timedelta(seconds=seconds)
            fn()
    at(0, lambda: engine.update(apps,browser,'github.com'))
    at(15, lambda: engine.update(apps,browser,'youtube.com'))
    at(20, lambda: engine.pause(True))
    at(25, lambda: engine.pause(False))
    at(30, lambda: engine.update(apps,code))
    at(35, lambda: engine.update(apps,browser))
    at(40, engine.flush)
    rows = store.websites('2026-12-02','2026-12-03')
    assert {(r['date'],r['domain']):r['active'] for r in rows} == {
        ('2026-12-02','github.com'):10000, ('2026-12-03','github.com'):5000,
        ('2026-12-03','youtube.com'):10000, ('2026-12-03',UNKNOWN):5000}
    assert sum(r['active'] for r in rows) == sum(r['active'] for r in store.usage('2026-12-02','2026-12-03') if r['path']==browser)
    store.aggregate('2026-12-03',include_today=True)
    assert store.websites('2026-12-02','2026-12-03') == rows


def test_atomic_rollback(tmp_path):
    store = Store(tmp_path/'test.db')
    with store.transaction() as db:
        db.execute("CREATE TRIGGER reject_site BEFORE INSERT ON daily_website_usage BEGIN SELECT RAISE(ABORT,'test'); END")
    with pytest.raises(Exception):
        store.record([('Chrome','chrome.exe','2026-12-03','a','b',1000,'ACTIVE')], websites=[('chrome.exe','2026-12-03','github.com',1000)])
    assert not store.usage('2026-12-03','2026-12-03')
    assert not store.websites('2026-12-03','2026-12-03')


def test_reader_failure():
    from unittest.mock import Mock
    reader = BrowserReader()
    reader.desktop = Mock()
    reader.desktop.window.side_effect = RuntimeError('UIA unavailable')
    assert reader.read(123) == UNKNOWN
