import pytest
from tracky.database.store import Store

def test_failed_delete_rolls_back_summary(tmp_path):
    s = Store(tmp_path / 'test.db')
    s.record([('Code', 'code.exe', '2026-01-01', 'a', 'b', 1000, 'ACTIVE')])
    with s.transaction() as db:
        db.execute("CREATE TRIGGER reject_delete BEFORE DELETE ON activity_sessions BEGIN SELECT RAISE(ABORT,'test failure'); END")
    with pytest.raises(Exception):
        s.aggregate('2026-01-02')
    with s.transaction() as db:
        assert db.execute('SELECT COUNT(*) FROM daily_app_usage').fetchone()[0] == 0
        assert db.execute('SELECT COUNT(*) FROM activity_sessions').fetchone()[0] == 1
