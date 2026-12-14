
import {
  PanelLeft,
  SquarePen,
  Search,
  Files,
} from 'lucide-react'

import BrandWordmark from '../brand/BrandWordmark'

type SidebarProps = {
  collapsed: boolean
  onToggle: () => void
  onNewChat: () => void
}

export default function Sidebar({
  collapsed,
  onToggle,
  onNewChat,
}: SidebarProps) {
  return (
    <aside
      className={`app-sidebar ${
        collapsed ? 'collapsed' : ''
      }`}
    >
      <div className="sidebar-header">
        {!collapsed && <BrandWordmark size={30} />}

        <button
          type="button"
          className="sidebar-icon-button"
          onClick={onToggle}
          aria-label={
            collapsed ? 'Expand sidebar' : 'Collapse sidebar'
          }
          aria-expanded={!collapsed}
          title={
            collapsed ? 'Expand sidebar' : 'Collapse sidebar'
          }
        >
          <PanelLeft size={20} aria-hidden="true" />
        </button>
      </div>

      <nav className="sidebar-navigation" aria-label="Main navigation">

        <button
          type="button"
          className="sidebar-item"
          onClick={onNewChat}
          aria-label="New chat"
          title="New chat"
        >
          <SquarePen size={19} aria-hidden="true" />
          {!collapsed && <span>New chat</span>}
        </button>

        <button
          type="button"
          className="sidebar-item"
          aria-label="Search chats — coming soon"
          title="Coming soon"
          disabled
        >
          <Search size={19} aria-hidden="true" />
          {!collapsed && <span>Search chats</span>}
        </button>

        <button
          type="button"
          className="sidebar-item"
          aria-label="Documents — coming soon"
          title="Coming soon"
          disabled
        >
          <Files size={19} aria-hidden="true" />
          {!collapsed && <span>Documents</span>}
        </button>

      </nav>

      {!collapsed && (
        <div className="sidebar-history">
          <h2>Your chats</h2>
          <p>No conversations yet</p>
        </div>
      )}

      <div className="sidebar-footer">
        <div className="workspace-avatar">D</div>

        {!collapsed && (
          <div className="workspace-info">
            <span>My workspace</span>
            <small>DocuMind</small>
          </div>
        )}
      </div>
    </aside>
  )
}
