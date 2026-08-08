import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import {
  LineChart, Line, XAxis, YAxis, CartesianGrid,
  Tooltip, ReferenceLine, Area, ComposedChart, ResponsiveContainer
} from 'recharts'
import { fetchForecast } from '../api/client'
import LoadingSpinner from '../components/ui/LoadingSpinner'
import AlertBadge from '../components/ui/AlertBadge'

// Generate 24 hourly forecast points for a given base date
const HOURS = Array.from({ length: 24 }, (_, i) => i)
const RMSE  = 326 // from Phase 2 test evaluation

const BASE_PARAMS = {
  temperature:   35.0,
  humidity:      65.0,
  wind_speed:    12.0,
  precipitation: 0.0,
  cloud_cover:   10.0,
}

const OVERLOAD_THRESHOLD = 44187

function CustomTooltip({ active, payload, label }) {
  if (!active || !payload?.length) return null
  const d = payload[0]?.payload
  return (
    <div className="bg-surface border border-border rounded p-3 text-xs space-y-1">
      <p className="text-muted font-mono">{label}:00</p>
      <p className="text-accent">
        Predicted: <span className="font-semibold">
          {d?.predicted?.toLocaleString()} MW
        </span>
      </p>
      <p className="text-muted">
        Range: {d?.lower?.toLocaleString()} — {d?.upper?.toLocaleString()} MW
      </p>
      <p className={d?.overload_prob > 50 ? 'text-danger' : 'text-success'}>
        Risk: {d?.overload_prob?.toFixed(2)}%
      </p>
    </div>
  )
}

export default function Forecast() {
  const [baseDate, setBaseDate] = useState('2018-07-15')

  // Fetch all 24 hours
  const queries = HOURS.map(h => {
    const dt = `${baseDate}T${String(h).padStart(2, '0')}:00:00`
    return useQuery({
      queryKey:  ['forecast', dt],
      queryFn:   () => fetchForecast({ ...BASE_PARAMS, target_datetime: dt }),
      staleTime: 300000,
    })
  })

  const loading = queries.some(q => q.isLoading)

  const chartData = queries.map((q, h) => ({
    hour:         h,
    predicted:    q.data?.predicted_mw ?? null,
    upper:        q.data ? Math.round(q.data.predicted_mw + RMSE) : null,
    lower:        q.data ? Math.round(q.data.predicted_mw - RMSE) : null,
    overload_prob: q.data?.overload_prob ?? 0,
  })).filter(d => d.predicted !== null)

  const peakHour = chartData.reduce((max, d) =>
    d.predicted > (max?.predicted ?? 0) ? d : max, null)

  const highRiskHours = chartData.filter(d => d.overload_prob > 30)

  return (
    <div className="space-y-6">

      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-xl font-semibold text-text">Demand Forecast</h1>
          <p className="text-sm text-muted mt-1">
            24-hour hourly demand prediction with confidence band
          </p>
        </div>
        <input
          type="date"
          value={baseDate}
          min="2018-01-01"
          max="2018-08-03"
          onChange={e => setBaseDate(e.target.value)}
          className="bg-surface border border-border text-text text-sm rounded px-3 py-1.5 focus:outline-none focus:border-accent"
        />
      </div>

      {/* Summary cards */}
      <div className="grid grid-cols-3 gap-4">
        <div className="bg-surface border border-border rounded-lg p-4">
          <p className="text-xs text-muted uppercase tracking-wider">Peak Demand</p>
          <p className="text-2xl font-semibold text-accent mt-2">
            {peakHour?.predicted?.toLocaleString() ?? '—'}
            <span className="text-sm text-muted ml-1">MW</span>
          </p>
          <p className="text-xs text-muted mt-1">
            at {peakHour?.hour ?? '—'}:00
          </p>
        </div>
        <div className="bg-surface border border-border rounded-lg p-4">
          <p className="text-xs text-muted uppercase tracking-wider">Confidence Band</p>
          <p className="text-2xl font-semibold text-text mt-2">
            ±{RMSE.toLocaleString()}
            <span className="text-sm text-muted ml-1">MW</span>
          </p>
          <p className="text-xs text-muted mt-1">±1 RMSE from Phase 2</p>
        </div>
        <div className="bg-surface border border-border rounded-lg p-4">
          <p className="text-xs text-muted uppercase tracking-wider">Elevated Risk Hours</p>
          <p className={`text-2xl font-semibold mt-2 ${
            highRiskHours.length > 0 ? 'text-warning' : 'text-success'
          }`}>
            {highRiskHours.length}
            <span className="text-sm text-muted ml-1">hours</span>
          </p>
          <p className="text-xs text-muted mt-1">overload prob &gt; 30%</p>
        </div>
      </div>

      {/* Main chart */}
      <div className="bg-surface border border-border rounded-lg p-4">
        <p className="text-xs text-muted uppercase tracking-wider mb-4">
          24-Hour Demand Forecast — {baseDate}
        </p>

        {loading ? (
          <LoadingSpinner message="Fetching 24-hour forecast..." />
        ) : (
          <ResponsiveContainer width="100%" height={340}>
            <ComposedChart data={chartData} margin={{ top: 10, right: 20, left: 20, bottom: 0 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#2a2d3a" />
              <XAxis
                dataKey="hour"
                tickFormatter={h => `${h}:00`}
                stroke="#64748b"
                tick={{ fontSize: 11 }}
              />
              <YAxis
                domain={['auto', 'auto']}
                tickFormatter={v => `${(v/1000).toFixed(0)}k`}
                stroke="#64748b"
                tick={{ fontSize: 11 }}
              />
              <Tooltip content={<CustomTooltip />} />

              {/* Confidence band */}
              <Area
                type="monotone"
                dataKey="upper"
                stroke="none"
                fill="#3b82f6"
                fillOpacity={0.08}
                legendType="none"
              />
              <Area
                type="monotone"
                dataKey="lower"
                stroke="none"
                fill="#0f1117"
                fillOpacity={1}
                legendType="none"
              />

              {/* Main forecast line */}
              <Line
                type="monotone"
                dataKey="predicted"
                stroke="#3b82f6"
                strokeWidth={2}
                dot={false}
                activeDot={{ r: 4, fill: '#3b82f6' }}
              />

              {/* Overload threshold */}
              <ReferenceLine
                y={OVERLOAD_THRESHOLD}
                stroke="#ef4444"
                strokeDasharray="4 4"
                label={{
                  value: 'Overload threshold',
                  fill: '#ef4444',
                  fontSize: 11,
                  position: 'right'
                }}
              />
            </ComposedChart>
          </ResponsiveContainer>
        )}
      </div>

      {/* High risk hours detail */}
      {highRiskHours.length > 0 && (
        <div className="bg-surface border border-warning/30 rounded-lg p-4">
          <p className="text-xs text-warning uppercase tracking-wider mb-3">
            ⚠ Elevated Risk Hours
          </p>
          <div className="flex gap-3 flex-wrap">
            {highRiskHours.map(d => (
              <div key={d.hour}
                className="bg-warning/10 border border-warning/30 rounded px-3 py-1.5 text-xs">
                <span className="text-text font-mono">{d.hour}:00</span>
                <span className="text-warning ml-2">{d.overload_prob.toFixed(1)}%</span>
              </div>
            ))}
          </div>
        </div>
      )}

    </div>
  )
}