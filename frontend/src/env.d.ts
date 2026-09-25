/// <reference types="vite/client" />

interface ImportMetaEnv {
  /** Backend origin, without /api/v1. Empty when the Vercel proxy serves the API. */
  readonly VITE_API_BASE_URL: string
  /** Support channel ("Fale com o suporte"). Optional: without it the links are hidden. */
  readonly VITE_SUPPORT_URL?: string
  /** "Esqueci minha senha" link with a ready message. Optional: falls back to VITE_SUPPORT_URL. */
  readonly VITE_PASSWORD_HELP_URL?: string
  /** Terms of Use. Required in production: the build fails without it (vite.config.ts). */
  readonly VITE_TERMS_URL?: string
  /** Privacy Policy. Required in production: the build fails without it (vite.config.ts). */
  readonly VITE_PRIVACY_URL?: string
}

interface ImportMeta {
  readonly env: ImportMetaEnv
}
