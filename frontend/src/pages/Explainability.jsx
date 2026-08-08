import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import {
  BarChart, Bar, XAxis, YAxis, CartesianGrid,
  Tooltip, ResponsiveContainer, Cell
} from 'recharts'
import { fetchExplanation } from '../api/client'
import LoadingSpinner from '../components/ui/LoadingSpinner'

const MODEL_DESCRIPTIONS = {
  forecaster: {
    title:   'Demand Forecaster',
    sub:     'LightGBM regression — predicts hourly MW demand',
    metric:  'Mean |SHAP| value in MW',
    color:   '#3b82f6',
    insight: 'The model relies most heavily on recent demand history (lag features), followed by time of day (cyclical hour encoding), then weather. This matches energy forecasting literature — autocorrelation dominates, weather modulates.',
  },
  classifier: {
    title:   'Overload Risk Classifier',
    sub:     'LightGBM binary classifier — predicts overload probability',
    metric:  'Mean |SHAP| value (log-odds)',
    color:   '#ef4444',
    insight: 'The classifier weights recent demand trajectory most heavily, then weather interactions (heat_index, temp_discomfort). High lag_1h + high heat_index together strongly predict overload risk.',
  },
}

export default function Explainability() {
  const [modelType, setModelType] = useState('forecaster')

  const { data, isLoading } = useQuery({
    queryKey:  ['explain', modelType],
    queryFn:   () => fetchExplanation(modelType),
    staleTime: Infinity,
  })

  const desc    = MODEL_DESCRIPTIONS[modelType]
  const barData = data?.top_features?.map(f => ({
    name:  f.feature,
    value: parseFloat(
      modelType === 'forecaster'
        ? f.mean_abs_shap.toFixed(1)
        : f.mean_abs_shap.toFixed(4)
    ),
  })) ?? []

  return (
    <div className="space-y-6">

      {/* Header + toggle */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-xl font-semibold text-text">Model Explainability</h1>
          <p className="text-sm text-muted mt-1">
            Global SHAP feature importance — what does the model rely on?
          </p>
        </div>

        {/* Model toggle */}
        <div className="flex bg-surface border border-border rounded overflow-hidden">
          {['forecaster', 'classifier'].map(m => (
            <button
              key={m}
              onClick={() => setModelType(m)}
              className={`px-4 py-1.5 text-sm transition-colors ${
                modelType === m
                  ? 'bg-accent text-white'
                  : 'text-muted hover:text-text'
              }`}
            >
              {m === 'forecaster' ? 'Forecaster' : 'Classifier'}
            </button>
          ))}
        </div>
      </div>

      {/* Model info card */}
      <div className="bg-surface border border-border rounded-lg p-4">
        <div className="flex items-start justify-between">
          <div>
            <p className="text-sm font-medium text-text">{desc.title}</p>
            <p className="text-xs text-muted mt-0.5">{desc.sub}</p>
          </div>
          <div className="text-right text-xs text-muted">
            <p>Expected value</p>
            <p className="text-accent font-mono mt-0.5">
              {data?.expected_value?.toLocaleString(undefined, {
                maximumFractionDigits: 2
              }) ?? '—'}
            </p>
          </div>
        </div>
      </div>

      {/* SHAP bar chart */}
      <div className="bg-surface border border-border rounded-lg p-4">
        <p className="text-xs text-muted uppercase tracking-wider mb-1">
          Global Feature Importance
        </p>
        <p className="text-xs text-muted mb-4">{desc.metric}</p>

        {isLoading ? <LoadingSpinner /> : (
          <ResponsiveContainer width="100%" height={320}>
            <BarChart
              data={barData}
              layout="vertical"
              margin={{ left: 130, right: 80, top: 0, bottom: 0 }}
            >
              <CartesianGrid
                strokeDasharray="3 3"
                stroke="#2a2d3a"
                horizontal={false}
              />
              <XAxis
                type="number"
                stroke="#64748b"
                tick={{ fontSize: 10 }}
              />
              <YAxis
                type="category"
                dataKey="name"
                stroke="#64748b"
                tick={{ fontSize: 11, fill: '#94a3b8', fontFamily: 'monospace' }}
                width={125}
              />
              <Tooltip
                formatter={(v) => [v, desc.metric]}
                contentStyle={{
                  backgroundColor: '#1a1d26',
                  border: '1px solid #2a2d3a',
                  borderRadius: '6px',
                  fontSize: '11px',
                }}
              />
              <Bar dataKey="value" radius={[0, 4, 4, 0]}>
                {barData.map((_, i) => (
                  <Cell
                    key={i}
                    fill={desc.color}
                    fillOpacity={1 - (i * 0.06)}
                  />
                ))}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        )}
      </div>

      {/* Insight panel */}
      <div className="bg-surface border border-border rounded-lg p-4">
        <p className="text-xs text-muted uppercase tracking-wider mb-2">
          What This Means
        </p>
        <p className="text-sm text-text leading-relaxed">{desc.insight}</p>
      </div>

      {/* Feature table */}
      {data?.top_features && (
        <div className="bg-surface border border-border rounded-lg p-4">
          <p className="text-xs text-muted uppercase tracking-wider mb-3">
            Feature Rankings
          </p>
          <table className="w-full text-sm">
            <thead>
              <tr className="text-xs text-muted border-b border-border">
                <th className="text-left pb-2">Rank</th>
                <th className="text-left pb-2">Feature</th>
                <th className="text-right pb-2">Mean |SHAP|</th>
                <th className="text-right pb-2">Category</th>
              </tr>
            </thead>
            <tbody>
              {data.top_features.map((f, i) => {
                const category =
                  f.feature.startsWith('lag')          ? 'Lag'
                  : f.feature.startsWith('rolling')    ? 'Rolling'
                  : f.feature.includes('temp') ||
                    f.feature.includes('heat') ||
                    f.feature.includes('cool') ||
                    f.feature.includes('hum')          ? 'Weather'
                  : f.feature.includes('hour') ||
                    f.feature.includes('dow')  ||
                    f.feature.includes('month')        ? 'Time'
                  : 'Other'

                const catColor = {
                  Lag:     'text-accent',
                  Rolling: 'text-warning',
                  Weather: 'text-danger',
                  Time:    'text-success',
                  Other:   'text-muted',
                }[category]

                return (
                  <tr key={f.feature}
                    className="border-b border-border/50 hover:bg-white/5">
                    <td className="py-2 text-muted text-xs">#{i + 1}</td>
                    <td className="py-2 font-mono text-xs text-text">
                      {f.feature}
                    </td>
                    <td className="py-2 text-right font-mono text-xs">
                      {modelType === 'forecaster'
                        ? f.mean_abs_shap.toFixed(1)
                        : f.mean_abs_shap.toFixed(4)}
                    </td>
                    <td className={`py-2 text-right text-xs ${catColor}`}>
                      {category}
                    </td>
                  </tr>
                )
              })}
            </tbody>
          </table>
        </div>
      )}

    </div>
  )
}