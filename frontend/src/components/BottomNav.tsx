import { Home, Search, ScanLine, UserRound, Warehouse } from 'lucide-react'
import type { View } from '../types'

type BottomNavProps = { active: View; onChange: (view: View) => void }

const navItems: { view: View; label: string; icon: typeof Home }[] = [
  { view: 'home', label: 'Home', icon: Home },
  { view: 'search', label: 'Search', icon: Search },
  { view: 'scan', label: 'Scan', icon: ScanLine },
  { view: 'spaces', label: 'Spaces', icon: Warehouse },
  { view: 'profile', label: 'Profile', icon: UserRound },
]

export function BottomNav({ active, onChange }: BottomNavProps) {
  return <nav className="bottom-nav" aria-label="Primary navigation">{navItems.map(({ view, label, icon: Icon }) => <button key={view} className={`bottom-nav__item ${active === view ? 'is-active' : ''} ${view === 'scan' ? 'bottom-nav__item--scan' : ''}`} onClick={() => onChange(view)}><span className="bottom-nav__icon"><Icon size={view === 'scan' ? 21 : 19} /></span><span>{label}</span></button>)}</nav>
}

