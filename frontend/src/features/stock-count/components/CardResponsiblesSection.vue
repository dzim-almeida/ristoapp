<script setup lang="ts">
import { LayoutGrid } from '@lucide/vue'
import { computed } from 'vue'

import { BaseIconTile, BaseSelect, BaseSkeleton, type SelectOption } from '@/shared/components'

import { RESPONSIBLE_ROLE_LABELS } from '../constants'
import type { Responsible } from '../types'

const { cards, countResponsible, responsibles, loading = false } = defineProps<{
  /** One card per item group of the preview. */
  cards: { id: string; name: string; itemCount: number }[]
  /** The count's responsible: the one a card follows when the admin picks nobody else (D2). */
  countResponsible: { id: string; name: string } | null
  /** Admin, stockist and cook, for the admin; null for the stockist, who has no choice. */
  responsibles: Responsible[] | null
  loading?: boolean
  error?: string
}>()

/** Item group id → the chosen responsible; a missing id follows the count's responsible. */
const chosen = defineModel<Record<string, string>>('chosen', { required: true })

const options = computed<SelectOption[]>(() => [
  { value: null, label: `Mesmo da contagem (${countResponsible?.name ?? '—'})` },
  ...(responsibles ?? []).map((person) => ({ value: person.id, label: `${person.name} (${RESPONSIBLE_ROLE_LABELS[person.role]})` })),
])

function choose(cardId: string, value: string | null): void {
  const { [cardId]: _removed, ...rest } = chosen.value
  chosen.value = value === null ? rest : { ...rest, [cardId]: value }
}

const itemsText = (n: number) => `${n.toLocaleString('pt-BR')} ${n === 1 ? 'insumo' : 'insumos'}`
</script>

<template>
  <section aria-labelledby="cards-title" class="flex flex-col gap-4" data-part="cards-section">
    <div class="flex items-start gap-3">
      <BaseIconTile :icon="LayoutGrid" size="sm" />
      <div>
        <h2 id="cards-title" class="text-base font-semibold text-text">Grupos e responsáveis</h2>
        <p class="mt-0.5 text-sm text-text-muted">A contagem é dividida pelos grupos de insumo. Quem é responsável mede e envia o grupo.</p>
      </div>
    </div>

    <div v-if="loading" class="flex flex-col gap-2" data-part="cards-loading" aria-hidden="true">
      <BaseSkeleton v-for="n in 3" :key="n" width="w-full" height="h-11" />
    </div>
    <p v-else-if="cards.length === 0" data-part="cards-empty" class="text-sm text-text-muted">Os grupos aparecem quando você escolher o que contar.</p>
    <template v-else>
      <ul class="flex flex-col divide-y divide-divider rounded-xl border border-border" data-part="cards">
        <li v-for="card in cards" :key="card.id" data-part="card-row" class="flex flex-col gap-2 px-3 py-2.5 sm:flex-row sm:items-center sm:justify-between sm:gap-4">
          <div class="min-w-0">
            <p class="truncate text-sm font-medium text-text" data-part="card-name">{{ card.name }}</p>
            <p class="text-xs text-text-muted">{{ itemsText(card.itemCount) }}</p>
          </div>
          <BaseSelect
            v-if="responsibles"
            class="sm:w-72"
            :label="`Responsável do grupo ${card.name}`"
            :model-value="chosen[card.id] ?? null"
            :options="options"
            @update:model-value="choose(card.id, $event as string | null)"
          />
          <span v-else data-part="card-self" class="text-sm font-semibold text-text">Você</span>
        </li>
      </ul>
      <p v-if="!responsibles" data-part="cards-note" class="text-xs text-text-muted">Você fica com todos os grupos. Só o administrador distribui os grupos.</p>
    </template>
    <p v-if="error" class="text-sm text-danger-text" role="alert" data-part="cards-error">{{ error }}</p>
  </section>
</template>
