export default function Panel({ title, subtitle, children, className = "" }) {
  return (
    <section
      className={`rounded-lg border border-[var(--color-border)] bg-[var(--color-panel)] p-4 ${className}`}
    >
      {title && (
        <header className="mb-3">
          <h2 className="text-sm font-semibold tracking-wide text-[var(--color-text)]">{title}</h2>
          {subtitle && <p className="text-xs text-[var(--color-text-faint)]">{subtitle}</p>}
        </header>
      )}
      {children}
    </section>
  )
}
