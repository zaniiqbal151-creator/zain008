import {
  Area,
  AreaChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts"

function formatHour(bucket) {
  const d = new Date(bucket)
  return d.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })
}

function CustomTooltip({ active, payload, label }) {
  if (!active || !payload?.length) return null
  return (
    <div className="rounded-md border border-[var(--color-border)] bg-[var(--color-panel-raised)] px-3 py-2 shadow-lg">
      <div className="font-mono text-xs text-[var(--color-text-dim)]">{formatHour(label)}</div>
      <div className="font-mono text-sm font-semibold text-[var(--color-accent)]">
        {payload[0].value.toFixed(2)} kW
      </div>
    </div>
  )
}

export default function UsageTrendChart({ buckets = [] }) {
  const data = buckets.map((b) => ({ ...b, label: formatHour(b.bucket) }))

  if (data.length === 0) {
    return (
      <div className="flex h-56 items-center justify-center text-sm text-[var(--color-text-faint)]">
        No usage data yet — start the simulator or flash the ESP32.
      </div>
    )
  }

  return (
    <ResponsiveContainer width="100%" height={224}>
      <AreaChart data={data} margin={{ top: 8, right: 8, left: -16, bottom: 0 }}>
        <defs>
          <linearGradient id="usageFill" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor="var(--color-accent)" stopOpacity={0.35} />
            <stop offset="100%" stopColor="var(--color-accent)" stopOpacity={0} />
          </linearGradient>
        </defs>
        <CartesianGrid vertical={false} stroke="var(--color-border-soft)" />
        <XAxis
          dataKey="label"
          tick={{ fill: "var(--color-text-faint)", fontSize: 11, fontFamily: "var(--font-mono)" }}
          axisLine={{ stroke: "var(--color-border)" }}
          tickLine={false}
          minTickGap={24}
        />
        <YAxis
          tick={{ fill: "var(--color-text-faint)", fontSize: 11, fontFamily: "var(--font-mono)" }}
          axisLine={false}
          tickLine={false}
          width={36}
          tickFormatter={(v) => v.toFixed(1)}
        />
        <Tooltip content={<CustomTooltip />} cursor={{ stroke: "var(--color-border)", strokeWidth: 1 }} />
        <Area
          type="monotone"
          dataKey="avg_kw"
          stroke="var(--color-accent)"
          strokeWidth={2}
          fill="url(#usageFill)"
          isAnimationActive={false}
        />
      </AreaChart>
    </ResponsiveContainer>
  )
}
