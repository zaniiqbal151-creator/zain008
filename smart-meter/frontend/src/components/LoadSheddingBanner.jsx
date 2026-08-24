export default function LoadSheddingBanner({ recommendation, targetKw, onTargetChange }) {
  const shouldShed = recommendation?.action === "shed"

  return (
    <div
      className={`rounded-lg border p-4 transition-colors ${
        shouldShed
          ? "border-[var(--color-danger)]/50 bg-[var(--color-danger)]/10"
          : "border-[var(--color-border)] bg-[var(--color-panel)]"
      }`}
    >
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-2">
          <span
            className="inline-block h-2.5 w-2.5 rounded-full"
            style={{
              backgroundColor: shouldShed ? "var(--color-danger)" : "var(--color-ok)",
            }}
          />
          <span className="text-sm font-medium">
            {shouldShed ? "Load-shedding advisory" : "Load within target"}
          </span>
        </div>

        <label className="flex items-center gap-2 text-xs text-[var(--color-text-dim)]">
          Target load
          <input
            type="number"
            step="0.1"
            min="0.1"
            value={targetKw}
            onChange={(e) => onTargetChange(Number(e.target.value))}
            className="w-16 rounded border border-[var(--color-border)] bg-[var(--color-panel-raised)] px-1.5 py-0.5 font-mono text-[var(--color-text)] outline-none focus:border-[var(--color-accent)]"
          />
          kW
        </label>
      </div>

      {recommendation && (
        <p className="mt-2 text-sm text-[var(--color-text-dim)]">
          {recommendation.message}{" "}
          {typeof recommendation.current_kw === "number" && (
            <span className="font-mono text-[var(--color-text)]">
              ({recommendation.current_kw.toFixed(2)} kW now)
            </span>
          )}
        </p>
      )}

      {shouldShed && recommendation.recommended_to_turn_off?.length > 0 && (
        <ul className="mt-3 flex flex-wrap gap-2">
          {recommendation.recommended_to_turn_off.map((a, i) => (
            <li
              key={a.id}
              className="flex items-center gap-1.5 rounded-md border border-[var(--color-danger)]/40 bg-[var(--color-panel-raised)] px-2.5 py-1 text-xs"
            >
              <span className="font-mono text-[var(--color-text-faint)]">{i + 1}.</span>
              <span className="font-medium text-[var(--color-text)]">{a.name}</span>
              <span className="font-mono text-[var(--color-text-dim)]">{a.wattage}W</span>
            </li>
          ))}
        </ul>
      )}
    </div>
  )
}
