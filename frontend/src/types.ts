export type View = 'home' | 'search' | 'scan' | 'spaces' | 'profile' | 'privacy'

export type Memory = {
  id: string
  name: string
  description: string
  color: string
  location: string
  locationDetail: string
  seenLabel: string
  seenAt: string
  image: string
  category: string
  confidence: number
  scanId?: string
  sightingId?: string
  boundingBox?: { x_min: number; y_min: number; x_max: number; y_max: number }
  confirmed?: boolean
  history?: Array<{ location: string; seenAt: string; image: string; boundingBox?: Memory['boundingBox']; confirmed?: boolean }>
}

export type Space = {
  id: string
  name: string
  type: string
  itemCount: number
  image: string
  accent: string
}
