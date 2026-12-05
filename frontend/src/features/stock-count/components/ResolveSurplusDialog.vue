<script setup lang="ts">
// "Resolver sobra" (F03; Stock-Count 19 §9.6): only "Aceitar sem explicação" resolves on this
// screen; the purchase opens Movements in a new tab (D2), the recount and the exclusion their dialogs.
import { Check, Plus, RefreshCw, Trash2, TriangleAlert } from '@lucide/vue'
import { computed, ref, watch } from 'vue'

import { BaseButton, BaseDialog, BaseField, BaseOptionCard, BaseOptionCardGroup, BaseTextarea } from '@/shared/components'

import { REASON_MAX, REASON_MIN } from '../constants'
import { reviewReasonSchema } from '../schemas/review-actions.schema'
import type { Pending, ResultItem } from '../types'
import { formatSigned, quantityText } from '../utils'

const { pending, item } = defineProps<{
  pending: Pending
  item: ResultItem | null
}>()

const open = defineModel<boolean>('open', { default: false })
const emit = defineEmits<{ purchase: []; recount: []; exclude: []; accept: [reason: string] }>()

type Choice = 'purchase' | 'recount' | 'exclude' | 'accept'
const choice = ref<Choice | null>(null)
const reason = ref('')
const error = ref<string | null>(null)
watch(open, (isOpen) => {
  if (!isOpen) return
  choice.value = null
  reason.value = ''
  error.value = null
})

const unit = computed(() => item?.item.unit ?? null)
const surplus = computed(() => pending.quantity ?? item?.difference ?? '0')
const title = computed(() => `${pending.item.name}: sobra de ${quantityText(surplus.value.replace(/^-/, ''), unit.value)}`)
const description = computed(() => {
  if (pending.tolerance === null) return 'Acima da tolerância.'
  const percent = item && Number(item.expected) > 0 ? ` (${formatPercent(Number(pending.tolerance) / Number(item.expected))} do marco)` : ''
  return `Acima da tolerância de ${quantityText(pending.tolerance, unit.value)}${percent}.`
})
function formatPercent(ratio: number): string {
  return `${(ratio * 100).toLocaleString('pt-BR', { maximumFractionDigits: 1 })}%`
}

const ACTIONS: Record<Choice, string> = {
  purchase: 'Abrir Movimentações',
  recount: 'Pedir recontagem',
  exclude: 'Excluir o insumo',
  accept: 'Aceitar a sobra',
}

function confirm(): void {
  switch (choice.value) {
    case 'purchase':
      emit('purchase')
      return
    case 'recount':
      emit('recount')
      return
    case 'exclude':
      emit('exclude')
      return
    case 'accept': {
      const parsed = reviewReasonSchema.safeParse(reason.value)
      if (!parsed.success) {
        error.value = parsed.error.issues[0]!.message
        return
      }
      emit('accept', parsed.data)
    }
  }
}
</script>

<template>
  <BaseDialog v-model:open="open" :title="title" :description="description" :icon="TriangleAlert">
    <div class="flex flex-col gap-4">
      <dl data-part="surplus-cards" class="grid grid-cols-3 gap-3 rounded-xl border border-border bg-surface-muted p-3">
        <div>
          <dt class="text-2xs font-semibold tracking-wide text-text-muted uppercase">Referência</dt>
          <dd class="font-semibold text-text">{{ item ? quantityText(item.expected, unit) : '—' }}</dd>
        </div>
        <div>
          <dt class="text-2xs font-semibold tracking-wide text-text-muted uppercase">Físico</dt>
          <dd class="font-semibold text-text">{{ item ? quantityText(item.physical, unit) : '—' }}</dd>
        </div>
        <div class="text-right">
          <dt class="text-2xs font-semibold tracking-wide text-text-muted uppercase">Sobra</dt>
          <dd class="font-semibold text-text">{{ formatSigned(surplus, 'quantity', unit ?? undefined) }}</dd>
        </div>
      </dl>
      <BaseOptionCardGroup v-model="choice" legend="Como resolver a sobra" :columns="1" size="default">
        <BaseOptionCard value="purchase" :icon="Plus" title="Lançar a compra que faltou" description="Abre a Entrada. Recebida antes da medição, ela entra na referência." />
        <BaseOptionCard value="recount" :icon="RefreshCw" title="Pedir recontagem" description="Erro de contagem só se resolve contando de novo." />
        <BaseOptionCard value="exclude" :icon="Trash2" title="Excluir o insumo da contagem" description="Com justificativa. A contagem deixa de ser completa." />
        <BaseOptionCard value="accept" :icon="Check" title="Aceitar sem explicação" description="Entra pelo custo médio do momento e fica marcada nos relatórios." />
      </BaseOptionCardGroup>
      <BaseField v-if="choice === 'accept'" label="Justificativa" :hint="`Mínimo de ${REASON_MIN} caracteres.`" :error="error ?? undefined">
        <BaseTextarea v-model="reason" :maxlength="REASON_MAX" :invalid="!!error" @update:model-value="error = null" />
      </BaseField>
    </div>
    <template #footer>
      <BaseButton variant="secondary" @click="open = false">Cancelar</BaseButton>
      <BaseButton :disabled="choice === null" @click="confirm">{{ choice ? ACTIONS[choice] : 'Escolha uma opção' }}</BaseButton>
    </template>
  </BaseDialog>
</template>
