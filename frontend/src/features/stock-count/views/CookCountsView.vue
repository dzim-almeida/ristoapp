<script setup lang="ts">
// "Minhas contagens" (Stock-Count 57 §8.1): the counts with a card of the cook, with his cards only. No filter, no
// search and no "Nova contagem": the cook does not open counts (decision 190).
import { ClipboardList, RefreshCw, TriangleAlert } from '@lucide/vue'
import { computed } from 'vue'
import { useRouter } from 'vue-router'

import { useAuthStore } from '@/features/auth/store'
import { BaseButton, BaseEmptyState, BaseSkeleton } from '@/shared/components'

import CookCountCard from '../components/CookCountCard.vue'
import { useCookExecutions } from '../composables/useCookExecutions'
import { COOK_CARD_ROUTE_NAME, COOK_LIST_PAGE_SIZE } from '../constants'

const router = useRouter()
const auth = useAuthStore()
const now = new Date()
const list = useCookExecutions()
const executions = computed(() => list.data.value?.data ?? [])
const total = computed(() => list.data.value?.meta.total_items ?? 0)

function open(executionId: string, cardId: string): void {
  void router.push({ name: COOK_CARD_ROUTE_NAME, params: { executionId, cardId } })
}
</script>

<template>
  <section aria-labelledby="my-counts-title" class="flex flex-col gap-6">
    <header>
      <h1 id="my-counts-title" class="text-2xl font-bold tracking-tight text-text">Minhas contagens</h1>
      <p class="mt-1 text-sm text-text-muted">Os cartões que o administrador atribuiu a você. Meça os insumos e envie cada cartão.</p>
    </header>

    <div v-if="list.isPending.value" class="flex flex-col gap-4" aria-busy="true">
      <BaseSkeleton v-for="n in 3" :key="n" width="w-full" height="h-40" />
    </div>

    <div v-else-if="list.isError.value" class="rounded-2xl border border-border/90 bg-surface p-5 shadow-field">
      <BaseEmptyState title="Não foi possível carregar as contagens" description="Verifique sua conexão e tente novamente." :icon="TriangleAlert">
        <template #actions>
          <BaseButton variant="secondary" :leading-icon="RefreshCw" @click="list.refetch()">Tentar novamente</BaseButton>
        </template>
      </BaseEmptyState>
    </div>

    <BaseEmptyState
      v-else-if="executions.length === 0"
      title="Nenhum cartão com você agora"
      description="Quando o administrador atribuir um cartão de contagem a você, ele aparece aqui."
      :icon="ClipboardList"
    />

    <div v-else class="flex flex-col gap-4">
      <CookCountCard v-for="execution in executions" :key="execution.id" :execution="execution" :self-name="auth.user?.name" :now="now" @open="open(execution.id, $event)" />
      <p v-if="total > COOK_LIST_PAGE_SIZE" data-part="list-limit" class="text-sm text-text-muted">Mostrando {{ COOK_LIST_PAGE_SIZE }} de {{ total }} contagens.</p>
    </div>
  </section>
</template>
