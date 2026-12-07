export type ApiConfig = { baseUrl: string; accessToken?: string }

export const apiConfig: ApiConfig = {
  baseUrl: import.meta.env.VITE_API_URL ?? 'http://localhost:8000',
  accessToken: localStorage.getItem('put-it-access-token') ?? undefined,
}

export const isRealMode = Boolean(import.meta.env.VITE_API_URL && apiConfig.accessToken)

export async function apiFetch<T>(path: string, init: RequestInit = {}): Promise<T> {
  const headers = new Headers(init.headers)
  if (init.body && !(init.body instanceof FormData)) headers.set('Content-Type', 'application/json')
  if (apiConfig.accessToken) headers.set('Authorization', `Bearer ${apiConfig.accessToken}`)
  const response = await fetch(`${apiConfig.baseUrl}${path}`, { ...init, headers })
  if (!response.ok) {
    const payload = await response.json().catch(() => ({}))
    throw new Error(payload.error?.message ?? 'The request could not be completed.')
  }
  return response.json() as Promise<T>
}

export function setAccessToken(token: string | null) {
  apiConfig.accessToken = token ?? undefined
  if (token) localStorage.setItem('put-it-access-token', token)
  else localStorage.removeItem('put-it-access-token')
}

export function privateScanImage(scanId: string) {
  return `${apiConfig.baseUrl}/api/v1/scans/${scanId}/image`
}

export async function uploadScan(file: File, locationId: string) {
  const form = new FormData()
  form.append('image', file)
  form.append('location_id', locationId)
  return apiFetch('/api/v1/scans', { method: 'POST', body: form })
}
