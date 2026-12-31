<script setup lang="ts">
import { Ban, ExternalLink } from '@lucide/vue'
import { computed, inject } from 'vue'
import { RouterLink, routerKey } from 'vue-router'

import { BaseBadge, type BadgeTone } from '@/shared/components'

import { RECIPE_ROUTE_NAME } from '../constants'
import type { PairingProduct } from '../types'
import WholeText from './WholeText.vue'

// The "Sugestão do sistema" column (Sales 19): where it points, how sure and why. "Aceitar" is
// the primary action of the row, in the actions column
const { product } = defineProps<{ product: PairingProduct }>()

// The sheet opens in another tab, and only where its route exists (Sales 36 §5)
const router = inject(routerKey, null)
const recipeRoute = computed(() =>
  product.inactive_recipe && router?.hasRoute(RECIPE_ROUTE_NAME)
    ? { name: RECIPE_ROUTE_NAME, params: { recipeId: product.inactive_recipe.id } }
    : null,
)

type Suggestion = NonNullable<PairingProduct['suggestion']>

/** Why the system suggests it (Sales 19 D3): the reason code of the server and the confidence. */
function reasonOf(suggestion: Suggestion): string {
  if (suggestion.reason === 'PLACEHOLDER_PRICE') return 'Opção de R$ 0,01: costuma ser marcador do caixa.'
  if (suggestion.reason === 'PLACEHOLDER_NAME') return 'Nome entre parênteses: costuma ser marcador do caixa.'
  if (suggestion.confidence === 'review') return 'Nome parecido: confira antes de aceitar.'
  if (suggestion.kind === 'resale_item') {
    return suggestion.reason === 'SAME_NAME' ? 'Mesmo nome do item de revenda.' : 'Nome quase igual ao do item de revenda.'
  }
  return suggestion.reason === 'SAME_NAME' ? 'Mesmo nome da ficha.' : 'Nome quase igual ao da ficha.'
}

const view = computed<{ target: string; ignore: boolean; badge: string; tone: BadgeTone; reason: string } | null>(() => {
  const suggestion = product.suggestion
  if (!suggestion) return null
  if (suggestion.kind === 'ignore') return { target: 'Ignorar o produto', ignore: true, badge: 'Sugere ignorar', tone: 'neutral', reason: reasonOf(suggestion) }
  const { recipe, item } = suggestion
  const target =
    suggestion.kind === 'resale_item' ? `Revenda · ${item?.name ?? ''}` : recipe ? `Ficha · ${recipe.name} · ${recipe.code}` : 'Ficha'
  return {
    target,
    ignore: false,
    badge: suggestion.confidence === 'high' ? 'Alta confiança' : 'Revisar',
    tone: suggestion.confidence === 'high' ? 'success' : 'amber',
    reason: reasonOf(suggestion),
  }
})
</script>

<template>
  <div class="flex flex-col items-start gap-1">
    <div v-if="view" data-part="suggestion" class="flex flex-col items-start gap-1">
      <span data-part="suggestion-target" class="flex items-center gap-1.5 text-sm font-medium text-text">
        <Ban v-if="view.ignore" class="size-3.5 shrink-0 text-text-body" aria-hidden="true" /><WholeText :text="view.target" />
      </span>
      <BaseBadge data-part="suggestion-confidence" :tone="view.tone" shape="pill" size="sm" uppercase dot>{{ view.badge }}</BaseBadge>
      <span data-part="suggestion-reason" class="text-xs text-text-muted">{{ view.reason }}</span>
    </div>
    <span v-else-if="!product.inactive_recipe" class="text-xs text-text-muted">Sem sugestão</span>
    <!-- Why there is no better suggestion (decision 253) -->
    <p v-if="product.inactive_recipe" data-part="inactive-recipe" class="text-xs text-text-body">
      A ficha {{ product.inactive_recipe.name }} está inativa.
      <RouterLink
        v-if="recipeRoute"
        :to="recipeRoute"
        target="_blank"
        rel="noopener"
        class="inline-flex items-center gap-1 rounded-sm font-semibold text-primary underline underline-offset-2 hover:text-primary-hover focus-visible:ring-4 focus-visible:ring-focus-ring focus-visible:outline-none"
      >
        Abrir ficha<ExternalLink class="size-3 shrink-0" aria-hidden="true" /><span class="sr-only">(abre em nova aba)</span>
      </RouterLink>
    </p>
  </div>
</template>
