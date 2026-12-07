import { ArrowLeft, Camera, Check, ChevronDown, ImagePlus, Info, LoaderCircle, MapPin, Sparkles } from 'lucide-react'
import { useRef, useState } from 'react'
import { demoMemories } from '../data/demoData'
import { apiConfig, apiFetch, uploadScan } from '../lib/api'

type Detection = {
  name: string
  category?: string | null
  description: string
  colors: string[]
  possible_uses: string[]
  nearby_objects: string[]
  relative_position?: string | null
  bounding_box?: Record<string, number> | null
  uncertainty?: string | null
  image?: string
  confidence?: number
}

type ScanPageProps = { onBack: () => void; onSaved: () => void }

export function ScanPage({ onBack, onSaved }: ScanPageProps) {
  const [analysing, setAnalysing] = useState(false)
  const [analysed, setAnalysed] = useState(false)
  const [preview, setPreview] = useState<string>()
  const [selectedFile, setSelectedFile] = useState<File>()
  const [saveError, setSaveError] = useState('')
  const [scanId, setScanId] = useState<string>()
  const [detections, setDetections] = useState<Detection[]>([])
  const fileInput = useRef<HTMLInputElement>(null)
  const visibleDetections = detections.length ? detections : demoMemories

  const startAnalysis = async (file?: File) => {
    if (!file) return
    setSelectedFile(file)
    setPreview(URL.createObjectURL(file))
    setAnalysing(true)
    setSaveError('')
    if (apiConfig.accessToken) {
      try {
        const location = await apiFetch<{ id: string }>('/api/v1/locations', { method: 'POST', body: JSON.stringify({ name: 'Bedroom', location_type: 'room' }) })
        const scan = await uploadScan(file, location.id) as { id: string }
        setScanId(scan.id)
        const result = await apiFetch<{ objects: Detection[] }>(`/api/v1/scans/${scan.id}/analyze`, { method: 'POST' })
        setDetections(result.objects)
        setAnalysed(true)
      } catch (error) {
        setSaveError(error instanceof Error ? error.message : 'Unable to analyse this photo.')
      } finally { setAnalysing(false) }
    } else {
      window.setTimeout(() => { setAnalysing(false); setAnalysed(true) }, 900)
    }
  }

  const saveScan = async () => {
    setSaveError('')
    if (apiConfig.accessToken && scanId) {
      try {
        await apiFetch(`/api/v1/scans/${scanId}/confirm`, { method: 'POST', body: JSON.stringify({ detections: detections.map(detection => ({ detection })) }) })
      } catch (error) {
        setSaveError(error instanceof Error ? error.message : 'Unable to save this scan.')
        return
      }
    } else if (apiConfig.accessToken && selectedFile) {
      try {
        const location = await apiFetch<{ id: string }>('/api/v1/locations', { method: 'POST', body: JSON.stringify({ name: 'Bedroom', location_type: 'room' }) })
        await uploadScan(selectedFile, location.id)
      } catch (error) {
        setSaveError(error instanceof Error ? error.message : 'Unable to save this scan.')
        return
      }
    }
    onSaved()
  }

  return <div className="page">
    <header className="page-header"><button className="back-button" onClick={onBack}><ArrowLeft size={18} /> Back</button><span className="page-header__label">New scan</span><span className="demo-pill"><span /> {apiConfig.accessToken ? 'Real mode' : 'Demo mode'}</span></header>
    <main className="page-content page-content--narrow">
      <section className="scan-intro"><span className="eyebrow eyebrow--sage">CAPTURE A SPACE</span><h1>Where did you<br /><em>put it?</em></h1><p>Take a photo of a room, drawer, or bag. We’ll help you remember what’s where.</p></section>
      <div className={`upload-area ${analysing ? 'is-analysing' : ''}`}>
        {preview && !analysing && <img className="upload-preview" src={preview} alt="Selected space preview" />}
        <div className="upload-area__rings"><div className="upload-area__icon">{analysing ? <LoaderCircle className="spin" size={25} /> : <Camera size={25} />}</div></div>
        {analysing ? <><strong>{apiConfig.accessToken ? 'Analysing your space…' : 'Looking closely…'}</strong><span>{apiConfig.accessToken ? 'The configured vision provider is working' : 'Demo analysis is running'}</span></> : <><strong>{preview ? 'Space photo ready' : 'Show us your space'}</strong><span>{preview ? 'You can replace it before analysing' : 'Use your camera or upload a photo'}</span><div className="upload-actions"><button className="button button--dark" onClick={() => fileInput.current?.click()}><Camera size={17} /> Take photo</button><button className="button button--soft" onClick={() => fileInput.current?.click()}><ImagePlus size={17} /> Upload</button></div></>}
        <input ref={fileInput} aria-label="Upload space photo" className="visually-hidden" type="file" accept="image/jpeg,image/png,image/webp" capture="environment" onChange={event => { const file = event.target.files?.[0]; if (file) void startAnalysis(file) }} />
      </div>
      <div className="location-label"><span className="eyebrow">WHERE IS THIS?</span><button className="location-select"><MapPin size={17} /><span><strong>Bedroom</strong><small>Desk · Top drawer</small></span><ChevronDown size={17} /></button></div>
      {saveError && <div className="analysis-note"><Info size={15} />{saveError}</div>}
      {analysed && <section className="analysis-panel"><div className="analysis-panel__heading"><div><span className="eyebrow eyebrow--sage">{apiConfig.accessToken ? 'AI ANALYSIS COMPLETE' : 'DEMO ANALYSIS COMPLETE'}</span><h2>We found {visibleDetections.length} objects</h2></div><Check size={21} /></div><div className="analysis-note"><Info size={15} /><span>{apiConfig.accessToken ? 'Review the detections before confirming. AI descriptions are suggestions, not verified facts.' : 'This is sample data for demonstration. The selected photo is shown locally; no AI provider was called.'}</span></div><div className="detected-list">{visibleDetections.map((memory, index) => <div className="detected-item" key={'id' in memory ? memory.id : `${memory.name}-${index}`}><img src={'image' in memory && memory.image ? memory.image : preview} alt="" /><div><strong>{memory.name}</strong><span>{'color' in memory ? `${memory.color} · ${memory.confidence}% confidence` : `${memory.colors.join(', ')} · ${memory.uncertainty ?? 'provider-described uncertainty'}`}</span></div><button aria-label={`Confirm ${memory.name}`}><Check size={16} /></button></div>)}</div><button className="button button--dark button--full" onClick={() => void saveScan}>Confirm and save <span aria-hidden="true">→</span></button></section>}
      <div className="privacy-note"><Sparkles size={15} /><span>{apiConfig.accessToken ? 'Your photo is being sent to the configured external AI provider for analysis. Review before saving.' : 'In the full app, your photos stay private and you’ll be told before anything is sent to an AI provider.'}</span></div>
    </main>
  </div>
}

