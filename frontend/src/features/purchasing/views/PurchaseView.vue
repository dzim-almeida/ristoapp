<script setup lang="ts">
import { ArrowLeft, SearchX } from '@lucide/vue'
import { computed, useTemplateRef } from 'vue'
import { RouterLink, useRouter } from 'vue-router'

import { toApiError } from '@/shared/api/errors'
import { BaseAlert, BaseButton, BaseEmptyState, BaseSkeleton } from '@/shared/components'

import PurchaseDraftEditor from '../components/PurchaseDraftEditor.vue'
import { useNotice } from '../composables/useNotice'
import { usePurchase } from '../composables/usePurchase'
import { PURCHASES_LIST_ROUTE_NAME } from '../route'

const props = defineProps<{ purchaseId?: string }>()

const router = useRouter()
const purchaseId = computed(() => props.purchaseId)
const { query, notFound } = usePurchase(purchaseId)
const { notice, noticeTone, announce } = useNotice()
const editor = useTemplateRef<InstanceType<typeof PurchaseDraftEditor>>('editor')

const purchase = computed(() => query.data.value ?? null)
const isNew = computed(() => !props.purchaseId)
const loadFailed = computed(() => query.isError.value && !notFound.value)
const loadMessage = computed(() => (query.error.value ? toApiError(query.error.value).message : ''))
const loading = computed(() => !isNew.value && !purchase.value && !query.isError.value)
const showsDraft = computed(() => isNew.value || purchase.value?.status === 'draft')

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

    <PurchaseDraftEditor v-if="showsDraft && !loading" ref="editor" :purchase="purchase" @notice="announce" @reload="reload">
      <template #recommendations="slotProps"><slot name="recommendations" v-bind="slotProps" /></template>
    </PurchaseDraftEditor>

    <section v-else class="mx-auto flex max-w-5xl flex-col gap-6 pb-4" aria-labelledby="purchase-title">
      <header class="flex flex-col gap-3 border-b border-border/80 pb-5">
        <div>
          <RouterLink v-slot="{ navigate }" :to="{ name: PURCHASES_LIST_ROUTE_NAME }" custom>
            <BaseButton variant="secondary" size="sm" :leading-icon="ArrowLeft" @click="navigate">Voltar para Compras</BaseButton>
          </RouterLink>
        </div>
        <h1 id="purchase-title" class="text-2xl font-bold tracking-tight text-text">Compra</h1>
      </header>

      <BaseEmptyState
        v-if="notFound"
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
      <!-- Until Purchasing 08 brings the screen of the other situations (D11) -->
      <BaseEmptyState
        v-else
        title="Esta compra já foi feita."
        description="A tela de recebimento chega com a próxima etapa."
        as="h2"
      >
        <template #actions><BaseButton variant="secondary" @click="backToList">Voltar para Compras</BaseButton></template>
      </BaseEmptyState>
    </section>
  </div>
</template>
