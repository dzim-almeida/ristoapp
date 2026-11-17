// Pure helpers of the operational feature
import type { SecurityAlert } from './types'

/** "K7P2M9" shows as "K7P-2M9" (Operational 06 §6). */
export function formatPairingCode(code: string): string {
  return code.length === 6 ? `${code.slice(0, 3)}-${code.slice(3)}` : code
}

/** "mm:ss" of the seconds left, never negative. */
export function formatCountdown(seconds: number): string {
  const left = Math.max(0, Math.ceil(seconds))
  return `${String(Math.floor(left / 60)).padStart(2, '0')}:${String(left % 60).padStart(2, '0')}`
}

const dateTime = new Intl.DateTimeFormat('pt-BR', { day: '2-digit', month: '2-digit', year: 'numeric', hour: '2-digit', minute: '2-digit' })

/** "13/11/2026 14:05", or the fallback for an empty date. */
export function formatDateTime(value: string | null, fallback = '—'): string {
  return value ? dateTime.format(new Date(value)) : fallback
}

/** Minutes of the block, from locked_until − created_at (Operational 06 §6). */
export function blockMinutes(alert: SecurityAlert): number {
  return Math.round((new Date(alert.locked_until).getTime() - new Date(alert.created_at).getTime()) / 60_000)
}

/** "Dispositivo "Praça" bloqueado por 10 min" or "Marcos Silva bloqueado por 5 min". */
export function describeAlert(alert: SecurityAlert): string {
  const who = alert.type === 'device_blocked' || !alert.operator_name ? `Dispositivo "${alert.device_name}"` : alert.operator_name
  return `${who} bloqueado por ${blockMinutes(alert)} min`
}
