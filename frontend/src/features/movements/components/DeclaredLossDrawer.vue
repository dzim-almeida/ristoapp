<script setup lang="ts">
import { Pencil } from '@lucide/vue'
import { computed } from 'vue'

import { useAuthStore } from '@/features/auth/store'
import { BaseBadge, BaseButton, BaseDrawer } from '@/shared/components'
import { formatMoney } from '@/shared/utils/decimal'

import { LOSS_CAUSE_LABELS } from '../constants'
import type { DeclaredLoss } from '../types'
import { formatDateTime, lossPlace, lossQuantityText, lossSituation } from '../utils'

/** H05: the loss, its situation in the count and who declared it. No history yet (Inventory 35 §2). */
const { loss } = defineProps<{ loss: DeclaredLoss | null }>()

const open = defineModel<boolean>('open', { required: true })
const emit = defineEmits<{ edit: [loss: DeclaredLoss] }>()

const auth = useAuthStore()
// Only the admin sees R$ (decision 138); the stockist's rows have no such field anyway
const isAdmin = computed(() => auth.hasRole('admin'))

const description = computed(() =>
  loss ? `Perda declarada em ${formatDateTime(loss.occurred_at).replace(' ', ' às ')}` : '',
)
const situation = computed(() => (loss ? lossSituation(loss) : null))

// Two panels on top of each other confuse the focus: this one closes first (as the reversal)
function requestEdit(): void {
  if (!loss) return
  open.value = false
  emit('edit', loss)
}
</script>

<template>
  <BaseDrawer v-model:open="open" variant="panel" side="right" width="lg" :title="loss?.item.name ?? ''" :description="description">
    <div v-if="loss" class="flex flex-col gap-5">
      <BaseBadge v-if="situation" data-part="situation" :tone="situation.tone" size="sm" class="self-start">{{ situation.label }}</BaseBadge>
      <dl data-part="details" class="grid grid-cols-[minmax(0,9rem)_minmax(0,1fr)] gap-x-4 gap-y-3 text-sm">
        <dt class="text-text-muted">Quantidade</dt>
        <dd class="text-text-body tabular-nums">{{ lossQuantityText(loss) }}</dd>
        <template v-if="isAdmin">
          <dt class="text-text-muted">Valor estimado</dt>
          <dd data-part="value" class="text-text-body tabular-nums">
            {{ loss.estimated_value != null ? formatMoney(loss.estimated_value) : '—' }}
          </dd>
        </template>
        <dt class="text-text-muted">Causa</dt>
        <dd class="text-text-body">{{ LOSS_CAUSE_LABELS[loss.cause] }}</dd>
        <dt class="text-text-muted">Declarada por</dt>
        <dd class="text-text-body">{{ loss.actor_name }}</dd>
        <dt class="text-text-muted">Onde</dt>
        <dd class="text-text-body">{{ lossPlace(loss) }}</dd>
        <dt class="text-text-muted">Registrada em</dt>
        <dd class="text-text-body">{{ formatDateTime(loss.created_at) }}</dd>
        <template v-if="loss.reference">
          <dt class="text-text-muted">Ordem de produção</dt>
          <dd class="font-mono font-semibold text-primary">{{ loss.reference.code }}</dd>
        </template>
        <template v-if="loss.cancelled_at">
          <dt class="text-text-muted">Cancelada por</dt>
          <dd class="text-text-body">{{ loss.cancelled_by_name }} em {{ formatDateTime(loss.cancelled_at) }}</dd>
        </template>
        <dt class="text-text-muted">Observação</dt>
        <dd class="break-words whitespace-pre-line text-text-body">{{ loss.notes || '—' }}</dd>
      </dl>
    </div>

    <template #footer>
      <div class="flex flex-col-reverse gap-3 sm:flex-row sm:justify-end">
        <BaseButton variant="secondary" @click="open = false">Fechar</BaseButton>
        <BaseButton v-if="loss?.can_edit" :leading-icon="Pencil" @click="requestEdit">Corrigir</BaseButton>
      </div>
    </template>
  </BaseDrawer>
</template>
