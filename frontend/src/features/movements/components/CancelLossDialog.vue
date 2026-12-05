<script setup lang="ts">
import { Info, Trash2 } from '@lucide/vue'
import { computed, ref, watch } from 'vue'

import { BaseAlert, BaseButton, BaseDialog } from '@/shared/components'

import { useCancelLoss } from '../composables/useDeclaredLosses'
import type { DeclaredLoss } from '../types'
import { shortDateTime, lossQuantityText } from '../utils'

/**
 * What cancelling needs: a row of the losses tab or a line of Minhas movimentações (Inventory 34
 * §11.5), whose shapes differ.
 */
export type CancellableLoss = Pick<DeclaredLoss, 'id' | 'quantity' | 'unit' | 'occurred_at'> & { item: { name: string } }

/** H04: cancelling marks the loss, never deletes it (Inventory 29 D3). */
const { loss } = defineProps<{ loss: CancellableLoss | null }>()

const open = defineModel<boolean>('open', { required: true })
const emit = defineEmits<{ cancelled: [loss: CancellableLoss] }>()

const { cancel, isPending } = useCancelLoss()
const alert = ref<string | null>(null)

const description = computed(() =>
  loss ? `${loss.item.name} · ${lossQuantityText(loss)} · ${shortDateTime(loss.occurred_at)}` : '',
)

watch(open, (isOpen) => {
  if (isOpen) alert.value = null
})

async function confirm(): Promise<void> {
  if (!loss) return
  const result = await cancel(loss.id)
  if ('ok' in result) {
    emit('cancelled', loss)
    open.value = false
    return
  }
  alert.value = result.error
}
</script>

<template>
  <BaseDialog v-model:open="open" title="Cancelar esta perda?" :description="description" :icon="Trash2" icon-tone="brand" size="sm">
    <div class="flex flex-col gap-3">
      <BaseAlert v-if="alert" tone="danger" live>{{ alert }}</BaseAlert>
      <div class="flex items-start gap-2.5 rounded-xl border border-border bg-surface-muted p-4 text-xs leading-relaxed text-text-body">
        <Info class="mt-0.5 size-4 shrink-0" aria-hidden="true" />
        <p>Ela deixa de explicar a diferença na próxima contagem e continua no histórico como "Cancelada".</p>
      </div>
    </div>
    <template #footer>
      <BaseButton variant="secondary" :disabled="isPending" @click="open = false">Voltar</BaseButton>
      <BaseButton :loading="isPending" :disabled="isPending" @click="confirm">Cancelar perda</BaseButton>
    </template>
  </BaseDialog>
</template>
