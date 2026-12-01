import { useEffect, useRef, useState } from 'react';
import { CalendarDays, ChevronLeft, ChevronRight } from 'lucide-react';
import { day, shift } from './api';
export default function DateNavigation({ value, onChange, heading = false }: {
    value: string;
    onChange: (s: string) => void;
    heading?: boolean;
}) {

    const [open, setOpen] = useState(false);
    const [month, setMonth] = useState(value.slice(0, 7));

    const root = useRef<HTMLDivElement>(null);

    const today = day();

    const d = new Date(value + 'T12:00:00');
    const m = new Date(month + '-01T12:00:00');

    const count = new Date(m.getFullYear(), m.getMonth() + 1, 0).getDate();

    const offset = (m.getDay() + 6) % 7;

    const move = (n: number) => {
        const next = new Date(m.getFullYear(), m.getMonth() + n, 1, 12);
        setMonth(day(next).slice(0, 7));
    };

    useEffect(() => {

        if (!open)
            return;
        const outside = (e: PointerEvent) => {

            if (!root.current?.contains(e.target as Node))
                setOpen(false);

        };
        const key = (e: KeyboardEvent) => {

            if (e.key === 'Escape')
                setOpen(false);

        };
        document.addEventListener('pointerdown', outside);
        document.addEventListener('keydown', key);
        return () => {
            document.removeEventListener('pointerdown', outside);
            document.removeEventListener('keydown', key);
        };

    }, [open]);

    const pick = (s: string) => {

        if (s <= today) {

            onChange(s);

            setOpen(false);

        }

    };

    return <div className={'date-navigation ' + (heading ? 'date-heading' : '')} ref={root}>
        <div className="date-arrows">
            <button aria-label="Previous day" onClick={() => onChange(shift(value, -1))}>
                <ChevronLeft size={19} />
            </button>
            <span className="date-label">{d.toLocaleDateString('en-GB', { day: 'numeric', month: 'short' })} - {d.toLocaleDateString('en-GB', { weekday: 'long' })}</span>
            <button aria-label="Next day" disabled={value >= today} onClick={() => onChange(shift(value, 1))}>
                <ChevronRight size={19} />
            </button>
        </div>
        <button className="calendar-trigger" aria-label="Open calendar" aria-expanded={open} onClick={() => {
            setMonth(value.slice(0, 7));
            setOpen(!open);
        }}>
            <CalendarDays size={19} />
        </button>
        {open && <div className="calendar" role="dialog" aria-label="Choose date">
            <div className="calendar-header">
                <button aria-label="Previous month" onClick={() => move(-1)}>
                    <ChevronLeft size={17} />
                </button>
                <b>
                    {m.toLocaleDateString('en-GB', { month: 'long', year: 'numeric' })}
                </b>
                <button aria-label="Next month" disabled={month >= today.slice(0, 7)} onClick={() => move(1)}>
                    <ChevronRight size={17} />
                </button>
            </div>
            <div className="calendar-grid">
                {['Mo', 'Tu', 'We', 'Th', 'Fr', 'Sa', 'Su'].map(w => <small key={w}>
                    {w}
                </small>)}
                {Array.from({ length: offset }, (_, i) => <span key={'blank' + i} />)}
                {Array.from({ length: count }, (_, i) => {

                    const s = month + '-' + String(i + 1).padStart(2, '0');
                    return <button key={s} disabled={s > today} aria-label={s} aria-pressed={s === value} className={(s === value ? 'selected ' : '') + (s === today ? 'today' : '')} onClick={() => pick(s)}>
                        {i + 1}
                    </button>;

                })}
            </div>
            <button className="today-button" onClick={() => pick(today)}>Today</button>
        </div>}
    </div>;

}
