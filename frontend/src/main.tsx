
import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'

import App from './App'
import { ThemeProvider } from './context/ThemeContext'

import './index.css'
import './styles/glass.css'
import './styles/brand.css'
import './styles/layout.css'
import './styles/composer.css'
import './styles/attachment.css'

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <ThemeProvider>
      <App />
    </ThemeProvider>
  </StrictMode>
)
