import { useResizeObserver } from '@vueuse/core'
import { computed, ref, type Ref } from 'vue'

/**
 * Attributes for a BaseTable that may be wider than its place: the keyboard only scrolls an area
 * that takes the focus, and a table of plain texts (or without rows) has nothing else to receive it.
 * `box` is the element around the table; a table that fits adds no stop to the Tab.
 */
export function useScrollFocus(box: Readonly<Ref<HTMLElement | null>>, label: string) {
  const scrolls = ref(false)
  const table = () => box.value?.querySelector<HTMLElement>('table') ?? null

  useResizeObserver([box, table], () => {
    const area = table()?.parentElement
    scrolls.value = area ? area.scrollWidth > area.clientWidth : false
  })

  // The box clips what is outside it: the ring goes inside
  return computed(() =>
    scrolls.value
      ? {
          tabindex: 0,
          role: 'group',
          'aria-label': label,
          class: 'focus-visible:ring-4 focus-visible:ring-focus-ring focus-visible:ring-inset focus-visible:outline-none',
        }
      : {},
  )
}
