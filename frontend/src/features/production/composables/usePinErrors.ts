// The refusals of a PIN on the shared device (Operational 02; Production 19 §6), as screen states:
// the wrong PIN with the attempts left, the blocked cook and the blocked device with their countdown.
import { computed, onBeforeUnmount, ref, watch } from 'vue'

import type { ApiError } from '@/shared/api/errors'

const PIN_ERROR_CODES = new Set(['INVALID_PIN', 'OPERATOR_BLOCKED', 'DEVICE_BLOCKED', 'PIN_NOT_SET', 'OPERATOR_NOT_ALLOWED'])

/** A refusal of the identification step: the dialog stays open on it (Production 19 §6). */
export function isPinError(error: ApiError): boolean {
  return PIN_ERROR_CODES.has(error.code)
}

/** "4:32": minutes and seconds left, rounded up. */
export function formatCountdown(ms: number): string {
  const seconds = Math.max(0, Math.ceil(ms / 1000))
  return `${Math.floor(seconds / 60)}:${String(seconds % 60).padStart(2, '0')}`
}

const lockedUntil = (error: ApiError): number | null => {
  const value = error.fields.locked_until
  const time = value ? Date.parse(value) : Number.NaN
  return Number.isNaN(time) ? null : time
}

export function usePinErrors() {
  const now = ref(Date.now())
  /** Attempts left after the last wrong PIN; null without one. */
  const remaining = ref<number | null>(null)
  /** PIN_NOT_SET, OPERATOR_NOT_ALLOWED and a blocked cook without a date: the server's message. */
  const message = ref<string | null>(null)
  /** Blocked cooks of this dialog: id → end of the lock (ms). */
  const blocked = ref<Record<string, number>>({})
  /** The last cook blocked, for the alert above the strip (screen 13). */
  const lastBlocked = ref<string | null>(null)
  const deviceUntil = ref<number | null>(null)

  // A clock only while something counts down
  let timer: ReturnType<typeof setInterval> | undefined
  const counting = computed(() => (deviceUntil.value ?? 0) > now.value || Object.values(blocked.value).some((until) => until > now.value))
  watch(
    counting,
    (active) => {
      clearInterval(timer)
      timer = active ? setInterval(() => (now.value = Date.now()), 1000) : undefined
    },
    { immediate: true },
  )
  onBeforeUnmount(() => clearInterval(timer))

  function apply(error: ApiError, operatorId: string | null): void {
    now.value = Date.now()
    remaining.value = null
    message.value = null
    switch (error.code) {
      case 'INVALID_PIN': {
        const left = Number(error.fields.remaining_attempts)
        remaining.value = Number.isFinite(left) ? left : null
        if (remaining.value === null) message.value = error.message
        return
      }
      case 'OPERATOR_BLOCKED': {
        const until = lockedUntil(error)
        if (operatorId && until) {
          blocked.value = { ...blocked.value, [operatorId]: until }
          lastBlocked.value = operatorId
        } else message.value = error.message
        return
      }
      case 'DEVICE_BLOCKED':
        deviceUntil.value = lockedUntil(error) ?? Date.now() + 60_000
        return
      default:
        message.value = error.message
    }
  }

  /** Another cook was chosen: the attempts and the message were of the previous one. */
  function clearAttempt(): void {
    remaining.value = null
    message.value = null
  }

  const isBlocked = (operatorId: string | null) => operatorId !== null && (blocked.value[operatorId] ?? 0) > now.value
  const countdownOf = (operatorId: string) => formatCountdown((blocked.value[operatorId] ?? 0) - now.value)

  const invalidMessage = computed(() => {
    if (remaining.value === null) return null
    return remaining.value === 1 ? 'PIN incorreto. Resta 1 tentativa.' : `PIN incorreto. Restam ${remaining.value} tentativas.`
  })

  return {
    apply,
    clearAttempt,
    isBlocked,
    countdownOf,
    invalidMessage,
    message,
    lastBlocked: computed(() => (isBlocked(lastBlocked.value) ? lastBlocked.value : null)),
    deviceBlocked: computed(() => (deviceUntil.value ?? 0) > now.value),
    deviceCountdown: computed(() => formatCountdown((deviceUntil.value ?? 0) - now.value)),
  }
}
