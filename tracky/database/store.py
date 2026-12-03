import sqlite3
from datetime import datetime, timedelta
from collections import defaultdict
from contextlib import contextmanager
from pathlib import Path

class Store:

    def __init__(self, path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.transaction() as db:
            db.executescript("\n            CREATE TABLE IF NOT EXISTS applications(id INTEGER PRIMARY KEY, name TEXT NOT NULL, path TEXT NOT NULL UNIQUE);\n            CREATE TABLE IF NOT EXISTS activity_sessions(id INTEGER PRIMARY KEY, app_id INTEGER NOT NULL REFERENCES applications(id), date TEXT NOT NULL, start_time TEXT NOT NULL, end_time TEXT NOT NULL, duration_ms INTEGER NOT NULL CHECK(duration_ms>=0), activity_type TEXT NOT NULL CHECK(activity_type IN ('ACTIVE','BACKGROUND')));\n            CREATE INDEX IF NOT EXISTS session_date ON activity_sessions(date,app_id);\n            CREATE TABLE IF NOT EXISTS daily_app_usage(app_id INTEGER REFERENCES applications(id), date TEXT NOT NULL, active_duration_ms INTEGER NOT NULL DEFAULT 0, background_duration_ms INTEGER NOT NULL DEFAULT 0, PRIMARY KEY(app_id,date));\n            CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY,value TEXT NOT NULL);\n            ")

        with self.transaction() as db:
            db.execute("""CREATE TABLE IF NOT EXISTS hourly_app_usage(
                app_id INTEGER NOT NULL REFERENCES applications(id), date TEXT NOT NULL,
                hour INTEGER NOT NULL CHECK(hour BETWEEN 0 AND 23),
                active_duration_ms INTEGER NOT NULL DEFAULT 0,
                background_duration_ms INTEGER NOT NULL DEFAULT 0,
                PRIMARY KEY(app_id,date,hour))""")

        with self.transaction() as db:
            db.execute("""CREATE TABLE IF NOT EXISTS daily_website_usage(
                app_id INTEGER NOT NULL REFERENCES applications(id), date TEXT NOT NULL,
                domain TEXT NOT NULL, active_duration_ms INTEGER NOT NULL CHECK(active_duration_ms>=0),
                PRIMARY KEY(app_id,date,domain))""")

        with self.transaction() as db:
            db.execute("""CREATE TABLE IF NOT EXISTS daily_project_usage(
                app_id INTEGER NOT NULL REFERENCES applications(id), date TEXT NOT NULL,
                project TEXT NOT NULL, active_duration_ms INTEGER NOT NULL CHECK(active_duration_ms>=0),
                PRIMARY KEY(app_id,date,project))""")

    @staticmethod
    def hourly_totals(rows):
        totals = defaultdict(lambda: [0, 0])
        for app, day, start, end, ms, kind in rows:
            try:
                cursor, finish = datetime.fromisoformat(start), datetime.fromisoformat(end)
            except ValueError:
                continue  # Legacy malformed timestamps cannot be reconstructed.
            span = (finish - cursor).total_seconds()
            if span <= 0:
                continue
            allocated = 0
            while cursor < finish:
                boundary = min(finish, cursor.replace(minute=0, second=0, microsecond=0) + timedelta(hours=1))
                amount = ms - allocated if boundary == finish else round(ms * (boundary-cursor).total_seconds()/span)
                amount = max(0, min(ms-allocated, amount))
                totals[app, cursor.date().isoformat(), cursor.hour][kind == 'BACKGROUND'] += amount
                allocated += amount
                cursor = boundary
        return totals

    @contextmanager
    # Commit related database operations together or roll them back.
    def transaction(self):
        db = sqlite3.connect(self.path, timeout=10)
        db.row_factory = sqlite3.Row
        db.execute('PRAGMA foreign_keys=ON')
        try:
            db.execute('BEGIN IMMEDIATE')
            yield db
            db.commit()
        except BaseException:
            db.rollback()
            raise
        finally:
            db.close()

    def record(self, rows, *, websites=(), projects=()):
        with self.transaction() as db:
            for name, path, day, start, end, ms, kind in rows:
                db.execute('INSERT OR IGNORE INTO applications(name,path) VALUES (?,?)', (name, path))
                app = db.execute('SELECT id FROM applications WHERE path=?', (path,)).fetchone()[0]
                db.execute('INSERT INTO activity_sessions(app_id,date,start_time,end_time,duration_ms,activity_type) VALUES (?,?,?,?,?,?)', (app, day, start, end, ms, kind))

            for path, day, domain, ms in websites:
                app = db.execute('SELECT id FROM applications WHERE path=?', (path,)).fetchone()[0]
                db.execute("""INSERT INTO daily_website_usage VALUES (?,?,?,?)
                    ON CONFLICT(app_id,date,domain) DO UPDATE SET
                    active_duration_ms=active_duration_ms+excluded.active_duration_ms""", (app,day,domain,ms))

            for path, day, project, ms in projects:
                app = db.execute('SELECT id FROM applications WHERE path=?', (path,)).fetchone()[0]
                db.execute("""INSERT INTO daily_project_usage VALUES (?,?,?,?)
                    ON CONFLICT(app_id,date,project) DO UPDATE SET
                    active_duration_ms=active_duration_ms+excluded.active_duration_ms""", (app,day,project,ms))

    def projects(self, start, end):
        with self.transaction() as db:
            return [dict(r) for r in db.execute("""SELECT app_id AS id,date,project,active_duration_ms AS active
                FROM daily_project_usage WHERE date BETWEEN ? AND ? ORDER BY active DESC""", (start,end))]

    def websites(self, start, end):
        with self.transaction() as db:
            return [dict(r) for r in db.execute("""SELECT app_id AS id,date,domain,active_duration_ms AS active
                FROM daily_website_usage WHERE date BETWEEN ? AND ? ORDER BY active DESC""", (start,end))]

    def aggregate(self, today, *, include_today=False):
        """Merge completed sessions into one summary per application and date."""
        # Both queries use the same scope inside a single write transaction.
        cutoff = "date <= ?" if include_today else "date < ?"
        with self.transaction() as db:
            rows = db.execute(
                f"""
                SELECT app_id, date,
                    SUM(CASE WHEN activity_type = 'ACTIVE' THEN duration_ms ELSE 0 END),
                    SUM(CASE WHEN activity_type = 'BACKGROUND' THEN duration_ms ELSE 0 END)
                FROM activity_sessions
                WHERE {cutoff}
                GROUP BY app_id, date
                """,
                (today,),
            ).fetchall()
            for app, day, active, background in rows:
                old = db.execute(
                    """SELECT active_duration_ms, background_duration_ms
                       FROM daily_app_usage WHERE app_id = ? AND date = ?""",
                    (app, day),
                ).fetchone() or (0, 0)
                expected = (old[0] + active, old[1] + background)
                db.execute(
                    """
                    INSERT INTO daily_app_usage VALUES (?, ?, ?, ?)
                    ON CONFLICT(app_id, date) DO UPDATE SET
                        active_duration_ms = excluded.active_duration_ms,
                        background_duration_ms = excluded.background_duration_ms
                    """,
                    (app, day, *expected),
                )
                actual = db.execute(
                    """SELECT active_duration_ms, background_duration_ms
                       FROM daily_app_usage WHERE app_id = ? AND date = ?""",
                    (app, day),
                ).fetchone()
                if actual is None or tuple(actual) != expected:
                    raise RuntimeError('Aggregation verification failed')

            hourly = self.hourly_totals(db.execute(
                f"SELECT app_id,date,start_time,end_time,duration_ms,activity_type FROM activity_sessions WHERE {cutoff}", (today,)))
            for (app, day, hour), (active, background) in hourly.items():
                old = db.execute("SELECT active_duration_ms,background_duration_ms FROM hourly_app_usage WHERE app_id=? AND date=? AND hour=?", (app,day,hour)).fetchone() or (0,0)
                expected = (old[0]+active, old[1]+background)
                db.execute("""INSERT INTO hourly_app_usage VALUES (?,?,?,?,?)
                    ON CONFLICT(app_id,date,hour) DO UPDATE SET active_duration_ms=excluded.active_duration_ms,
                    background_duration_ms=excluded.background_duration_ms""", (app,day,hour,*expected))
                actual = db.execute("SELECT active_duration_ms,background_duration_ms FROM hourly_app_usage WHERE app_id=? AND date=? AND hour=?", (app,day,hour)).fetchone()
                if tuple(actual) != expected:
                    raise RuntimeError('Hourly aggregation verification failed')

            # Deletion is committed only if every summary was verified.
            db.execute(f"DELETE FROM activity_sessions WHERE {cutoff}", (today,))

    def applications(self):
        with self.transaction() as db:
            return [dict(r) for r in db.execute("SELECT name,path FROM applications ORDER BY name COLLATE NOCASE")]

    def usage(self, start, end):
        with self.transaction() as db:
            return [dict(r) for r in db.execute("SELECT a.id,a.name,a.path,u.date,SUM(u.active) active,SUM(u.background) background FROM (SELECT app_id,date,active_duration_ms active,background_duration_ms background FROM daily_app_usage UNION ALL SELECT app_id,date,CASE WHEN activity_type='ACTIVE' THEN duration_ms ELSE 0 END,CASE WHEN activity_type='BACKGROUND' THEN duration_ms ELSE 0 END FROM activity_sessions) u JOIN applications a ON a.id=u.app_id WHERE u.date BETWEEN ? AND ? GROUP BY a.id,u.date ORDER BY active DESC", (start, end))]

    def hourly(self, day):
        with self.transaction() as db:
            totals = self.hourly_totals(db.execute(
                "SELECT app_id,date,start_time,end_time,duration_ms,activity_type FROM activity_sessions WHERE date=?", (day,)))
            for app, d, hour, active, background in db.execute(
                "SELECT * FROM hourly_app_usage WHERE date=?", (day,)):
                pair = totals[app,d,hour]
                pair[0] += active
                pair[1] += background
            return [dict(id=app, date=d, hour=hour, active=v[0], background=v[1])
                    for (app,d,hour),v in sorted(totals.items()) if d == day]

    def timeline(self, day):
        with self.transaction() as db:
            return [dict(r) for r in db.execute("SELECT a.name,s.* FROM activity_sessions s JOIN applications a ON a.id=s.app_id WHERE date=? AND activity_type='ACTIVE' ORDER BY start_time DESC", (day,))]

    def settings(self):
        with self.transaction() as db:
            return dict(db.execute('SELECT key,value FROM settings').fetchall())

    def setting(self, key, value):
        with self.transaction() as db:
            db.execute('INSERT INTO settings VALUES (?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value', (key, value))
