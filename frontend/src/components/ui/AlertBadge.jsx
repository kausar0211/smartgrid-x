export default function AlertBadge({ prob }) {
  // prob is 0-100
  const level = prob > 70 ? 'high' : prob > 30 ? 'moderate' : 'low'

  const styles = {
    high:     'bg-danger/10 text-danger border-danger/30',
    moderate: 'bg-warning/10 text-warning border-warning/30',
    low:      'bg-success/10 text-success border-success/30',
  }

  const labels = {
    high:     '● HIGH RISK',
    moderate: '● MODERATE',
    low:      '● LOW RISK',
  }

  return (
    <span className={`text-xs px-2 py-1 rounded border ${styles[level]}`}>
      {labels[level]}
    </span>
  )
}