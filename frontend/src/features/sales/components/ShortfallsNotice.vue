<script setup lang="ts">
import { ArrowRight, TriangleAlert } from '@lucide/vue'
import { computed } from 'vue'
import { RouterLink, useRouter } from 'vue-router'

import { BaseAlert, BaseButton } from '@/shared/components'

import { SHORTFALLS_ROUTE_NAME } from '../constants'

// The open shortfalls with their action in sight (user review 2026-11-23): the card alone hid it.
// On the history it counts the postings; on a posting page it speaks of that posting
const { items, postings } = defineProps<{
  /** Items with an open shortfall. */
  items: number
  /** Postings with one; without it, the notice speaks of "este lançamento". */
  postings?: number
}>()

const router = useRouter()
const shown = computed(() => items > 0 && router.hasRoute(SHORTFALLS_ROUTE_NAME))

const title = computed(() => {
  const what = `${items} ${items === 1 ? 'insumo' : 'insumos'} com divergência`
  if (postings === undefined) return `${what} neste lançamento`
  return `${what} em ${postings} ${postings === 1 ? 'lançamento' : 'lançamentos'}`
})
</script>

<template>
  <BaseAlert v-if="shown" tone="warning" :icon="TriangleAlert" :title="title" data-part="shortfalls-notice">
    <p>Faltou saldo para baixar parte do consumo. Depois de lançar a compra, resolva para completar a baixa e o custo.</p>
    <template #actions>
      <RouterLink v-slot="{ navigate }" :to="{ name: SHORTFALLS_ROUTE_NAME }" custom>
        <BaseButton variant="secondary" size="sm" :trailing-icon="ArrowRight" data-part="shortfalls-action" @click="navigate">
          Resolver divergências
        </BaseButton>
      </RouterLink>
    </template>
  </BaseAlert>
</template>
