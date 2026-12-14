
import { useEffect, useState } from 'react'

import GlassComposer from './components/chat/GlassComposer'
import Sidebar from './components/layout/Sidebar'
import Header from './components/layout/Header'

function App() {
  const [sidebarCollapsed, setSidebarCollapsed] =
    useState(false)

  const [mobileSidebarOpen, setMobileSidebarOpen] =
    useState(false)

  const [message, setMessage] = useState('')

  function handleSidebarToggle() {
    if (window.matchMedia('(max-width: 767px)').matches) {
      setMobileSidebarOpen(false)
    } else {
      setSidebarCollapsed(previous => !previous)
    }
  }

  function handleNewChat() {
    setMessage('')
    setMobileSidebarOpen(false)
  }

  useEffect(() => {
    function handleKeyDown(event: KeyboardEvent) {
      if (event.key === 'Escape') {
        setMobileSidebarOpen(false)
      }
    }

    window.addEventListener('keydown', handleKeyDown)

    return () => {
      window.removeEventListener('keydown', handleKeyDown)
    }
  }, [])

  return (
    <div
      className={`app-shell aurora-background ${
        mobileSidebarOpen ? 'mobile-sidebar-open' : ''
      }`}
    >
      <Sidebar
        collapsed={sidebarCollapsed && !mobileSidebarOpen}
        onToggle={handleSidebarToggle}
        onNewChat={handleNewChat}
      />

      {mobileSidebarOpen && (
        <button
          type="button"
          className="mobile-backdrop"
          aria-label="Close sidebar"
          onClick={() => setMobileSidebarOpen(false)}
        />
      )}

      <main className="app-workspace">

        <Header
          onOpenSidebar={() => setMobileSidebarOpen(true)}
        />

        <section className="welcome-area">

          <h1 className="welcome-heading">
            What can I help with?
          </h1>

          <GlassComposer
            value={message}
            onChange={setMessage}
          />

        </section>

      </main>
    </div>
  )
}

export default App
