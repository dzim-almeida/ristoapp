<script setup lang="ts">
// "Confiabilidade do estoque" (Dashboard 11 §5.2): the newest complete closing, with the surplus and the coverage of cost
import { BaseEmptyState } from '@/shared/components'
import { formatMoney } from '@/shared/utils/decimal'

import type { ProductionCount } from '../schemas/production-count.schema'
import { formatDay } from '../utils'

const props = defineProps<{ data: ProductionCount['reliability'] }>()
</script>

<template>
  <article class="flex flex-col gap-4 rounded-xl border border-border bg-surface p-5">
    <div class="flex flex-col gap-1">
      <h3 class="text-base font-semibold text-text">Confiabilidade do estoque</h3>
      <p v-if="props.data.closing" class="text-sm text-text-muted">
        Fechamento do ciclo · {{ props.data.closing.code }} · {{ formatDay(props.data.closing.day) }} · completa
      </p>
    </div>

    <BaseEmptyState v-if="props.data.state === 'no_closing'" title="Nenhuma contagem completa validada" />
    <template v-else>
      <div class="flex flex-col gap-1 rounded-lg bg-surface-muted p-4">
        <span class="text-3xl font-bold text-text" :title="'Itens contados a mais que o saldo do livro-razão'">
          {{ props.data.surplus_value === null ? '—' : formatMoney(props.data.surplus_value) }}
        </span>
        <span class="text-sm text-text-body">
          {{ props.data.surplus_value === null ? 'Sem ciclo para comparar' : 'Sobras encontradas' }}
        </span>
      </div>
      <dl class="flex flex-col gap-2 text-sm">
        <div class="flex justify-between gap-3">
          <dt class="text-text-body">Insumos contados no fechamento</dt>
          <dd class="font-medium text-text">{{ props.data.counted_items }}</dd>
        </div>
        <div class="flex justify-between gap-3">
          <dt class="text-text-body">Insumos sem custo (valem zero)</dt>
          <dd class="font-medium" :class="props.data.cost_missing_items > 0 ? 'text-amber' : 'text-text'">{{ props.data.cost_missing_items }}</dd>
        </div>
      </dl>
      <p class="text-xs text-text-muted">Sobras mantidas na contagem não entram neste valor.</p>
    </template>
  </article>
</template>
