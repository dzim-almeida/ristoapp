<script setup lang="ts">
import { Info, Pencil, TriangleAlert } from '@lucide/vue'
import { computed, ref, watch } from 'vue'

import { useAuthStore } from '@/features/auth/store'
import { BaseAlert, BaseButton, BaseDialog, type ComboboxOption } from '@/shared/components'
import type { DeclaredLossRequest } from '@/shared/composables/useDeclaredLoss'

import { useLossItemSearch } from '../composables/useLossItemSearch'
import { useSaveLoss, type LossFeedback } from '../composables/useDeclaredLosses'
import {
  lossFormDefaults,
  toDeclareLossPayload,
  toUpdateLossPayload,
  validateLossForm,
  type LossFormErrors,
  type LossFormValues,
} from '../schemas/loss-form.schema'
import { localDateTime } from '../schemas/movement-form.schema'
import type { LossCause, SavedLoss, Unit } from '../types'
import { shortDateTime } from '../utils'
import DeclaredLossFields from './DeclaredLossFields.vue'

/**
 * Declare (B07) and correct (H03) a loss: the same fields, so the same dialog (Transactions 20 D2).
 * The loss only explains the count difference; it never touches the stock (decision 106).
 */
const { request } = defineProps<{ request: DeclaredLossRequest | null }>()

const open = defineModel<boolean>('open', { required: true })
const emit = defineEmits<{ saved: [loss: SavedLoss, mode: 'declare' | 'edit'] }>()

const auth = useAuthStore()
const { save, isPending } = useSaveLoss()

const values = ref<LossFormValues>(lossFormDefaults())
const itemName = ref('')
const itemUnit = ref<Unit | null>(null)
const errors = ref<LossFormErrors>({})
const alert = ref<string | null>(null)
const submitted = ref(false)

const editing = computed(() => (request?.mode === 'edit' ? request.loss : null))
const title = computed(() => (editing.value ? 'Corrigir perda declarada' : 'Declarar perda'))
const description = computed(() =>
  editing.value
    ? `Declarada por ${editing.value.actorName} em ${shortDateTime(editing.value.createdAt)}`
    : 'A perda só explica a diferença. Quem baixa o estoque é a contagem.',
)

// --- item ---------------------------------------------------------------------------------------
const search = ref('')
const selected = ref<ComboboxOption | null>(null)
const suggestions = useLossItemSearch(search)

function chooseItem(option: ComboboxOption | null): void {
  selected.value = option
  const item = option ? suggestions.items.value.find((candidate) => candidate.id === option.value) : null
  values.value = { ...values.value, itemId: option?.value ?? null, unit: item?.unit ?? null, quantity: null }
  itemUnit.value = item?.unit ?? null
  itemName.value = item?.name ?? ''
}

// --- fields -------------------------------------------------------------------------------------
const serverFields = ref<LossFeedback['fields']>({})

/** The server's error first; the client's once a submit was tried. */
function show(field: keyof LossFormErrors): string | undefined {
  const server = field === 'cause' ? undefined : serverFields.value[field]
  return server ?? (submitted.value ? errors.value[field] : undefined)
}
const fieldErrors = computed(() => ({
  itemId: show('itemId'),
  quantity: show('quantity'),
  unit: show('unit'),
  when: show('when'),
  cause: show('cause'),
}))

watch(values, (current) => {
  errors.value = validateLossForm(current)
  serverFields.value = {}
}, { deep: true })

// --- open and close -----------------------------------------------------------------------------
watch(
  () => (open.value ? request : null),
  (current) => {
    if (!current) return
    submitted.value = false
    alert.value = null
    search.value = ''
    if (current.mode === 'edit') {
      const loss = current.loss
      const at = localDateTime(new Date(loss.occurredAt))
      itemName.value = loss.item.name
      itemUnit.value = loss.item.unit as Unit
      selected.value = { value: loss.item.id, label: loss.item.name }
      values.value = {
        itemId: loss.item.id,
        quantity: loss.quantity,
        unit: loss.unit as Unit,
        cause: loss.cause as LossCause,
        date: at.date,
        time: at.time,
      }
    } else {
      const item = current.item
      itemName.value = item?.name ?? ''
      itemUnit.value = (item?.unit as Unit | undefined) ?? null
      selected.value = item ? { value: item.id, label: item.name } : null
      values.value = { ...lossFormDefaults(), itemId: item?.id ?? null, unit: (item?.unit as Unit | undefined) ?? null }
    }
    serverFields.value = {}
    errors.value = validateLossForm(values.value)
  },
  { immediate: true },
)

async function confirm(): Promise<void> {
  submitted.value = true
  errors.value = validateLossForm(values.value)
  if (Object.keys(errors.value).length > 0 || !request) return
  alert.value = null
  const loss = editing.value
  const result = loss
    ? await save({ kind: 'update', lossId: loss.id, payload: toUpdateLossPayload(values.value) })
    : await save({ kind: 'declare', payload: toDeclareLossPayload(values.value) })
  if ('loss' in result) {
    emit('saved', result.loss, loss ? 'edit' : 'declare')
    open.value = false
    return
  }
  alert.value = result.feedback.alert
  serverFields.value = result.feedback.fields
}
</script>

<template>
  <BaseDialog
    v-model:open="open"
    :title="title"
    :description="description"
    :icon="editing ? Pencil : TriangleAlert"
    icon-tone="brand"
    size="md"
  >
    <form class="flex flex-col gap-4" novalidate @submit.prevent="confirm">
      <BaseAlert v-if="alert" tone="danger" live>{{ alert }}</BaseAlert>

      <div
        v-if="editing?.countCode"
        data-part="counted-warning"
        class="flex items-start gap-2.5 rounded-xl border border-amber-border/70 bg-amber-soft p-4 text-xs leading-relaxed text-amber"
      >
        <TriangleAlert class="mt-0.5 size-4 shrink-0" aria-hidden="true" />
        <p>
          <strong class="block font-semibold">A contagem {{ editing.countCode }} já foi validada</strong>
          Só o administrador corrige agora. O relatório dela muda; o estoque e o CMV, não.
        </p>
      </div>

      <DeclaredLossFields
        v-model:search="search"
        :values="values"
        :locked="Boolean(editing)"
        :item-name="itemName"
        :selected="selected"
        :options="suggestions.options.value"
        :loading="suggestions.loading.value"
        :errors="fieldErrors"
        @choose="chooseItem"
        @patch="(patch) => (values = { ...values, ...patch })"
      />

      <div
        v-if="!editing"
        data-part="owner-note"
        class="flex items-start gap-2.5 rounded-xl border border-info-border bg-info-soft p-4 text-xs leading-relaxed text-info"
      >
        <Info class="mt-0.5 size-4 shrink-0" aria-hidden="true" />
        <p>Fica no seu nome ({{ auth.user?.name }}). Você pode corrigir ou cancelar até a próxima contagem ser validada.</p>
      </div>
    </form>

    <template #footer>
      <BaseButton variant="secondary" @click="open = false">{{ editing ? 'Voltar' : 'Cancelar' }}</BaseButton>
      <BaseButton :loading="isPending" :disabled="isPending" @click="confirm">
        {{ editing ? 'Salvar correção' : 'Declarar perda' }}
      </BaseButton>
    </template>
  </BaseDialog>
</template>
