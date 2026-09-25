/// <reference types="vite/client" />

interface ImportMetaEnv {
  /** Backend origin, without /api/v1. Empty when the Vercel proxy serves the API. */
  readonly VITE_API_BASE_URL: string
}

interface ImportMeta {
  readonly env: ImportMetaEnv
}
