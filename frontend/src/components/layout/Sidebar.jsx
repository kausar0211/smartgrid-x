import { NavLink } from 'react-router-dom'

const links = [
  { to: '/dashboard',      icon: '⬡', label: 'Dashboard'      },
  { to: '/forecast',       icon: '📈', label: 'Forecast'       },
  { to: '/simulator',      icon: '🎛', label: 'Simulator'      },
  { to: '/explainability', icon: '🔍', label: 'Explainability' },
  { to: '/copilot',        icon: '🤖', label: 'AI Copilot'     },
]

export default function Sidebar() {
  return (
    <aside className="w-48 bg-surface border-r border-border flex flex-col shrink-0">

      {/* Nav links */}
      <nav className="flex flex-col gap-1 p-3 mt-2">
        {links.map(({ to, icon, label }) => (
          <NavLink
            key={to}
            to={to}
            className={({ isActive }) =>
              `flex items-center gap-3 px-3 py-2 rounded text-sm transition-colors ${
                isActive
                  ? 'bg-accent/10 text-accent font-medium'
                  : 'text-muted hover:text-text hover:bg-white/5'
              }`
            }
          >
            <span className="text-base">{icon}</span>
            <span>{label}</span>
          </NavLink>
        ))}
      </nav>

      {/* Bottom — dataset info */}
      <div className="mt-auto p-3 border-t border-border">
        <p className="text-xs text-muted">Dataset</p>
        <p className="text-xs text-text mt-0.5">PJM East</p>
        <p className="text-xs text-muted mt-1">2002 — 2018</p>
      </div>

    </aside>
  )
}