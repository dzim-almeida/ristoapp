<script setup lang="ts">
import { ChevronDown, ChevronUp, Sparkles } from '@lucide/vue'
import { computed, ref } from 'vue'

import { toApiError } from '@/shared/api/errors'
import { BaseAlert, BaseBadge, BaseButton, BaseSkeleton } from '@/shared/components'

import { useRecommendations } from '../composables/useRecommendations'
import { RECOMMENDATION_COLUMNS, RECOMMENDATIONS_COLLAPSED } from '../constants'
import { PURCHASE_ITEMS_MAX } from '../schemas/purchase.schema'
import type { DraftLine } from '../types'
import { lineFromRecommendation, visibleRecommendations } from '../utils'
import RecommendationRow from './RecommendationRow.vue'

const { lineItemIds, phone = false } = defineProps<{ lineItemIds: string[]; phone?: boolean }>()

const emit = defineEmits<{ include: [line: DraftLine] }>()

const query = useRecommendations()
const expanded = ref(false)

const data = computed(() => query.data.value)
const visible = computed(() => visibleRecommendations(data.value?.items ?? [], lineItemIds))
const shown = computed(() => (expanded.value ? visible.value : visible.value.slice(0, RECOMMENDATIONS_COLLAPSED)))
const canExpand = computed(() => visible.value.length > RECOMMENDATIONS_COLLAPSED)
const atLimit = computed(() => lineItemIds.length >= PURCHASE_ITEMS_MAX)
const hasBase = computed(() => data.value?.consumption_base === 'ready')
const capped = computed(() => (data.value?.total ?? 0) > (data.value?.items.length ?? 0))
const errorMessage = computed(() => (query.error.value ? toApiError(query.error.value).message : ''))
</script>

<template>
  <section class="rounded-2xl border border-primary-soft-border bg-primary-soft/40 p-5" aria-labelledby="recommendations-title">
    <header class="flex flex-wrap items-center gap-3">
      <Sparkles class="size-5 text-primary" aria-hidden="true" />
      <h2 id="recommendations-title" class="text-base font-semibold text-primary">Sugestão de Compras</h2>
      <BaseBadge v-if="data && hasBase" tone="brand">{{ visible.length }}</BaseBadge>
      <BaseButton
        v-if="canExpand"
        class="ml-auto"
        variant="ghost"
        size="sm"
        :trailing-icon="expanded ? ChevronUp : ChevronDown"
        :aria-expanded="expanded"
        @click="expanded = !expanded"
      >
        {{ expanded ? 'Mostrar menos' : `Ver todas as ${visible.length}` }}
      </BaseButton>
    </header>

    <div class="mt-4">
      <div v-if="query.isPending.value" class="flex flex-col gap-2" aria-busy="true">
        <BaseSkeleton v-for="index in 3" :key="index" class="h-16 w-full rounded-xl" />
      </div>
      <BaseAlert v-else-if="query.isError.value" tone="danger" live>
        <div class="flex flex-wrap items-center gap-3">
          <span>{{ errorMessage }}</span>
          <BaseButton variant="secondary" size="sm" @click="query.refetch()">Tentar novamente</BaseButton>
        </div>
      </BaseAlert>
      <p v-else-if="!hasBase" class="text-sm text-text-body">As sugestões aparecem depois de duas contagens validadas do estoque.</p>
      <p v-else-if="(data?.items.length ?? 0) === 0" class="text-sm text-text-body">Nenhum insumo precisa de compra agora.</p>
      <p v-else-if="visible.length === 0" class="text-sm text-text-body">Todas as sugestões já estão na compra.</p>
      <template v-else>
        <!-- The names of the columns, once, over the rows; on a phone each value carries its own name -->
        <div
          v-if="!phone"
          class="mb-2 grid gap-4 px-4 text-2xs font-semibold tracking-wider text-text-muted uppercase"
          :class="RECOMMENDATION_COLUMNS"
          data-part="columns"
          aria-hidden="true"
        >
          <span>Insumo</span>
          <span class="text-right">Estoque</span>
          <span class="text-right">Uso médio</span>
          <span>Previsão</span>
          <span />
        </div>
        <ul class="flex flex-col gap-2" aria-label="Sugestões de compra">
          <RecommendationRow
            v-for="rec in shown"
            :key="rec.item.id"
            :recommendation="rec"
            :generated-at="data!.generated_at"
            :phone="phone"
            :disabled="atLimit"
            @include="emit('include', lineFromRecommendation(rec))"
          />
        </ul>
        <p v-if="atLimit" class="mt-2 text-xs text-text-muted">Limite de 100 insumos por compra.</p>
        <p v-if="capped" class="mt-2 text-xs text-text-muted">Mostrando as {{ data!.items.length }} que acabam primeiro.</p>
      </template>
    </div>
  </section>
</template>
