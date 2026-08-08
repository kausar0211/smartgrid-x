export default function StatCard({ label, value, unit, sub, color = 'text-text' }) {
  return (
    <div className="bg-surface border border-border rounded-lg p-4">
      <p className="text-xs text-muted uppercase tracking-wider mb-2">{label}</p>
      <p className={`text-2xl font-semibold ${color}`}>
        {value}
        {unit && <span className="text-sm text-muted ml-1">{unit}</span>}
      </p>
      {sub && <p className="text-xs text-muted mt-1">{sub}</p>}
    </div>
  )
}