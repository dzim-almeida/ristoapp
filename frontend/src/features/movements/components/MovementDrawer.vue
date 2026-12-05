<script setup lang="ts">
import { CalendarDays, Check, Clock, Info, TriangleAlert } from '@lucide/vue'
import { computed, ref, watch } from 'vue'

import { useAuthStore } from '@/features/auth/store'
import {
  BaseAlert,
  BaseAvatar,
  BaseButton,
  BaseCombobox,
  BaseDrawer,
  BaseField,
  BaseInput,
  BaseTextarea,
  type ComboboxOption,
} from '@/shared/components'

import { DRAWER_DESCRIPTION, DRAWER_NOTICE, NOTES_MAX, REASON_MAX, RECEIVED_HINT, ROLE_LABELS } from '../constants'
import { useCreateMovement, type MovementFeedback } from '../composables/useCreateMovement'
import { useItemSearch } from '../composables/useItemSearch'
import { useMovementForm } from '../composables/useMovementForm'
import { useMovementItem } from '../composables/useMovementItem'
import {
  activePackage,
  localDateTime,
  movementFormDefaults,
  toCreateMovementPayload,
  type MovementContext,
  type MovementFormValues,
} from '../schemas/movement-form.schema'
import type { Movement, Unit } from '../types'
import MovementCostSection from './MovementCostSection.vue'
import MovementItemSummary from './MovementItemSummary.vue'
import MovementQuantityField from './MovementQuantityField.vue'

// "Nova Entrada" (J02): only a purchase is written by hand (Inventory 29, Transactions 20)
const open = defineModel<boolean>('open', { required: true })
const emit = defineEmits<{ created: [movement: Movement, lastCountedAt: string | null] }>()

const auth = useAuthStore()
const { submit, isPending } = useCreateMovement()

// --- item: suggestions and the chosen one ------------------------------------------------------
const search = ref('')
const selected = ref<ComboboxOption | null>(null)
const itemId = ref<string | null>(null)
const itemQuery = useMovementItem(itemId)
const item = computed(() => (itemId.value ? (itemQuery.data.value ?? null) : null))
// Raw items only: a semi-prepared one comes from production (J03)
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
  }
}

