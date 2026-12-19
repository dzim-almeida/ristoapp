<script setup lang="ts">
import { ArrowLeft, SearchX } from '@lucide/vue'
import { computed, onMounted } from 'vue'
import { RouterLink, useRouter } from 'vue-router'

import { toApiError } from '@/shared/api/errors'
import { BaseAlert, BaseButton, BaseCard, BaseEmptyState, BaseSkeleton } from '@/shared/components'

import PurchaseListHeader from '../components/PurchaseListHeader.vue'
import PurchaseListItemsTable from '../components/PurchaseListItemsTable.vue'
import PurchaseListSummaryCard from '../components/PurchaseListSummaryCard.vue'
import { useNotice } from '../composables/useNotice'
import { usePurchaseList } from '../composables/usePurchaseList'
import { PURCHASE_LISTS_ROUTE_NAME } from '../route'

const props = defineProps<{ listId: string }>()

const router = useRouter()
const listId = computed(() => props.listId)
const { query, notFound } = usePurchaseList(listId)
const { notice, noticeTone, announce } = useNotice()

// Coming from the edit form (Purchasing 16): the notice shows once, and the state is cleared
onMounted(() => {
  const message = history.state?.notice
  if (typeof message === 'string') {
    announce(message)
    history.replaceState({ ...history.state, notice: undefined }, '')
  }
})

const list = computed(() => query.data.value ?? null)
const loadFailed = computed(() => query.isError.value && !notFound.value)
const loadMessage = computed(() => (query.error.value ? toApiError(query.error.value).message : ''))
const loading = computed(() => !list.value && !query.isError.value)

function backToLists(): void {
  void router.push({ name: PURCHASE_LISTS_ROUTE_NAME })
}
</script>

<template>
  <section class="flex flex-col gap-6" aria-labelledby="purchase-list-title">
    <div v-if="notice" class="pointer-events-none fixed inset-x-4 bottom-4 z-50 mx-auto max-w-md">
      <BaseAlert class="pointer-events-auto shadow-popover" :tone="noticeTone" live>{{ notice }}</BaseAlert>
    </div>

    <template v-if="list">
      <PurchaseListHeader :list="list" />
      <PurchaseListSummaryCard :list="list" />
      <BaseCard>
        <PurchaseListItemsTable :items="list.items" />
      </BaseCard>
    </template>

    <template v-else>
      <header class="flex flex-col gap-3 border-b border-border/80 pb-5">
        <div>
          <RouterLink v-slot="{ navigate }" :to="{ name: PURCHASE_LISTS_ROUTE_NAME }" custom>
            <BaseButton variant="secondary" size="sm" :leading-icon="ArrowLeft" @click="navigate">Voltar para Listas de compra</BaseButton>
          </RouterLink>
        </div>
        <h1 id="purchase-list-title" class="text-2xl font-bold tracking-tight text-text">Lista de compra</h1>
      </header>

      <BaseEmptyState
        v-if="notFound"
        :icon="SearchX"
        title="Lista de compra não encontrada"
        description="Ela pode ter sido excluída ou não pertencer a esta empresa."
        as="h2"
      >
        <template #actions><BaseButton variant="secondary" @click="backToLists">Voltar para Listas de compra</BaseButton></template>
      </BaseEmptyState>
      <BaseAlert v-else-if="loadFailed" tone="danger" live>
        <div class="flex flex-wrap items-center gap-3">
          <span>{{ loadMessage }}</span>
          <BaseButton variant="secondary" size="sm" @click="query.refetch()">Tentar novamente</BaseButton>
        </div>
      </BaseAlert>
      <div v-else-if="loading" class="flex flex-col gap-4" aria-busy="true">
        <BaseSkeleton shape="block" height="h-24" />
        <BaseSkeleton shape="block" height="h-24" />
        <BaseSkeleton v-for="index in 5" :key="index" shape="block" height="h-12" />
      </div>
    </template>
  </section>
</template>
