import { useQuery } from '@tanstack/react-query'
import { fetchHistory, fetchForecast } from '../api/client'
import StatCard from '../components/ui/StatCard'
import AlertBadge from '../components/ui/AlertBadge'
import LoadingSpinner from '../components/ui/LoadingSpinner'

const DEMO_PARAMS = {
  target_datetime: '2018-07-15T14:00:00',
  temperature: 35.0,
  humidity: 65.0,
  wind_speed: 12.0,
  precipitation: 0.0,
  cloud_cover: 10.0,
}

export default function Dashboard() {
  const { data: forecast, isLoading: fLoading } = useQuery({
    queryKey: ['forecast', 'dashboard'],
    queryFn: () => fetchForecast(DEMO_PARAMS),
    staleTime: 60000,
  })

  const { data: history, isLoading: hLoading } = useQuery({
    queryKey: ['history'],
    queryFn: () => fetchHistory(5),
    staleTime: 30000,
  })

  return (
    <div className="space-y-6">

      {/* Page header */}
      <div>
        <h1 className="text-xl font-semibold text-text">Dashboard</h1>
        <p className="text-sm text-muted mt-1">
          Grid status overview — PJM East Region
        </p>
      </div>

      {/* Stat cards */}
      {fLoading ? <LoadingSpinner message="Loading grid status..." /> : (
        <div className="grid grid-cols-3 gap-4">
          <StatCard
            label="Predicted Demand"
            value={forecast?.predicted_mw?.toLocaleString() ?? '—'}
            unit="MW"
            sub="Next hour forecast"
            color="text-accent"
          />
          <StatCard
            label="Overload Probability"
            value={`${forecast?.overload_prob ?? '—'}%`}
            sub={<AlertBadge prob={forecast?.overload_prob ?? 0} />}
          />
          <StatCard
            label="Overload Threshold"
            value="44,187"
            unit="MW"
            sub="p95 historical demand"
            color="text-warning"
          />
        </div>
      )}

      {/* Weather context */}
      <div className="bg-surface border border-border rounded-lg p-4">
        <p className="text-xs text-muted uppercase tracking-wider mb-3">
          Weather Context
        </p>
        <div className="grid grid-cols-4 gap-4">
          {[
            { label: 'Temperature', value: '35.0°C' },
            { label: 'Humidity',    value: '65%'    },
            { label: 'Wind Speed',  value: '12 km/h'},
            { label: 'Cloud Cover', value: '10%'    },
          ].map(({ label, value }) => (
            <div key={label}>
              <p className="text-xs text-muted">{label}</p>
              <p className="text-sm text-text font-medium mt-0.5">{value}</p>
            </div>
          ))}
        </div>
      </div>

      {/* Top SHAP drivers */}
      {forecast?.top_shap_features && (
        <div className="bg-surface border border-border rounded-lg p-4">
          <p className="text-xs text-muted uppercase tracking-wider mb-3">
            Top Demand Drivers (SHAP)
          </p>
          <div className="space-y-2">
            {forecast.top_shap_features.map((f) => {
              const positive = f.shap_value > 0
              const maxVal   = Math.abs(forecast.top_shap_features[0].shap_value)
              const width    = `${(Math.abs(f.shap_value) / maxVal) * 100}%`
              return (
                <div key={f.feature} className="flex items-center gap-3">
                  <span className="text-xs text-muted w-36 shrink-0 font-mono">
                    {f.feature}
                  </span>
                  <div className="flex-1 bg-border rounded-full h-2">
                    <div
                      className={`h-2 rounded-full ${positive ? 'bg-danger' : 'bg-accent'}`}
                      style={{ width }}
                    />
                  </div>
                  <span className={`text-xs w-20 text-right font-mono ${
                    positive ? 'text-danger' : 'text-accent'
                  }`}>
                    {positive ? '+' : ''}{f.shap_value.toFixed(0)} MW
                  </span>
                </div>
              )
            })}
          </div>
        </div>
      )}

      {/* Recent predictions table */}
      <div className="bg-surface border border-border rounded-lg p-4">
        <p className="text-xs text-muted uppercase tracking-wider mb-3">
          Recent Predictions
        </p>
        {hLoading ? <LoadingSpinner /> : (
          <table className="w-full text-sm">
            <thead>
              <tr className="text-xs text-muted border-b border-border">
                <th className="text-left pb-2">Time</th>
                <th className="text-right pb-2">Demand (MW)</th>
                <th className="text-right pb-2">Risk %</th>
                <th className="text-right pb-2">Status</th>
              </tr>
            </thead>
            <tbody>
              {history?.map((row) => (
                <tr key={row.id} className="border-b border-border/50 hover:bg-white/5">
                  <td className="py-2 text-muted font-mono text-xs">
                    {new Date(row.target_datetime).toLocaleString()}
                  </td>
                  <td className="py-2 text-right font-mono">
                    {row.predicted_mw.toLocaleString()}
                  </td>
                  <td className="py-2 text-right font-mono">
                    {(row.overload_prob * 100).toFixed(2)}%
                  </td>
                  <td className="py-2 text-right">
                    <AlertBadge prob={row.overload_prob * 100} />
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>

    </div>
  )
}