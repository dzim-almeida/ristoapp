<script setup lang="ts">
import { ArrowLeft } from '@lucide/vue'
import { computed, ref } from 'vue'
import { RouterLink, useRoute, useRouter } from 'vue-router'

import { toApiError } from '@/shared/api/errors'
import { BaseAlert, BaseButton, BaseEmptyState, BaseSkeleton } from '@/shared/components'

import BelowMinimumTable from '../components/BelowMinimumTable.vue'
import PostingHeader from '../components/PostingHeader.vue'
import PostingItemsTable from '../components/PostingItemsTable.vue'
import PostingResultCards from '../components/PostingResultCards.vue'
import ReversePostingDialog from '../components/ReversePostingDialog.vue'
import ShortfallsNotice from '../components/ShortfallsNotice.vue'
import { usePosting } from '../composables/usePosting'
import { POSTING_FAILED, POSTING_GONE, SALES_ROUTE_NAME } from '../constants'
import { formatDateAt } from '../utils'

const route = useRoute()
const router = useRouter()
const postingId = computed(() => String(route.params.postingId ?? ''))
const query = usePosting(postingId)
const posting = computed(() => query.data.value ?? null)

// The confirmation hands over the code once (§9.8): a reload does not show it again
const routerState = router.options.history.state
const confirmedCode = ref<string | null>(typeof routerState?.confirmed === 'string' ? routerState.confirmed : null)
if (confirmedCode.value) router.options.history.replace(router.currentRoute.value.fullPath, { ...routerState, confirmed: null })

const errorText = computed(() => {
  if (!query.isError.value) return null
  return toApiError(query.error.value).code === 'POSTING_NOT_FOUND' ? POSTING_GONE : POSTING_FAILED
})
const notFound = computed(() => errorText.value === POSTING_GONE)
const belowMinimum = computed(() => {
  const data = posting.value
  if (!data) return []
  const ids = new Set(data.below_minimum)
  return data.items.filter((item) => ids.has(item.item_id))
})
// --- reversal (Sales 15) -------------------------------------------------------------------------------
const reversing = ref(false)
const notice = ref<{ tone: 'success' | 'warning'; text: string } | null>(null)

function onReversed(reversed: { code: string }): void {
  confirmedCode.value = null
  notice.value = { tone: 'success', text: `Lançamento ${reversed.code} estornado.` }
}

// The reversal already reloaded ['sales'] (useReversePosting): the posting is read again
function onGone(text: string): void {
  notice.value = { tone: 'warning', text }
}

// The title exists only with the posting: before it (loading, error) the section has a name of its own
const reversalText = computed(() => {
  const reversal = posting.value?.reversal
  if (!reversal) return null
  // The justification may already end the sentence (V10): no double period
  const reason = /[.!?…]$/.test(reversal.reason) ? reversal.reason : `${reversal.reason}.`
  return `Estornado em ${formatDateAt(reversal.reversed_at)} por ${reversal.reversed_by_name}. Justificativa: ${reason}`
})
</script>

<template>
  <section
    :aria-labelledby="posting && !errorText ? 'posting-title' : undefined"
    :aria-label="posting && !errorText ? undefined : 'Lançamento'"
    class="flex flex-col gap-6"
  >
    <div>
      <RouterLink v-slot="{ navigate }" :to="{ name: SALES_ROUTE_NAME }" custom>
        <BaseButton variant="secondary" size="sm" :leading-icon="ArrowLeft" @click="navigate">Voltar para Vendas</BaseButton>
      </RouterLink>
    </div>

    <BaseEmptyState v-if="errorText" :title="errorText" as="h1" data-part="posting-error">
      <template #actions>
        <RouterLink v-if="notFound" v-slot="{ navigate }" :to="{ name: SALES_ROUTE_NAME }" custom>
          <BaseButton variant="secondary" @click="navigate">Voltar para Vendas</BaseButton>
        </RouterLink>
        <BaseButton v-else variant="secondary" @click="query.refetch()">Tentar novamente</BaseButton>
      </template>
    </BaseEmptyState>

    <template v-else-if="posting">
      <PostingHeader :posting="posting" can-reverse @reverse="reversing = true" />
      <BaseAlert v-if="notice" :tone="notice.tone" live data-part="notice">{{ notice.text }}</BaseAlert>
      <BaseAlert v-if="confirmedCode" tone="success" live data-part="confirmed">Lançamento {{ confirmedCode }} confirmado.</BaseAlert>
      <BaseAlert v-if="reversalText" tone="warning" data-part="reversed">{{ reversalText }}</BaseAlert>
      <!-- The open shortfalls of this posting and their action in sight (user review 2026-11-23) -->
      <ShortfallsNotice v-if="posting.status === 'confirmed'" :items="posting.shortfalls_pending" />
      <PostingResultCards :posting="posting" />
      <BelowMinimumTable v-if="belowMinimum.length" :items="belowMinimum" />
      <PostingItemsTable :items="posting.items" />
      <ReversePostingDialog v-model:open="reversing" :posting="posting" @reversed="onReversed" @gone="onGone" />
    </template>

    <div v-else role="status" aria-label="Carregando o lançamento" class="flex flex-col gap-4">
      <BaseSkeleton width="w-80" height="h-9" />
      <BaseSkeleton width="w-full" height="h-28" />
    </div>
  </section>
</template>
