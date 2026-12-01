export default function UsageRing({ milliseconds }: {
    milliseconds: number;
}) {

    const ratio = Math.max(0, Math.min(1, milliseconds / 86400000));
    return <div className="usage-ring">
        <svg viewBox="0 0 180 180" role="img" aria-label={`${(ratio * 100).toFixed(1)} percent of 24 hours`}>
            <circle className="ring-track" cx="90" cy="90" r="70" fill="none" strokeWidth="14" />
            {ratio > 0 && <circle className="ring-fill" cx="90" cy="90" r="70" fill="none" strokeWidth="14" pathLength="100" strokeDasharray={`${ratio * 100} 100`} strokeLinecap="round" transform="rotate(-90 90 90)" />}
            <text className="ring-number" x="90" y="86" textAnchor="middle">{(ratio * 100).toFixed(1)}%</text>
            <text className="ring-caption" x="90" y="106" textAnchor="middle">of 24 hours</text>
        </svg>
    </div>;

}
