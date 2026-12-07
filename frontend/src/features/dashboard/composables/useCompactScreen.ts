import { onBeforeUnmount, onMounted, ref } from 'vue'

/** True below 640 px (frame R2): the history shows 4 cycles and the touch detail. */
export function useCompactScreen(query = '(max-width: 639px)') {
  const compact = ref(false)
  let media: MediaQueryList | undefined
  const update = () => {
    compact.value = media?.matches ?? false
  }
  onMounted(() => {
    if (typeof window === 'undefined' || typeof window.matchMedia !== 'function') return
    media = window.matchMedia(query)
    update()
    media.addEventListener('change', update)
  })
  onBeforeUnmount(() => media?.removeEventListener('change', update))
  return compact
}
