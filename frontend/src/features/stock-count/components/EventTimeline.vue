<script setup lang="ts">
import { ChevronDown, History, RefreshCw } from '@lucide/vue'
import { useMediaQuery } from '@vueuse/core'
import { computed, ref, watch } from 'vue'

import { BaseButton, BaseCard, BaseSectionHeader, BaseSkeleton } from '@/shared/components'

import type { ExecutionEvent } from '../types'
import { timelineEntries } from '../utils'

const { events, origin, now, loading = false, error = false } = defineProps<{
  events: ExecutionEvent[]
  /** The routine name or "Contagem avulsa", for the started event. */
  origin: string
  now: Date
  loading?: boolean
  /** The trail failed alone: the result stays (case 35). */
  error?: boolean
}>()

const emit = defineEmits<{ retry: [] }>()

const entries = computed(() => timelineEntries(events, origin, now))
// Folded on phones (frame 26); always open from 640 px
const wide = useMediaQuery('(min-width: 640px)')
const expanded = ref(wide.value)
watch(wide, (isWide) => {
  if (isWide) expanded.value = true
})
</script>

<template>
  <!-- The standard history of the system (the item history of the inventory): a card with the section header
       and a divided list, newest first (pending items 3 and 8) -->
  <BaseCard size="lg" as="section" aria-labelledby="timeline-title">
    <BaseSectionHeader
      id="timeline-title"
      title="Histórico da contagem"
      description="Trilha de tudo o que aconteceu, do mais novo ao mais antigo."
      :icon="History"
    />
    <!-- Under the header, not at its right: beside the title it took the room of the text (responsive review 2026-12-14) -->
    <BaseButton
      v-if="!wide"
      data-part="timeline-toggle"
      variant="ghost"
      size="sm"
      class="mt-2 -ml-2"
      :aria-expanded="expanded"
      aria-controls="timeline-list"
      @click="expanded = !expanded"
    >
      <ChevronDown :class="['size-4 transition-transform', expanded && 'rotate-180']" aria-hidden="true" />
      {{ expanded ? 'Ocultar histórico' : 'Mostrar histórico' }}
    </BaseButton>
    <div v-show="expanded" id="timeline-list" class="mt-5">
      <div v-if="loading" class="flex flex-col gap-3" aria-busy="true">
        <BaseSkeleton v-for="n in 3" :key="n" width="w-full" height="h-14" />
      </div>
      <div v-else-if="error" data-part="timeline-error" class="flex flex-wrap items-center justify-between gap-3 text-sm text-text-muted">
        Não foi possível carregar o histórico.
        <BaseButton variant="secondary" size="sm" :leading-icon="RefreshCw" @click="emit('retry')">Tentar novamente</BaseButton>
      </div>
      <p v-else-if="entries.length === 0" class="text-sm text-text-muted">Nenhum evento registrado.</p>
      <ol v-else class="flex flex-col divide-y divide-divider rounded-xl border border-border">
        <li v-for="entry in entries" :key="entry.id" data-part="event" class="flex flex-col gap-1 px-4 py-3">
          <p class="text-xs text-text-muted">
            <span data-part="event-time">{{ entry.time }}</span>
            · {{ entry.actor }}
          </p>
          <p data-part="event-title" class="text-sm font-semibold text-text">{{ entry.title }}</p>
          <p v-if="entry.detail" data-part="event-detail" class="text-sm text-text-body">{{ entry.detail }}</p>
        </li>
      </ol>
    </div>
  </BaseCard>
</template>
