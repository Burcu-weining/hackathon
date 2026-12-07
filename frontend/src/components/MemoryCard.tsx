import { ArrowUpRight, Clock3, MapPin } from 'lucide-react'
import type { Memory } from '../types'

type MemoryCardProps = { memory: Memory; compact?: boolean; onClick?: () => void }

export function MemoryCard({ memory, compact = false, onClick }: MemoryCardProps) {
  return (
    <button className={`memory-card ${compact ? 'memory-card--compact' : ''}`} onClick={onClick}>
      <div className="memory-card__image-wrap">
        <img src={memory.image} alt="" className="memory-card__image" />
        <span className="freshness-badge"><Clock3 size={12} /> {memory.seenLabel}</span>
      </div>
      <div className="memory-card__body">
        <div className="memory-card__title-row">
          <div>
            <span className="eyebrow">{memory.category}</span>
            <h3>{memory.name}</h3>
          </div>
          <ArrowUpRight size={18} className="muted-icon" />
        </div>
        <p>{memory.description}</p>
        <div className="memory-card__location"><MapPin size={14} /> <span>{memory.location} <b>·</b> {memory.locationDetail}</span></div>
      </div>
    </button>
  )
}

