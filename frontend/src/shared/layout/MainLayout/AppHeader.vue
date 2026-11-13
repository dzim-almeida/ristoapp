<script setup lang="ts">
import { Bell, Menu, PanelLeftClose, PanelLeftOpen } from '@lucide/vue'

import { BaseBreadcrumb, BaseIconButton } from '@/shared/components'

import AppUserMenu from './AppUserMenu.vue'
import { useNavigation, useNavigationScope } from './useNavigation'
import { useSidebar } from './useSidebar'

const { isDesktop, collapsed, drawerOpen, toggle } = useSidebar()
const { breadcrumb } = useNavigation()
// No account on the device: no notifications nor user menu (UI 13)
const { device } = useNavigationScope()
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
      <!-- No notifications module yet: disabled, focusable, no red dot (D8) -->
      <BaseIconButton :icon="Bell" label="Notificações (em breve)" disabled />
      <AppUserMenu />
    </div>
  </header>
</template>
