<script setup lang="ts">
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
const recipesText = computed(() =>
  recipes.value.length === 1
    ? `1 prato usa ficha inativa e baixa mesmo assim: ${recipes.value[0]}.`
    : `${recipes.value.length} pratos usam ficha inativa e baixam mesmo assim: ${joinNames(recipes.value)}.`,
)
</script>

<template>
  <div v-if="preview.overlaps.length || preview.reversed_postings.length || hasWarnings" class="flex flex-col gap-4">
    <!-- Only warnings: the admin decides (decisions 12, 23 and 24) -->
    <OverlapNotice :period="preview.period" :overlaps="preview.overlaps" />
    <BaseAlert v-for="reversed in preview.reversed_postings" :key="reversed.posting_id" tone="warning" data-part="reversed">
      Este arquivo já foi lançado em {{ dayMonth(reversed.confirmed_at) }} e estornado em {{ dayMonth(reversed.reversed_at) }}.
    </BaseAlert>
    <BaseAlert v-if="hasWarnings" tone="warning" title="Fichas inativas" data-part="inactive">
      <p v-if="recipes.length">{{ recipesText }} Inativar a ficha não desfaz uma venda que já aconteceu.</p>
      <p v-if="inactiveItems.length">Itens de revenda inativos baixam mesmo assim: {{ joinNames(inactiveItems) }}.</p>
      <p v-if="notResale.length">Itens que deixaram de ser de revenda baixam mesmo assim: {{ joinNames(notResale) }}.</p>
    </BaseAlert>
  </div>
</template>
