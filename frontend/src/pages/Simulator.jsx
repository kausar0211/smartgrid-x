import { useState } from 'react'
import { useMutation } from '@tanstack/react-query'
import {
  BarChart, Bar, XAxis, YAxis, CartesianGrid,
  Tooltip, ResponsiveContainer, Cell
} from 'recharts'
import { fetchSimulation } from '../api/client'
import LoadingSpinner from '../components/ui/LoadingSpinner'
import AlertBadge from '../components/ui/AlertBadge'
import jsPDF from 'jspdf'

const DEFAULT_PARAMS = {
  base_datetime:     '2018-07-15T14:00:00',
  temp_offset:       0,
  humidity_override: null,
  wind_override:     null,
  heatwave_hours:    0,
  session_name:      '',
}

function Slider({ label, value, min, max, step = 1, unit, onChange }) {
  return (
    <div className="space-y-2">
      <div className="flex justify-between items-center">
        <label className="text-xs text-muted uppercase tracking-wider">{label}</label>
        <span className="text-sm font-mono text-accent">
          {value > 0 && label.includes('Temp') ? '+' : ''}{value}{unit}
        </span>
      </div>
      <input
        type="range"
        min={min} max={max} step={step}
        value={value}
        onChange={e => onChange(Number(e.target.value))}
        className="w-full accent-accent cursor-pointer"
      />
      <div className="flex justify-between text-xs text-muted">
        <span>{min}{unit}</span>
        <span>{max}{unit}</span>
      </div>
    </div>
  )
}

function ResultCard({ label, value, unit, sub, color = 'text-text' }) {
  return (
    <div className="text-center p-4">
      <p className="text-xs text-muted uppercase tracking-wider mb-2">{label}</p>
      <p className={`text-3xl font-semibold ${color}`}>
        {value}
        <span className="text-sm text-muted ml-1">{unit}</span>
      </p>
      {sub && <div className="mt-2">{sub}</div>}
    </div>
  )
}

function exportPDF(result, params) {
  const doc = new jsPDF()
  const now  = new Date().toLocaleString()

  doc.setFontSize(18)
  doc.setTextColor(59, 130, 246)
  doc.text('SmartGrid-X Simulation Report', 20, 25)

  doc.setFontSize(10)
  doc.setTextColor(100, 116, 139)
  doc.text(`Generated: ${now}`, 20, 35)
  doc.text(`Scenario: ${params.session_name || 'Unnamed'}`, 20, 42)
  doc.text(`Base datetime: ${params.base_datetime}`, 20, 49)

  doc.setFontSize(13)
  doc.setTextColor(226, 232, 240)
  doc.text('Simulation Parameters', 20, 62)

  doc.setFontSize(10)
  doc.setTextColor(100, 116, 139)
  doc.text(`Temperature offset : ${params.temp_offset > 0 ? '+' : ''}${params.temp_offset}°C`, 25, 72)
  doc.text(`Heatwave hours     : ${params.heatwave_hours} hours`, 25, 79)
  if (params.humidity_override) doc.text(`Humidity override  : ${params.humidity_override}%`, 25, 86)

  doc.setFontSize(13)
  doc.setTextColor(226, 232, 240)
  doc.text('Grid Impact', 20, 100)

  doc.setFontSize(10)
  doc.setTextColor(100, 116, 139)
  doc.text(`Baseline demand  : ${result.baseline.predicted_mw.toLocaleString()} MW`, 25, 110)
  doc.text(`Simulated demand : ${result.simulated.predicted_mw.toLocaleString()} MW`, 25, 117)
  doc.text(`Delta            : ${result.delta_mw > 0 ? '+' : ''}${result.delta_mw.toLocaleString()} MW`, 25, 124)
  doc.text(`Baseline risk    : ${result.baseline.overload_prob}%`, 25, 131)
  doc.text(`Simulated risk   : ${result.simulated.overload_prob}%`, 25, 138)
  doc.text(`Risk delta       : ${result.delta_risk > 0 ? '+' : ''}${result.delta_risk}%`, 25, 145)
  doc.text(`Cache hit        : ${result.cache_hit ? 'Yes' : 'No'}`, 25, 152)

  doc.setFontSize(13)
  doc.setTextColor(226, 232, 240)
  doc.text('Key Demand Drivers (SHAP)', 20, 165)

  doc.setFontSize(10)
  result.top_shap_features.forEach((f, i) => {
    const sign = f.shap_value > 0 ? '+' : ''
    doc.setTextColor(f.shap_value > 0 ? 239 : 59, f.shap_value > 0 ? 68 : 130, f.shap_value > 0 ? 68 : 246)
    doc.text(`${f.feature}: ${sign}${f.shap_value.toFixed(0)} MW`, 25, 175 + (i * 8))
  })

  doc.save(`smartgrid-simulation-${Date.now()}.pdf`)
}

