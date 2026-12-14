<script setup lang="ts">
import { Calculator, Info, TriangleAlert } from '@lucide/vue'
import { RouterLink } from 'vue-router'

import { BaseAlert } from '@/shared/components'

import { ITEM_GROUPS_PATH, NO_CMV_GROUPS_MESSAGE } from '../constants'

const {
  count,
  tooLarge = false,
  noCmvGroups = false,
  loading = false,
  tooLargeText = '',
  waitingText = '',
} = defineProps<{
  /** How many items the complete count holds today; null while unknown. */
  count: number | null
  /** More than the limit: the text of the screen replaces the total. */
  tooLarge?: boolean
  /** No item group counts in the CMV (the server refused it, or the preview came empty). */
  noCmvGroups?: boolean
  loading?: boolean
  tooLargeText?: string
  /** Shown instead of "Calculando…" when nothing is being calculated (e.g. the schedule is incomplete). */
  waitingText?: string
}>()

const number = (n: number) => n.toLocaleString('pt-BR')
</script>

<template>
  <!-- No group counts in the CMV: the count cannot start (Stock-Count 35, L3) -->
  <BaseAlert v-if="noCmvGroups" tone="warning" title="Nenhum grupo conta no CMV" :icon="TriangleAlert" live>
    {{ NO_CMV_GROUPS_MESSAGE }}
    <RouterLink :to="ITEM_GROUPS_PATH" class="font-semibold underline">Ver grupos de insumo</RouterLink>
  </BaseAlert>

  <BaseAlert v-else-if="tooLarge" tone="neutral" :icon="Info">{{ tooLargeText }}</BaseAlert>

  <BaseAlert v-else tone="info" title="Entram só os grupos que contam no CMV" :icon="Calculator" live>
    A contagem traz os insumos dos grupos de insumo com "Conta no CMV" marcado: os ativos e os inativos que ainda têm saldo.
    <span v-if="count !== null">{{ number(count) }} {{ count === 1 ? 'insumo' : 'insumos' }} hoje.</span>
    <span v-else-if="loading">Calculando…</span>
    <span v-else-if="waitingText">{{ waitingText }}</span>
    <RouterLink :to="ITEM_GROUPS_PATH" class="ml-1 font-semibold underline">Ver grupos de insumo</RouterLink>
  </BaseAlert>
</template>
