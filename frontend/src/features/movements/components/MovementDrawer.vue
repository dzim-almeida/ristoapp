<script setup lang="ts">
import { Check, Clock, Info } from '@lucide/vue'
import { computed, ref, useTemplateRef, watch } from 'vue'

import { useAuthStore } from '@/features/auth/store'
import {
  BaseAlert,
  BaseAvatar,
  BaseButton,
  BaseCombobox,
  BaseDrawer,
  BaseField,
  BaseInput,
  BaseSegmentedControl,
  BaseTextarea,
  type ComboboxOption,
} from '@/shared/components'
import { compareDecimal } from '@/shared/utils/decimal'

import { DRAWER_DESCRIPTION, DRAWER_NOTICE, KIND_CARDS, NOTES_MAX, REASON_MAX, ROLE_LABELS } from '../constants'
import { useCreateMovement, type MovementFeedback } from '../composables/useCreateMovement'
import { useItemLots } from '../composables/useItemLots'
import { useItemSearch } from '../composables/useItemSearch'
import { useMovementForm } from '../composables/useMovementForm'
import { useMovementItem } from '../composables/useMovementItem'
import {
  isOutgoing,
  activePackage,
  movementFormDefaults,
  previewBalance,
  takesLot,
  toCreateMovementPayload,
  type MovementContext,
  type MovementFormValues,
  type MovementKind,
} from '../schemas/movement-form.schema'
import type { Movement, MovementPreset, Unit } from '../types'
import { formatQuantity } from '../utils'
import MovementCostSection from './MovementCostSection.vue'
import MovementItemSummary from './MovementItemSummary.vue'
import MovementLotField from './MovementLotField.vue'
import MovementQuantityField from './MovementQuantityField.vue'
import MovementTypeCards from './MovementTypeCards.vue'

const { preset = null } = defineProps<{
  /** Opens filled from a shortcut of the URL: a Saída of an item and lot (the lot page,
   * Transactions 14 §5) or an Ajuste (the result of a stock count, Transactions 19). */
  preset?: MovementPreset | null
}>()

const open = defineModel<boolean>('open', { required: true })
const emit = defineEmits<{ created: [movement: Movement] }>()

const auth = useAuthStore()
const { submit, isPending } = useCreateMovement()

// --- item: suggestions and the chosen one ------------------------------------------------------
const search = ref('')
const selected = ref<ComboboxOption | null>(null)
const itemId = ref<string | null>(null)
const itemQuery = useMovementItem(itemId)
const item = computed(() => (itemId.value ? (itemQuery.data.value ?? null) : null))
const suggestions = useItemSearch(search)

// --- form ---------------------------------------------------------------------------------------
const alert = ref<string | null>(null)
const serverErrors = ref<MovementFeedback['fields']>({})
const submitted = ref(false)

/** What the rules need of the chosen item (§6.2); null before the choice. */
function context(): MovementContext | null {
  const current = item.value
  if (!current) return null
  return {
    unit: current.unit,
    stock: current.stock,
    baseUnit: current.base_unit,
    packages: current.packages,
    reserved: current.reserved_quantity,
    free: current.free_quantity,
    separated: current.separated_quantity,
    expired: current.expired_quantity,
  }
}

const form = useMovementForm({
  context,
  onSubmit: async (values) => {
    alert.value = null
    const result = await submit(toCreateMovementPayload(values))
    if ('movement' in result) {
      emit('created', result.movement)
      open.value = false
      return
    }
    const { feedback } = result
    // The package is gone or inactive: back to the stock unit (Transactions 09 §10), before the
    // server errors are kept, since a changed field drops its own server error
    if (feedback.dropPackage) backToStockUnit()
    alert.value = feedback.alert
    serverErrors.value = feedback.fields
    if (feedback.dropItem) chooseItem(null)
    // The balance changed: the preview takes the new one (§10)
    if (feedback.reloadItem) void itemQuery.refetch()
  },
})

