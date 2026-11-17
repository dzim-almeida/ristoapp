<script setup lang="ts">
import { BrandLogo } from '@/shared/components'

import DeviceSidebarCard from '../DeviceLayout/DeviceSidebarCard.vue'
import AppSidebarNav from './AppSidebarNav.vue'
import AppSidebarUserCard from './AppSidebarUserCard.vue'
import { useNavigationScope } from './useNavigation'

withDefaults(defineProps<{ collapsed?: boolean }>(), { collapsed: false })

// The device shows its own name, never a person (UI 13; operational decision 41)
const { device } = useNavigationScope()
</script>

<template>
  <div class="flex min-h-full flex-col">
    <!-- 40 px line at 76 px from the top, 58 px above the navigation (Figma, §3.1).
         Collapsed, the mark sits where the "o" of the logo was, so the items keep
         their vertical position. Not a link: the dashboard is the first item -->
    <div class="box-content flex h-10 shrink-0 items-center justify-center pt-19 pb-14.5">
      <BrandLogo v-if="!collapsed" size="lg" />
      <BrandLogo v-else variant="mark" size="md" />
    </div>
    <AppSidebarNav :collapsed="collapsed" />
    <div class="mt-auto pt-6">
      <DeviceSidebarCard v-if="device" :collapsed="collapsed" />
      <AppSidebarUserCard v-else :collapsed="collapsed" />
    </div>
  </div>
</template>
