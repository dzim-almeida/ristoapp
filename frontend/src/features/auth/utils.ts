// Password strength for the registration meter. A visual hint only: it blocks
// nothing (the schema rules do). No library: zxcvbn weighs about 800 KB.

export type StrengthLevel = 0 | 1 | 2 | 3 | 4

const COMMON = ['123456', '12345678', 'senha', 'password', 'qwerty', 'abc123', 'ristoapp', 'restaurante']

/**
 * @param context personal data (name, e-mail local part, trade name): a password
 * containing it is weak.
 */
export function passwordStrength(password: string, context: string[] = []): StrengthLevel {
  if (password.length === 0) return 0
  if (password.length < 8) return 1

  const lower = password.toLowerCase()
  const personal = context.map((c) => c.trim().toLowerCase()).filter((c) => c.length >= 3)
  if (COMMON.some((w) => lower.includes(w)) || personal.some((c) => lower.includes(c))) return 1

  const classes = [/[a-z]/, /[A-Z]/, /\d/, /[^A-Za-z0-9]/].filter((r) => r.test(password)).length

  // Long passphrases rank high even without symbols (NIST, as in Spec 03)
  let score = 1
  if (password.length >= 12) score++
  if (classes >= 2) score++
  if (classes >= 3 || password.length >= 16) score++
  return Math.min(score, 4) as StrengthLevel
}

// --- Dates of Minha Conta (Auth 23), in the browser zone ----------------------------------
const DATE = new Intl.DateTimeFormat('pt-BR', { day: '2-digit', month: '2-digit', year: 'numeric' })
const DAY_MONTH = new Intl.DateTimeFormat('pt-BR', { day: '2-digit', month: '2-digit' })
const TIME = new Intl.DateTimeFormat('pt-BR', { hour: '2-digit', minute: '2-digit' })

/** "10/01/2023". */
export function formatJoinedAt(iso: string): string {
  return DATE.format(new Date(iso))
}

/** "15/09/2026, 14:02". */
export function formatDateTime(iso: string): string {
  const date = new Date(iso)
  return `${DATE.format(date)}, ${TIME.format(date)}`
}

function sameDay(a: Date, b: Date): boolean {
  return a.getFullYear() === b.getFullYear() && a.getMonth() === b.getMonth() && a.getDate() === b.getDate()
}

/** "hoje, 08:05", "ontem, 22:40" or "28/11, 07:00" (Auth 23 §4.3). */
export function formatLastActivity(iso: string, now: Date = new Date()): string {
  const date = new Date(iso)
  const yesterday = new Date(now.getFullYear(), now.getMonth(), now.getDate() - 1)
  const day = sameDay(date, now) ? 'hoje' : sameDay(date, yesterday) ? 'ontem' : DAY_MONTH.format(date)
  return `${day}, ${TIME.format(date)}`
}
