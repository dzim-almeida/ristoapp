<script setup lang="ts">
import { CircleCheck } from '@lucide/vue'
import { computed, onMounted, ref, useTemplateRef } from 'vue'
import { RouterLink, type RouteLocationRaw } from 'vue-router'

import { BaseButton, BaseIconTile } from '@/shared/components'

import { IMPORT_LIST_LIMIT, INVENTORY_ITEM_ROUTE_NAME, INVENTORY_OVERVIEW_ROUTE_NAME } from '../constants'
import { RECIPES_OVERVIEW_ROUTE_NAME } from '../route'
import type { ImportRecipe, RecipeImportResult } from '../types'
import { focusLine, joinNames, productionsCount, recipesByType, recipesCount } from '../utils'
import NewTabLink from './NewTabLink.vue'

const { result, withError, unmarked } = defineProps<{
  result: RecipeImportResult
  /** Recipes of the preview that couldn't enter. */
  withError: ImportRecipe[]
  /** Recipes that could enter and the person left out. */
  unmarked: ImportRecipe[]
}>()
const emit = defineEmits<{ again: [] }>()

const title = useTemplateRef<HTMLElement>('title')
onMounted(() => title.value?.focus())

const total = computed(() => result.productions_created + result.dishes_created)
const one = computed(() => total.value === 1)

interface Point {
  key: string
  title: string
  text: string
  link?: { label: string; to: RouteLocationRaw }
}
const itemLink = (label: string, itemId: string) => ({ label, to: { name: INVENTORY_ITEM_ROUTE_NAME, params: { itemId } } })

const LIMITS_TEXT = 'Sem os limites, o RistoApp não avisa quando a produção está acabando.'
/** From this number on, one line for all, with the list of the stock instead of a tab for each. */
const LIMITS_TOGETHER = 3
const limits = computed<Point[]>(() => {
  const items = result.pending_limits
  if (items.length >= LIMITS_TOGETHER) {
    const both = items.every((item) => item.missing_min && item.missing_max)
    return [{
      key: 'limits',
      title: `${productionsCount(items.length)} estão sem estoque mínimo ${both ? 'e' : 'ou'} máximo`,
      text: LIMITS_TEXT,
      link: { label: 'Definir limites', to: { name: INVENTORY_OVERVIEW_ROUTE_NAME, query: { nivel: 'pending_limits' } } },
    }]
  }
  return items.map((item) => ({
    key: `limits-${item.item_id}`,
    title: `${item.name} está sem estoque ${item.missing_min && item.missing_max ? 'mínimo e máximo' : item.missing_min ? 'mínimo' : 'máximo'}`,
    text: LIMITS_TEXT,
    link: itemLink('Definir limites', item.item_id),
  }))
})
const costs = computed<Point[]>(() =>
  result.pending_costs.map((item) => ({
    key: `cost-${item.item_id}`,
    title: `${item.name} está sem custo`,
    text: `O custo de ${joinNames(item.recipes)} fica incompleto até a primeira entrada com valor.`,
    link: itemLink('Abrir insumo', item.item_id),
  })),
)
const names = (recipes: ImportRecipe[]) => joinNames(recipes.map((recipe) => recipe.name))
const leftOut = computed<Point[]>(() => [
  ...(withError.length
    ? [{
        key: 'errors',
        title: withError.length === 1 ? '1 ficha com erro ficou de fora' : `${withError.length} fichas com erro ficaram de fora`,
        text: `${names(withError)}. Corrija a planilha e envie de novo: as já cadastradas são ignoradas.`,
      }]
    : []),
  ...(unmarked.length
    ? [{
        key: 'unmarked',
        title: unmarked.length === 1 ? '1 ficha desmarcada ficou de fora' : `${unmarked.length} fichas desmarcadas ficaram de fora`,
        text: `${names(unmarked)}. Envie o arquivo de novo para cadastrar.`,
      }]
    : []),
])

const showAll = ref(false)
const list = useTemplateRef<HTMLElement>('list')
const points = computed(() => [...limits.value, ...(showAll.value ? costs.value : costs.value.slice(0, IMPORT_LIST_LIMIT))])
function showCosts(): void {
  const index = points.value.length
  showAll.value = true
  void focusLine(list.value, index)
}
const hasPoints = computed(() => limits.value.length + costs.value.length + leftOut.value.length > 0)
</script>

<template>
  <div class="flex flex-col gap-6">
    <section class="flex flex-col gap-4 rounded-2xl border border-border bg-surface p-4 sm:p-6 lg:flex-row lg:items-center lg:justify-between">
      <div class="flex min-w-0 items-start gap-4">
        <BaseIconTile :icon="CircleCheck" tone="success" look="soft" />
        <div class="min-w-0">
          <h2 ref="title" tabindex="-1" class="font-heading text-lg font-bold text-text outline-none">
            {{ recipesCount(total) }} {{ one ? 'cadastrada' : 'cadastradas' }}
          </h2>
          <p class="text-sm text-text-body">
            {{ recipesByType(result.productions_created, result.dishes_created) }} já {{ one ? 'está' : 'estão' }} em Fichas Técnicas.
          </p>
        </div>
      </div>
      <div class="flex flex-col-reverse gap-3 sm:flex-row">
        <BaseButton variant="secondary" @click="emit('again')">Importar outro arquivo</BaseButton>
        <RouterLink v-slot="{ navigate }" :to="{ name: RECIPES_OVERVIEW_ROUTE_NAME }" custom>
          <BaseButton @click="navigate">Ver fichas técnicas</BaseButton>
        </RouterLink>
      </div>
    </section>

    <section v-if="hasPoints" aria-labelledby="import-pending-title" data-part="pending" class="rounded-2xl border border-border bg-surface">
      <div class="p-4 sm:px-6 sm:py-5">
        <h2 id="import-pending-title" class="text-sm font-bold text-text">O que falta completar</h2>
        <p class="mt-1 text-xs text-text-muted">As fichas já valem. Estes pontos deixam o estoque e o custo certos.</p>
      </div>
      <ul ref="list">
        <li
          v-for="point in points"
          :key="point.key"
          tabindex="-1"
          class="flex flex-col gap-2 border-t border-divider px-4 py-4 outline-none sm:flex-row sm:items-center sm:justify-between sm:gap-6 sm:px-6"
        >
          <div class="min-w-0">
            <p class="text-sm font-semibold text-text">{{ point.title }}</p>
            <p class="mt-0.5 text-sm text-text-body">{{ point.text }}</p>
          </div>
          <NewTabLink v-if="point.link" :to="point.link.to" class="shrink-0">{{ point.link.label }}</NewTabLink>
        </li>
        <li v-if="!showAll && costs.length > IMPORT_LIST_LIMIT" class="border-t border-divider px-4 py-2 sm:px-6">
          <BaseButton variant="ghost" size="sm" @click="showCosts">Ver todos ({{ costs.length }})</BaseButton>
        </li>
        <li v-for="point in leftOut" :key="point.key" class="border-t border-divider px-4 py-4 sm:px-6">
          <p class="text-sm font-semibold text-text">{{ point.title }}</p>
          <p class="mt-0.5 text-sm text-text-body">{{ point.text }}</p>
        </li>
      </ul>
    </section>
  </div>
</template>
