from datetime import datetime, timedelta
import time
import threading
from tracky.core.websites import is_browser, UNKNOWN

from tracky.core.projects import is_editor, UNKNOWN_PROJECT

AGGREGATION_INTERVAL = 60 * 60


class Engine:

    def __init__(self, store):
        self.store = store
        self.lock = threading.RLock()
        self.apps = {}
        self.excluded = set()
        self.foreground = None
        self.website = None
        self.project = None
        self.paused = False
        self.blocked = set()
        self.wall = datetime.now()
        self.tick = time.monotonic()
        self.error = None
        self.last_aggregation = self.tick
        self.aggregation_day = self.wall.date()

    # Record elapsed time using the previous application state.
    def flush(self):
        with self.lock:
            now = datetime.now()
            tick = time.monotonic()
            elapsed = max(0, tick - self.tick)
            # Ignore long gaps, such as missed suspend events.
            if elapsed > 45:
                elapsed = 0
            rows = []
            websites = []
            projects = []
            cursor = self.wall
            end = cursor + timedelta(seconds=elapsed)
            if not self.paused and (not self.blocked):
                while cursor < end:
                    boundary = min(end, cursor.replace(minute=0, second=0, microsecond=0) + timedelta(hours=1))
                    ms = round((boundary - cursor).total_seconds() * 1000)
                    for path, name in self.apps.items():
                        if ms:
                            rows.append((name, path, cursor.date().isoformat(), cursor.isoformat(), boundary.isoformat(), ms, 'ACTIVE' if path == self.foreground else 'BACKGROUND'))
                    if ms and self.foreground in self.apps and is_browser(self.foreground):
                        websites.append((self.foreground, cursor.date().isoformat(), self.website or UNKNOWN, ms))
                    if ms and self.foreground in self.apps and is_editor(self.foreground):
                        projects.append((self.foreground, cursor.date().isoformat(), self.project or UNKNOWN_PROJECT, ms))
                    cursor = boundary
            if rows:
                self.store.record(rows, websites=websites, projects=projects)
            self.wall = now
            self.tick = tick
            # Compact current-day sessions hourly and finish older days at rollover.
            hourly_due = tick - self.last_aggregation >= AGGREGATION_INTERVAL
            if hourly_due or now.date() != self.aggregation_day:
                self.store.aggregate(now.date().isoformat(), include_today=hourly_due)
                self.aggregation_day = now.date()
                if hourly_due:
                    self.last_aggregation = tick

    # Flush the previous state before applying a new observation.
    def update(self, apps, foreground, website=None, project=None):
        with self.lock:
            apps = {p: n for p, n in apps.items() if p not in self.excluded}
            if foreground in self.excluded:
                foreground = None
            website = (website or UNKNOWN) if is_browser(foreground) else None
            project = (project or UNKNOWN_PROJECT) if is_editor(foreground) else None
            if project != self.project or website != self.website or apps != self.apps or foreground != self.foreground or time.monotonic() - self.tick >= 15:
                self.flush()
                self.apps = apps
                self.foreground = foreground
                self.website = website
                self.project = project

    def pause(self, value):
        with self.lock:
            self.flush()
            self.paused = value

    def block(self, reason, value):
        with self.lock:
            self.flush()
            if value:
                self.blocked.add(reason)
            else:
                self.blocked.discard(reason)

    def status(self):
        with self.lock:
            return {'paused': self.paused, 'blocked': sorted(self.blocked), 'current': self.apps.get(self.foreground), 'error': self.error}
