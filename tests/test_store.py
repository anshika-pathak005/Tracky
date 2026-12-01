from tracky.database.store import Store

def test_aggregation(tmp_path):
    s = Store(tmp_path / 'test.db')
    s.record([('Code', 'code.exe', '2026-01-01', 'a', 'b', 1000, 'ACTIVE'), ('Code', 'code.exe', '2026-01-01', 'b', 'c', 2000, 'BACKGROUND')])
    s.aggregate('2026-01-02')
    s.aggregate('2026-01-02')
    r = s.usage('2026-01-01', '2026-01-01')[0]
    assert (r['active'], r['background']) == (1000, 2000)
    assert not s.timeline('2026-01-01')

def test_current_day(tmp_path):
    s = Store(tmp_path / 'test.db')
    s.record([('Code', 'code.exe', '2026-01-02', 'a', 'b', 1000, 'ACTIVE')])
    s.aggregate('2026-01-02')
    assert len(s.timeline('2026-01-02')) == 1
