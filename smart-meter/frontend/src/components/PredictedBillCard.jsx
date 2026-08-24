export default function PredictedBillCard({ prediction, error }) {
  if (error) {
    return (
      <div className="text-sm text-[var(--color-text-faint)]">
        Prediction unavailable — {error.message}
      </div>
    )
  }

  if (!prediction) {
    return <div className="text-sm text-[var(--color-text-faint)]">Loading prediction…</div>
  }

  return (
    <div>
      <div className="flex items-baseline gap-2">
        <span className="font-mono text-4xl font-semibold text-[var(--color-accent)]">
          {prediction.predicted_bill.toLocaleString()}
        </span>
        <span className="font-mono text-lg text-[var(--color-text-dim)]">
          {prediction.currency}
        </span>
      </div>
      <div className="mt-1 text-xs text-[var(--color-text-faint)]">projected for the next 30 days</div>

      <dl className="mt-4 space-y-1.5 text-xs">
        <div className="flex justify-between">
          <dt className="text-[var(--color-text-dim)]">Projected usage</dt>
          <dd className="font-mono text-[var(--color-text)]">
            {prediction.predicted_next_30day_kwh.toLocaleString()} kWh
          </dd>
        </div>
        <div className="flex justify-between">
          <dt className="text-[var(--color-text-dim)]">Current draw</dt>
          <dd className="font-mono text-[var(--color-text)]">{prediction.current_avg_kw} kW</dd>
        </div>
        <div className="flex justify-between">
          <dt className="text-[var(--color-text-dim)]">Based on</dt>
          <dd className="font-mono text-[var(--color-text)]">{prediction.based_on_days} days of data</dd>
        </div>
      </dl>
    </div>
  )
}
