/// <reference types="vitest/config" />
import vue from '@vitejs/plugin-vue'
import { defineConfig, loadEnv } from 'vite'
import tailwindcss from '@tailwindcss/vite'
import { resolve } from 'path'

// The registration asks users to accept the Terms of Use and the Privacy Policy:
// a production build without the links to read them must fail (Spec 11 §9).
const REQUIRED_IN_PRODUCTION = ['VITE_TERMS_URL', 'VITE_PRIVACY_URL']

// https://vite.dev/config/
export default defineConfig(({ mode }) => {
  if (mode === 'production') {
    const env = loadEnv(mode, process.cwd())
    const missing = REQUIRED_IN_PRODUCTION.filter((name) => !env[name])
    if (missing.length) {
      throw new Error(`Missing required environment variables for production: ${missing.join(', ')}`)
    }
  }

  return {
    plugins: [
      vue(),
      tailwindcss(),
    ],
    resolve: {
      alias: { '@': resolve(import.meta.dirname, 'src') },
    },
    test: {
      environment: 'jsdom',
    },
  }
})
