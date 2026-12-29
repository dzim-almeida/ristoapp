<script setup lang="ts">
import { CircleAlert, Info } from '@lucide/vue'
import { computed } from 'vue'

import { BaseSkeleton } from '@/shared/components'

import { EXECUTION_ITEMS_MAX } from '../constants'
import type { NewCountFormOutput } from '../schemas/new-count-form.schema'
import type { SelectionPreview } from '../types'
import { ALL_ITEMS_EMPTY_MESSAGE } from '../utils'

const { preview, scope, chosenGroups = [], loading = false } = defineProps<{
  preview: SelectionPreview | null
  scope: NewCountFormOutput['scope']
  /** The item groups the user picked (id and name), to warn about the ones that became no card. */
  chosenGroups?: { id: string; name: string }[]
  loading?: boolean
}>()

const number = (n: number) => n.toLocaleString('pt-BR')
const plural = (n: number, one: string, many: string) => `${number(n)} ${n === 1 ? one : many}`

/** Nothing to count, or more than the limit: "Iniciar contagem" is off (frame 19). */
const problem = computed(() => {
  if (!preview) return null
  if (preview.item_count === 0) {
    return scope === 'all' ? ALL_ITEMS_EMPTY_MESSAGE : 'Nenhum insumo para contar na seleção. Escolha outro grupo ou insumo.'
  }
  if (preview.too_large) return `A seleção passa de ${number(EXECUTION_ITEMS_MAX)} insumos. Divida em mais de uma contagem.`
  return null
})

/** The complete count holds the CMV items (Stock-Count 37 §8.3); the partial one, the items chosen. */
const countLabel = computed(() => (!problem.value && scope === 'all' ? 'insumos do CMV' : 'insumos'))

const cards = computed(() => preview?.groups.length ?? 0)
/** A chosen item group with nothing to count makes no card (Stock-Count 52, decision 198). */
const leftOut = computed(() => {
  if (!preview || scope !== 'item_groups') return []
  const cardIds = new Set(preview.groups.map((group) => group.id))
  return chosenGroups.filter((group) => !cardIds.has(group.id)).map((group) => group.name)
})
const notes = computed(() => {
  if (!preview || problem.value) return []
  const list: { text: string; tone: 'info' | 'amber' }[] = []
  if (preview.closing && scope !== 'all') {
    list.push({ text: 'Esta seleção cobre todos os insumos do CMV: a contagem vai fechar o ciclo.', tone: 'info' })
  }
  if (leftOut.value.length > 0) {
    list.push({ text: `Sem insumo para contar, fica de fora: ${leftOut.value.join(', ')}.`, tone: 'amber' })
  }
  if (preview.skipped_inactive > 0) {
    list.push({ text: `${plural(preview.skipped_inactive, 'insumo inativo fica', 'insumos inativos ficam')} de fora.`, tone: 'amber' })
  }
  return list
})
</script>

<template>
  <section
    aria-labelledby="summary-title"
    :class="[
      'grid grid-cols-1 gap-5 rounded-2xl border bg-surface p-5 shadow-field md:grid-cols-[auto_1fr_1fr] md:divide-x md:divide-divider',
      problem ? 'border-danger-border' : 'border-border/90',
    ]"
  >
    <div class="flex flex-col gap-1 md:pr-6">
      <h2 id="summary-title" class="text-2xs font-semibold tracking-wide text-text-muted uppercase">Resumo da contagem</h2>
      <BaseSkeleton v-if="loading && !preview" width="w-24" height="h-10" />
      <p v-else class="flex items-baseline gap-2" aria-live="polite">
        <span data-part="count" :class="['text-4xl font-bold', problem ? 'text-danger-text' : 'text-text']">{{ number(preview?.item_count ?? 0) }}</span>
        <span class="text-sm text-text-muted">{{ countLabel }}</span>
      </p>
      <p v-if="!problem && preview" data-part="card-count" class="text-sm text-text-muted">{{ plural(cards, 'cartão', 'cartões') }}</p>
      <p v-if="problem" data-part="problem" class="flex items-start gap-1.5 text-sm text-danger-text" role="alert">
        <CircleAlert class="mt-0.5 size-4 shrink-0" aria-hidden="true" />{{ problem }}
      </p>
    </div>

    <div v-if="scope === 'item_groups' && preview && preview.groups.length > 0" class="flex flex-col gap-2 md:px-6">
      <h3 class="text-2xs font-semibold tracking-wide text-text-muted uppercase">Por cartão</h3>
      <ul class="flex flex-col gap-1.5 text-sm" data-part="by-group">
        <li v-for="group in preview.groups" :key="group.id" class="flex justify-between gap-3">
          <span class="text-text-body">{{ group.name }}</span>
          <span class="font-semibold whitespace-nowrap text-text">{{ plural(group.item_count, 'insumo', 'insumos') }}</span>
        </li>
      </ul>
    </div>
    <div v-else class="hidden md:block" aria-hidden="true" />

    <div class="flex flex-col gap-2 md:pl-6">
      <h3 class="text-2xs font-semibold tracking-wide text-text-muted uppercase">Avisos</h3>
      <ul class="flex flex-col gap-2 text-sm" data-part="notes">
        <li v-for="note in notes" :key="note.text" class="flex items-start gap-2" :class="note.tone === 'info' ? 'text-info' : 'text-amber'">
          <component :is="note.tone === 'info' ? Info : CircleAlert" class="mt-0.5 size-4 shrink-0" aria-hidden="true" />
          <span class="text-text-body">{{ note.text }}</span>
        </li>
        <li class="text-xs text-text-muted">Limite de {{ number(EXECUTION_ITEMS_MAX) }} insumos por contagem.</li>
      </ul>
    </div>
  </section>
</template>
