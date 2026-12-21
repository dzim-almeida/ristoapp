<script setup lang="ts">
// "Pedir recontagem" of the review, once for every item marked on the screen (pending item 16): one reason, one
// responsible, the table of the items that go. Taking an item off the list here unmarks it. In a count with cards the
// recount reopens the card of each item and, by default, keeps its responsible (Stock-Count 58 §8.3).
import { X } from '@lucide/vue'
import { computed, ref, watch } from 'vue'

import { BaseAlert, BaseButton, BaseDialog, BaseField, BaseIconButton, BaseSelect, BaseTable, BaseTextarea, type SelectOption, type TableColumn } from '@/shared/components'
import { formatDecimal } from '@/shared/utils/decimal'

import { REASON_MAX, RESPONSIBLE_ROLE_LABELS, UNIT_LABELS } from '../constants'
import { reviewReasonSchema } from '../schemas/review-actions.schema'
import type { Card, Responsible, ResultItem, Unit } from '../types'
import { cardOfItem, hasCards } from '../utils'
import SignedValue from './SignedValue.vue'

const { items, current, responsibles, cards = [], pending = false, error = null } = defineProps<{
  /** The marked items, in the order they were marked. */
  items: ResultItem[]
  /** The responsible of the execution, marked "(atual)". */
  current: { id: string; name: string }
  responsibles: Responsible[]
  /** The cards of the count; empty in an old count, which keeps the rule of the whole count. */
  cards?: Card[]
  pending?: boolean
  error?: string | null
}>()

const open = defineModel<boolean>('open', { default: false })
/**
 * responsibleId null keeps the current one (or, with cards, the one of each card): the body goes without
 * responsible_id, and the name is null when nobody was chosen.
 */
const emit = defineEmits<{ confirm: [reason: string, responsibleId: string | null, responsibleName: string | null]; remove: [itemId: string] }>()

const byCard = computed(() => hasCards({ groups: cards }))

const reason = ref('')
const touched = ref(false)
const chosen = ref<string | null>(null)
const check = computed(() => reviewReasonSchema.safeParse(reason.value))
const reasonError = computed(() => (touched.value && !check.value.success ? check.value.error.issues[0]?.message : undefined))

const person = (candidate: Responsible): SelectOption => ({ value: candidate.id, label: `${candidate.name} (${RESPONSIBLE_ROLE_LABELS[candidate.role]})` })
// The cook is a card responsible only: a count without cards never offers him (Stock-Count 51 D6)
const options = computed<SelectOption[]>(() =>
  byCard.value
    ? [{ value: null, label: 'Manter o responsável de cada cartão' }, ...responsibles.map(person)]
    : [{ value: current.id, label: `${current.name} (atual)` }, ...responsibles.filter((candidate) => candidate.id !== current.id && candidate.role !== 'cook').map(person)],
)
/** Null is the default of both forms: "Manter o responsável de cada cartão", or the current responsible of an old count. */
const selected = computed(() => (byCard.value ? chosen.value : (chosen.value ?? current.id)))

const columns = computed<TableColumn[]>(() => [
  { key: 'item', label: 'Insumo' },
  ...(byCard.value ? [{ key: 'card', label: 'Cartão' }] : []),
  { key: 'expected', label: 'Estoque atual', align: 'end' },
  { key: 'physical', label: 'Físico', align: 'end' },
  { key: 'difference', label: 'Diferença', align: 'end' },
  { key: 'actions', label: 'Tirar da lista', hideLabel: true, align: 'end', width: 'w-14' },
])
const quantity = (value: string, unit: string) => `${formatDecimal(value)} ${UNIT_LABELS[unit as Unit] ?? unit}`
const total = computed(() => items.length)
const description = computed(() =>
  byCard.value
    ? 'Os cartões destes itens voltam para medição. Os outros cartões não mudam. Depois de medidos, os cartões são enviados de novo e você finaliza de novo.'
    : 'A contagem volta para o responsável, que mede só estes itens e envia de novo.',
)
const cardName = (item: ResultItem) => cardOfItem(item, cards)?.name ?? '—'