function exportCSV(result, params) {
  const rows = [
    ['SmartGrid-X Simulation Export'],
    [`Generated,${new Date().toLocaleString()}`],
    [`Scenario,${params.session_name || 'Unnamed'}`],
    [],
    ['Metric', 'Baseline', 'Simulated', 'Delta'],
    ['Demand (MW)', result.baseline.predicted_mw, result.simulated.predicted_mw, result.delta_mw],
    ['Overload Risk (%)', result.baseline.overload_prob, result.simulated.overload_prob, result.delta_risk],
    [],
    ['SHAP Feature', 'Impact (MW)'],
    ...result.top_shap_features.map(f => [f.feature, f.shap_value.toFixed(2)]),
  ]
  const csv  = rows.map(r => r.join(',')).join('\n')
  const blob = new Blob([csv], { type: 'text/csv' })
  const url  = URL.createObjectURL(blob)
  const a    = document.createElement('a')
  a.href     = url
  a.download = `smartgrid-simulation-${Date.now()}.csv`
  a.click()
}

export default function Simulator() {
  const [params, setParams]   = useState(DEFAULT_PARAMS)
  const [hasRun,  setHasRun]  = useState(false)

  const mutation = useMutation({
    mutationFn: fetchSimulation,
    onSuccess:  () => setHasRun(true),
  })

  const result = mutation.data

  const shapData = result?.top_shap_features?.map(f => ({
    name:  f.feature,
    value: parseFloat(f.shap_value.toFixed(1)),
  })) ?? []

  return (
    <div className="space-y-6">

      {/* Header */}
      <div>
        <h1 className="text-xl font-semibold text-text">Weather Simulator</h1>
        <p className="text-sm text-muted mt-1">
          Modify weather conditions and observe grid impact
        </p>
      </div>

      <div className="grid grid-cols-5 gap-6">

        {/* Left — controls */}
        <div className="col-span-2 space-y-6">
          <div className="bg-surface border border-border rounded-lg p-5 space-y-5">
            <p className="text-xs text-muted uppercase tracking-wider">
              Simulation Parameters
            </p>

            {/* Base datetime */}
            <div className="space-y-1.5">
              <label className="text-xs text-muted uppercase tracking-wider">
                Base Datetime
              </label>
              <input
                type="datetime-local"
                value={params.base_datetime}
                min="2018-01-01T00:00"
                max="2018-08-03T23:00"
                onChange={e => setParams(p => ({
                  ...p, base_datetime: e.target.value
                }))}
                className="w-full bg-bg border border-border text-text text-sm rounded px-3 py-1.5 focus:outline-none focus:border-accent"
              />
            </div>

            {/* Session name */}
            <div className="space-y-1.5">
              <label className="text-xs text-muted uppercase tracking-wider">
                Scenario Name (optional)
              </label>
              <input
                type="text"
                placeholder="e.g. Summer heatwave +10°C"
                value={params.session_name}
                onChange={e => setParams(p => ({
                  ...p, session_name: e.target.value
                }))}
                className="w-full bg-bg border border-border text-text text-sm rounded px-3 py-1.5 focus:outline-none focus:border-accent placeholder-muted"
              />
            </div>

            {/* Sliders */}
            <Slider
              label="Temperature Offset"
              value={params.temp_offset}
              min={-10} max={20} step={0.5} unit="°C"
              onChange={v => setParams(p => ({ ...p, temp_offset: v }))}
            />

            <Slider
              label="Heatwave Duration"
              value={params.heatwave_hours}
              min={0} max={72} unit="h"
              onChange={v => setParams(p => ({ ...p, heatwave_hours: v }))}
            />

            <Slider
              label="Humidity Override"
              value={params.humidity_override ?? 65}
              min={0} max={100} unit="%"
              onChange={v => setParams(p => ({ ...p, humidity_override: v }))}
            />

            {/* Run button */}
            <button
              onClick={() => mutation.mutate(params)}
              disabled={mutation.isPending}
              className="w-full bg-accent hover:bg-accent/80 disabled:opacity-50 text-white text-sm font-medium py-2.5 rounded transition-colors"
            >
              {mutation.isPending ? 'Running simulation...' : 'Run Simulation'}
            </button>
          </div>
        </div>

        {/* Right — results */}
        <div className="col-span-3 space-y-4">
          {!hasRun && !mutation.isPending && (
            <div className="bg-surface border border-border rounded-lg p-8 text-center">
              <p className="text-muted text-sm">
                Adjust parameters and click Run Simulation
              </p>
              <p className="text-muted text-xs mt-2">
                Results will appear here
              </p>
            </div>
          )}

          {mutation.isPending && (
            <div className="bg-surface border border-border rounded-lg p-8">
              <LoadingSpinner message="Running weather simulation..." />
            </div>
          )}

          {result && (
            <>
              {/* Cache indicator */}
              <div className="flex items-center gap-2 text-xs text-muted">
                <span className={`w-2 h-2 rounded-full ${
                  result.cache_hit ? 'bg-success' : 'bg-warning'
                }`} />
                {result.cache_hit
                  ? 'Result from cache (instant)'
                  : 'Fresh computation'}
              </div>

              {/* Baseline vs Simulated */}
              <div className="bg-surface border border-border rounded-lg overflow-hidden">
                <div className="grid grid-cols-2 divide-x divide-border">
                  <div className="p-4 space-y-1">
                    <p className="text-xs text-muted uppercase tracking-wider mb-3">
                      Baseline
                    </p>
                    <ResultCard
                      label="Demand"
                      value={result.baseline.predicted_mw.toLocaleString()}
                      unit="MW"
                      color="text-text"
                    />
                    <div className="text-center">
                      <AlertBadge prob={result.baseline.overload_prob} />
                      <p className="text-xs text-muted mt-1">
                        {result.baseline.overload_prob}% risk
                      </p>
                    </div>
                  </div>
                  <div className="p-4 space-y-1">
                    <p className="text-xs text-muted uppercase tracking-wider mb-3">
                      Simulated
                    </p>
                    <ResultCard
                      label="Demand"
                      value={result.simulated.predicted_mw.toLocaleString()}
                      unit="MW"
                      color="text-accent"
                    />
                    <div className="text-center">
                      <AlertBadge prob={result.simulated.overload_prob} />
                      <p className="text-xs text-muted mt-1">
                        {result.simulated.overload_prob}% risk
                      </p>
                    </div>
                  </div>
                </div>

                {/* Delta bar */}
                <div className={`p-4 border-t border-border text-center ${
                  result.delta_mw > 0 ? 'bg-danger/5' : 'bg-success/5'
                }`}>
                  <p className="text-xs text-muted uppercase tracking-wider mb-1">
                    Impact
                  </p>
                  <p className={`text-2xl font-semibold ${
                    result.delta_mw > 0 ? 'text-danger' : 'text-success'
                  }`}>
                    {result.delta_mw > 0 ? '+' : ''}
                    {result.delta_mw.toLocaleString()} MW
                  </p>
                  <p className="text-xs text-muted mt-1">
                    {result.delta_risk > 0 ? '+' : ''}
                    {result.delta_risk}% overload risk change
                  </p>
                </div>
              </div>

              {/* SHAP chart */}
              <div className="bg-surface border border-border rounded-lg p-4">
                <p className="text-xs text-muted uppercase tracking-wider mb-4">
                  Key Demand Drivers (SHAP)
                </p>
                <ResponsiveContainer width="100%" height={200}>
                  <BarChart
                    data={shapData}
                    layout="vertical"
                    margin={{ left: 100, right: 60, top: 0, bottom: 0 }}
                  >
                    <CartesianGrid strokeDasharray="3 3" stroke="#2a2d3a" horizontal={false} />
                    <XAxis
                      type="number"
                      stroke="#64748b"
                      tick={{ fontSize: 10 }}
                      tickFormatter={v => `${v > 0 ? '+' : ''}${v}`}
                    />
                    <YAxis
                      type="category"
                      dataKey="name"
                      stroke="#64748b"
                      tick={{ fontSize: 10, fill: '#64748b' }}
                      width={95}
                    />
                    <Tooltip
                      formatter={(v) => [`${v > 0 ? '+' : ''}${v} MW`, 'SHAP Impact']}
                      contentStyle={{
                        backgroundColor: '#1a1d26',
                        border: '1px solid #2a2d3a',
                        borderRadius: '6px',
                        fontSize: '11px',
                      }}
                    />
                    <Bar dataKey="value" radius={[0, 3, 3, 0]}>
                      {shapData.map((entry, i) => (
                        <Cell
                          key={i}
                          fill={entry.value > 0 ? '#ef4444' : '#3b82f6'}
                          fillOpacity={0.85}
                        />
                      ))}
                    </Bar>
                  </BarChart>
                </ResponsiveContainer>
              </div>

              {/* Export buttons */}
              <div className="flex gap-3">
                <button
                  onClick={() => exportPDF(result, params)}
                  className="flex-1 bg-surface border border-border hover:border-accent text-text text-sm py-2 rounded transition-colors"
                >
                  Download PDF Report
                </button>
                <button
                  onClick={() => exportCSV(result, params)}
                  className="flex-1 bg-surface border border-border hover:border-accent text-text text-sm py-2 rounded transition-colors"
                >
                  Download CSV
                </button>
              </div>
            </>
          )}
        </div>
      </div>
    </div>
  )
}
