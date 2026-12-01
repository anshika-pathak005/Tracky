from datetime import datetime
from unittest.mock import patch

import pytest

from tracky.core.engine import Engine, AGGREGATION_INTERVAL
from tracky.database.store import Store

DAY = '2026-12-02'


def record(store, ms, kind='ACTIVE', day=DAY):
    store.record([('Chrome', 'chrome.exe', day, 'a', 'b', ms, kind)])


def test_repeated_hourly_merge(tmp_path):
    store = Store(tmp_path / 'test.db')
    record(store, 1000)
    store.aggregate(DAY, include_today=True)
    record(store, 2000)
    record(store, 3000, 'BACKGROUND')
    assert store.usage(DAY, DAY)[0]['active'] == 3000
    store.aggregate(DAY, include_today=True)
    store.aggregate(DAY, include_today=True)
    with store.transaction() as db:
        assert db.execute('SELECT COUNT(*) FROM daily_app_usage').fetchone()[0] == 1
        assert db.execute('SELECT COUNT(*) FROM activity_sessions').fetchone()[0] == 0
    result = store.usage(DAY, DAY)[0]
    assert (result['active'], result['background']) == (3000, 3000)


def test_hourly_failure_preserves_existing_summary(tmp_path):
    store = Store(tmp_path / 'test.db')
    record(store, 1000)
    store.aggregate(DAY, include_today=True)
    record(store, 2000)
    with store.transaction() as db:
        db.execute("CREATE TRIGGER reject_delete BEFORE DELETE ON activity_sessions BEGIN SELECT RAISE(ABORT,'test'); END")
    with pytest.raises(Exception):
        store.aggregate(DAY, include_today=True)
    with store.transaction() as db:
        assert db.execute('SELECT active_duration_ms FROM daily_app_usage').fetchone()[0] == 1000
        assert db.execute('SELECT COUNT(*) FROM activity_sessions').fetchone()[0] == 1
        db.execute('DROP TRIGGER reject_delete')
    store.aggregate(DAY, include_today=True)
    assert store.usage(DAY, DAY)[0]['active'] == 3000


def test_hourly_schedule(tmp_path):
    store = Store(tmp_path / 'test.db')
    with patch('tracky.core.engine.time.monotonic', return_value=100):
        engine = Engine(store)
    day = engine.wall.date().isoformat()
    record(store, 1000, day=day)
    with patch('tracky.core.engine.time.monotonic', return_value=100 + AGGREGATION_INTERVAL - 1):
        engine.flush()
    assert store.timeline(day)
    with patch('tracky.core.engine.time.monotonic', return_value=100 + AGGREGATION_INTERVAL):
        engine.flush()
    assert not store.timeline(day)
    assert store.usage(day, day)[0]['active'] == 1000


def test_rollover_keeps_current_day_pending(tmp_path):
    store = Store(tmp_path / 'test.db')
    record(store, 1000, day='2026-12-01')
    record(store, 2000)
    store.aggregate(DAY)
    assert not store.timeline('2026-12-01')
    assert store.timeline(DAY)
    store.aggregate(DAY, include_today=True)
    assert not store.timeline(DAY)
    assert len(store.usage('2026-12-01', DAY)) == 2
