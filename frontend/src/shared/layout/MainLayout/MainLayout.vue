<script setup lang="ts">
import { nextTick, onUnmounted, provide, ref } from 'vue'
import { useRouter } from 'vue-router'

import { BaseTooltipProvider } from '@/shared/components'

import AppFooter from './AppFooter.vue'
import AppHeader from './AppHeader.vue'
import AppSidebar from './AppSidebar.vue'
import AppSidebarDrawer from './AppSidebarDrawer.vue'
import { createSidebar, SIDEBAR_CONTEXT } from './useSidebar'

const sidebar = createSidebar()
provide(SIDEBAR_CONTEXT, sidebar)
const { isDesktop } = sidebar

const main = ref<HTMLElement>()
const router = useRouter()

// A single-page app does not move the focus when the page changes: keyboard and
// screen reader users would stay in the sidebar (R7). The first load is not moved:
// this hook is registered after the navigation that mounted the layout
let navigatedFromDrawer = false
const removeAfterEach = router.afterEach((to, from, failure) => {
  if (failure || to.path === from.path) return
  navigatedFromDrawer = sidebar.drawerOpen.value
  nextTick(() => main.value?.focus({ preventScroll: true }))
})
onUnmounted(removeAfterEach)

// The drawer gives the focus back to the menu button when it closes. After a
// navigation from the drawer, the focus must stay on the content instead
function onDrawerCloseAutoFocus(event: Event): void {
  if (!navigatedFromDrawer) return
  navigatedFromDrawer = false
  event.preventDefault()
  main.value?.focus({ preventScroll: true })
}
</script>

<template>
  <BaseTooltipProvider>
    <!-- First focusable element of the page; shows up when focused -->
    <a
      href="#conteudo"
      class="sr-only focus:not-sr-only focus:fixed focus:top-3 focus:left-3 focus:z-60 focus:rounded-xl focus:border focus:border-border focus:bg-surface focus:px-4 focus:py-2.5 focus:text-sm focus:font-semibold focus:text-text focus:shadow-popover focus:ring-4 focus:ring-focus-ring focus:outline-none"
    >
      Pular para o conteúdo
    </a>
    <div class="min-h-dvh bg-app-background lg:flex">
      <!-- One navigation at a time: two in the DOM would be read twice (R4) -->
      <AppSidebar v-if="isDesktop" />
      <AppSidebarDrawer v-else @close-auto-focus="onDrawerCloseAutoFocus" />
      <div class="flex min-h-dvh min-w-0 flex-1 flex-col">
        <AppHeader />
        <main id="conteudo" ref="main" tabindex="-1" class="flex-1 p-4 focus:outline-none sm:p-6 lg:p-8">
          <RouterView />
        </main>
        <AppFooter />
      </div>
    </div>
  </BaseTooltipProvider>
</template>
