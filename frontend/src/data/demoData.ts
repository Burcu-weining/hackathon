import type { Memory, Space } from '../types'

export const demoMemories: Memory[] = [
  {
    id: 'wallet',
    name: 'Black leather wallet',
    description: 'Slim black leather wallet with a small silver edge.',
    color: 'Black',
    location: 'Bedroom',
    locationDetail: 'Top desk drawer · next to your keys',
    seenLabel: '12 min ago',
    seenAt: 'Today, 8:42 PM',
    image: 'https://images.unsplash.com/photo-1627123424574-724758594e93?auto=format&fit=crop&w=900&q=85',
    category: 'Everyday carry',
    confidence: 96,
  },
  {
    id: 'glasses',
    name: 'Black-framed glasses',
    description: 'Rectangular black frames with clear lenses.',
    color: 'Black',
    location: 'Bedroom',
    locationDetail: 'Top desk drawer · beside your wallet',
    seenLabel: '12 min ago',
    seenAt: 'Today, 8:42 PM',
    image: 'https://images.unsplash.com/photo-1574258495973-f010dfbb5371?auto=format&fit=crop&w=900&q=85',
    category: 'Everyday carry',
    confidence: 92,
  },
  {
    id: 'keys',
    name: 'Silver keys',
    description: 'Small key ring with two silver keys and a blue tag.',
    color: 'Silver',
    location: 'Entryway',
    locationDetail: 'Wooden catch-all tray · on the right',
    seenLabel: 'Yesterday',
    seenAt: 'Yesterday, 6:15 PM',
    image: 'https://images.unsplash.com/photo-1582139329536-e7284fece509?auto=format&fit=crop&w=900&q=85',
    category: 'Everyday carry',
    confidence: 89,
  },
  {
    id: 'passport',
    name: 'Blue passport',
    description: 'Dark blue passport with a gold crest on the cover.',
    color: 'Blue',
    location: 'Study',
    locationDetail: 'Second shelf · inside the travel folder',
    seenLabel: '3 days ago',
    seenAt: 'Dec 4, 3:20 PM',
    image: 'https://images.unsplash.com/photo-1548777123-e216912df7d8?auto=format&fit=crop&w=900&q=85',
    category: 'Documents',
    confidence: 98,
  },
]

export const demoSpaces: Space[] = [
  { id: 'bedroom', name: 'Bedroom', type: '3 locations', itemCount: 12, image: 'https://images.unsplash.com/photo-1618220179428-22790b461013?auto=format&fit=crop&w=800&q=85', accent: '#dfece7' },
  { id: 'entryway', name: 'Entryway', type: '2 locations', itemCount: 6, image: 'https://images.unsplash.com/photo-1600607687920-4e2a09cf159d?auto=format&fit=crop&w=800&q=85', accent: '#e9e3d5' },
  { id: 'study', name: 'Study', type: '4 locations', itemCount: 18, image: 'https://images.unsplash.com/photo-1497366754035-f200968a6e72?auto=format&fit=crop&w=800&q=85', accent: '#e0e8ef' },
]

export const recentlyScanned = [
  { label: 'Bedroom · Desk', date: 'Today, 8:42 PM', count: 4, image: demoMemories[0].image },
  { label: 'Entryway · Catch-all tray', date: 'Yesterday, 6:15 PM', count: 3, image: demoMemories[2].image },
]