const form = useMovementForm({
  context,
  onSubmit: async (values) => {
    alert.value = null
    const lastCountedAt = item.value?.last_counted_at ?? null
    const result = await submit(toCreateMovementPayload(values))
    if ('movement' in result) {
      emit('created', result.movement, lastCountedAt)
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
    if (feedback.reloadItem) void itemQuery.refetch()
  },
})

const values = form.useStore((state) => state.values)
const fieldMeta = form.useStore((state) => state.fieldMeta)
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

/** Leaves a package for the item's stock unit, with no quantity (Transactions 09 §9.3). */
function backToStockUnit(): void {
  set('packageId', null)
  set('unit', item.value?.unit ?? null)
  set('quantity', null)
}

/** A new item: its display unit comes with its detail; the quantity starts again (§6). */
function chooseItem(option: ComboboxOption | null): void {
  selected.value = option
  itemId.value = option?.value ?? null
  set('itemId', itemId.value)
  set('unit', null)
  set('packageId', null)
  set('quantity', null)
}

const isSemiPrepared = computed(() => item.value?.kind === 'semi_prepared')

watch(item, (current) => {
  if (current && values.value.unit === null) set('unit', current.unit)
})

const blocked = computed(() => !itemId.value || isSemiPrepared.value)
const confirmDisabled = computed(() => blocked.value || isPending.value)

function confirm(): void {
  submitted.value = true
  void form.handleSubmit()
}

// Closing discards everything, without a question (D2); the receipt starts at now again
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
watch(open, (isOpen) => {
  if (!isOpen) return
  const now = localDateTime(new Date())
  set('receivedDate', now.date)
  set('receivedTime', now.time)
})

const responsible = computed(() => ({
  name: auth.user?.name ?? '',
  role: auth.role ? (ROLE_LABELS[auth.role] ?? '') : '',
}))
</script>

<template>
  <BaseDrawer v-model:open="open" variant="panel" side="right" width="xl" title="Nova Entrada" :description="DRAWER_DESCRIPTION">
    <form class="flex flex-col gap-5" novalidate @submit.prevent="confirm">
      <BaseAlert v-if="alert" tone="danger" live>{{ alert }}</BaseAlert>

      <section class="flex flex-col gap-3">
        <BaseField label="Insumo" :error="message('itemId')" required>
          <BaseCombobox
            :model-value="selected"
            :options="suggestions.options.value"
            :search="search"
            :loading="suggestions.loading.value"
            placeholder="Buscar insumo por nome ou SKU"
            hint="Digite ao menos 2 letras."
            empty-text="Nenhum insumo bruto ativo encontrado."
            @update:model-value="chooseItem"
            @update:search="search = $event"
          />
        </BaseField>
        <MovementItemSummary v-if="itemId" :item="item" :loading="itemQuery.isPending.value" />
        <div
          v-if="isSemiPrepared"
          data-part="semi-prepared-note"
          class="flex items-start gap-2.5 rounded-xl border border-border bg-surface-muted p-4 text-xs leading-relaxed text-text-body"
        >
          <Info class="mt-0.5 size-4 shrink-0" aria-hidden="true" />
          <p>Semi-preparado entra pela produção. Escolha um insumo bruto ou de revenda.</p>
        </div>
      </section>

      <section class="flex flex-col gap-3">
        <MovementQuantityField
          :item="item"
          kind="purchase"
          :unit="values.unit"
          :package-id="values.packageId"
          :quantity="values.quantity"
          label="Entrada"
          :outgoing="false"
          :disabled="blocked"
          :error="message('quantity')"
          :input-error="message('unit') ?? message('packageId')"
          @update:unit="(value: Unit | null) => set('unit', value)"
          @update:package-id="(value) => set('packageId', value)"
          @update:quantity="(value) => set('quantity', value)"
        />
      </section>

      <section class="flex flex-col gap-3">
        <MovementCostSection
          kind="purchase"
          direction="increase"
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

      <section class="flex flex-col gap-2">
        <div class="grid grid-cols-1 gap-3 sm:grid-cols-2">
          <BaseField label="Recebida em" :error="message('receivedDate')" required>
            <BaseInput
              :model-value="values.receivedDate"
              name="received-date"
              :leading-icon="CalendarDays"
              mask="##/##/####"
              inputmode="numeric"
              placeholder="DD/MM/AAAA"
              :disabled="blocked"
              @update:model-value="(value) => set('receivedDate', value ?? '')"
            />
          </BaseField>
          <BaseField label="Hora" required>
            <BaseInput
              :model-value="values.receivedTime"
              name="received-time"
              :leading-icon="Clock"
              mask="##:##"
              inputmode="numeric"
              placeholder="HH:MM"
              :disabled="blocked"
              @update:model-value="(value) => set('receivedTime', value ?? '')"
            />
          </BaseField>
        </div>
        <p data-part="received-hint" class="text-xs text-text-muted">{{ RECEIVED_HINT }}</p>
      </section>

      <section class="flex flex-col gap-1.5">
        <BaseField label="Motivo (opcional)" :error="message('reason')">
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
        data-part="notice"
        class="flex items-start gap-2.5 rounded-xl border border-amber-border/70 bg-amber-soft p-4 text-2xs leading-relaxed text-amber"
      >
        <TriangleAlert class="mt-0.5 size-4 shrink-0" aria-hidden="true" />
        <p>{{ DRAWER_NOTICE }}</p>
      </div>
    </form>

    <template #footer>
      <div class="flex flex-col-reverse gap-3 sm:flex-row sm:justify-end">
        <BaseButton variant="secondary" @click="open = false">Cancelar</BaseButton>
        <BaseButton :leading-icon="Check" :loading="isPending" :disabled="confirmDisabled" @click="confirm">Registrar entrada</BaseButton>
      </div>
    </template>
  </BaseDrawer>
</template>
