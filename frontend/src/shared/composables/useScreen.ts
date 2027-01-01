import { onScopeDispose, readonly, ref, type Ref } from 'vue'

// The ranges the series already uses: columns hidden below `lg`, actions fixed below `sm`
export const PHONE_QUERY = '(max-width: 639.98px)'
export const TABLET_QUERY = '(min-width: 640px) and (max-width: 1023.98px)'
// The filter bar of the shared components stacks every filter below 768 px (`md`)
export const COMPACT_QUERY = '(max-width: 767.98px)'

/**
 * Whether the screen matches the query, read at creation (no phone layout flashing on a desktop,
 * as the VueUse `useMediaQuery` does before the mount) and kept up with the `change` event.
 * Without `matchMedia` (jsdom) it is false: the desktop layout (Stock-Count 13 §5).
 */
function useMedia(query: string): Readonly<Ref<boolean>> {
  const matches = ref(false)
  if (typeof window === 'undefined' || typeof window.matchMedia !== 'function') return readonly(matches)

  const media = window.matchMedia(query)
  matches.value = media.matches
  const update = (event: MediaQueryListEvent): void => {
    matches.value = event.matches
  }
  media.addEventListener('change', update)
  onScopeDispose(() => media.removeEventListener('change', update))
  return readonly(matches)
}

/** Below 640 px. */
export const usePhone = (): Readonly<Ref<boolean>> => useMedia(PHONE_QUERY)
/** From 640 to 1023 px. */
export const useTablet = (): Readonly<Ref<boolean>> => useMedia(TABLET_QUERY)
/** Below 768 px: the phone and a phone held sideways, where the filter bar would stack. */
export const useCompact = (): Readonly<Ref<boolean>> => useMedia(COMPACT_QUERY)
/**
 * A phone in the hand, upright or sideways, by its touch screen (Stock-Count 70 §5): a narrow window or the zoom of
 * a computer is not one.
 */
export const HANDHELD_QUERY = '(pointer: coarse) and (max-width: 767.98px), (pointer: coarse) and (max-height: 479.98px)'
export const useHandheld = (): Readonly<Ref<boolean>> => useMedia(HANDHELD_QUERY)
