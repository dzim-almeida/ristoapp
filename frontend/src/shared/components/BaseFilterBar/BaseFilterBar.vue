<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref, useSlots, useTemplateRef, watch } from 'vue'

defineSlots<{
  /** The search field: the free space on one line, the whole width when the bar stacks. */
  search(): unknown
  /** The filters, each with its fixed width (md:w-44...). */
  default?(): unknown
  /** A short status ("2 de 5 modos ativos") or the action of the bar ("Aceitar todas"), at the right. */
  end?(): unknown
}>()

// md:min-w-64 of the search and the gap-3 between the parts (UI 15 §6.2)
const SEARCH_MIN = 256
const GAP = 12

const slots = useSlots()
const root = useTemplateRef<HTMLElement>('root')
const filters = useTemplateRef<HTMLElement>('filters')
const end = useTemplateRef<HTMLElement>('end')
const layout = ref<'inline' | 'stacked' | 'split'>('inline')

/**
 * One line when the search at its minimum, the filters and the end fit (`inline`); otherwise the
 * search on a line of its own and every filter below (D1), the end beside them (`stacked`) or, when
 * it does not fit there, beside the search (`split`, D4: the end never sits alone on a third line).
 * The widths read do not depend on the layout (fixed filter widths, the end never wraps), so the
 * bar never flips back and forth.
 */
function measure(): void {
  const bar = root.value
  if (!bar) return
  const items = filters.value ? ([...filters.value.children] as HTMLElement[]) : []
  const filtersWidth = items.reduce((total, item) => total + item.offsetWidth, 0) + GAP * Math.max(items.length - 1, 0)
  const endWidth = end.value?.offsetWidth ?? 0
  const gaps = (items.length > 0 ? GAP : 0) + (endWidth > 0 ? GAP : 0)
  // clientWidth counts the padding a screen may give the bar (the pairing header has p-5)
  const style = getComputedStyle(bar)
  const available = bar.clientWidth - (parseFloat(style.paddingLeft) || 0) - (parseFloat(style.paddingRight) || 0)
  if (SEARCH_MIN + filtersWidth + endWidth + gaps <= available) layout.value = 'inline'
  else if (endWidth === 0 || filtersWidth + GAP + endWidth <= available) layout.value = 'stacked'
  else layout.value = 'split'
}

let observer: ResizeObserver | null = null
onMounted(() => {
  measure()
  // The bar (window, collapsed sidebar) and the filters (one shown or hidden) change the count
  if (typeof ResizeObserver === 'undefined') return
  observer = new ResizeObserver(measure)
  for (const element of [root.value, filters.value, end.value]) if (element) observer.observe(element)
})
// The filters or the end can show up after the mount ("Aceitar todas" once the data loads)
watch([filters, end], (current, previous) => {
  for (const [index, element] of current.entries()) {
    if (element === previous[index]) continue
    if (previous[index]) observer?.unobserve(previous[index])
    if (element) observer?.observe(element)
  }
  measure()
}, { flush: 'post' })
onBeforeUnmount(() => observer?.disconnect())
</script>

<template>
  <div ref="root" :data-layout="layout" class="flex flex-col gap-3 md:flex-row md:flex-wrap md:items-center">
    <!-- Below 768 px everything stacks, as before: search, each filter, the end -->
    <div
      data-part="search"
      :class="[
        '*:w-full',
        layout === 'stacked' && 'md:basis-full',
        layout === 'inline' && 'md:min-w-64 md:flex-1',
        layout === 'split' && 'md:order-1 md:min-w-64 md:flex-1',
      ]"
    >
      <slot name="search" />
    </div>
    <div
      v-if="slots.default"
      ref="filters"
      data-part="filters"
      :class="[
        'flex max-w-full flex-col gap-3 md:flex-row md:flex-wrap md:items-center md:*:shrink-0',
        layout === 'split' && 'md:order-3 md:basis-full',
      ]"
    >
      <slot />
    </div>
    <div
      v-if="slots.end"
      ref="end"
      data-part="end"
      :class="['shrink-0 whitespace-nowrap md:ml-auto', layout === 'split' && 'md:order-2']"
    >
      <slot name="end" />
    </div>
  </div>
</template>
