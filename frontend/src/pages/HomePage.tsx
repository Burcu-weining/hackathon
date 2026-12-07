import { ArrowRight, Bell, Camera, ChevronRight, Search, Sparkles } from 'lucide-react'
import { demoMemories, demoSpaces, recentlyScanned } from '../data/demoData'
import type { View } from '../types'
import { IconButton } from '../components/IconButton'
import { MemoryCard } from '../components/MemoryCard'
import { SectionHeading } from '../components/SectionHeading'

type HomePageProps = { onNavigate: (view: View) => void; onMemory: (id: string) => void }

export function HomePage({ onNavigate, onMemory }: HomePageProps) {
  return <div className="page home-page">
    <header className="topbar"><div className="brand-mark"><span className="brand-mark__dot" /><span>put it</span></div><div className="topbar__actions"><IconButton icon={Bell} label="Notifications" /><button className="avatar" aria-label="Open profile" onClick={() => onNavigate('profile')}>B</button></div></header>
    <main className="page-content">
      <section className="welcome"><span className="eyebrow eyebrow--sage">WEDNESDAY, DECEMBER 11</span><h1>Good evening, Burcu<span className="serif-dot">.</span></h1><p>Your memories are safe here. What can we help you find?</p></section>
      <button className="home-search" onClick={() => onNavigate('search')}><Search size={20} /><span>What are you looking for?</span><kbd>⌘ K</kbd></button>
      <section className="scan-cta"><div><span className="eyebrow eyebrow--light">KEEP YOUR MEMORY FRESH</span><h2>Scan a space,<br /><em>find it later.</em></h2><button className="button button--light" onClick={() => onNavigate('scan')}><Camera size={17} /> Scan a space <ArrowRight size={16} /></button></div><div className="scan-cta__orb"><Sparkles size={29} /></div></section>
      <section><SectionHeading eyebrow="YOUR MEMORY" title="Recently seen" action="See all" onAction={() => onNavigate('search')} /><div className="memory-grid">{demoMemories.slice(0, 2).map(memory => <MemoryCard key={memory.id} memory={memory} onClick={() => onMemory(memory.id)} />)}</div></section>
      <section><SectionHeading eyebrow="YOUR PLACES" title="Saved spaces" action="Manage" onAction={() => onNavigate('spaces')} /><div className="spaces-row">{demoSpaces.map(space => <button className="space-tile" key={space.id} onClick={() => onNavigate('spaces')}><img src={space.image} alt="" /><div><strong>{space.name}</strong><span>{space.itemCount} memories <ChevronRight size={13} /></span></div></button>)}</div></section>
      <section className="recent-scans"><SectionHeading eyebrow="ACTIVITY" title="Recent scans" /><div className="scan-list">{recentlyScanned.map(scan => <div className="scan-row" key={scan.label}><img src={scan.image} alt="" /><div><strong>{scan.label}</strong><span>{scan.date} · {scan.count} objects found</span></div><ChevronRight size={17} className="muted-icon" /></div>)}</div></section>
    </main>
  </div>
}

