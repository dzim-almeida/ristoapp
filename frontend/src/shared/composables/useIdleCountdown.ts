// "Fecha sozinho em {s} s" of the device label reading (Operational 10 §12.6): counts down from the
// opening; any activity starts it over; it pauses while something is being written.
import { computed, onBeforeUnmount, ref, watch, type Ref } from 'vue'

export interface IdleCountdownOptions {
  /** Counting only while true (the dialog is open). */
  active: Ref<boolean>
  /** Paused while true (the write of the batch): the count stays where it is. */
  paused?: Ref<boolean>
}

export function useIdleCountdown(seconds: number, onExpire: () => void, { active, paused = ref(false) }: IdleCountdownOptions) {
  const left = ref(seconds)
  let timer: ReturnType<typeof setInterval> | undefined

  function stop(): void {
    clearInterval(timer)
    timer = undefined
  }

  function tick(): void {
    if (paused.value) return
    left.value -= 1
    if (left.value > 0) return
    stop()
    onExpire()
  }

  /** Any activity in the dialog: a touch, a key or a QR read. */
  function restart(): void {
    left.value = seconds
    if (!active.value) return
    stop()
    timer = setInterval(tick, 1000)
  }

  watch(
    active,
    (isActive) => {
      if (isActive) restart()
      else stop()
    },
    { immediate: true },
  )

  // Leaving the pause gives the whole time again: the write may have taken long
  watch(paused, (isPaused, wasPaused) => {
    if (!isPaused && wasPaused) restart()
  })

  onBeforeUnmount(stop)

  return { left: computed(() => left.value), restart, stop }
}
