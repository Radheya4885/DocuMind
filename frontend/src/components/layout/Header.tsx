
import { PanelLeft } from 'lucide-react'
import ThemeSelector from '../ui/ThemeSelector'

type HeaderProps = {
  onOpenSidebar: () => void
}

export default function Header({
  onOpenSidebar,
}: HeaderProps) {
  return (
    <header className="app-header">
      <div className="header-left">

        <button
          type="button"
          className="sidebar-icon-button mobile-menu-button"
          onClick={onOpenSidebar}
          aria-label="Open sidebar"
        >
          <PanelLeft size={21} aria-hidden="true" />
        </button>

        <span className="header-title">
          DocuMind
        </span>

      </div>

      <ThemeSelector />
    </header>
  )
}
