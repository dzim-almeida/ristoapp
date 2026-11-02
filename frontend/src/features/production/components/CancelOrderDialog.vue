<script setup lang="ts">
import { CircleX, Flame, PackageOpen } from '@lucide/vue'
import { computed, ref, watch } from 'vue'

import {
  BaseAlert,
  BaseButton,
  BaseDialog,
  BaseField,
  BaseOptionCard,
  BaseOptionCardGroup,
  BaseSelect,
  BaseTextarea,
  type SelectOption,
} from '@/shared/components'

import type { CloseFeedback } from '../composables/useCloseOrder'
import { LOSS_CATEGORY_LABELS } from '../constants'
import { cancelFormSchema, JUSTIFICATION_MAX } from '../schemas/closing-form.schema'
import type { CancellationPayload, CancelKind, LossCategory, Order } from '../types'

const { order, busy = false, feedback = null } = defineProps<{
  order: Order
  busy?: boolean
  feedback?: CloseFeedback | null
}>()

const open = defineModel<boolean>('open', { required: true })
const emit = defineEmits<{ confirm: [payload: CancellationPayload] }>()

// Nothing chosen at first: the system cannot know whether the items left the pantry (D1)
const kind = ref<CancelKind | null>(null)
const category = ref<LossCategory | null>(null)
const justification = ref('')
const submitted = ref(false)

watch(open, (isOpen) => {
  if (isOpen) {
    kind.value = null
    category.value = null
    justification.value = ''
    submitted.value = false
  }
})

const CATEGORY_OPTIONS: SelectOption[] = (Object.entries(LOSS_CATEGORY_LABELS) as [LossCategory, string][]).map(
  ([value, label]) => ({ value, label }),
)

const parsed = computed(() =>
  cancelFormSchema.safeParse({ kind: kind.value, category: kind.value === 'loss' ? category.value : null, justification: justification.value }),
)
const errorOf = (field: 'category' | 'justification') => {
  if (feedback?.fields[field]) return feedback.fields[field]
  if (!submitted.value || parsed.value.success) return undefined
  return parsed.value.error.issues.find((issue) => issue.path[0] === field)?.message
}

function confirm(): void {
  submitted.value = true
  if (!parsed.value.success || busy || kind.value === null) return
  const text = justification.value.trim()
  emit(
    'confirm',
    kind.value === 'loss' ? { kind: 'loss', category: category.value!, justification: text } : { kind: 'unused', justification: text },
  )
}
</script>

<template>
  <!-- No frame (decision 7): two cards, "Insumos não usados" or "Houve perda" (decision 34) -->
  <BaseDialog
    v-model:open="open"
    title="Cancelar produção"
    :description="`${order.recipe.name} · ${order.code}`"
    :icon="CircleX"
    icon-tone="brand"
    size="md"
    :dismissible="!busy"
  >
    <form class="flex flex-col gap-5" novalidate @submit.prevent="confirm">
      <BaseAlert v-if="feedback?.alert" tone="danger" live>
        <p>{{ feedback.alert }}</p>
        <ul v-if="feedback.details.length > 0" data-part="shortages" class="mt-1 list-disc pl-5">
          <li v-for="detail in feedback.details" :key="detail">{{ detail }}</li>
        </ul>
      </BaseAlert>

      <BaseOptionCardGroup v-model="kind" legend="O que aconteceu com os insumos?" :columns="1">
        <BaseOptionCard
          value="unused"
          title="Insumos não usados"
          description="Os insumos não saíram da despensa. A reserva é liberada e nada é lançado no estoque."
          :icon="PackageOpen"
          tone="success"
        />
        <BaseOptionCard
          value="loss"
          title="Houve perda"
          description="Os insumos foram usados e perdidos. Eles saem do estoque como perda e não voltam para a despensa."
          :icon="Flame"
          tone="brand"
        />
      </BaseOptionCardGroup>

      <BaseField v-if="kind === 'loss'" label="Motivo da perda" :error="errorOf('category')" required>
        <BaseSelect
          :model-value="category"
          :options="CATEGORY_OPTIONS"
          placeholder="Escolha o motivo"
          @update:model-value="category = $event as LossCategory | null"
        />
      </BaseField>

      <BaseField label="Justificativa" hint="Mínimo de 10 caracteres." :error="errorOf('justification')" required>
        <BaseTextarea
          :model-value="justification"
          name="justification"
          :rows="3"
          counter
          :maxlength="JUSTIFICATION_MAX"
          @update:model-value="justification = $event ?? ''"
        />
      </BaseField>
    </form>

    <template #footer>
      <BaseButton variant="secondary" :disabled="busy" @click="open = false">Voltar</BaseButton>
      <BaseButton :loading="busy" :disabled="busy || kind === null" @click="confirm">
        {{ kind === 'loss' ? 'Registrar perda' : 'Cancelar produção' }}
      </BaseButton>
    </template>
  </BaseDialog>
</template>
