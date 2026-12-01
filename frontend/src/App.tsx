import DateNavigation from './DateNavigation';
import UsageRing from './UsageRing';
import { useEffect, useState } from 'react';
import { Activity, LayoutDashboard, AppWindow, ChartNoAxesColumn, Settings as Gear, Info, Pause, Play, ChevronRight, ArrowLeft, Search, LogOut, Minus, Square, Copy, X } from 'lucide-react';
import { api, day, shift, fmt, group, Usage, Status, Settings } from './api';
const nav = [['Overview', LayoutDashboard], ['Applications', AppWindow], ['Reports', ChartNoAxesColumn], ['Settings', Gear], ['About', Info]] as const;
function Stat({ label, value, sub }: {
    label: string;
    value: string;
    sub: string;
}) {

    return <div className="card">
        <small>
            {label}
        </small>
        <strong className="big">
            {value}
        </strong>
        <small>
            {sub}
        </small>
    </div>;

}
function Bars({ values }: {
    values: {
        label: string;
        value: number;
    }[];
}) {

    const max = Math.max(1, ...values.map(x => x.value));
    return <div className="bars">
        {values.map(x => <div key={x.label} className="barcol" title={fmt(x.value)}>
            <small>
                {fmt(x.value)}
            </small>
            <div className="barfill" style={{ height: `${x.value / max * 100}px` }} />
            <small>
                {x.label}
            </small>
        </div>)}
    </div>;

}
export default function App() {

    const [page, P] = useState('Overview');
    const [date, D] = useState(day());
    const [period, R] = useState('Daily');
    const [tab, T] = useState('General');
    const [rows, U] = useState<Usage[]>([]);
    const [history, H] = useState<Usage[]>([]);
    const [status, V] = useState<Status>({ paused: false, blocked: [], current: null, error: null });
    const [settings, G] = useState<Settings | null>(null);
    const [selected, I] = useState<number | null>(null);
    const [query, Q] = useState('');
    const [sort, O] = useState('active');
    const [modal, M] = useState('');
    const [error, E] = useState('');
    const [ready, B] = useState(false);

    const start = shift(date, page === 'Reports' ? (period === 'Weekly' ? -6 : period === 'Monthly' ? -29 : 0) : 0);

    // Fetch the selected date range and the latest tracking state.
    const refresh = async () => {

        const a = api();
        if (!a)
            return;
        try {

            const [u, h, v, g] = await Promise.all([a.usage(start, date), a.usage(shift(date, -6), date), a.status(), a.settings()]);

            U(u);

            H(h);

            V(v);

            G(g);

            B(true);

        }
        catch (e) {

            E(String(e));

        }

    };

    // Refresh only when the native API is ready; avoid overlapping requests.
    useEffect(() => {

        let stopped = false;
        let busy = false;
        const tick = async () => {

            if (stopped || busy || !api())
                return;
            busy = true;
            try {

                await refresh();

            }
            finally {

                busy = false;

            }

        };
        const onReady = () => void tick();
        window.addEventListener('pywebviewready', onReady);
        void tick();
        const timer = setInterval(onReady, 2000);
        return () => {
            stopped = true;
            clearInterval(timer);
            window.removeEventListener('pywebviewready', onReady);
        };

    }, [date, start]);

    useEffect(() => {
        document.documentElement.dataset.theme = settings?.theme === 'Light' || (settings?.theme === 'System' && matchMedia('(prefers-color-scheme: light)').matches) ? 'light' : 'dark';
    }, [settings?.theme]);

    const action = async (fn: () => Promise<unknown>) => {

        try {

            await fn();

            await refresh();

            E('');

        }
        catch (e) {

            E(String(e));

        }

    };

    const apps = group(rows);
    const total = apps.reduce((s, a) => s + a.active, 0);
    const active = status.paused || status.blocked.length > 0 ? false : true;

    const detail = apps.find(a => a.id === selected) || history.find(a => a.id === selected);

    const go = (p: string) => {
        P(p);
        Q('');
    };

    const toggle = () => void action(() => api()!.pause(!status.paused));

    const setting = (k: string, v: string) => void action(() => api()!.setting(k, v));

    // Shared application rows for the overview and reports.
    const list = (items: Usage[], bg = false) => <div>
        {items.length === 0 ? <p>No recorded usage for this period.</p> : items.map(a => <button className="app-row" key={a.id} onClick={() => {
            I(a.id);
            P('Detail');
        }}>
            <span className="appicon">
                <AppWindow size={18} />
            </span>
            <span className="appname">
                {a.name}
                <small>
                    {a.path.split('\\').pop()}
                </small>
            </span>
            <span className="duration">
                {fmt(a.active)}
                {bg ? <small>BG {fmt(a.background)}</small> : <span className="track">
                    <i style={{ width: `${a.active / Math.max(total, 1) * 100}%` }} />
                </span>}
            </span>
            <ChevronRight size={16} />
        </button>)}
    </div>;

    const datebox = <DateNavigation value={date} onChange={D} />;

    const [maximized, setMaximized] = useState(true);

    const windowAction = async (command: string) => {

        try {

            const result = await api()?.window_action(command);

            if (typeof result === 'boolean' && command === 'maximize')
                setMaximized(result);

        }
        catch (e) {

            E(String(e));

        }

    };

    return <>
        <div className="titlebar">
            <div className="pywebview-drag-region title-drag" onDoubleClick={() => void windowAction('maximize')}><Activity size={16} /> Tracky</div>
            <div className="window-controls">
                <button aria-label="Minimize" onClick={() => void windowAction('minimize')}>
                    <Minus size={16} />
                </button>
                <button aria-label="Maximize or restore" onClick={() => void windowAction('maximize')}>
                    {maximized ? <Copy size={15} /> : <Square size={14} />}
                </button>
                <button className="window-close" aria-label="Close" onClick={() => void windowAction('close')}>
                    <X size={17} />
                </button>
            </div>
        </div>
        <div className="layout">
            <aside>
                <div className="logo"><Activity /> tracky<span>.</span></div>
                {nav.map(([n, Icon]) => <button key={n} className={'nav ' + (page === n || page === 'Detail' && n === 'Applications' ? 'selected' : '')} onClick={() => go(n)}>
                    <Icon size={18} />
                    {n}
                </button>)}
                <div className="bottom">
                    <small>
                        <i className={'dot ' + (active ? '' : 'off')} />
                        {active ? 'Tracking active' : status.paused ? 'Paused' : 'Suspended'}
                    </small>
                    <button onClick={toggle}>
                        {status.paused ? <Play size={15} /> : <Pause size={15} />}
                        {status.paused ? 'Resume' : 'Pause'}
                    </button>
                    <button onClick={() => M('exit')}><LogOut size={15} /> Exit Tracky</button>
                </div>
            </aside>
            <main>
                {error && <div className="error">
                    {error}
                    <button onClick={() => E('')}>Dismiss</button>
                </div>}
                {status.error && <div className="error">Tracking error: {status.error}</div>}
                {!ready && <p>Connecting to local tracking engine…</p>}

                {page === 'Overview' && <>
                    <DateNavigation value={date} onChange={D} heading />
                    <section className="card overview-summary">
                        <div className="summary-info">
                            <small>Total screen time</small>
                            <strong className="big">
                                {fmt(total)}
                            </strong>
                            <small>Foreground application usage</small>
                            <div className="summary-divider" />
                            <small>Applications used</small>
                            <strong className="summary-value">
                                {apps.filter(a => a.active > 0).length}
                            </strong>
                            <small>Most used application</small>
                            <strong className="summary-value">
                                {apps[0]?.active ? apps[0].name : '—'}
                            </strong>
                        </div>
                        <UsageRing milliseconds={total} />
                    </section>
                    <section className="card">
                        <header>
                            <h2>Top applications</h2>
                            <button onClick={() => go('Applications')}>View all</button>
                        </header>
                        {list(apps.filter(a => a.active > 0).slice(0, 5))}
                    </section>
                </>}

                {page === 'Applications' && <>
                    <header>
                        <div>
                            <h1>Applications</h1>
                            <p>Application-wise usage</p>
                        </div>
                        {datebox}
                    </header>
                    <header>
                        <div className="search">
                            <Search size={16} />
                            <input placeholder="Search applications" value={query} onChange={e => Q(e.target.value)} />
                        </div>
                        <select value={sort} onChange={e => O(e.target.value)}>
                            <option value="active">Active time</option>
                            <option value="background">Background time</option>
                            <option value="name">Name</option>
                        </select>
                    </header>
                    <section className="card">
                        {list(apps.filter(a => a.name.toLowerCase().includes(query.toLowerCase())).sort((a, b) => sort === 'name' ? a.name.localeCompare(b.name) : sort === 'background' ? b.background - a.background : b.active - a.active), true)}
                    </section>
                </>}

                {page === 'Detail' && <>
                    <button onClick={() => go('Applications')}><ArrowLeft size={15} /> Applications</button>
                    <header>
                        <div>
                            <h1>
                                {detail?.name || 'Application details'}
                            </h1>
                            <p>
                                {detail?.path}
                            </p>
                        </div>
                        {datebox}
                    </header>
                    <section className="card detail-summary">
                        <small>Active time</small>
                        <strong className="big">
                            {fmt(apps.find(a => a.id === selected)?.active || 0)}
                        </strong>
                        <small>Foreground usage</small>
                        <div className="summary-divider" />
                        <div className="secondary-stat">
                            <small>Background time</small>
                            <span>
                                {fmt(apps.find(a => a.id === selected)?.background || 0)}
                            </span>
                        </div>
                        <div className="secondary-stat">
                            <small>Total runtime</small>
                            <span>
                                {fmt((apps.find(a => a.id === selected)?.active || 0) + (apps.find(a => a.id === selected)?.background || 0))}
                            </span>
                        </div>
                    </section>
                    <section className="card">
                        <h2>Last 7 days — active time</h2>
                        <Bars values={Array.from({ length: 7 }, (_, i) => {
                            const d = shift(date, i - 6);
                            return { label: d.slice(5), value: history.filter(a => a.id === selected && a.date === d).reduce((s, a) => s + a.active, 0) };
                        })} />
                    </section>
                </>}

                {page === 'Reports' && <>
                    <h1>Reports</h1>
                    <p>Understand your usage patterns</p>
                    <header>
                        <div className="tabs">
                            {['Daily', 'Weekly', 'Monthly'].map(p => <button className={p === period ? 'selected' : ''} key={p} onClick={() => R(p)}>
                                {p}
                            </button>)}
                        </div>
                        {datebox}
                    </header>
                    <div className="cards">
                        <Stat label="Total screen time" value={fmt(total)} sub={period} />
                        <Stat label="Daily average" value={fmt(total / (period === 'Daily' ? 1 : period === 'Weekly' ? 7 : 30))} sub="Calendar days" />
                        <Stat label="Applications" value={String(apps.length)} sub="Unique apps" />
                    </div>
                    <section className="card">
                        <h2>
                            {period === 'Daily' ? 'Active time by application' : 'Screen time trend'}
                        </h2>
                        <Bars values={period === 'Daily' ? apps.slice(0, 8).map(a => ({ label: a.name, value: a.active })) : Array.from({ length: period === 'Weekly' ? 7 : 30 }, (_, i) => {
                            const d = shift(start, i);
                            return { label: d.slice(5), value: rows.filter(a => a.date === d).reduce((s, a) => s + a.active, 0) };
                        })} />
                    </section>
                    <section className="card">
                        <h2>Application breakdown</h2>
                        {list(apps, true)}
                    </section>
                </>}

                {page === 'Settings' && <>
                    <h1>Settings</h1>
                    <p>Manage Tracky preferences and local data</p>
                    <div className="tabs">
                        {['General', 'Appearance', 'Data & Privacy'].map(t => <button className={t === tab ? 'selected' : ''} key={t} onClick={() => T(t)}>
                            {t}
                        </button>)}
                    </div>
                    <section className="card">
                        {tab === 'General' ? <>
                            <h2>General preferences</h2>
                            {[['startup', 'Start with Windows', 'Automatically start at user login'], ['minimize', 'Minimize to system tray', 'Keep tracking when the window closes']].map(([k, l, s]) => <div className="setting" key={k}>
                                <div>
                                    {l}
                                    <small>
                                        {s}
                                    </small>
                                </div>
                                <input aria-label={l} type="checkbox" checked={settings?.[k as 'startup' | 'minimize'] === 'true'} onChange={e => setting(k, String(e.target.checked))} />
                            </div>)}
                            <div className="setting">Activity tracking<button onClick={toggle}>
                                {status.paused ? 'Resume' : 'Pause'}
                            </button></div>
                        </> : tab === 'Appearance' ? <div className="setting">Theme<select value={settings?.theme || 'Dark'} onChange={e => setting('theme', e.target.value)}>
                            {['Dark', 'Light', 'System'].map(t => <option key={t}>
                                {t}
                            </option>)}
                        </select></div> : <>
                            <h2>Local data</h2>
                            <div className="setting">Database size <span>{Math.round((settings?.size || 0) / 1024)} KB</span></div>
                            <div className="setting">Storage location<small>
                                {settings?.path}
                            </small></div>
                            <div className="setting">Detailed sessions<span>Hourly cleanup</span></div>
                            <div className="setting">Daily summaries<span>All time</span></div>
                            <p>All data stays on your device.</p>
                        </>}
                    </section>
                </>}

                {page === 'About' && <>
                    <h1>About Tracky</h1>
                    <p>Track your time. Understand your usage.</p>
                    <section className="card">
                        <div className="logo">Tracky<span>.</span></div>
                        {[['Version', '1.6.0'], ['Developer', 'Anshika Pathak'], ['Platform', 'Windows'], ['Storage', 'Local SQLite'], ['Privacy', 'Local-first']].map(([a, b]) => <div className="setting" key={a}>
                            {a}
                            <span>
                                {b}
                            </span>
                        </div>)}
                    </section>
                </>}

            </main>
            {modal && <div className="overlay">
                <div className="card dialog">
                    <h2>Exit Tracky?</h2>
                    <p>Tracking will stop and recorded activity will be saved.</p>
                    <header>
                        <button onClick={() => M('')}>Cancel</button>
                        <button className="danger" onClick={() => {
                            M('');
                            void action(() => api()!.exit());
                        }}>Save & exit</button>
                    </header>
                </div>
            </div>}
        </div>
    </>;

}
