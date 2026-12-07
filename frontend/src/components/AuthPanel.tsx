import { FormEvent, useState } from 'react'
import { LogIn, LogOut, UserPlus } from 'lucide-react'
import { apiFetch, apiConfig, setAccessToken } from '../lib/api'

type AuthPanelProps = { onAuthenticated: (email: string) => void }
type AuthResponse = { access_token: string; user: { email?: string } }

export function AuthPanel({ onAuthenticated }: AuthPanelProps) {
  const [registering, setRegistering] = useState(false)
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [message, setMessage] = useState('')
  const [loading, setLoading] = useState(false)
  const hasSession = Boolean(apiConfig.accessToken)
  const submit = async (event: FormEvent) => {
    event.preventDefault(); setLoading(true); setMessage('')
    try {
      const result = await apiFetch<AuthResponse>(registering ? '/auth/register' : '/auth/login', { method: 'POST', body: JSON.stringify({ email, password }) })
      if (!result.access_token) throw new Error('Check your email to confirm the account before logging in.')
      setAccessToken(result.access_token); onAuthenticated(result.user.email ?? email); setMessage('You are signed in.')
    } catch (error) { setMessage(error instanceof Error ? error.message : 'Unable to authenticate.') }
    finally { setLoading(false) }
  }
  if (hasSession) return <div className="auth-card"><div><strong>Real account connected</strong><span>Your saved memories use your authenticated session.</span></div><button className="button button--soft" onClick={() => { setAccessToken(null); window.location.reload() }}><LogOut size={15} /> Sign out</button></div>
  return <form className="auth-card auth-card--form" onSubmit={submit}><div className="auth-card__heading"><div className="settings-row__icon">{registering ? <UserPlus size={17} /> : <LogIn size={17} />}</div><div><strong>{registering ? 'Create your real account' : 'Sign in to save for real'}</strong><span>Demo mode stays available without credentials.</span></div></div><input required type="email" value={email} onChange={event => setEmail(event.target.value)} placeholder="Email address" aria-label="Email address" /><input required minLength={8} type="password" value={password} onChange={event => setPassword(event.target.value)} placeholder="Password (8+ characters)" aria-label="Password" /><button className="button button--dark button--full" disabled={loading}>{loading ? 'Connecting…' : registering ? 'Create account' : 'Sign in'}</button><button type="button" className="text-button" onClick={() => setRegistering(value => !value)}>{registering ? 'Already have an account? Sign in' : 'New here? Create an account'}</button>{message && <small className="auth-card__message">{message}</small>}</form>
}

