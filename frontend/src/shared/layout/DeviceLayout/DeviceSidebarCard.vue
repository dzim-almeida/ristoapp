<script setup lang="ts">
import { Tablet } from '@lucide/vue'
import { computed } from 'vue'

import { deviceState } from '@/shared/api/device'
import { BaseAvatar, BaseSkeleton, BaseTooltip } from '@/shared/components'

withDefaults(defineProps<{ collapsed?: boolean }>(), { collapsed: false })

const KIND = 'Dispositivo operacional'
const name = computed(() => deviceState.name)
</script>

<template>
  <div
    v-if="!collapsed"
    class="mx-4 mb-4 flex items-center gap-3 rounded-2xl border-t border-border/80 bg-surface/60 p-4"
  >
    <BaseAvatar size="md" ring :icon="Tablet" />
    <div class="min-w-0 flex-1">
      <p class="truncate text-xs font-medium text-text-muted">{{ KIND }}</p>
      <p v-if="name" class="truncate text-sm font-semibold text-text" :title="name">{{ name }}</p>
      <BaseSkeleton v-else width="w-28" class="mt-1" />
    </div>
  </div>
  <div v-else class="mb-4 flex justify-center py-4">
    <BaseTooltip :text="name ?? KIND" side="right" decorative>
      <span
        role="img"
        tabindex="0"
        :aria-label="name ? `${KIND}: ${name}` : KIND"
        class="rounded-full focus-visible:ring-4 focus-visible:ring-focus-ring focus-visible:outline-none"
      >
        <BaseAvatar size="md" ring :icon="Tablet" />
      </span>
    </BaseTooltip>
  </div>
</template>
