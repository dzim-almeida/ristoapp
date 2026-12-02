<script setup lang="ts">
import { Bell, Menu, PanelLeftClose, PanelLeftOpen } from '@lucide/vue'
import { computed } from 'vue'
import { RouterLink, useRoute } from 'vue-router'

import { BaseBreadcrumb, BaseIconButton, BaseTooltip } from '@/shared/components'

import AppUserMenu from './AppUserMenu.vue'
import { useNavigation, useNavigationScope } from './useNavigation'
import { useSidebar } from './useSidebar'
import { NOTIFICATIONS_ROUTE_NAME, useUnreadNotifications } from './useUnreadNotifications'

const { isDesktop, collapsed, drawerOpen, toggle } = useSidebar()
const { breadcrumb } = useNavigation()
// No account on the device: no notifications nor user menu (UI 13)
const { device } = useNavigationScope()

// Admin and stockist: the bell opens the notification center (Settings 06 §4.3)
const route = useRoute()
const { notified, unread } = useUnreadNotifications()
const bellLabel = computed(() => {
  if (unread.value === 0) return 'Notificações'
  return `Notificações (${unread.value} ${unread.value === 1 ? 'não lida' : 'não lidas'})`
})
const onCenter = computed(() => route.name === NOTIFICATIONS_ROUTE_NAME)
</script>

<template>
  <header
    class="sticky top-0 z-20 flex h-16 shrink-0 items-center gap-3 border-b border-border/80 bg-surface px-4 sm:px-6 lg:px-8"
  >
    <!-- The navigation control stays in the same place on every screen size (D15) -->
    <BaseIconButton
      v-if="isDesktop"
      :icon="collapsed ? PanelLeftOpen : PanelLeftClose"
      :label="collapsed ? 'Expandir menu' : 'Recolher menu'"
      :aria-expanded="!collapsed"
      aria-controls="menu-lateral"
      @click="toggle"
    />
    <BaseIconButton v-else :icon="Menu" label="Abrir menu" :aria-expanded="drawerOpen" @click="toggle" />

    <!-- Below 640 px only the page title shows -->
    <BaseBreadcrumb compact :items="breadcrumb" class="min-w-0 flex-1" />

    <!-- -mr-1.5: the 32 px avatar sits centered in its 44 px button; this puts the
         avatar itself on the 32 px margin of the Figma, keeping the touch area -->
    <div v-if="!device" class="-mr-1.5 flex shrink-0 items-center gap-2">
      <BaseTooltip v-if="notified" :text="bellLabel" decorative>
        <RouterLink
          :to="{ name: NOTIFICATIONS_ROUTE_NAME }"
          :aria-label="bellLabel"
          :aria-current="onCenter ? 'page' : undefined"
          data-part="bell"
          :class="[
            'relative inline-flex size-11 shrink-0 items-center justify-center rounded-xl border transition-colors motion-reduce:transition-none',
            'focus-visible:ring-4 focus-visible:ring-focus-ring focus-visible:outline-none',
            onCenter
              ? 'border-primary-soft-border bg-primary-soft text-primary'
              : 'border-transparent text-text-muted hover:bg-surface-subtle hover:text-text',
          ]"
        >
          <Bell class="size-5" aria-hidden="true" />
          <!-- Decorative: the label carries the count -->
          <span
            v-if="unread > 0"
            data-part="unread-dot"
            class="absolute top-2.5 right-2.5 size-2 rounded-full bg-primary ring-2 ring-surface"
            aria-hidden="true"
          />
        </RouterLink>
      </BaseTooltip>
      <!-- The cook gets no notifications: disabled, focusable, no red dot (decision 38) -->
      <BaseIconButton v-else :icon="Bell" label="Notificações (em breve)" disabled />
      <AppUserMenu />
    </div>
  </header>
</template>
