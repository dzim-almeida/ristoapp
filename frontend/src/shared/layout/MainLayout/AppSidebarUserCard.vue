<script setup lang="ts">
import { BaseAvatar, BaseTooltip } from '@/shared/components'

import { useCurrentUser } from './useCurrentUser'

withDefaults(defineProps<{ collapsed?: boolean }>(), { collapsed: false })

const { name, displayName, secondary } = useCurrentUser()
</script>

<template>
  <div
    v-if="!collapsed"
    class="mx-4 mb-4 flex items-center gap-3 rounded-2xl border-t border-border/80 bg-surface/60 p-4"
  >
    <!-- Informative, not clickable: the header avatar opens the user menu (D7) -->
    <BaseAvatar size="md" ring :name="name" />
    <div class="min-w-0">
      <p class="truncate text-sm font-semibold text-text" :title="displayName">{{ displayName }}</p>
      <p class="truncate text-xs font-medium text-text-muted" :title="secondary">{{ secondary }}</p>
    </div>
  </div>
  <div v-else class="mb-4 flex justify-center py-4">
    <!-- The avatar is decorative and a tooltip needs a focusable element: a named,
         focusable image that shows the name on hover or focus (§10.10) -->
    <BaseTooltip :text="displayName" side="right" decorative>
      <span
        role="img"
        tabindex="0"
        :aria-label="displayName"
        class="rounded-full focus-visible:ring-4 focus-visible:ring-focus-ring focus-visible:outline-none"
      >
        <BaseAvatar size="md" ring :name="name" />
      </span>
    </BaseTooltip>
  </div>
</template>
