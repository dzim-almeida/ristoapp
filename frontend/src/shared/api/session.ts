// Bridge between the HTTP client (shared) and the session owner (features/auth).
// shared never imports features: main.ts injects the implementation here.

export interface SessionHandlers {
  /** Current in-memory access token, or null. */
  getAccessToken: () => string | null
  /** Renews the session and resolves with the new token. Rejects if it cannot be renewed. */
  refreshSession: () => Promise<string>
  /** Called when the session is gone for good (refresh failed). */
  onSessionExpired: () => void
}

let handlers: SessionHandlers | null = null

export function configureSession(value: SessionHandlers): void {
  handlers = value
}

export function getSessionHandlers(): SessionHandlers {
  if (!handlers) throw new Error('configureSession() was not called in main.ts.')
  return handlers
}
