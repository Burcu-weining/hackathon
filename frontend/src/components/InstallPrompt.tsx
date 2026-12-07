import { Download, WifiOff, X } from 'lucide-react'
import { useEffect, useState } from 'react'

type InstallEvent = Event & { prompt: () => Promise<void>; userChoice: Promise<{ outcome: 'accepted' | 'dismissed' }> }

export function InstallPrompt() {
  const [installEvent, setInstallEvent] = useState<InstallEvent>()
  const [offline, setOffline] = useState(!navigator.onLine)
  const [dismissed, setDismissed] = useState(() => localStorage.getItem('put-it-install-dismissed') === '1')
  const [ios, setIos] = useState(false)
  useEffect(() => {
    const onBeforeInstall = (event: Event) => { event.preventDefault(); setInstallEvent(event as InstallEvent) }
    const onOnline = () => setOffline(false)
    const onOffline = () => setOffline(true)
    const standalone = (window.matchMedia?.('(display-mode: standalone)').matches ?? false) || (navigator as Navigator & { standalone?: boolean }).standalone
    setIos(/iPhone|iPad|iPod/.test(navigator.userAgent) && !standalone)
    window.addEventListener('beforeinstallprompt', onBeforeInstall)
    window.addEventListener('online', onOnline); window.addEventListener('offline', onOffline)
    return () => { window.removeEventListener('beforeinstallprompt', onBeforeInstall); window.removeEventListener('online', onOnline); window.removeEventListener('offline', onOffline) }
  }, [])
  if (offline) return <div className="offline-banner" role="status"><WifiOff size={15} /> Offline: saved app shell is available; AI, search, and uploads need internet.</div>
  if (dismissed || (!installEvent && !ios)) return null
  return <div className="install-card" role="status"><button className="install-card__close" aria-label="Dismiss install instructions" onClick={() => { setDismissed(true); localStorage.setItem('put-it-install-dismissed', '1') }}><X size={16} /></button><strong><Download size={16} /> Keep Put It close</strong>{installEvent ? <><span>Install the app for a faster home-screen experience.</span><button className="button button--dark" onClick={async () => { await installEvent.prompt(); setInstallEvent(undefined) }}>Install app</button></> : <span>In Safari, tap Share, then “Add to Home Screen”.</span>}</div>
}
