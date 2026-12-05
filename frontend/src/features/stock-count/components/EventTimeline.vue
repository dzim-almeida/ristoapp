<script setup lang="ts">
import { ChevronDown, RefreshCw } from '@lucide/vue'
import { useMediaQuery } from '@vueuse/core'
import { computed, ref, watch } from 'vue'

import { BaseButton, BaseSkeleton } from '@/shared/components'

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
  <section aria-labelledby="timeline-title" class="flex flex-col gap-4 rounded-2xl border border-border/90 bg-surface p-5 shadow-field">
    <div class="flex flex-wrap items-start justify-between gap-3">
      <div>
        <h2 id="timeline-title" class="text-base font-semibold text-text">Histórico da contagem</h2>
        <p class="mt-0.5 text-sm text-text-muted">Trilha de tudo o que aconteceu, do mais novo ao mais antigo.</p>
      </div>
      <BaseButton
        v-if="!wide"
        variant="ghost"
        size="sm"
        :aria-expanded="expanded"
        aria-controls="timeline-list"
        @click="expanded = !expanded"
      >
        <ChevronDown :class="['size-4 transition-transform', expanded && 'rotate-180']" aria-hidden="true" />
        {{ expanded ? 'Ocultar histórico' : 'Mostrar histórico' }}
      </BaseButton>
    </div>
    <div v-show="expanded" id="timeline-list">
      <div v-if="loading" class="flex flex-col gap-3" aria-busy="true">
        <BaseSkeleton v-for="n in 3" :key="n" width="w-full" height="h-10" />
      </div>
      <div v-else-if="error" data-part="timeline-error" class="flex flex-wrap items-center justify-between gap-3 text-sm text-text-muted">
        Não foi possível carregar o histórico.
        <BaseButton variant="secondary" size="sm" :leading-icon="RefreshCw" @click="emit('retry')">Tentar novamente</BaseButton>
      </div>
      <p v-else-if="entries.length === 0" class="text-sm text-text-muted">Nenhum evento registrado.</p>
      <ol v-else class="flex flex-col">
        <li v-for="entry in entries" :key="entry.id" data-part="event" class="flex gap-3 border-l-2 border-divider py-2 pl-4">
          <div class="flex flex-col gap-0.5">
            <p class="text-sm">
              <span data-part="event-time" class="font-mono text-text-muted">{{ entry.time }}</span>
              <span class="text-text-muted"> · </span>
              <span data-part="event-title" class="font-semibold text-text">{{ entry.title }}</span>
              <span class="text-text-muted"> · {{ entry.actor }}</span>
            </p>
            <p v-if="entry.detail" data-part="event-detail" class="text-sm text-text-body">{{ entry.detail }}</p>
          </div>
        </li>
      </ol>
    </div>
  </section>
</template>
