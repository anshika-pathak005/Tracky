from datetime import datetime, timedelta
from unittest.mock import patch
import pytest
from tracky.core.projects import project_from_title
from tracky.core.engine import Engine
from tracky.database.store import Store

@pytest.mark.parametrize('title, expected', [
    ('main.py - Tracky - Visual Studio Code', 'Tracky'),
    ('App.tsx - Funzy - Visual Studio Code', 'Funzy'),
    ('notes.txt - Visual Studio Code', 'Standalone files'),
    ('Visual Studio Code', 'No project'),
    ('Welcome - Visual Studio Code', 'No project'),
    ('Tracky - Visual Studio Code', 'Tracky'),
    ('main.py - MyWorkspace (Workspace) - Visual Studio Code', 'MyWorkspace'),
    ('custom title', 'Unknown project'),
])
def test_title(title, expected):
    assert project_from_title(title) == expected


def test_project_switch_and_rollover(tmp_path):
    store = Store(tmp_path / 'test.db')
    engine = Engine(store)
    code = r'C:\VSCode\Code.exe'
    apps = {code: 'VS Code', 'chrome.exe': 'Chrome'}
    base = datetime(2026, 12, 3, 23, 59, 50)
    engine.wall, engine.tick = base, 100
    engine.aggregation_day, engine.last_aggregation = base.date(), 100
    def at(seconds, fn):
        with patch('tracky.core.engine.datetime') as dt, patch('tracky.core.engine.time.monotonic', return_value=100+seconds):
            dt.now.return_value = base + timedelta(seconds=seconds)
            fn()
    at(0, lambda: engine.update(apps, code, project='Tracky'))
    at(15, lambda: engine.update(apps, code, project='Funzy'))
    at(20, lambda: engine.pause(True))
    at(25, lambda: engine.pause(False))
    at(30, lambda: engine.update(apps, 'chrome.exe', 'github.com'))
    at(35, engine.flush)
    rows = store.projects('2026-12-03', '2026-12-04')
    assert {(r['date'], r['project']): r['active'] for r in rows} == {('2026-12-03','Tracky'):10000, ('2026-12-04','Tracky'):5000, ('2026-12-04','Funzy'):10000}
    assert sum(r['active'] for r in rows) == sum(r['active'] for r in store.usage('2026-12-03','2026-12-04') if r['path']==code)
    store.aggregate('2026-12-04', include_today=True)
    assert store.projects('2026-12-03','2026-12-04') == rows
