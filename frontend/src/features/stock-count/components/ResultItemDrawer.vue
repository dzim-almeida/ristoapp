<script setup lang="ts">
import { History, RefreshCw, Trash2 } from '@lucide/vue'

import { BaseButton, BaseDrawer } from '@/shared/components'
import { formatDecimal } from '@/shared/utils/decimal'

import { UNIT_LABELS } from '../constants'
import type { CauseCode, ResultItem, Unit } from '../types'
import { adjustmentTone, formatSigned, type ItemAlert } from '../utils'
import CauseSelect from './CauseSelect.vue'
import ItemAlerts from './ItemAlerts.vue'
import ItemLotsRow from './ItemLotsRow.vue'
import SignedValue from './SignedValue.vue'

/** The detail of an item of the review on tablets, where the table hides "Esperado" and "Valor est." (frame 26). */
const { executionId, item, cause, alerts, expected } = defineProps<{
  executionId: string
  item: ResultItem
  cause: CauseCode
  alerts: ItemAlert[]
  /** The text of "Esperado", with the entry after the marker when there is one. */
  expected: string
}>()

const open = defineModel<boolean>('open', { default: false })
const emit = defineEmits<{ cause: [cause: CauseCode]; recount: []; rounds: []; exclude: [] }>()

const unitLabel = (unit: string) => UNIT_LABELS[unit as Unit] ?? unit
const quantity = (value: string) => `${formatDecimal(value)} ${unitLabel(item.item.unit)}`
const diverges = () => adjustmentTone(item.difference) !== 'neutral'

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
          <dt class="text-2xs font-semibold tracking-wide text-text-muted uppercase">Esperado</dt>
          <dd data-part="expected" class="text-text-body tabular-nums">{{ expected }}</dd>
        </div>
        <div class="flex flex-col gap-0.5">
          <dt class="text-2xs font-semibold tracking-wide text-text-muted uppercase">Físico</dt>
          <dd data-part="physical" class="font-semibold text-text tabular-nums">{{ quantity(item.physical) }}</dd>
        </div>
        <div class="flex flex-col gap-0.5">
          <dt class="text-2xs font-semibold tracking-wide text-text-muted uppercase">Diferença</dt>
          <dd class="flex flex-col">
            <SignedValue data-part="difference" :value="item.difference" kind="quantity" :unit="item.item.unit" class="font-semibold" />
            <span v-if="diverges()" class="text-2xs text-text-muted">{{ item.percent === null ? '—' : formatSigned(item.percent, 'percent') }}</span>
          </dd>
        </div>
        <div v-if="item.estimated_value !== undefined" class="flex flex-col gap-0.5">
          <dt class="text-2xs font-semibold tracking-wide text-text-muted uppercase">Valor est.</dt>
          <dd><SignedValue data-part="value" :value="item.estimated_value ?? null" kind="money" :cost-missing="item.cost_missing" class="font-semibold" /></dd>
        </div>
      </dl>
      <div v-if="diverges()" class="flex flex-col gap-1.5">
        <p class="text-2xs font-semibold tracking-wide text-text-muted uppercase">Causa</p>
        <CauseSelect :cause="cause" :item-name="item.item.name" @change="emit('cause', $event)" />
      </div>
      <ItemAlerts :alerts="alerts" />
      <ItemLotsRow v-if="item.item.kind === 'semi_prepared'" :execution-id="executionId" :item-id="item.id" :item-name="item.item.name" />
    </div>
    <template #footer>
      <div class="flex flex-wrap gap-3">
        <BaseButton variant="secondary" :leading-icon="RefreshCw" @click="act('recount')">Pedir recontagem</BaseButton>
        <BaseButton v-if="item.recount_count > 0" variant="secondary" :leading-icon="History" @click="act('rounds')">Ver rodadas anteriores</BaseButton>
        <BaseButton variant="secondary" :leading-icon="Trash2" @click="act('exclude')">Excluir item</BaseButton>
      </div>
    </template>
  </BaseDrawer>
</template>
