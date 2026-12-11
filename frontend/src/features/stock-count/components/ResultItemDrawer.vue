<script setup lang="ts">
import { History, RefreshCw, Trash2 } from '@lucide/vue'

import { BaseButton, BaseDrawer } from '@/shared/components'
import { formatDecimal } from '@/shared/utils/decimal'

import { UNIT_LABELS } from '../constants'
import type { ResultItem, Unit } from '../types'
import type { ItemAlert } from '../utils'
import ItemAlerts from './ItemAlerts.vue'
import ItemLotsRow from './ItemLotsRow.vue'
import SignedValue from './SignedValue.vue'

/** The detail of an item of the review on tablets, where the table hides "Estoque atual" and "Valor est." (frame 26). */
const { executionId, item, alerts, expected, canExclude = true, recountMarked = false } = defineProps<{
  executionId: string
  item: ResultItem
  alerts: ItemAlert[]
  /** The text of "Estoque atual", with the entry after the marker when there is one. */
  expected: string
  canExclude?: boolean
  /** The item is marked for the recount asked together at the end (pending item 16). */
  recountMarked?: boolean
}>()

const open = defineModel<boolean>('open', { default: false })
const emit = defineEmits<{ recount: []; rounds: []; exclude: [] }>()

const unitLabel = (unit: string) => UNIT_LABELS[unit as Unit] ?? unit
const quantity = (value: string) => `${formatDecimal(value)} ${unitLabel(item.item.unit)}`

/** The action, then the drawer closes in the same tick: the page opens the dialog of the action while the
 * item is still known. */
function act(action: 'recount' | 'rounds' | 'exclude'): void {
  if (action === 'recount') emit('recount')
  else if (action === 'rounds') emit('rounds')
  else emit('exclude')
  open.value = false
}
</script>

<template>
  <BaseDrawer
    v-model:open="open"
    :title="item.item.name"
    :description="item.groups.map((group) => group.name).join(', ') || item.item.category"
    variant="panel"
    side="right"
    width="lg"
  >
    <div data-part="item-drawer" class="flex flex-col gap-5">
      <dl class="grid grid-cols-2 gap-x-4 gap-y-3 text-sm">
        <div class="flex flex-col gap-0.5">
          <dt class="text-2xs font-semibold tracking-wide text-text-muted uppercase">Estoque atual</dt>
          <dd data-part="expected" class="text-text-body tabular-nums">{{ expected }}</dd>
        </div>
        <div class="flex flex-col gap-0.5">
          <dt class="text-2xs font-semibold tracking-wide text-text-muted uppercase">Físico</dt>
          <dd data-part="physical" class="font-semibold text-text tabular-nums">{{ quantity(item.physical) }}</dd>
        </div>
        <div class="flex flex-col gap-0.5">
          <dt class="text-2xs font-semibold tracking-wide text-text-muted uppercase">Diferença</dt>
          <dd><SignedValue data-part="difference" :value="item.difference" kind="quantity" :unit="item.item.unit" class="font-semibold" /></dd>
        </div>
        <div v-if="item.estimated_value !== undefined" class="flex flex-col gap-0.5">
          <dt class="text-2xs font-semibold tracking-wide text-text-muted uppercase">Valor est.</dt>
          <dd><SignedValue data-part="value" :value="item.estimated_value ?? null" kind="money" :cost-missing="item.cost_missing" class="font-semibold" /></dd>
        </div>
      </dl>
      <ItemAlerts :alerts="alerts" />
      <ItemLotsRow v-if="item.item.kind === 'semi_prepared'" :execution-id="executionId" :item-id="item.id" :item-name="item.item.name" />
    </div>
    <template #footer>
      <div class="flex flex-wrap gap-3">
        <BaseButton variant="secondary" :leading-icon="RefreshCw" data-part="recount-item" @click="act('recount')">
          {{ recountMarked ? 'Tirar da recontagem' : 'Marcar para recontagem' }}
        </BaseButton>
        <BaseButton v-if="item.recount_count > 0" variant="secondary" :leading-icon="History" @click="act('rounds')">Ver rodadas anteriores</BaseButton>
        <BaseButton variant="secondary" :leading-icon="Trash2" :disabled="!canExclude" :title="canExclude ? undefined : 'Último item da contagem: para tirá-lo, cancele a contagem.'" @click="act('exclude')">
          Excluir item
        </BaseButton>
      </div>
    </template>
  </BaseDrawer>
</template>
