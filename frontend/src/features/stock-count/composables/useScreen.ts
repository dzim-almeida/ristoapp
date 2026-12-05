import { onScopeDispose, readonly, ref, type Ref } from 'vue'

// The ranges the series already uses: columns hidden below `lg`, actions fixed below `sm`
export const PHONE_QUERY = '(max-width: 639.98px)'
export const TABLET_QUERY = '(min-width: 640px) and (max-width: 1023.98px)'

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
