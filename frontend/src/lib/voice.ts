export type VoiceState = 'idle' | 'listening' | 'unsupported' | 'error'

type RecognitionEvent = { results: ArrayLike<ArrayLike<{ transcript: string }>> }
type Recognition = { lang: string; interimResults: boolean; continuous: boolean; start: () => void; stop: () => void; onresult: ((event: RecognitionEvent) => void) | null; onerror: (() => void) | null; onend: (() => void) | null }

export function createVoiceRecognition(language: string, onText: (text: string) => void, onState: (state: VoiceState) => void) {
  const Recognition = (window as unknown as { SpeechRecognition?: new () => Recognition; webkitSpeechRecognition?: new () => Recognition }).SpeechRecognition ?? (window as unknown as { webkitSpeechRecognition?: new () => Recognition }).webkitSpeechRecognition
  if (!Recognition) { onState('unsupported'); return null }
  const recognition = new Recognition()
  recognition.lang = language
  recognition.interimResults = true
  recognition.continuous = false
  recognition.onresult = event => onText(Array.from(event.results).map(result => result[0].transcript).join(''))
  recognition.onerror = () => onState('error')
  recognition.onend = () => onState('idle')
  return recognition
}
