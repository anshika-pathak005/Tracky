# Tracky
Track your time. Understand your usage.

Windows desktop activity tracker, local SQLite storage, Python engine and React/TypeScript dashboard.

## Setup (PowerShell, existing project folder)

```powershell
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
cd frontend
npm install
npm run build
cd ..
python main.py
```

Requires Windows, Python 3.13, Node.js 20.19+ or 22.12+, and Microsoft Edge WebView2 Runtime. Existing matching global dependencies are reused by a system-site-packages venv. No administrator access intended. No network needed during ordinary use.

## Tests
`python -m pytest -q` (pytest required). Test switching apps, minimizing, lock/unlock, sleep/wake, date rollover, tray, and startup on Windows before relying on the results.

## Data
Stored in `%LOCALAPPDATA%\Tracky\tracky.db`. Foreground time is not attention time. No idle detection. Background totals overlap across apps. Tracky itself is excluded. Old sessions are aggregated and verified before deletion in a single transaction. Current-day reports combine persisted summaries and session records. Checkpoints create bounded internal interval records. Unexpected termination may lose time since the last checkpoint. Database is not encrypted.

## Known limitations
Windows integration has not been executed in the build environment. Foreground hook wakes a polling worker; rapid switches may be missed. Process scanning can lag by five seconds and grouping by executable path is heuristic; some tray-only or packaged apps may be missed. Lock/suspend notifications are implemented but not verified; independent lid-close notification is not implemented. Generic application icons are used. Dashboard refresh is every two seconds, persisted duration checkpoints every 15 seconds. Reports use trailing 7/30 days. No installer or executable is included. Frontend dependency installation/build must be performed locally. Tray exit saves without a separate confirmation; dashboard exit has confirmation. System theme is evaluated when settings change. This is a development build, not a verified production release.

## UI update (1.1)
The dashboard uses a 24-hour foreground usage ring, shared themed calendar, date arrows, compact duration labels, secondary background/runtime details and custom frameless window chrome. Existing database and tracking engine are unchanged. Windows window dragging, resizing, maximize/restore and tray close behavior require device testing. Rebuild the frontend after replacing files.

## Update 1.2
Removed the timeline page and bridge endpoint; internal session storage and aggregation are unchanged. Frontend waits for the PyWebView ready event and checks required API functions before polling. Rebuild frontend after replacing files. Windows startup behavior requires device verification.

## v1.4
Removed manual usage-history deletion from Settings and all associated API, engine and database methods. Automatic daily aggregation and retention remain unchanged.

## v1.5 — Source readability

- Formatted Python, TypeScript, JSX, CSS and JSON source.
- Added concise comments for key operations.
- Reduced scrollbar thickness to 3px horizontal and 4px vertical.
- No database migration or new runtime dependencies.

## v1.6 — Hourly aggregation

- Every 60 minutes of engine runtime, merge saved sessions into daily summaries. The next tracking checkpoint performs the cleanup (normally within 15 seconds).
- Startup also merges pending sessions; midnight merges remaining older dates.
- One summary per application and date is enforced by the existing primary key. Reports already combine summaries and pending sessions in one query.
- Verify totals and delete processed sessions in the same transaction. Failed transactions retain sessions and are retried on a later checkpoint.
- No database migration or new dependencies. SQLite can reuse freed pages without immediately shrinking the file.

## v1.7 — Windows executable packaging

Exit the development instance and turn off Start with Windows before building. From the activated Windows virtual environment:

```powershell
python -m pip install -r requirements.txt
python -m pip install pyinstaller==6.14.1
cd frontend
npm install
npm run build
cd ..
python -m PyInstaller --clean --noconfirm Tracky.spec
```

Move `dist/Tracky.exe` to its permanent location before enabling Start with Windows again. The existing database remains in LOCALAPPDATA. The spec bundles the frontend and icon; WebView2 Runtime is still required. The tray uses the supplied ICO. A second normal launch signals the existing instance to show the dashboard. Windows packaging, taskbar icon rendering and activation need device testing. One-file extraction adds startup overhead.
