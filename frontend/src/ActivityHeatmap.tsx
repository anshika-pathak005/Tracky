import { useEffect, useState } from 'react';
import { createPortal } from 'react-dom';
import { api, day, fmt } from './api';

export default function ActivityHeatmap({ selected, onSelect, todayActive }: {
    selected: string; onSelect: (date: string) => void; todayActive?: number;
}) {
    const today = day();
    const [tip, setTip] = useState<{ label: string; x: number; y: number } | null>(null);
    const showTip = (element: HTMLElement, label: string) => {
        const rect = element.getBoundingClientRect();
        setTip({ label, x: Math.max(110, Math.min(window.innerWidth - 110, rect.left + rect.width / 2)), y: rect.top });
    };
    useEffect(() => {
        const hide = () => setTip(null);
        window.addEventListener('scroll', hide, true);
        window.addEventListener('resize', hide);
        return () => { window.removeEventListener('scroll', hide, true); window.removeEventListener('resize', hide); };
    }, []);
    const [year, setYear] = useState(Number(selected.slice(0, 4)));
    const [totals, setTotals] = useState<Map<string, number>>(new Map());
    const [loaded, setLoaded] = useState(false);
    const [error, setError] = useState(false);
    useEffect(() => { setYear(Number(selected.slice(0, 4))); }, [selected]);
    useEffect(() => {
        let stopped = false, busy = false;
        setTotals(new Map()); setLoaded(false); setError(false);
        const load = async () => {
            const bridge = api();
            if (!bridge || busy || stopped) return;
            busy = true;
            try {
                const end = `${year}-12-31`;
                const rows = await bridge.usage(`${year}-01-01`, end < today ? end : today);
                const next = new Map<string, number>();
                for (const row of rows) next.set(row.date, (next.get(row.date) || 0) + row.active);
                if (!stopped) { setTotals(next); setLoaded(true); setError(false); }
            } catch { if (!stopped) setError(true); }
            finally { busy = false; }
        };
        void load();
        const timer = setInterval(load, 30000);
        window.addEventListener('pywebviewready', load);
        return () => { stopped = true; clearInterval(timer); window.removeEventListener('pywebviewready', load); };
    }, [year, today]);
    const value = (date: string) => date === today && todayActive !== undefined ? todayActive : totals.get(date) || 0;
    const level = (ms: number) => ms <= 0 ? 0 : ms < 7200000 ? 1 : ms < 14400000 ? 2 : ms < 28800000 ? 3 : 4;
    return <section className="card heatmap">
        <header><div><h2>Activity overview</h2><small>Daily desktop usage</small></div>
            <div className="heatmap-nav"><button aria-label="Previous year" disabled={year <= 1900} onClick={() => setYear(y => y-1)}>‹</button><strong>{year}</strong><button aria-label="Next year" disabled={year >= Number(today.slice(0,4))} onClick={() => setYear(y => y+1)}>›</button></div>
        </header>
        {error ? <p>Unable to load activity. Retrying…</p> : !loaded ? <p>Loading activity…</p> : <div className="heatmap-scroll"><div className="heatmap-months">
            {Array.from({length:12}, (_, month) => {
                const first = new Date(year, month, 1, 12);
                const offset = (first.getDay()+6)%7;
                const count = new Date(year, month+1, 0).getDate();
                return <div className="heatmap-month" key={month}>
                    <div className="heatmap-grid" style={{gridTemplateColumns:`repeat(${Math.ceil((offset+count)/7)}, var(--heat-cell))`}}>
                        {Array.from({length:count}, (_, i) => {
                            const date = day(new Date(year, month, i+1, 12));
                            const future = date > today;
                            const ms = value(date);
                            const label = `${date}: ${future ? 'Future date' : ms ? fmt(ms) : 'No recorded usage'}`;
                            return <button type="button" key={date} disabled={future} aria-label={label} onMouseEnter={e => showTip(e.currentTarget, label)} onMouseLeave={() => setTip(null)} onFocus={e => showTip(e.currentTarget, label)} onBlur={() => setTip(null)} aria-pressed={date===selected} className={`heatmap-cell heat-level-${level(ms)}${future?' future':''}`} style={{gridRow:(offset+i)%7+1,gridColumn:Math.floor((offset+i)/7)+1}} onClick={() => { setTip(null); onSelect(date); }}/>;
                        })}
                    </div><small>{first.toLocaleDateString('en-GB',{month:'short'})}</small>
                </div>;
            })}
        </div></div>}
        <div className="heatmap-legend"><small>Less</small>{['No recorded usage','Under 2h','2–4h','4–8h','8h or more'].map((label,i)=><span key={label} aria-label={label} onMouseEnter={e => showTip(e.currentTarget, label)} onMouseLeave={() => setTip(null)} className={`heatmap-cell heat-level-${i}`}/>)}<small>More</small></div>
        {tip && createPortal(<div role="tooltip" className="heatmap-tooltip" style={{left:tip.x, top:tip.y}}>{tip.label}</div>, document.body)}
    </section>;
}
