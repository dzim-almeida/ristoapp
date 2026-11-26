<script setup lang="ts">
import { TriangleAlert } from '@lucide/vue'
import { computed } from 'vue'
import { useRouter } from 'vue-router'

import { BaseAlert, BaseButton } from '@/shared/components'

import { NEW_SALES_ROUTE_NAME } from '../constants'
import type { SalesStatus } from '../types'
import { salesNoticeNeeded } from '../utils'

const { status, startedAt, canPost = false } = defineProps<{
  /** null while not read, or when the reading failed: the notice stays away (§9.3). */
  status: SalesStatus | null
  startedAt: string | null
  /** The admin posts sales. */
  canPost?: boolean
}>()

const router = useRouter()
const visible = computed(() => status !== null && salesNoticeNeeded(status.posted_until, startedAt))
const title = computed(() => {
  const until = status?.posted_until
  return until ? `As vendas estão lançadas só até ${until.slice(8, 10)}/${until.slice(5, 7)}` : 'Nenhuma venda foi lançada ainda'
})
const showButton = computed(() => canPost && router.hasRoute(NEW_SALES_ROUTE_NAME))
</script>

<template>
  <BaseAlert v-if="visible" data-part="sales-notice" tone="warning" :icon="TriangleAlert" :title="title">
    O saldo de referência não considera as vendas depois dessa data. Lance as vendas antes de ajustar o estoque.
    <template v-if="showButton" #actions>
      <BaseButton variant="secondary" size="sm" @click="router.push({ name: NEW_SALES_ROUTE_NAME })">Lançar vendas</BaseButton>
    </template>
  </BaseAlert>
</template>
