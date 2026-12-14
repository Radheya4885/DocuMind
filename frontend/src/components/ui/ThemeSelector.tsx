
import { Sun, Moon, Monitor } from 'lucide-react'
import { useTheme } from '../../context/ThemeContext'

const themes = [
  { value: 'light', label: 'Light', icon: Sun },
  { value: 'dark', label: 'Dark', icon: Moon },
  { value: 'system', label: 'System', icon: Monitor },
] as const

export default function ThemeSelector() {
  const { theme, setTheme } = useTheme()

  return (
    <div
      className="theme-selector glass-surface"
      role="group"
      aria-label="Appearance"
    >
      {themes.map(({ value, label, icon: Icon }) => (
        <button
          key={value}
          type="button"
          className={`theme-option ${
            theme === value ? 'active' : ''
          }`}
          onClick={() => setTheme(value)}
          aria-label={`${label} theme`}
          aria-pressed={theme === value}
          title={label}
        >
          <Icon size={17} strokeWidth={1.8} aria-hidden="true" />
        </button>
      ))}
    </div>
  )
}
