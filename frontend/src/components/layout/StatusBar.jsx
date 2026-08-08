import { useQuery } from '@tanstack/react-query'
import { fetchHealth } from '../../api/client'

function StatusDot({ ok, label }) {
  return (
    <div className="flex items-center gap-1.5">
      <div className={`w-2 h-2 rounded-full ${ok ? 'bg-success' : 'bg-danger'}`} />
      <span className="text-xs text-muted">{label}</span>
    </div>
  )
}

export default function StatusBar() {
  const { data, isError } = useQuery({
    queryKey: ['health'],
    queryFn: fetchHealth,
    refetchInterval: 30000, // check every 30 seconds
    retry: false,
  })

  const ok = data?.status === 'ok'

  return (
    <div className="h-8 bg-surface border-b border-border flex items-center px-4 gap-6 shrink-0">

      {/* Brand */}
      <span className="text-xs font-semibold text-accent tracking-widest uppercase">
        SmartGrid-X
      </span>

      <div className="w-px h-4 bg-border" />

      {/* System status indicators */}
      <StatusDot ok={data?.models_loaded} label="Models" />
      <StatusDot ok={data?.db_connected}  label="Database" />
      <StatusDot ok={data?.redis_ok}      label="Redis" />

      {/* Overall status */}
      <div className={`text-xs px-2 py-0.5 rounded ${
        ok ? 'bg-success/10 text-success' : 'bg-danger/10 text-danger'
      }`}>
        {isError ? 'OFFLINE' : ok ? 'OPERATIONAL' : 'DEGRADED'}
      </div>

      {/* Version + time — pushed to right */}
      <div className="ml-auto flex items-center gap-4 text-xs text-muted">
        <span>{data?.version ?? 'v1.0.0'}</span>
        <span>{new Date().toLocaleTimeString()}</span>
      </div>

    </div>
  )
}