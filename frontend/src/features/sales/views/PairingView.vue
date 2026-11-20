<script setup lang="ts">
import { ArrowLeft, ArrowRight } from '@lucide/vue'
import { computed, onMounted } from 'vue'
import { RouterLink, useRouter } from 'vue-router'

import { BaseAlert, BaseButton, BaseEmptyState } from '@/shared/components'

import CoverageCard from '../components/CoverageCard.vue'
import PairingTable from '../components/PairingTable.vue'
import PostingStepper from '../components/PostingStepper.vue'
import { usePairing } from '../composables/usePairing'
import { usePostingDraftGuard } from '../composables/usePostingDraftGuard'
import { NEW_POSTING_ROUTE_NAME, REVIEW_ROUTE_NAME } from '../constants'

const STEPS = ['Envio', 'Pareamento', 'Conferência', 'Confirmação']

const router = useRouter()
// After a reload the upload is gone: back to it with the notice (Sales 11 §9.9)
const hasDraft = usePostingDraftGuard()
const pairing = usePairing()

// The links are saved on the server: coming back resolves again (§10)
onMounted(() => {
  if (hasDraft) void pairing.load()
})

const pending = computed(() => pairing.counts.value.pending + pairing.counts.value.suggested)
const pendingText = computed(() =>
  pending.value === 0
    ? 'Tudo pareado. Você pode continuar.'
    : `Ligue ou ignore ${pending.value === 1 ? 'o produto pendente' : `os ${pending.value} produtos pendentes`} para continuar.`,
)

// The review arrives with Sales 14: until then the screen stays (D4 of Sales 10)
function next(): void {
  if (pending.value === 0 && router.hasRoute(REVIEW_ROUTE_NAME)) void router.push({ name: REVIEW_ROUTE_NAME })
}
</script>

<template>
  <section aria-labelledby="pairing-title" class="flex flex-col gap-6">
    <div>
      <RouterLink v-slot="{ navigate }" :to="{ name: NEW_POSTING_ROUTE_NAME }" custom>
        <BaseButton variant="secondary" size="sm" :leading-icon="ArrowLeft" @click="navigate">Voltar para o envio</BaseButton>
      </RouterLink>
      <h1 id="pairing-title" class="mt-6 text-3xl font-bold tracking-tight text-text">Pareamento dos Produtos</h1>
      <p class="mt-1 text-sm text-text-muted">
        Ligue cada produto do relatório a uma ficha técnica, a um insumo de revenda ou a "Ignorar". O que você liga fica salvo na
        hora, mesmo que saia sem confirmar.
      </p>
    </div>
    <PostingStepper :steps="STEPS" :current="2" />

    <BaseEmptyState v-if="pairing.loadError.value" :title="pairing.loadError.value" as="h2">
      <template #actions>
        <BaseButton variant="secondary" @click="pairing.load">Tentar novamente</BaseButton>
      </template>
    </BaseEmptyState>
    <template v-else-if="pairing.products.value.length > 0">
      <CoverageCard :coverage="pairing.coverage.value" :counts="pairing.counts.value" :products="pairing.products.value" />
      <BaseAlert v-if="pairing.acceptError.value" tone="danger" live>{{ pairing.acceptError.value }}</BaseAlert>
      <PairingTable
        :products="pairing.products.value"
        :busy-keys="pairing.busyKeys.value"
        :row-errors="pairing.rowErrors.value"
        :accepting="pairing.accepting.value"
        @link="pairing.link"
        @unlink="pairing.unlink"
        @accept="pairing.accept"
        @accept-all="pairing.acceptAll"
      />
    </template>
    <p v-else-if="pairing.loading.value" class="text-sm text-text-muted" role="status">Carregando o pareamento...</p>

    <div class="flex flex-col-reverse gap-4 sm:flex-row sm:items-center sm:justify-between">
      <RouterLink v-slot="{ navigate }" :to="{ name: NEW_POSTING_ROUTE_NAME }" custom>
        <BaseButton variant="secondary" size="sm" class="self-start" @click="navigate">Voltar</BaseButton>
      </RouterLink>
      <div class="flex flex-col gap-3 sm:flex-row sm:items-center sm:gap-4">
        <p data-part="pending-text" class="text-xs text-text-body">{{ pendingText }}</p>
        <BaseButton :trailing-icon="ArrowRight" :disabled="pending > 0 || pairing.products.value.length === 0" @click="next">
          Continuar para a conferência
        </BaseButton>
      </div>
    </div>
  </section>
</template>
