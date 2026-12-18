# Tracky

Tracky is a lightweight, local-first desktop application for Windows that automatically monitors application usage and provides detailed insights into daily screen time, active usage, background activity, and application runtime.

It runs silently in the background, allowing users to understand their digital habits without interrupting their workflow.

## Screenshots

> Screenshots use demonstration data to protect personal activity and browsing history.

### Overview Dashboard

Monitor daily screen time, most-used applications, usage percentage, and yearly activity through an interactive heatmap.

![Overview Dashboard](screenshots/overview.png)

### Application Usage

Explore application-wise usage with search, sorting, and foreground activity statistics.

![Application Usage](screenshots/applications.png)

### Usage Reports

Analyze historical usage trends and detailed application-wise activity breakdowns.

![Usage Reports](screenshots/reports.png)

### Individual Application Analytics

View active time, background time, total runtime, and historical usage patterns for individual applications.

![Postman Analytics](screenshots/postman-analytics.png)

![Windows Terminal Analytics](screenshots/terminal-analytics.png)

### VS Code Project Tracking

Monitor time spent on individual Visual Studio Code projects through a dedicated project-wise usage breakdown.

![VS Code Project Tracking](screenshots/vscode-projects.png)

### Settings

Manage automatic Windows startup, system tray behavior, and activity tracking preferences.

![General Settings](screenshots/settings.png)

## Features

### Automatic Application Tracking

- Automatically detects running applications.
- Tracks foreground and background application usage.
- Records application runtime.
- Continues monitoring when the dashboard is closed.
- Supports pausing and resuming tracking.
- Prevents duplicate application instances.

### Usage Dashboard

- Total daily screen time.
- Number of applications used.
- Most-used application.
- Visual representation of daily screen time.
- Date navigation and calendar-based history.
- Automatically refreshed usage statistics.

### Application Analytics

- Individual application usage statistics.
- Active time, background time, and total runtime.
- Daily and hourly usage graphs.
- Seven-day application usage history.
- Hourly usage breakdown across 24 hours.
- Application search and sorting.

### Usage Reports

- Daily, weekly, and monthly reports.
- Hourly screen time distribution.
- Historical application usage.
- Application-wise usage breakdown.
- Interactive charts with detailed tooltips.

### Application Tracking Management

- Enable or disable tracking for individual applications.
- View included and excluded applications.
- Search applications from tracking settings.
- Automatically filter unnecessary system processes.
- Preserve historical usage when an application is excluded.
- Resume tracking previously excluded applications.

### Background Operation

- Runs silently in the Windows system tray.
- Continues tracking after the dashboard is closed.
- Supports automatic startup with Windows.
- Pauses tracking during supported system lock and suspend events.
- Resumes tracking when the system becomes available again.

### User Interface

- Modern and minimal desktop interface.
- Dark, Light, and System themes.
- Custom window controls.
- Theme-matched dropdowns and tooltips.
- Responsive dashboard layout.
- Interactive usage charts.

### Privacy and Data Management

- Completely local data storage.
- No account or registration required.
- No cloud synchronization.
- No external analytics services.
- No keyboard or mouse activity recording.
- No screenshots or browser history collection.
- No internet connection required for tracking.
- Automatic database aggregation and maintenance.

## Technology Stack

| Component | Technology |
|---|---|
| Backend | Python |
| Frontend | React, TypeScript |
| Build Tool | Vite |
| Desktop Interface | PyWebView |
| Database | SQLite |
| Process Monitoring | psutil |
| Windows Integration | PyWin32, ctypes |
| System Tray | pystray |
| Image Processing | Pillow |
| Application Packaging | PyInstaller |
| Testing | pytest |

## How Tracky Works

Tracky uses a background monitoring engine to detect running applications and identify the currently active foreground window.

The collected usage information is periodically stored in a local SQLite database. Historical records are aggregated into daily and hourly summaries to maintain efficient storage and reporting.

The desktop dashboard retrieves this information through the Python backend and presents it using interactive charts and usage statistics.

### Usage Metrics

