<script setup lang="ts">
import { ArrowRight, Check, CircleCheck, RefreshCw } from '@lucide/vue'
import { computed } from 'vue'
import { RouterLink, useRouter } from 'vue-router'

import { BaseButton, BaseDrawer, BaseProgress } from '@/shared/components'
import { formatDecimal } from '@/shared/utils/decimal'

import { MOVEMENTS_ROUTE_NAME, UNIT_LABELS } from '../constants'
import type { ResultItem, Unit } from '../types'
import { instantTime } from '../utils'

const { items, isAccepted, startedAt, submittedAt } = defineProps<{
  items: ResultItem[]
  isAccepted: (itemId: string) => boolean
  startedAt: string | null
  submittedAt: string | null
}>()

const open = defineModel<boolean>('open', { default: false })
const emit = defineEmits<{ accept: [item: ResultItem]; undo: [item: ResultItem]; recount: [item: ResultItem] }>()

const router = useRouter()
const decided = computed(() => items.filter((item) => isAccepted(item.id)).length)
const description = computed(() => {
  const from = startedAt ? ` (${instantTime(startedAt)})` : ''
  const to = submittedAt ? ` (${instantTime(submittedAt)})` : ''
  return `O saldo destes insumos mudou entre o início da contagem${from} e o envio${to}. Decida cada um.`
})
const quantity = (value: string, unit: string) => `${formatDecimal(value)} ${UNIT_LABELS[unit as Unit] ?? unit}`
const hasMovements = computed(() => router.hasRoute(MOVEMENTS_ROUTE_NAME))
</script>

<template>
  <BaseDrawer v-model:open="open" title="Itens movimentados" :description="description" side="right" width="lg" variant="panel">
    <div class="flex flex-col gap-4">
      <div class="flex items-center gap-3">
        <span data-part="moved-decided" class="text-xs font-semibold whitespace-nowrap text-text">{{ decided }} de {{ items.length }} revisados</span>
        <BaseProgress :value="decided" :max="items.length" tone="success" size="sm" :label="`${decided} de ${items.length} itens movimentados revisados`" class="flex-1" />
      </div>
      <ul class="flex flex-col gap-3">
        <li
          v-for="item in items"
          :key="item.id"
          data-part="moved-item"
          :class="['flex flex-col gap-3 rounded-xl border p-4', isAccepted(item.id) ? 'border-success-border bg-success-soft/40' : 'border-border']"
        >
          <div>
            <h3 class="font-semibold text-text">{{ item.item.name }}</h3>
            <p class="text-xs text-text-muted">{{ [item.item.sku, item.item.category].filter(Boolean).join(' · ') }}</p>
          </div>
          <dl class="grid grid-cols-2 gap-3">
            <div>
              <dt class="text-2xs font-semibold tracking-wide text-text-muted uppercase">Esperado no início</dt>
              <dd class="font-semibold text-text">{{ quantity(item.expected, item.item.unit) }}</dd>
            </div>
            <div>
              <dt class="text-2xs font-semibold tracking-wide text-text-muted uppercase">Contado</dt>
              <dd class="font-semibold text-text">{{ quantity(item.physical, item.item.unit) }}</dd>
            </div>
          </dl>
          <RouterLink
            v-if="hasMovements"
            data-part="movements-link"
            :to="{ name: MOVEMENTS_ROUTE_NAME, query: { busca: item.item.name } }"
            class="inline-flex w-fit items-center gap-1 text-xs font-semibold text-info hover:underline focus-visible:rounded-sm focus-visible:ring-4 focus-visible:ring-focus-ring focus-visible:outline-none"
          >
            Ver movimentações deste insumo <ArrowRight class="size-3.5" aria-hidden="true" />
          </RouterLink>
          <div v-if="isAccepted(item.id)" class="flex items-center justify-between gap-3">
            <span class="inline-flex items-center gap-1.5 text-sm font-semibold text-success-text"><CircleCheck class="size-4" aria-hidden="true" />Movimento aceito</span>
            <BaseButton variant="ghost" size="sm" @click="emit('undo', item)">Desfazer</BaseButton>
          </div>
          <div v-else class="grid grid-cols-1 gap-2 sm:grid-cols-2">
            <BaseButton :leading-icon="Check" @click="emit('accept', item)">Aceitar movimento</BaseButton>
            <BaseButton variant="secondary" :leading-icon="RefreshCw" @click="emit('recount', item)">Pedir recontagem</BaseButton>
          </div>
        </li>
      </ul>
    </div>
    <template #footer>
      <div class="flex w-full items-center justify-between gap-3">
        <p class="text-xs text-text-muted">Aceitar não muda o saldo nem o resultado.</p>
        <BaseButton variant="secondary" @click="open = false">Fechar</BaseButton>
      </div>
    </template>
  </BaseDrawer>
</template>
