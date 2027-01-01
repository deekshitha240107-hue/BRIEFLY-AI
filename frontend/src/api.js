const DEFAULT_API_URL = 'https://briefly-ai-backend-id01.onrender.com'

export const API_BASE_URL = (
  import.meta.env.VITE_API_URL || DEFAULT_API_URL
).replace(/\/+$/, '')

const REQUEST_TIMEOUT_MS = 90000 // Allows Render free-tier cold start

async function requestJson(path, options = {}) {
  const controller = new AbortController()
  const timeoutId = setTimeout(() => controller.abort(), REQUEST_TIMEOUT_MS)

  try {
    const response = await fetch(`${API_BASE_URL}${path}`, {
      ...options,
      signal: controller.signal,
      headers: {
        'Content-Type': 'application/json',
        ...(options.headers || {}),
      },
    })

    if (!response.ok) {
      let detail = `Request failed (${response.status}).`
      try {
        const body = await response.json()
        if (body?.detail) {
          detail =
            typeof body.detail === 'string'
              ? body.detail
              : JSON.stringify(body.detail)
        }
      } catch {
        // Ignore non-JSON error responses
      }
      throw new Error(detail)
    }

    return await response.json()
  } catch (error) {
    if (error.name === 'AbortError') {
      throw new Error(
        'The backend took too long to respond. If hosted on Render free tier, it may still be waking up—please try again in a few seconds.'
      )
    }
    throw error
  } finally {
    clearTimeout(timeoutId)
  }
}

export async function checkBackendHealth() {
  return requestJson('/health', { method: 'GET' })
}

export async function analyzeProjectIdea(idea) {
  return requestJson('/analyze', {
    method: 'POST',
    body: JSON.stringify({ idea }),
  })
}

export async function refineProjectBrief(payload) {
  return requestJson('/refine', {
    method: 'POST',
    body: JSON.stringify(payload),
  })
}

export async function downloadServerPdf(brief) {
  const controller = new AbortController()
  const timeoutId = setTimeout(() => controller.abort(), 30000)
  try {
    const response = await fetch(`${API_BASE_URL}/export-pdf`, {
      method: 'POST',
      signal: controller.signal,
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(brief),
    })
    if (!response.ok) {
      throw new Error('Server PDF export unavailable.')
    }
    const blob = await response.blob()
    const url = window.URL.createObjectURL(blob)
    const link = document.createElement('a')
    const slug = (brief.project_title || 'BRIEFLY-AI-Project-Brief')
      .replace(/[^a-zA-Z0-9-_]+/g, '-')
      .replace(/^-+|-+$/g, '')
      .slice(0, 60)
    link.href = url
    link.download = `${slug || 'BRIEFLY-AI-Project-Brief'}.pdf`
    document.body.appendChild(link)
    link.click()
    link.remove()
    window.URL.revokeObjectURL(url)
  } finally {
    clearTimeout(timeoutId)
  }
}
