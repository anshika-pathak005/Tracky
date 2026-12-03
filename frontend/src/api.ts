export type ProjectUsage = { id: number; date: string; project: string; active: number };
export type WebsiteUsage = { id: number; date: string; domain: string; active: number };
export type Usage = {
    id: number;
    name: string;
    path: string;
    date: string;
    active: number;
    background: number;
};
export type Status = {
    paused: boolean;
    blocked: string[];
    current: string | null;
    error: string | null;
};
export type Settings = {
    startup: string;
    minimize: string;
    theme: string;
    size: number;
    path: string;
};
export type Hourly = { id: number; date: string; hour: number; active: number; background: number };
export type KnownApp = { name: string; path: string; included: boolean; system: boolean };
type API = {
    icon: (path: string, domain: string | null) => Promise<string | null>;
    projects: (start: string, end: string) => Promise<ProjectUsage[]>;
    websites: (start: string, end: string) => Promise<WebsiteUsage[]>;
    applications: () => Promise<KnownApp[]>;
    hourly: (day: string) => Promise<Hourly[]>;
    exclusions: () => Promise<string[]>;
    exclude: (path: string, value: boolean) => Promise<string[]>;
    window_action: (command: string) => Promise<boolean>;
    usage: (a: string, b: string) => Promise<Usage[]>;
    status: () => Promise<Status>;
    settings: () => Promise<Settings>;
    setting: (k: string, v: string) => Promise<Settings>;
    pause: (v: boolean) => Promise<Status>;
    exit: () => Promise<boolean>;
};
// PyWebView exposes the API object before all generated functions are ready.
let bridgeReady = false;
window.addEventListener('pywebviewready', () => {
    bridgeReady = true;
});
export function api(): API | undefined {

    const bridge = (window as unknown as {
        pywebview?: {
            api: API;
            _bridgeReady?: boolean;
        };
    }).pywebview;

    const candidate = bridge?.api;

    if (!candidate || (!bridgeReady && bridge?._bridgeReady !== true))
        return undefined;

    const methods: (keyof API)[] = ['icon', 'websites', 'projects', 'applications', 'hourly', 'exclusions', 'exclude', 'window_action', 'usage', 'status', 'settings', 'setting', 'pause', 'exit'];

    return methods.every(key => typeof candidate[key] === 'function') ? candidate : undefined;

}
export const day = (d = new Date()) => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
export function shift(s: string, n: number) {
    const d = new Date(s + 'T12:00:00');
    d.setDate(d.getDate() + n);
    return day(d);
}
export function fmt(ms: number) {
    const seconds = Math.max(0, Math.floor(ms / 1000));
    const h = Math.floor(seconds / 3600);
    const m = Math.floor(seconds / 60) % 60;
    return h ? `${h}h${m ? ` ${m}m` : ''}` : m ? `${m}m` : `${seconds}s`;
}
export function group(rows: Usage[]) {

    const m = new Map<number, Usage>();
    for (const r of rows) {

        const old = m.get(r.id);

        m.set(r.id, old ? { ...old, active: old.active + r.active, background: old.background + r.background } : { ...r });

    }
    return [...m.values()].sort((a, b) => b.active - a.active);

}
