const RADIUS = 80
const ARC_LENGTH = Math.PI * RADIUS // half-circle path length

function statusColor(currentKw, targetKw) {
  if (currentKw > targetKw) return "var(--color-danger)"
  if (currentKw > targetKw * 0.8) return "var(--color-warn)"
  return "var(--color-ok)"
}

export default function LiveGauge({ currentKw = 0, targetKw = 3, connected }) {
  const maxScale = Math.max(Math.ceil(targetKw * 1.6), Math.ceil(currentKw * 1.3), 2)
  const fraction = Math.min(Math.max(currentKw / maxScale, 0), 1)
  const dashOffset = ARC_LENGTH * (1 - fraction)
  const targetFraction = Math.min(targetKw / maxScale, 1)
  const color = statusColor(currentKw, targetKw)

  return (
    <div className="flex flex-col items-center">
      <svg viewBox="0 0 200 110" className="w-full max-w-xs">
        <path
          d="M 20 100 A 80 80 0 0 1 180 100"
          fill="none"
          stroke="var(--color-border)"
          strokeWidth="14"
          strokeLinecap="round"
        />
        {/* target threshold tick */}
        <TargetTick fraction={targetFraction} />
        <path
          d="M 20 100 A 80 80 0 0 1 180 100"
          fill="none"
          stroke={color}
          strokeWidth="14"
          strokeLinecap="round"
          strokeDasharray={ARC_LENGTH}
          strokeDashoffset={dashOffset}
          style={{ transition: "stroke-dashoffset 600ms ease, stroke 600ms ease" }}
        />
        <text
          x="100"
          y="82"
          textAnchor="middle"
          className="font-mono"
          style={{ fontSize: "30px", fontWeight: 600, fill: "var(--color-text)" }}
        >
          {currentKw.toFixed(2)}
        </text>
        <text
          x="100"
          y="100"
          textAnchor="middle"
          className="font-mono"
          style={{ fontSize: "11px", letterSpacing: "0.1em", fill: "var(--color-text-dim)" }}
        >
          KW NOW
        </text>
      </svg>
      <div className="mt-1 flex items-center gap-2 text-xs font-mono text-[var(--color-text-dim)]">
        <span
          className="inline-block h-2 w-2 rounded-full"
          style={{ backgroundColor: connected ? "var(--color-ok)" : "var(--color-danger)" }}
        />
        {connected ? "live" : "no recent data"}
        <span className="text-[var(--color-text-faint)]">· target {targetKw.toFixed(1)} kW</span>
      </div>
    </div>
  )
}

function TargetTick({ fraction }) {
  const angle = Math.PI * (1 - fraction) // 0..PI across the semicircle
  const cx = 100
  const cy = 100
  const rInner = 62
  const rOuter = 92
  const x1 = cx + rInner * Math.cos(angle)
  const y1 = cy - rInner * Math.sin(angle)
  const x2 = cx + rOuter * Math.cos(angle)
  const y2 = cy - rOuter * Math.sin(angle)
  return (
    <line
      x1={x1}
      y1={y1}
      x2={x2}
      y2={y2}
      stroke="var(--color-text-faint)"
      strokeWidth="2"
      strokeDasharray="3 3"
    />
  )
}
