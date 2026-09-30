<script setup lang="ts">
import { RouterLink } from 'vue-router'

import { BaseTooltip } from '@/shared/components'

import { useNavigation } from './useNavigation'

withDefaults(defineProps<{ collapsed?: boolean }>(), { collapsed: false })

// Items come from the route meta: no list of its own (UI-03 R1)
const { items, activeName } = useNavigation()
</script>

<template>
  <nav aria-label="Principal" :class="collapsed ? 'px-3' : 'px-6'">
    <ul class="flex flex-col gap-1.5">
      <li v-for="item in items" :key="item.name">
        <!-- Collapsed: the label is sr-only, so the tooltip repeats the link name -->
        <BaseTooltip :text="item.label" side="right" :disabled="!collapsed" decorative>
          <RouterLink
            :to="item.to"
            :aria-current="item.name === activeName ? 'page' : undefined"
            :class="[
              'group flex h-11 items-center gap-3.5 rounded-xl border text-sm whitespace-nowrap transition-colors motion-reduce:transition-none',
              'focus-visible:outline-none',
              collapsed ? 'justify-center' : 'px-3.5',
              item.name === activeName ? activeClasses : idleClasses,
            ]"
          >
            <component
              :is="item.icon"
              :class="['size-5 shrink-0', item.name === activeName ? 'text-primary' : idleIconClasses]"
              aria-hidden="true"
            />
            <span :class="collapsed ? 'sr-only' : 'truncate'">{{ item.label }}</span>
          </RouterLink>
        </BaseTooltip>
      </li>
    </ul>
  </nav>
</template>

<script lang="ts">
// Active: white card, as in the Figma. Keyboard focus keeps the neutral ring of UI-01 (D7)
const activeClasses =
  'border-border/60 bg-surface font-semibold text-primary shadow-field focus-visible:ring-4 focus-visible:ring-focus-ring'

// Same highlight as the menu items, for mouse and keyboard (UI-03 revision 4)
const idleClasses =
  'border-transparent font-medium text-text-body hover:border-highlight-border hover:bg-highlight hover:text-brand focus-visible:border-highlight-border focus-visible:bg-highlight focus-visible:text-brand'

const idleIconClasses = 'text-text-muted group-hover:text-brand group-focus-visible:text-brand'
</script>