const values = form.useStore((state) => state.values)
const fieldMeta = form.useStore((state) => state.fieldMeta)
const kind = computed(() => values.value.movementType)
const outgoing = computed(() => isOutgoing(values.value))
const kindTitle = computed(() => KIND_CARDS.find((card) => card.value === kind.value)?.title ?? '')
const insufficient = computed(() => {
  const current = context()
  if (!current || !outgoing.value) return false
  const balance = previewBalance(values.value, current)
  return balance !== null && compareDecimal(balance, '0') < 0
})
const chosenPackage = computed(() => {
  const current = context()
  return current ? activePackage(current, values.value.packageId) : null
})

function set<K extends keyof MovementFormValues>(field: K, value: MovementFormValues[K]): void {
  form.setFieldValue(field, value as never)
  if (serverErrors.value[field]) serverErrors.value = { ...serverErrors.value, [field]: undefined }
}

/** Server error first, then the client error once the field was touched or a submit tried. */
function message(field: keyof MovementFormValues): string | undefined {
  const server = serverErrors.value[field]
  if (server) return server
  const meta = fieldMeta.value[field]
  if (!meta || (!meta.isTouched && !submitted.value)) return undefined
  const first = meta.errors[0] as { message?: string } | string | undefined
  return typeof first === 'string' ? first : first?.message
}

// The preview already says "Saldo insuficiente": the field does not repeat it
const quantityError = computed(() => (insufficient.value && !serverErrors.value.quantity ? undefined : message('quantity')))

/** Leaves a package for the item's stock unit, with no quantity (Transactions 09 §9.3). */
function backToStockUnit(): void {
  set('packageId', null)
  set('unit', item.value?.unit ?? null)
  set('quantity', null)
}

/** A new type clears the cost and starts the adjustment on "Acrescentar" (§6). */
function chooseKind(value: MovementKind): void {
  // Only an entry takes a package (decision 41)
  if (value !== 'purchase' && values.value.packageId) backToStockUnit()
  set('movementType', value)
  set('lotId', null)
  set('direction', 'increase')
  set('cost', null)
}

/** A new item: its display unit comes with its detail; the quantity starts again (§6). */
function chooseItem(option: ComboboxOption | null): void {
  selected.value = option
  itemId.value = option?.value ?? null
  set('itemId', itemId.value)
  set('unit', null)
  set('packageId', null)
  set('quantity', null)
  set('lotId', null)
}

const isSemiPrepared = computed(() => item.value?.kind === 'semi_prepared')

watch(item, (current) => {
  if (current && values.value.unit === null) set('unit', current.unit)
  // No purchase for a semi-prepared item: the entry becomes an outgoing one (Inventory 13 §6.5)
  if (current?.kind === 'semi_prepared' && values.value.movementType === 'purchase') chooseKind('production_use')
})

// --- lot of a semi-prepared item (Transactions 14) ------------------------------------------
const lotsQuery = useItemLots(itemId, isSemiPrepared)
const showLot = computed(() => isSemiPrepared.value && takesLot(values.value))
const lotField = useTemplateRef<InstanceType<typeof MovementLotField>>('lotField')
/** "Livre para saída" of a semi-prepared item: stored valid, without the separated and the expired (decisions 62 and 70). */
const freeLine = computed(() => {
  const current = item.value
  if (!current || !isSemiPrepared.value || kind.value !== 'production_use') return null
  const unit = current.unit === 'l' ? 'L' : current.unit
  const parts = [
    current.separated_quantity && compareDecimal(current.separated_quantity, '0') > 0 ? `o separado de ${formatQuantity(current.separated_quantity, unit)}` : null,
    current.expired_quantity && compareDecimal(current.expired_quantity, '0') > 0 ? `o vencido de ${formatQuantity(current.expired_quantity, unit)}` : null,
  ].filter(Boolean)
  const without = parts.length > 0 ? ` sem ${parts.join(' e ')}` : ''
  return { free: formatQuantity(current.free_quantity, unit), detail: `guardado válido (${formatQuantity(current.stock, unit)}${without})` }
})

const directions = [
  { value: 'increase', label: 'Acrescentar' },
  { value: 'decrease', label: 'Retirar' },
]

