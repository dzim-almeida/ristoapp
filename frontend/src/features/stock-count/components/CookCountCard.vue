<script setup lang="ts">
// One count of "Minhas contagens" (Stock-Count 57 §8.2): its title, its situation and one row per card of the
// cook. No responsible, no value (decision 190). A sent card also opens, read only.
import { ChevronRight } from '@lucide/vue'
import { computed } from 'vue'

import { BaseBadge, BaseProgress } from '@/shared/components'

import type { CookExecutionListEntry } from '../types'
import { cardState, cookCardSubmittedText } from '../utils'

const { execution, selfName, now = new Date() } = defineProps<{
  execution: CookExecutionListEntry
  /** The name of the cook, to say "Enviado por você". */
  selfName?: string
  now?: Date
}>()

const emit = defineEmits<{ open: [cardId: string] }>()

const waiting = computed(() => execution.status === 'awaiting_validation')
</script>

<template>
  <article data-part="cook-count" class="flex flex-col gap-4 rounded-2xl border border-border/90 bg-surface p-5 shadow-field">
    <header class="flex flex-wrap items-center justify-between gap-2">
      <div class="flex min-w-0 flex-wrap items-center gap-2">
        <h2 class="font-semibold text-text">{{ execution.display_name }}</h2>
        <span data-part="code" class="rounded-md border border-border bg-surface-muted px-2 py-0.5 font-mono text-xs text-text-body">{{ execution.code }}</span>
      </div>
      <BaseBadge data-part="count-status" :tone="waiting ? 'violet' : 'amber'" shape="pill" size="sm" uppercase dot>
        {{ waiting ? 'Enviada ao administrador' : 'Em andamento' }}
      </BaseBadge>
    </header>

    <ul class="flex flex-col gap-3">
      <li v-for="card in [...execution.cards].sort((a, b) => a.position - b.position)" :key="card.id">
        <button
          type="button"
          data-part="cook-card-row"
          :aria-label="`${card.name}: ${card.counted} de ${card.total} insumos`"
          class="flex w-full cursor-pointer items-center gap-3 rounded-xl border border-border bg-surface px-4 py-3 text-left hover:border-primary focus-visible:ring-4 focus-visible:ring-focus-ring focus-visible:outline-none"
          @click="emit('open', card.id)"
        >
          <span class="flex min-w-0 flex-1 flex-col gap-1.5">
            <span class="font-medium text-text">{{ card.name }}</span>
            <span class="text-sm text-text-muted">{{ card.counted }} de {{ card.total }} insumos</span>
            <BaseProgress :value="card.counted + card.excluded" :max="card.total" size="sm" :tone="cardState(card) === 'submitted' ? 'success' : 'brand'" :label="`Progresso de ${card.name}`" />
            <span v-if="cookCardSubmittedText(card, selfName, now)" data-part="card-submitted" class="text-sm font-medium text-success-text">
              {{ cookCardSubmittedText(card, selfName, now) }}
            </span>
          </span>
          <BaseBadge v-if="cardState(card) === 'submitted'" tone="success" shape="pill" size="sm" uppercase dot class="shrink-0">Enviado</BaseBadge>
          <span v-else class="inline-flex shrink-0 items-center gap-1 text-sm font-medium text-primary">
            Abrir<ChevronRight class="size-4" aria-hidden="true" />
          </span>
        </button>
      </li>
    </ul>
  </article>
</template>
