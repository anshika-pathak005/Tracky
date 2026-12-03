import ActivityHeatmap from './ActivityHeatmap';
import Dropdown from './Dropdown';
import DateNavigation from './DateNavigation';
import UsageRing from './UsageRing';
import { useEffect, useState } from 'react';
import { Activity, LayoutDashboard, AppWindow, ChartNoAxesColumn, Settings as Gear, Info, Pause, Play, ChevronRight, ChevronDown, Globe, Folder, ArrowLeft, Search, LogOut, Minus, Square, Copy, X } from 'lucide-react';
import { api, day, shift, fmt, group, Usage, Status, Settings, Hourly, KnownApp, WebsiteUsage, ProjectUsage } from './api';
const nav = [['Overview', LayoutDashboard], ['Applications', AppWindow], ['Reports', ChartNoAxesColumn], ['Settings', Gear], ['About', Info]] as const;
const iconPromises = new Map<string, Promise<string | null>>();
function UsageIcon({path, domain}: {path: string; domain?: string}) {
    const [src, setSrc] = useState<string | null>(null);
    useEffect(() => {
        let live = true;
        setSrc(null);
        const key = JSON.stringify([path, domain]);
        const load = () => {
            const bridge = api();
            if (!bridge) return;
            let pending = iconPromises.get(key);
            if (!pending) {
                pending = bridge.icon(path, domain ?? null).catch(() => null);
                iconPromises.set(key, pending);
                pending.then(value => { if (!value) iconPromises.delete(key); });
            }
            pending.then(value => { if (live) setSrc(value); });
        };
        load();
        const timer = setInterval(load, 300000);
        return () => { live = false; clearInterval(timer); };
    }, [path, domain]);
    return <span className={domain === undefined ? 'appicon' : 'siteicon'}>{src ? <img src={src} alt="" onError={() => setSrc(null)} /> : domain === undefined ? <AppWindow size={18}/> : <Globe size={16}/>}</span>;
}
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
function Bars({ values }: { values: { label: string; value: number; dateLabel?: string }[] }) {
    const peak = Math.max(1, ...values.map(x => x.value));
    const step = [60000, 300000, 900000, 1800000, 3600000, 7200000, 14400000, 21600000].find(n => n * 4 >= peak) || Math.ceil(peak / 14400000) * 3600000;
    const max = step * 4;
    return <div className="daily-scroll"><div className="daily-chart" style={{minWidth: values.length > 7 ? values.length * 76 + 60 : undefined}}>
        <div className="hour-plot">
            {[0,1,2,3,4].map(i => <div className="hour-grid" key={i} style={{bottom: `${i*25}%`}}><small>{fmt(i*step)}</small></div>)}
            {values.map(x => <div key={x.dateLabel || x.label} className="hour-slot" tabIndex={0}>
                <div className="barfill" style={{height: `${x.value/max*100}%`}} />
                {x.value > 0 && <span className="bar-value" style={{bottom: `${x.value/max*100}%`}}>{fmt(x.value)}</span>}
                <div className="chart-tip" role="tooltip">{x.label} {x.dateLabel}<br/>Active: {fmt(x.value)}</div>
            </div>)}
        </div>
        <div className="daily-labels">{values.map(x => <div key={x.dateLabel || x.label}><small>{x.label}</small><small>{x.dateLabel}</small></div>)}</div>
    </div></div>;
}
function dateLabels(d: string) {
    const date = new Date(d + 'T12:00:00');
    return { label: date.toLocaleDateString('en-GB', { weekday: 'long' }),
        dateLabel: date.toLocaleDateString('en-GB', { day: 'numeric', month: 'short' }) };
}
function HourChart({ rows, total }: { rows: Hourly[]; total: number }) {
    const slots = Array.from({length: 24}, (_, hour) => rows.filter(r => r.hour === hour)
        .reduce((a,r) => ({active:a.active+r.active, background:a.background+r.background}), {active:0,background:0}));
    const covered = slots.reduce((a,r) => a+r.active+r.background,0);
    const hourLabel = (h: number) => `${h%12 || 12}${h%24 < 12 ? 'am' : 'pm'}`;
    return <>
        {covered < total && <p>Hourly history is {covered ? 'partial' : 'not available'} for this date. Earlier daily totals are preserved.</p>}
        <div className="hour-chart">
            <div className="hour-plot">
                {[0,15,30,45,60].map(m => <div className="hour-grid" key={m} style={{bottom:`${m/60*100}%`}}><small>{m}m</small></div>)}
                {slots.map((r,h) => <div className="hour-slot" key={h} tabIndex={0}>
                    <div className="barfill" style={{height:`${Math.min(100,r.active/3600000*100)}%`}} />
                    {r.active > 0 && <span className="bar-value" style={{bottom:`${Math.min(100,r.active/3600000*100)}%`}}>{fmt(r.active)}</span>}
                    <div className="chart-tip" role="tooltip"><b>{hourLabel(h)} – {hourLabel(h+1)}</b><br/>Active: {fmt(r.active)}<br/>Background: {fmt(r.background)}<br/>Runtime: {fmt(r.active+r.background)}</div>
                </div>)}
            </div>
            <div className="hour-labels">{Array.from({length:25}, (_,h) => <small key={h} style={{left:`${h/24*100}%`}}>{h%2===0 ? hourLabel(h) : '·'}</small>)}</div>
        </div>
    </>;
}
export default function App() {

    const [projects, setProjects] = useState<ProjectUsage[]>([]);
    const [websites, setWebsites] = useState<WebsiteUsage[]>([]);
    const [expanded, setExpanded] = useState<number[]>([]);
    const [graph, setGraph] = useState('Daily');
    const [hourly, setHourly] = useState<Hourly[]>([]);
    const [knownApps, setKnownApps] = useState<KnownApp[]>([]);
    const [trackingQuery, setTrackingQuery] = useState('');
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
    const refresh = async (valid = () => true) => {

        const a = api();
        if (!a)
            return;
        try {

            const [u, h, v, g, hours, exclusions, sites, projectRows] = await Promise.all([a.usage(start, date), a.usage(shift(date, -6), date), a.status(), a.settings(), a.hourly(date), a.applications(), a.websites(start, date), a.projects(start, date)]);
            if (!valid()) return;
            setWebsites(sites);
            setProjects(projectRows);
            setHourly(hours);
            setKnownApps(exclusions);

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

                await refresh(() => !stopped);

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

    const browser = (a: Usage) => /(?:^|[\\/])(chrome|msedge|brave)\.exe$/i.test(a.path);
    const websiteList = (a: Usage) => {
        const totals = new Map<string, number>();
        for (const site of websites.filter(w => w.id === a.id && w.date >= start && w.date <= date))
            totals.set(site.domain, (totals.get(site.domain) || 0) + site.active);
        const tracked = [...totals.values()].reduce((sum, ms) => sum + ms, 0);
        const missing = Math.max(0, a.active - tracked);
        return <div className="website-list">
            <small>Active websites · all browser profiles</small>
            {[...totals].sort((a,b) => b[1]-a[1]).map(([domain, ms]) => <div className="website-row" key={domain}>
                <span className="site-name"><UsageIcon path={a.path} domain={domain}/>{domain}</span><span>{fmt(ms)}</span>
                <span className="track"><i style={{width: `${Math.min(100, ms / Math.max(a.active, 1) * 100)}%`}} /></span>
            </div>)}
            {missing > 0 && <div className="website-row"><span className="site-name"><Globe size={16}/>Not recorded (older usage)</span><span>{fmt(missing)}</span></div>}
            {!totals.size && !missing && <p>No active website usage for this period.</p>}
        </div>;
    };

    const editor = (a: Usage) => /(?:^|[\\/])code\.exe$/i.test(a.path);
    const projectList = (a: Usage) => {
        const totals = new Map<string, number>();
        for (const site of projects.filter(w => w.id === a.id && w.date >= start && w.date <= date))
            totals.set(site.project, (totals.get(site.project) || 0) + site.active);
        const tracked = [...totals.values()].reduce((sum, ms) => sum + ms, 0);
        const missing = Math.max(0, a.active - tracked);
        return <div className="website-list">
            <small>Active projects</small>
            {[...totals].sort((a,b) => b[1]-a[1]).map(([domain, ms]) => <div className="website-row" key={domain}>
                <span className="site-name"><Folder size={16}/>{domain}</span><span>{fmt(ms)}</span>
                <span className="track"><i style={{width: `${Math.min(100, ms / Math.max(a.active, 1) * 100)}%`}} /></span>
            </div>)}
            {missing > 0 && <div className="website-row"><span className="site-name"><Folder size={16}/>Not recorded (older usage)</span><span>{fmt(missing)}</span></div>}
            {!totals.size && !missing && <p>No active project usage for this period.</p>}
        </div>;
    };

    // Shared application rows for the overview and reports.
    const list = (items: Usage[], bg = false) => <div>
        {items.length === 0 ? <p>No recorded usage for this period.</p> : items.map(a => <div key={a.id}><div className="app-line"><button className="app-row" onClick={() => {
            I(a.id);
            P('Detail');
        }}>
            <UsageIcon path={a.path}/>
            <span className="appname">
                {a.name}
                <small>
                    {a.path.split('\\').pop()}
                </small>
            </span>
        </button>
        {(browser(a) || editor(a)) && <button type="button" className="website-toggle" aria-expanded={expanded.includes(a.id)} onClick={() => setExpanded(old => old.includes(a.id) ? old.filter(id => id !== a.id) : [...old, a.id])}>
            {`${expanded.includes(a.id) ? 'Hide' : 'Show'} ${editor(a) ? 'projects' : 'websites'}`}
            <ChevronDown size={14} className={expanded.includes(a.id) ? 'rotated' : ''}/>
        </button>}
        <button type="button" className="app-time-button" aria-label={`View ${a.name} usage details`} onClick={() => { I(a.id); P('Detail'); }}>
            <span className="duration">
                <span className="active-duration">{fmt(a.active)}</span>
                {bg ? <small>BG {fmt(a.background)}</small> : <span className="track">
                    <i style={{ width: `${a.active / Math.max(total, 1) * 100}%` }} />
                </span>}
            </span>
            {!browser(a) && !editor(a) && <ChevronRight size={16} />}
        </button></div>
        {browser(a) && expanded.includes(a.id) && websiteList(a)}{editor(a) && expanded.includes(a.id) && projectList(a)}</div>)}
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
                    <ActivityHeatmap selected={date} onSelect={D} todayActive={ready && date === day() && rows.every(r => r.date === date) && rows.length ? total : undefined}/>
                    {/* <section className="card">
                        <header>
                            <h2>Top applications</h2>
                            <button onClick={() => go('Applications')}>View all</button>
                        </header>
                        {list(apps.filter(a => a.active > 0).slice(0, 5))}
                    </section> */}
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
                        <Dropdown label="Sort applications" value={sort} onChange={O} options={[
                            { value: 'active', label: 'Active time' },
                            { value: 'background', label: 'Background time' },
                            { value: 'name', label: 'Name' }
                        ]} />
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
                    {detail && browser(detail) && <section className="card"><h2>Website usage</h2>{websiteList(apps.find(a => a.id === selected) || {...detail, active: 0})}</section>}
                    {detail && editor(detail) && <section className="card"><h2>Project usage</h2>{projectList(apps.find(a => a.id === selected) || {...detail, active: 0})}</section>}
                    <section className="card">
                        <header><h2>{graph === 'Daily' ? 'Last 7 days — active time' : 'Hourly — active time'}</h2><Dropdown label="Graph interval" value={graph} onChange={setGraph} options={['Daily', 'Hourly'].map(t => ({ value: t, label: t }))} /></header>
                        {graph === 'Hourly' ? <HourChart rows={hourly.filter(r => r.id === selected && r.date === date)} total={(apps.find(a => a.id === selected)?.active || 0)+(apps.find(a => a.id === selected)?.background || 0)} /> : <Bars values={Array.from({ length: 7 }, (_, i) => {
                            const d = shift(date, i - 6);
                            return { ...dateLabels(d), value: history.filter(a => a.id === selected && a.date === d).reduce((s, a) => s + a.active, 0) };
                        })} />}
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
                            {period === 'Daily' ? 'Hourly screen time' : 'Screen time trend'}
                        </h2>
                        {period === 'Daily' ? <HourChart rows={hourly.filter(r => r.date === date)} total={apps.reduce((s,a) => s+a.active+a.background,0)} /> : <Bars values={Array.from({ length: period === 'Weekly' ? 7 : 30 }, (_, i) => {
                            const d = shift(start, i);
                            return { ...dateLabels(d), value: rows.filter(a => a.date === d).reduce((s, a) => s + a.active, 0) };
                        })} />}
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
                        {['General', 'Appearance', 'Data & Privacy', 'App Tracking'].map(t => <button className={t === tab ? 'selected' : ''} key={t} onClick={() => T(t)}>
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
                        </> : tab === 'Appearance' ? <div className="setting">Theme<Dropdown label="Theme" value={settings?.theme || 'Dark'} onChange={value => setting('theme', value)} options={['Dark', 'Light', 'System'].map(t => ({ value: t, label: t }))} /></div> : tab === 'App Tracking' ? <>
                            <h2>Manage application tracking</h2>
                            <p>Changes apply to future tracking only. Previous usage remains visible.</p>
                            <input placeholder="Search applications" value={trackingQuery} onChange={e => setTrackingQuery(e.target.value)} />
                            <p>{knownApps.filter(a => a.included).length} included · {knownApps.filter(a => !a.included).length} excluded</p>
                            {knownApps.filter(a => (a.name + ' ' + a.path).toLowerCase().includes(trackingQuery.toLowerCase())).map(a => <div className="setting" key={a.path}>
                                <UsageIcon path={a.path}/><div className="appname">{a.name}<small>{a.path}</small><small>{a.system ? 'Excluded — system process' : a.included ? 'Included' : 'Excluded'}</small></div>
                                <input className="tracking-toggle" type="checkbox" aria-label={`Track ${a.name}`} checked={a.included} disabled={a.system} onChange={e => { const exclude = !e.target.checked; void action(() => api()!.exclude(a.path, exclude)); }} />
                            </div>)}
                        </> : <>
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
                        {[['Version', '1.9.1'], ['Developer', 'Anshika Pathak'], ['Platform', 'Windows'], ['Storage', 'Local SQLite'], ['Privacy', 'Local-first']].map(([a, b]) => <div className="setting" key={a}>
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
