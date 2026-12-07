import { useState } from 'react'
import { BottomNav } from './components/BottomNav'
import { InstallPrompt } from './components/InstallPrompt'
import { HomePage } from './pages/HomePage'
import { ProfilePage } from './pages/ProfilePage'
import { ScanPage } from './pages/ScanPage'
import { SearchPage } from './pages/SearchPage'
import { SpacesPage } from './pages/SpacesPage'
import { PrivacyPage } from './pages/PrivacyPage'
import type { View } from './types'
import { apiConfig } from './lib/api'

export default function App() {
  const [view, setView] = useState<View>('home')
  const [selectedMemory, setSelectedMemory] = useState<string>()
  const [toast, setToast] = useState('')
  const navigate = (nextView: View) => { setSelectedMemory(undefined); setView(nextView) }
  const showMemory = (id: string) => { setSelectedMemory(id); setView('search') }
  const showSavedToast = () => { setToast('Scan saved to your demo memory'); window.setTimeout(() => setToast(''), 2600); navigate('home') }
  return <div className="app-shell">{!apiConfig.accessToken && <div className="demo-ribbon"><span>DEMO MODE</span> Exploring sample memories · no real AI analysis yet</div>}<InstallPrompt />{view === 'home' && <HomePage onNavigate={navigate} onMemory={showMemory} />}{view === 'search' && <SearchPage initialMemoryId={selectedMemory} onBack={() => navigate('home')} onMemory={showMemory} />}{view === 'scan' && <ScanPage onBack={() => navigate('home')} onSaved={showSavedToast} />}{view === 'spaces' && <SpacesPage />}{view === 'profile' && <ProfilePage onPrivacy={() => navigate('privacy')} />}{view === 'privacy' && <PrivacyPage onBack={() => navigate('profile')} />}<BottomNav active={view === 'privacy' ? 'profile' : view} onChange={navigate} />{toast && <div className="toast" role="status">{toast}</div>}</div>
}