const blocked = computed(() => !itemId.value)
const confirmDisabled = computed(() => blocked.value || isPending.value || insufficient.value || Boolean(showLot.value && lotField.value?.blocked))

function confirm(): void {
  submitted.value = true
  void form.handleSubmit()
}

// Closing discards everything, without a question (D2)
watch(open, (isOpen) => {
  if (isOpen) return
  form.reset(movementFormDefaults())
  search.value = ''
  selected.value = null
  itemId.value = null
  alert.value = null
  serverErrors.value = {}
  submitted.value = false
})

// A shortcut of the URL opens the panel filled (Transactions 14 §5 and 19 §6.3)
watch(
  () => (open.value ? preset : null),
  (current) => {
    if (!current) return
    // A reset, not field by field (chooseItem would clear the quantity): the fields start
    // untouched, without errors. The unit stays null until the item's detail brings its display
    // unit, the one the quantity of the shortcut is in.
    selected.value = { value: current.itemId, label: '' }
    itemId.value = current.itemId
    if (current.kind === 'adjustment') {
      form.reset({
        ...movementFormDefaults(),
        movementType: 'stock_adjustment',
        itemId: current.itemId,
        direction: current.direction,
        quantity: current.quantity,
        reason: current.reason,
      })
      return
    }
    form.reset({ ...movementFormDefaults(), movementType: 'production_use', itemId: current.itemId, lotId: current.lotId })
  },
  { immediate: true },
)
// The name of an item chosen by the preset comes with its detail
watch(item, (current) => {
  if (current && selected.value?.value === current.id && !selected.value.label) selected.value = { value: current.id, label: current.name }
})

const responsible = computed(() => ({
  name: auth.user?.name ?? '',
  role: auth.role ? (ROLE_LABELS[auth.role] ?? '') : '',
}))
</script>

