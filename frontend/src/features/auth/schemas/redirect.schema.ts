// The `redirect` query parameter comes from the URL, so anyone can craft it.
// Only internal paths are followed, otherwise a genuine RistoApp link could send
// the user to a fake site after login (open redirect).
import { z } from 'zod'

/** Pages that would loop back to the authentication screens. */
const FALLBACK_PATHS = ['/login', '/cadastro', '/nova-senha', '/recuperar-senha']

export const redirectSchema = z
  .string()
  .max(2048)
  .refine((value) => value.startsWith('/'), 'Redirect must be an internal path.')
  // "//host" is another domain for the browser; some browsers read "\" as "/"
  .refine((value) => !value.startsWith('//') && !value.includes('\\'), 'External redirect.')
  .refine((value) => !FALLBACK_PATHS.some((path) => value.startsWith(path)), 'Invalid redirect.')

/** Returns a safe internal path, or null. Accepts the raw shape of route.query. */
export function parseRedirect(raw: unknown): string | null {
  const value = Array.isArray(raw) ? raw[0] : raw
  const parsed = redirectSchema.safeParse(value)
  return parsed.success ? parsed.data : null
}
