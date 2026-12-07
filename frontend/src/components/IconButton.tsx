import type { LucideIcon } from 'lucide-react'

type IconButtonProps = {
  icon: LucideIcon
  label: string
  onClick?: () => void
  className?: string
}

export function IconButton({ icon: Icon, label, onClick, className = '' }: IconButtonProps) {
  return <button className={`icon-button ${className}`} aria-label={label} onClick={onClick}><Icon size={19} strokeWidth={1.8} /></button>
}

