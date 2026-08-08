/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,jsx}",
  ],
  theme: {
    extend: {
      colors: {
        // SmartGrid-X dark enterprise theme
        bg:      '#0f1117',
        surface: '#1a1d26',
        border:  '#2a2d3a',
        text:    '#e2e8f0',
        muted:   '#64748b',
        accent:  '#3b82f6',
        warning: '#f59e0b',
        danger:  '#ef4444',
        success: '#10b981',
      },
      fontFamily: {
        mono: ['JetBrains Mono', 'Fira Code', 'monospace'],
      }
    },
  },
  plugins: [],
}