<template>
  <BaseDrawer v-model:open="open" variant="panel" side="right" width="xl" title="Nova Movimentação" :description="DRAWER_DESCRIPTION">
    <!-- Blocks 20 px apart and in the order of the Figma (Transactions 10 §9.6) -->
    <form class="flex flex-col gap-5" novalidate @submit.prevent="confirm">
      <BaseAlert v-if="alert" tone="danger" live>{{ alert }}</BaseAlert>

      <section class="flex flex-col gap-3">
        <h3 class="text-xs font-semibold tracking-wider text-text-body uppercase">Tipo de movimentação</h3>
        <MovementTypeCards :model-value="kind" :purchase-disabled="isSemiPrepared" @update:model-value="chooseKind" />
      </section>

      <section class="flex flex-col gap-3">
        <BaseField label="Insumo" :error="message('itemId')" required>
          <BaseCombobox
            :model-value="selected"
            :options="suggestions.options.value"
            :search="search"
            :loading="suggestions.loading.value"
            placeholder="Buscar insumo por nome ou SKU"
            hint="Digite ao menos 2 letras."
            empty-text="Nenhum insumo ativo encontrado."
            @update:model-value="chooseItem"
            @update:search="search = $event"
          />
        </BaseField>
        <MovementItemSummary v-if="itemId" :item="item" :loading="itemQuery.isPending.value" />
        <p v-if="freeLine" data-part="free-line" class="text-xs text-text-body">
          Livre para saída: <strong class="text-text">{{ freeLine.free }}</strong> · {{ freeLine.detail }}
        </p>
      </section>

      <section v-if="kind === 'stock_adjustment'" class="flex flex-col gap-3">
        <h3 class="text-xs font-semibold tracking-wider text-text-body uppercase">Direção</h3>
        <BaseSegmentedControl
          :model-value="values.direction"
          :options="directions"
          legend="Direção do ajuste"
          @update:model-value="(value) => { set('direction', value as 'increase' | 'decrease'); set('cost', null) }"
        />
      </section>

      <section class="flex flex-col gap-3">
        <MovementQuantityField
          :item="item"
          :kind="kind"
          :unit="values.unit"
          :package-id="values.packageId"
          :quantity="values.quantity"
          :label="kindTitle"
          :outgoing="outgoing"
          :disabled="blocked"
          :error="quantityError"
          :input-error="message('unit') ?? message('packageId')"
          @update:unit="(value: Unit | null) => set('unit', value)"
          @update:package-id="(value) => set('packageId', value)"
          @update:quantity="(value) => set('quantity', value)"
        />
      </section>

      <MovementLotField
        v-if="showLot && item"
        ref="lotField"
        :model-value="values.lotId"
        :item-id="item.id"
        :unit="item.unit"
        :lots="lotsQuery.data.value ?? []"
        :outgoing="kind === 'production_use'"
        :error="message('lotId')"
        @update:model-value="(value) => set('lotId', value)"
      />

      <section class="flex flex-col gap-3">
        <MovementCostSection
          :kind="kind"
          :direction="values.direction"
          :item="item"
          :unit="values.unit"
          :package="chosenPackage"
          :quantity="values.quantity"
          :cost-mode="values.costMode"
          :cost="values.cost"
          :disabled="blocked"
          :error="message('cost')"
          @update:cost="(value) => set('cost', value)"
          @update:cost-mode="(mode) => set('costMode', mode)"
        />
      </section>

      <section class="flex flex-col gap-1.5">
        <BaseField
          :label="kind === 'purchase' ? 'Origem / motivo (opcional)' : 'Motivo'"
          :error="message('reason')"
          :required="kind !== 'purchase'"
        >
          <BaseInput
            :model-value="values.reason"
            name="reason"
            :maxlength="REASON_MAX"
            :disabled="blocked"
            @update:model-value="(value) => set('reason', value ?? '')"
          />
        </BaseField>
        <p class="text-right text-xs text-text-muted" aria-hidden="true">{{ values.reason.length }}/{{ REASON_MAX }}</p>
      </section>

      <section class="flex flex-col gap-2">
        <h3 class="text-xs font-semibold tracking-wider text-text-body uppercase">Responsável</h3>
        <div data-part="responsible" class="flex items-center gap-2.5 rounded-xl border border-border bg-surface-muted p-3">
          <BaseAvatar :name="responsible.name" size="sm" />
          <div class="min-w-0">
            <p class="truncate text-xs font-semibold text-text">{{ responsible.name }}</p>
            <!-- text-body: text-muted on surface-muted falls below 4.5:1 in 11 px -->
            <p class="text-2xs text-text-body">{{ responsible.role }}</p>
          </div>
        </div>
      </section>

      <BaseField label="Observações adicionais" :error="message('notes')">
        <BaseTextarea
          :model-value="values.notes"
          name="notes"
          :rows="3"
          counter
          :maxlength="NOTES_MAX"
          @update:model-value="(value) => set('notes', value ?? '')"
        />
      </BaseField>

      <div
        v-if="isSemiPrepared"
        data-part="semi-prepared-note"
        class="flex items-start gap-2.5 rounded-xl border border-border bg-surface-muted p-4 text-2xs leading-relaxed text-text-body"
      >
        <Info class="mt-0.5 size-4 shrink-0" aria-hidden="true" />
        <p>Separado e vencido não saem por aqui: devolva ou registre a perda na Separação, ou descarte o lote vencido.</p>
      </div>

      <div
        data-part="notice"
        class="flex items-start gap-2.5 rounded-xl border border-amber-border/70 bg-amber-soft p-4 text-2xs leading-relaxed text-amber"
      >
        <Clock class="mt-0.5 size-4 shrink-0" aria-hidden="true" />
        <p>{{ DRAWER_NOTICE }}</p>
      </div>
    </form>

    <template #footer>
      <div class="flex flex-col-reverse gap-3 sm:flex-row sm:justify-end">
        <BaseButton variant="secondary" @click="open = false">Cancelar</BaseButton>
        <BaseButton :leading-icon="Check" :loading="isPending" :disabled="confirmDisabled" @click="confirm">
          Confirmar {{ kindTitle.toLowerCase() }}
        </BaseButton>
      </div>
    </template>
  </BaseDrawer>
</template>
