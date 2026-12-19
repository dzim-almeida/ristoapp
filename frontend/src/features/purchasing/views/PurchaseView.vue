<script setup lang="ts">
import { ArrowLeft, SearchX } from '@lucide/vue'
import { computed, useTemplateRef } from 'vue'
import { RouterLink, useRoute, useRouter } from 'vue-router'
import { z } from 'zod'

import { toApiError } from '@/shared/api/errors'
import { BaseAlert, BaseButton, BaseEmptyState, BaseSkeleton } from '@/shared/components'

import PurchaseDraftEditor from '../components/PurchaseDraftEditor.vue'
import PurchaseReceive from '../components/PurchaseReceive.vue'
import { useNotice } from '../composables/useNotice'
import { usePurchase } from '../composables/usePurchase'
import { usePurchaseList } from '../composables/usePurchaseList'
import { LIST_ITEMS_LEFT_OUT } from '../constants'
import { PURCHASE_LISTS_ROUTE_NAME, PURCHASE_NEW_ROUTE_NAME, PURCHASES_LIST_ROUTE_NAME } from '../route'
import { draftFromList } from '../utils'

const props = defineProps<{ purchaseId?: string }>()

const router = useRouter()
const route = useRoute()
const purchaseId = computed(() => props.purchaseId)
const { query, notFound } = usePurchase(purchaseId)
const { notice, noticeTone, announce } = useNotice()
const editor = useTemplateRef<InstanceType<typeof PurchaseDraftEditor>>('editor')

const purchase = computed(() => query.data.value ?? null)
const isNew = computed(() => !props.purchaseId)
const loadFailed = computed(() => query.isError.value && !notFound.value)
const loadMessage = computed(() => (query.error.value ? toApiError(query.error.value).message : ''))
const loading = computed(() => (!isNew.value && !purchase.value && !query.isError.value) || listLoading.value)

// --- a purchase made from a list: `/compras/nova?lista={id}` (Purchasing 17 §9.1) ---------------------
const listId = computed(() => {
  const raw = Array.isArray(route.query.lista) ? route.query.lista[0] : route.query.lista
  return !props.purchaseId && z.uuid().safeParse(raw).success ? (raw as string) : undefined
})
const { query: listQuery, notFound: listNotFound } = usePurchaseList(listId)
const fromList = computed(() => (listId.value && listQuery.data.value ? draftFromList(listQuery.data.value) : null))
const sourceList = computed(() => (fromList.value && listQuery.data.value ? { id: listQuery.data.value.id, name: listQuery.data.value.name } : null))
const listLoading = computed(() => Boolean(listId.value) && !listQuery.data.value && !listQuery.isError.value)
const listFailed = computed(() => Boolean(listId.value) && listQuery.isError.value && !listNotFound.value)
const listMissing = computed(() => Boolean(listId.value) && listNotFound.value)
const leftOutText = computed(() => (fromList.value && fromList.value.leftOut > 0 ? LIST_ITEMS_LEFT_OUT(fromList.value.leftOut) : null))
const listMessage = computed(() => (listQuery.error.value ? toApiError(listQuery.error.value).message : ''))

function blankPurchase(): void {
  void router.replace({ name: PURCHASE_NEW_ROUTE_NAME })
}

function backToLists(): void {
  void router.push({ name: PURCHASE_LISTS_ROUTE_NAME })
}

const showsDraft = computed(() => isNew.value || purchase.value?.status === 'draft')
const showsReceive = computed(() => !isNew.value && purchase.value !== null && purchase.value.status !== 'draft' && !notFound.value)

function backToList(): void {
  void router.push({ name: PURCHASES_LIST_ROUTE_NAME })
}

/** "Recarregar e descartar minhas alterações": the server's draft replaces what was typed. */
async function reload(): Promise<void> {
  const result = await query.refetch()
  if (result.data) editor.value?.reseed(result.data)
}
</script>

<template>
  <div>
    <!-- Floats over the bottom of the screen; it clears itself after a few seconds (useNotice) -->
    <div v-if="notice" class="pointer-events-none fixed inset-x-4 bottom-4 z-50 mx-auto max-w-md">
      <BaseAlert class="pointer-events-auto shadow-popover" :tone="noticeTone" live>{{ notice }}</BaseAlert>
    </div>

    <BaseAlert v-if="leftOutText && showsDraft && !loading" tone="info" class="mx-auto mb-6 max-w-5xl">{{ leftOutText }}</BaseAlert>

    <PurchaseDraftEditor
      v-if="showsDraft && !loading && !listMissing && !listFailed"
      ref="editor"
      :purchase="purchase"
      :seed="fromList?.values ?? null"
      :source-list="sourceList"
      @notice="announce"
      @reload="reload"
    >
      <template #recommendations="slotProps"><slot name="recommendations" v-bind="slotProps" /></template>
    </PurchaseDraftEditor>

    <PurchaseReceive v-else-if="showsReceive && purchase" :purchase="purchase" @notice="announce" />

    <section v-else class="mx-auto flex max-w-5xl flex-col gap-6 pb-4" aria-labelledby="purchase-title">
      <header class="flex flex-col gap-3 border-b border-border/80 pb-5">
        <div>
          <RouterLink v-slot="{ navigate }" :to="{ name: PURCHASES_LIST_ROUTE_NAME }" custom>
            <BaseButton variant="secondary" size="sm" :leading-icon="ArrowLeft" @click="navigate">Voltar para Compras</BaseButton>
          </RouterLink>
        </div>
        <h1 id="purchase-title" class="text-2xl font-bold tracking-tight text-text">{{ isNew ? 'Nova compra' : 'Compra' }}</h1>
      </header>

      <BaseEmptyState
        v-if="listMissing"
        :icon="SearchX"
        title="Lista de compra não encontrada"
        description="Ela pode ter sido excluída. Você pode montar uma compra em branco."
        as="h2"
      >
        <template #actions>
          <BaseButton @click="blankPurchase">Nova compra</BaseButton>
          <BaseButton variant="secondary" @click="backToLists">Voltar para Listas de compra</BaseButton>
        </template>
      </BaseEmptyState>
      <BaseAlert v-else-if="listFailed" tone="danger" live>
        <div class="flex flex-wrap items-center gap-3">
          <span>{{ listMessage }}</span>
          <BaseButton variant="secondary" size="sm" @click="listQuery.refetch()">Tentar novamente</BaseButton>
        </div>
      </BaseAlert>
      <BaseEmptyState
        v-else-if="notFound"
        :icon="SearchX"
        title="Compra não encontrada"
        description="Ela pode ter sido descartada ou não pertencer a esta empresa."
        as="h2"
      >
        <template #actions><BaseButton variant="secondary" @click="backToList">Voltar para Compras</BaseButton></template>
      </BaseEmptyState>
      <BaseAlert v-else-if="loadFailed" tone="danger" live>
        <div class="flex flex-wrap items-center gap-3">
          <span>{{ loadMessage }}</span>
          <BaseButton variant="secondary" size="sm" @click="query.refetch()">Tentar novamente</BaseButton>
        </div>
      </BaseAlert>
      <div v-else-if="loading" class="flex flex-col gap-4" aria-busy="true">
        <BaseSkeleton class="h-48 w-full rounded-2xl" />
        <BaseSkeleton class="h-64 w-full rounded-2xl" />
      </div>
    </section>
  </div>
</template>
