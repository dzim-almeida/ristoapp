<script setup lang="ts">
import { Info } from '@lucide/vue'
import { computed } from 'vue'

import { BaseAlert } from '@/shared/components'

import type { Preview, PreviewWarning } from '../types'
import { joinNames } from '../utils'
import OverlapNotice from './OverlapNotice.vue'

const { preview } = defineProps<{ preview: Preview }>()

const dayMonth = (iso: string) => {
  const moment = new Date(iso)
  return `${String(moment.getDate()).padStart(2, '0')}/${String(moment.getMonth() + 1).padStart(2, '0')}`
}

const namesOf = (code: PreviewWarning['code']) => preview.warnings.filter((warning) => warning.code === code).map((warning) => warning.name)
const recipes = computed(() => namesOf('RECIPE_INACTIVE'))
const inactiveItems = computed(() => namesOf('ITEM_INACTIVE'))
const notResale = computed(() => namesOf('ITEM_NOT_RESALE'))
const hasWarnings = computed(() => preview.warnings.length > 0)
// The frame K02: the sales only compare, so an inactive recipe "counts" (Sales 21)
const recipesText = computed(() =>
  recipes.value.length === 1
    ? `Fichas inativas: 1 prato usa ficha inativa e conta mesmo assim (${recipes.value[0]}).`
    : `Fichas inativas: ${recipes.value.length} pratos usam ficha inativa e contam mesmo assim (${joinNames(recipes.value)}).`,
)
</script>

<template>
  <div v-if="preview.overlaps.length || preview.reversed_postings.length || hasWarnings" class="flex flex-col gap-4">
    <!-- Only warnings: the admin decides (decisions 12, 23 and 24) -->
    <OverlapNotice :period="preview.period" :overlaps="preview.overlaps" consequence />
    <BaseAlert v-for="reversed in preview.reversed_postings" :key="reversed.posting_id" tone="warning" data-part="reversed">
      Este arquivo já foi lançado em {{ dayMonth(reversed.confirmed_at) }} e cancelado em {{ dayMonth(reversed.reversed_at) }}.
    </BaseAlert>
    <BaseAlert v-if="hasWarnings" tone="neutral" :icon="Info" data-part="inactive">
      <p v-if="recipes.length">{{ recipesText }} Inativar a ficha não desfaz uma venda que aconteceu.</p>
      <p v-if="inactiveItems.length">Itens de revenda inativos contam mesmo assim: {{ joinNames(inactiveItems) }}.</p>
      <p v-if="notResale.length">Itens que deixaram de ser de revenda contam mesmo assim: {{ joinNames(notResale) }}.</p>
    </BaseAlert>
  </div>
</template>
