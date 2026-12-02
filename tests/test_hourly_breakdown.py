from tracky.database.store import Store
from tracky.core.engine import Engine
from datetime import datetime
from unittest.mock import patch
import pytest

DAY = '2026-12-02'

def add(s):
    s.record([('Code','code.exe',DAY,DAY+'T10:59:50',DAY+'T11:00:05',15000,'ACTIVE')])

def test_split_and_repeat(tmp_path):
    s = Store(tmp_path/'db'); add(s)
    assert [(r['hour'],r['active']) for r in s.hourly(DAY)] == [(10,10000),(11,5000)]
    s.aggregate(DAY,include_today=True); add(s)
    assert [r['active'] for r in s.hourly(DAY)] == [20000,10000]
    s.aggregate(DAY,include_today=True); s.aggregate(DAY,include_today=True)
    assert [r['active'] for r in s.hourly(DAY)] == [20000,10000]
    assert s.usage(DAY,DAY)[0]['active'] == 30000

def test_rollback_both(tmp_path):
    s=Store(tmp_path/'db'); add(s)
    with s.transaction() as db:
        db.execute("CREATE TRIGGER reject_hour BEFORE INSERT ON hourly_app_usage BEGIN SELECT RAISE(ABORT,'test'); END")
    with pytest.raises(Exception): s.aggregate(DAY,include_today=True)
    with s.transaction() as db:
        assert db.execute('SELECT COUNT(*) FROM daily_app_usage').fetchone()[0]==0
        assert db.execute('SELECT COUNT(*) FROM activity_sessions').fetchone()[0]==1

def test_legacy_daily_preserved(tmp_path):
    s=Store(tmp_path/'db')
    with s.transaction() as db:
        db.execute("INSERT INTO applications VALUES(1,'Code','code.exe')")
        db.execute("INSERT INTO daily_app_usage VALUES(1,?,60000,0)",(DAY,))
    assert s.hourly(DAY)==[]
    assert s.usage(DAY,DAY)[0]['active']==60000
    add(s); s.aggregate(DAY,include_today=True)
    assert s.usage(DAY,DAY)[0]['active']==75000
    assert sum(r['active'] for r in s.hourly(DAY))==15000

def test_exclusion_future_only(tmp_path):
    s=Store(tmp_path/'db'); add(s)
    e=Engine(s); e.excluded={'code.exe'}
    e.update({'code.exe':'Code'},'code.exe')
    assert not e.apps and e.foreground is None
    assert s.usage(DAY,DAY)[0]['active']==15000

def test_engine_hour_boundary(tmp_path):
    s=Store(tmp_path/'db'); e=Engine(s)
    e.wall=datetime.fromisoformat(DAY+'T10:59:50'); e.tick=100; e.last_aggregation=100
    e.apps={'code.exe':'Code'}; e.foreground='code.exe'
    with patch('tracky.core.engine.time.monotonic',return_value=115): e.flush()
    assert [r['active'] for r in s.hourly(DAY)]==[10000,5000]
