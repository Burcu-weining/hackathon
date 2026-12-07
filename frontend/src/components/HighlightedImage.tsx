import { Maximize2, Pencil, ScanLine, ZoomIn, ZoomOut } from 'lucide-react'
import { useEffect, useRef, useState } from 'react'

type Box = { x_min: number; y_min: number; x_max: number; y_max: number }
type Props = { src: string; alt: string; label: string; box?: Box; editable?: boolean; onSave?: (box: Box) => void }

export function HighlightedImage({ src, alt, label, box, editable = false, onSave }: Props) {
  const [highlight, setHighlight] = useState(true)
  const [zoom, setZoom] = useState(1)
  const [editing, setEditing] = useState(false)
  const [draft, setDraft] = useState(box)
  const imageRef = useRef<HTMLImageElement>(null)
  useEffect(() => setDraft(box), [box])
  const changeBox = (key: keyof Box, value: number) => setDraft(current => current ? { ...current, [key]: Math.max(0, Math.min(1, value)) } : current)
  return <div className="highlight-viewer">
    <div className="highlight-viewer__toolbar"><button onClick={() => setHighlight(value => !value)} aria-pressed={highlight}><ScanLine size={16} /> {highlight ? 'Highlighted' : 'Original'}</button><button onClick={() => setZoom(value => Math.min(2.5, value + .25))} aria-label="Zoom in"><ZoomIn size={16} /></button><button onClick={() => setZoom(value => Math.max(1, value - .25))} aria-label="Zoom out"><ZoomOut size={16} /></button><button onClick={() => imageRef.current?.requestFullscreen?.()} aria-label="View full screen"><Maximize2 size={16} /></button>{editable && box && <button onClick={() => setEditing(value => !value)} aria-pressed={editing}><Pencil size={16} /> Correct</button>}</div>
    <div className="highlight-viewer__canvas" style={{ transform: `scale(${zoom})` }}><img ref={imageRef} src={src} alt={alt} loading="lazy" />{highlight && box && <><div className="highlight-viewer__shade" /><div className="highlight-box" style={{ left: `${(draft ?? box).x_min * 100}%`, top: `${(draft ?? box).y_min * 100}%`, width: `${((draft ?? box).x_max - (draft ?? box).x_min) * 100}%`, height: `${((draft ?? box).y_max - (draft ?? box).y_min) * 100}%` }}><span>{label}</span></div></>}</div>
    {!box && <p className="highlight-viewer__note">No reliable coordinates were saved. Review the original photo and spatial description.</p>}
    {editing && draft && <div className="box-editor"><p>Adjust the normalized edges, then save the correction.</p>{(['x_min', 'y_min', 'x_max', 'y_max'] as const).map(key => <label key={key}>{key.replace('_', ' ')}<input type="range" min="0" max="1" step="0.01" value={draft[key]} onChange={event => changeBox(key, Number(event.target.value))} /></label>)}<button className="button button--dark" onClick={() => { onSave?.(draft); setEditing(false) }}>Save correction</button></div>}
  </div>
}
