import { onScopeDispose, readonly, ref, type Ref } from 'vue'

const TOUCH_QUERY = '(pointer: coarse)'

/**
 * True on touch devices (tablet, phone): the on-screen PIN pad shows only there (UI 11;
 * premise 3 of the operational series). Follows changes of the media, as a tablet with a
 * keyboard attached.
 */
export function useTouchInput(): Readonly<Ref<boolean>> {
  const touch = ref(false)
  if (typeof window === 'undefined' || typeof window.matchMedia !== 'function') return readonly(touch)

  const media = window.matchMedia(TOUCH_QUERY)
  touch.value = media.matches
  const update = (event: MediaQueryListEvent): void => {
    touch.value = event.matches
  }
  media.addEventListener('change', update)
  onScopeDispose(() => media.removeEventListener('change', update))
  return readonly(touch)
}