function confirm(): void {
  if (!check.value.success || total.value === 0) return
  const picked = selected.value
  // With cards, only "Manter o responsável de cada cartão" sends none; an old count keeps its responsible by choosing him
  const reassign = picked !== null && (byCard.value || picked !== current.id)
  const named = responsibles.find((candidate) => candidate.id === picked)?.name
  const name = reassign ? (named ?? current.name) : byCard.value ? null : current.name
  emit('confirm', check.value.data, reassign ? picked : null, name)
}

watch(open, (isOpen) => {
  if (isOpen) return
  reason.value = ''
  touched.value = false
  chosen.value = null
})
// The list can empty while the dialog is open (every item taken off): there is nothing left to ask
watch(total, (count) => {
  if (count === 0) open.value = false
})
</script>

<template>
  <BaseDialog
    v-model:open="open"
    size="lg"
    :title="total === 1 ? 'Pedir recontagem de 1 item' : `Pedir recontagem de ${total} itens`"
    :description="description"
    :dismissible="!pending"
  >
    <div class="flex flex-col gap-4">
      <div data-part="recount-items" class="overflow-hidden rounded-xl border border-border/90 [&>div]:rounded-none [&>div]:border-0">
        <BaseTable :columns="columns" :rows="items" :row-key="(item: ResultItem) => item.id" caption="Itens que vão para a recontagem">
          <template #cell-item="{ row }">
            <span class="flex flex-col gap-0.5">
              <span data-part="item-name" class="font-semibold text-text">{{ row.item.name }}</span>
              <span class="text-xs text-text-muted">{{ row.groups.map((group) => group.name).join(', ') || row.item.category }}</span>
            </span>
          </template>
          <template #cell-card="{ row }">
            <span data-part="item-card" class="text-text-body">{{ cardName(row) }}</span>
          </template>
          <template #cell-expected="{ row }">
            <span class="whitespace-nowrap text-text-body tabular-nums">{{ quantity(row.expected, row.item.unit) }}</span>
          </template>
          <template #cell-physical="{ row }">
            <span class="font-semibold whitespace-nowrap text-text tabular-nums">{{ quantity(row.physical, row.item.unit) }}</span>
          </template>
          <template #cell-difference="{ row }">
            <SignedValue :value="row.difference" kind="quantity" :unit="row.item.unit" class="font-semibold" />
          </template>
          <template #cell-actions="{ row }">
            <BaseIconButton :icon="X" :label="`Tirar ${row.item.name} da recontagem`" data-part="remove-item" :disabled="pending" @click="emit('remove', row.id)" />
          </template>
        </BaseTable>
      </div>
      <BaseField label="Motivo da recontagem" :error="reasonError" hint="Vale para todos os itens da lista." required>
        <BaseTextarea v-model="reason" name="reason" :rows="3" counter :maxlength="REASON_MAX" placeholder="Explique por que estes itens serão recontados..." @blur="touched = true" />
      </BaseField>
      <BaseField
        label="Responsável pela recontagem"
        :hint="byCard ? 'Escolher alguém reatribui os cartões destes itens a essa pessoa.' : 'Trocar o responsável reatribui a contagem inteira.'"
      >
        <BaseSelect :model-value="selected" :options="options" @update:model-value="chosen = ($event as string | null) ?? null" />
      </BaseField>
      <p class="text-sm text-text-muted">
        Quem recontar refaz todo o conjunto de medições de cada item. As rodadas anteriores ficam guardadas. Em contagem cega, a nova rodada não mostra saldo nem diferença.
      </p>
      <BaseAlert v-if="error" tone="danger" live>{{ error }}</BaseAlert>
    </div>
    <template #footer>
      <BaseButton variant="secondary" :disabled="pending" @click="open = false">Voltar</BaseButton>
      <BaseButton :disabled="!check.success || total === 0" :loading="pending" @click="confirm">
        {{ total === 1 ? 'Pedir recontagem de 1 item' : `Pedir recontagem de ${total} itens` }}
      </BaseButton>
    </template>
  </BaseDialog>
</template>
