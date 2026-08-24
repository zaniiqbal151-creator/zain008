import { useState } from "react"

const PRIORITY_STYLE = {
  essential: "bg-[var(--color-accent-soft)] text-[var(--color-accent)] border-[var(--color-accent-dim)]",
  high: "text-[var(--color-text)] border-[var(--color-accent-dim)]/60",
  medium: "text-[var(--color-text-dim)] border-[var(--color-border)]",
  low: "text-[var(--color-text-faint)] border-[var(--color-border-soft)] border-dashed",
}

const PRIORITY_LABEL = {
  essential: "essential",
  high: "high",
  medium: "medium",
  low: "low",
}

function PriorityBadge({ priority }) {
  return (
    <span
      className={`rounded border px-1.5 py-0.5 text-[10px] font-mono uppercase tracking-wide ${PRIORITY_STYLE[priority] ?? PRIORITY_STYLE.medium}`}
    >
      {PRIORITY_LABEL[priority] ?? priority}
    </span>
  )
}

function Toggle({ on, onClick }) {
  return (
    <button
      type="button"
      onClick={onClick}
      aria-pressed={on}
      aria-label={on ? "Turn off" : "Turn on"}
      className={`relative h-6 w-11 shrink-0 rounded-full border transition-colors ${
        on
          ? "border-[var(--color-accent-dim)] bg-[var(--color-accent)]"
          : "border-[var(--color-border)] bg-[var(--color-panel-raised)]"
      }`}
    >
      <span
        className={`absolute top-0.5 h-4 w-4 rounded-full bg-[var(--color-bg)] transition-transform ${
          on ? "translate-x-6" : "translate-x-0.5"
        }`}
      />
    </button>
  )
}

const EMPTY_FORM = { name: "", room: "", wattage: "", priority: "medium" }

export default function ApplianceList({ appliances, onToggle, onDelete, onAdd }) {
  const [showForm, setShowForm] = useState(false)
  const [form, setForm] = useState(EMPTY_FORM)
  const [submitting, setSubmitting] = useState(false)
  const [formError, setFormError] = useState(null)

  async function handleSubmit(e) {
    e.preventDefault()
    setFormError(null)
    if (!form.name || !form.wattage) {
      setFormError("Name and wattage are required")
      return
    }
    setSubmitting(true)
    try {
      await onAdd({ ...form, wattage: Number(form.wattage) })
      setForm(EMPTY_FORM)
      setShowForm(false)
    } catch (err) {
      setFormError(err.message)
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <div>
      <ul className="divide-y divide-[var(--color-border-soft)]">
        {appliances.map((a) => (
          <li key={a.id} className="flex items-center gap-3 py-2.5">
            <Toggle on={a.is_on} onClick={() => onToggle(a.id)} />
            <div className="min-w-0 flex-1 pl-0.5">
              <div className="truncate text-sm font-medium text-[var(--color-text)]">{a.name}</div>
              <div className="truncate text-xs text-[var(--color-text-faint)]">{a.room || "Unassigned"}</div>
            </div>
            <PriorityBadge priority={a.priority} />
            <div className="w-16 text-right font-mono text-xs text-[var(--color-text-dim)]">
              {a.wattage} W
            </div>
            <button
              type="button"
              onClick={() => onDelete(a.id)}
              className="text-[var(--color-text-faint)] hover:text-[var(--color-danger)]"
              aria-label={`Delete ${a.name}`}
            >
              ✕
            </button>
          </li>
        ))}
        {appliances.length === 0 && (
          <li className="py-4 text-sm text-[var(--color-text-faint)]">No appliances registered yet.</li>
        )}
      </ul>

      {showForm ? (
        <form onSubmit={handleSubmit} className="mt-3 grid grid-cols-2 gap-2 rounded-md border border-[var(--color-border)] p-3">
          <input
            className="col-span-2 rounded border border-[var(--color-border)] bg-[var(--color-panel-raised)] px-2 py-1.5 text-sm outline-none focus:border-[var(--color-accent)]"
            placeholder="Name (e.g. Ceiling Fan)"
            value={form.name}
            onChange={(e) => setForm({ ...form, name: e.target.value })}
          />
          <input
            className="rounded border border-[var(--color-border)] bg-[var(--color-panel-raised)] px-2 py-1.5 text-sm outline-none focus:border-[var(--color-accent)]"
            placeholder="Room"
            value={form.room}
            onChange={(e) => setForm({ ...form, room: e.target.value })}
          />
          <input
            className="rounded border border-[var(--color-border)] bg-[var(--color-panel-raised)] px-2 py-1.5 text-sm font-mono outline-none focus:border-[var(--color-accent)]"
            placeholder="Watts"
            type="number"
            min="0"
            value={form.wattage}
            onChange={(e) => setForm({ ...form, wattage: e.target.value })}
          />
          <select
            className="col-span-2 rounded border border-[var(--color-border)] bg-[var(--color-panel-raised)] px-2 py-1.5 text-sm outline-none focus:border-[var(--color-accent)]"
            value={form.priority}
            onChange={(e) => setForm({ ...form, priority: e.target.value })}
          >
            <option value="essential">essential</option>
            <option value="high">high</option>
            <option value="medium">medium</option>
            <option value="low">low</option>
          </select>
          {formError && <div className="col-span-2 text-xs text-[var(--color-danger)]">{formError}</div>}
          <div className="col-span-2 flex gap-2">
            <button
              type="submit"
              disabled={submitting}
              className="rounded bg-[var(--color-accent)] px-3 py-1.5 text-sm font-medium text-[var(--color-bg)] disabled:opacity-50"
            >
              {submitting ? "Adding…" : "Add appliance"}
            </button>
            <button
              type="button"
              onClick={() => setShowForm(false)}
              className="rounded border border-[var(--color-border)] px-3 py-1.5 text-sm text-[var(--color-text-dim)]"
            >
              Cancel
            </button>
          </div>
        </form>
      ) : (
        <button
          type="button"
          onClick={() => setShowForm(true)}
          className="mt-3 w-full rounded-md border border-dashed border-[var(--color-border)] py-2 text-sm text-[var(--color-text-dim)] hover:border-[var(--color-accent-dim)] hover:text-[var(--color-accent)]"
        >
          + Add appliance
        </button>
      )}
    </div>
  )
}