| Metric | Description |
|---|---|
| Active Time | Time an application remains in the foreground. |
| Background Time | Time an application runs without being in the foreground. |
| Runtime | Combined active and background duration. |
| Screen Time | Total recorded foreground application usage. |

Active time represents foreground window duration, not necessarily continuous user interaction or attention.

Background application durations are not included in total screen time.

## System Architecture

```text
Windows Operating System
          |
          v
Application and Window Monitoring
          |
          v
Python Tracking Engine
          |
          v
Local SQLite Database
          |
          v
Python API / PyWebView Bridge
          |
          v
React Desktop Dashboard
```

## Database

Tracky uses SQLite to store application usage locally.

### Database Tables

| Table | Purpose |
|---|---|
| applications | Stores application identities and information. |
| activity_sessions | Stores temporary detailed usage records. |
| daily_app_usage | Stores aggregated daily application usage. |
| hourly_app_usage | Stores aggregated hourly application usage. |
| settings | Stores application preferences and tracking configuration. |

### Data Aggregation

- Usage information is periodically saved through checkpoints.
- Detailed activity records are aggregated approximately every hour.
- Daily and hourly summaries are maintained permanently.
- Successfully aggregated temporary records are removed.
- Database transactions help prevent duplicate counting and partial updates.
- Usage spanning hour or date boundaries is divided into the corresponding time periods.

### Database Location

The database is automatically created in the current user's local application data directory.

```text
%LOCALAPPDATA%\Tracky\tracky.db
```

The database remains independent of the application installation directory.

Updating or rebuilding the application does not normally remove existing usage history.

## System Requirements

### For End Users

- Windows 10 or Windows 11.
- Microsoft Edge WebView2 Runtime.
- Sufficient local storage for the application and database.

Python, Node.js, and other development dependencies are not required when using the packaged executable.

### For Development

- Python 3.13 or a compatible version.
- Node.js and npm.
- Microsoft Edge WebView2 Runtime.
- Git (optional).

## Installation and Development Setup

### 1. Open the Project Directory

Open a terminal in the Tracky project directory.

### 2. Create a Virtual Environment

```powershell
python -m venv .venv
```

### 3. Activate the Virtual Environment

```powershell
.\.venv\Scripts\Activate.ps1
```

### 4. Install Python Dependencies

```powershell
pip install -r requirements.txt
```

### 5. Install Frontend Dependencies

```powershell
cd frontend
npm install
```

### 6. Build the Frontend

```powershell
npm run build
cd ..
```

### 7. Run the Application

```powershell
python main.py
```

The local database is initialized automatically when the application starts.

## Building the Windows Executable

Tracky can be packaged as a standalone Windows executable using PyInstaller.

Make sure the virtual environment is activated and any existing Tracky instance has been stopped.

### Build the Frontend

```powershell
cd frontend
npm run build
cd ..
```

### Generate the Executable

```powershell
python -m PyInstaller --clean --noconfirm Tracky.spec
```

### Output Location

```text
dist/Tracky.exe
```

The generated executable includes the Python backend, compiled frontend, required Python dependencies, and application assets.

The executable can be distributed to compatible Windows computers without requiring users to install Python or Node.js.

## Using Tracky

1. Launch `Tracky.exe`.
2. Tracky automatically starts monitoring application usage.
3. Open the dashboard to view usage statistics.
4. Navigate between Overview, Applications, Reports, and Settings.
5. Close the dashboard to continue tracking in the background.
6. Use the system tray icon to reopen, pause, resume, or exit Tracky.

To completely stop tracking, select **Exit Tracky** from the system tray menu.

## Settings

### General

- Start Tracky automatically with Windows.
- Manage general application preferences.

### Appearance

- Dark theme.
- Light theme.
- System theme.

### Data & Privacy

- Local data storage information.
- Privacy and data collection information.

### App Tracking

- View known applications.
- Search applications.
- Check inclusion and exclusion status.
- Enable or disable future application tracking.

Excluding an application does not delete its previously recorded usage history.

## Testing

Run the backend test suite from the project root:

```powershell
python -m pytest
```

## Limitations

