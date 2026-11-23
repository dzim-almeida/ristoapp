<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref, useTemplateRef } from 'vue'

import { BrandLogo } from '@/shared/components'

import DeviceSidebarCard from '../DeviceLayout/DeviceSidebarCard.vue'
import AppSidebarNav from './AppSidebarNav.vue'
import AppSidebarUserCard from './AppSidebarUserCard.vue'
import { useNavigationScope } from './useNavigation'

withDefaults(defineProps<{ collapsed?: boolean }>(), { collapsed: false })

// The device shows its own name, never a person (UI 13; operational decision 41)
const { device } = useNavigationScope()

// Only the items scroll; the edge fades where items are hidden, so the cut reads as "more here"
const scroller = useTemplateRef<HTMLElement>('scroller')
const fadeTop = ref(false)
const fadeBottom = ref(false)

function measure(): void {
  const element = scroller.value
  if (!element) return
  fadeTop.value = element.scrollTop > 1
  fadeBottom.value = element.scrollTop + element.clientHeight < element.scrollHeight - 1
}

let observer: ResizeObserver | null = null
onMounted(() => {
  measure()
  // jsdom has no ResizeObserver; the browser re-measures when the window or the menu changes size
  if (typeof ResizeObserver !== 'undefined' && scroller.value) {
    observer = new ResizeObserver(measure)
    observer.observe(scroller.value)
  }
})
onBeforeUnmount(() => observer?.disconnect())
</script>

<template>
  <div class="flex h-full min-h-0 flex-col">
    <!-- 40 px line at 76 px from the top, 58 px above the navigation (Figma, §3.1).
         Collapsed, the mark sits where the "o" of the logo was, so the items keep
         their vertical position. Not a link: the dashboard is the first item -->
    <div class="box-content flex h-10 shrink-0 items-center justify-center pt-19 pb-14.5">
      <BrandLogo v-if="!collapsed" size="lg" />
      <BrandLogo v-else variant="mark" size="md" />
    </div>
    <!-- The only part that scrolls: the logo and the card stay in place on short screens -->
    <div
      ref="scroller"
      data-part="sidebar-scroll"
      :data-fade-top="fadeTop ? '' : undefined"
      :data-fade-bottom="fadeBottom ? '' : undefined"
      class="sidebar-scroll min-h-0 flex-1 overflow-x-hidden overflow-y-auto overscroll-contain py-1"
      @scroll.passive="measure"
    >
      <AppSidebarNav :collapsed="collapsed" />
    </div>
    <div data-part="sidebar-footer" class="shrink-0 pt-4">
      <DeviceSidebarCard v-if="device" :collapsed="collapsed" />
      <AppSidebarUserCard v-else :collapsed="collapsed" />
    </div>
  </div>
</template>
