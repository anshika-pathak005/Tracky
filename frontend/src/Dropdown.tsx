import { useEffect, useId, useRef, useState } from 'react';
import { Check, ChevronDown } from 'lucide-react';

type Option = { value: string; label: string };

export default function Dropdown({ value, options, onChange, label }: {
    value: string;
    options: Option[];
    onChange: (value: string) => void;
    label: string;
}) {
    const [open, setOpen] = useState(false);
    const [active, setActive] = useState(0);
    const root = useRef<HTMLDivElement>(null);
    const trigger = useRef<HTMLButtonElement>(null);
    const id = useId();
    const selected = Math.max(0, options.findIndex(option => option.value === value));

    useEffect(() => {
        if (!open) return;
        const outside = (event: PointerEvent) => {
            if (!root.current?.contains(event.target as Node)) setOpen(false);
        };
        document.addEventListener('pointerdown', outside);
        return () => document.removeEventListener('pointerdown', outside);
    }, [open]);

    function choose(index: number) {
        if (options[index]) onChange(options[index].value);
        setOpen(false);
        trigger.current?.focus();
    }

    return <div className="dropdown" ref={root} onBlur={event => {
        if (!event.currentTarget.contains(event.relatedTarget)) setOpen(false);
    }}>
        <button ref={trigger} type="button" className="dropdown-trigger" role="combobox"
            aria-label={label} aria-expanded={open} aria-controls={open ? id : undefined}
            aria-activedescendant={open ? `${id}-${active}` : undefined} aria-haspopup="listbox"
            onClick={() => { setActive(selected); setOpen(!open); }}
            onKeyDown={event => {
                const key = event.key;
                if (key === 'Escape' && open) { event.preventDefault(); setOpen(false); }
                else if (key === 'Tab') setOpen(false);
                else if (['ArrowDown', 'ArrowUp', 'Home', 'End', 'Enter', ' '].includes(key)) {
                    event.preventDefault();
                    if (!open) { setActive(selected); setOpen(true); return; }
                    if (key === 'Enter' || key === ' ') choose(active);
                    else if (key === 'Home') setActive(0);
                    else if (key === 'End') setActive(options.length - 1);
                    else setActive(i => (i + (key === 'ArrowDown' ? 1 : -1) + options.length) % options.length);
                }
            }}>
            <span>{options[selected]?.label || value}</span>
            <ChevronDown size={15} className={open ? 'dropdown-arrow open' : 'dropdown-arrow'} aria-hidden="true" />
        </button>
        {open && <div id={id} role="listbox" aria-label={label} className="dropdown-menu">
            {options.map((option, index) => <div key={option.value} id={`${id}-${index}`} role="option"
                aria-selected={option.value === value}
                className={`dropdown-option${index === active ? ' highlighted' : ''}${option.value === value ? ' chosen' : ''}`}
                onPointerMove={() => setActive(index)} onMouseDown={event => event.preventDefault()}
                onClick={() => choose(index)}>
                <span>{option.label}</span>{option.value === value && <Check size={14} aria-hidden="true" />}
            </div>)}
        </div>}
    </div>;
}