- Currently designed for Windows operating systems.
- Foreground duration does not necessarily represent actual user attention.
- Application identification depends on Windows process and window information.
- Usage during periods when Tracky is not running cannot be recovered.
- Unexpected termination may result in the loss of the latest unsaved usage interval.
- Hourly history is only available for periods with hourly usage records.
- Applications sharing the same executable may be grouped together.

## Privacy Policy

Tracky is designed with a local-first approach.

All recorded application usage and preferences remain on the user's device. Tracky does not upload usage information, collect personal content, record keystrokes, capture screenshots, or monitor browsing history.

Users retain control over which applications are tracked.

## Developer

**Anshika Pathak**

Designed and developed as a desktop productivity and digital activity monitoring application.

---

Tracky — Understand your screen time.
## Website usage tracking

Tracky reads the foreground Chromium browser address bar using Windows UI Automation (`pywinauto`). No browser extension, network service or per-profile setup is required. Chrome, Edge and Brave are recognized by executable name; actual address-bar compatibility must be verified on Windows. The current hostname is stored, with `www.` removed and other subdomains retained; localhost ports are retained. URL paths, query strings and page titles are not stored. Internal pages, focused address bars and inaccessible controls are counted as `Unknown website`.

Website time is a subset of browser active time, not additional desktop usage. A new SQLite table `daily_website_usage` is created automatically without replacing previous tables. Each browser executable path, date and domain has one cumulative row, updated in the same transaction as app sessions. Old browser usage has no retrospective website breakdown. The dashboard offers expandable website rows and browser detail views, including historical dates and report ranges.

### Upgrade and Windows verification

1. Exit Tracky from its tray menu before replacing source or executable. Back up `%LOCALAPPDATA%\Tracky\tracky.db` while stopped.
2. Activate the existing virtual environment; run `python -m pip install -r requirements.txt`.
3. Run `python browser_test.py`, then switch between websites, Chrome profiles and non-browser applications. Confirm printed domains; stop with Ctrl+C. No data is written by this diagnostic.
4. Run `npm ci` and `npm run build` in `frontend`, then run `python main.py` from the root.
5. Check tab changes, navigation in one tab, profile changes, background tabs, pause/resume, lock/sleep, date rollover, exclusion, old history, tray exit and restart. Verify website totals do not exceed browser active time. Test fullscreen and address-bar editing (unknown is acceptable). Check CPU usage and UI responsiveness.
6. Rebuild the executable using the existing `Tracky.spec` instructions and verify autostart still points to the correct executable.

Sampling is approximate (normally every 0.5 seconds plus UIA latency); very short visits may be missed. Browser UI changes, language, fullscreen and accessibility failures may prevent detection. UIA is synchronous in the existing monitor thread, so real Windows performance and shutdown responsiveness need testing. The automated tests cover platform-independent logic, not live Windows UIA.

### Local application and website icons

Application icons are extracted from Windows executable resources. Website favicons are read from standard Chrome, Edge and Brave profile databases in read-only mode. No external favicon service is contacted. Icons are cached under `%LOCALAPPDATA%/Tracky/icons`; unavailable icons use generic fallbacks and are retried after five minutes. Browser rows start collapsed; the right chevron expands website usage, while clicking the application name opens its details. Existing usage data and tracking logic are unchanged. Custom browser profile locations, uncached favicons and inaccessible executable resources may use fallback icons.

### VS Code project usage

Tracky reads the foreground Code.exe window title and aggregates project usage by day. Expand **Show projects** in application lists or open VS Code details. No extension or new dependency is required. Default titles are assumed; single-segment titles are heuristic (extensionless standalone files and dotted folder names can be ambiguous). Same-name folders are combined; multi-root workspaces are tracked by workspace name. Older usage is not reconstructed. Existing SQLite databases gain the new table automatically.

### Yearly activity heatmap

Overview includes a calendar heatmap above Top applications, with separate month groups, year navigation, hover durations and click-to-select dates. It uses the existing usage API (aggregated daily records plus pending sessions), counts foreground time only, and adds no database tables. The selected current day updates with the dashboard; the yearly data refreshes every 30 seconds. Future days are disabled. Dark and light themes use neutral intensity scales (0, under 2h, 2–4h, 4–8h, 8h+).
