<script setup lang="ts">
import { computed, ref, watch } from 'vue'

import { BaseAlert, BaseButton, BaseDialog, BaseField, BaseSelect, BaseTextarea, type SelectOption } from '@/shared/components'

import { REASON_MAX } from '../constants'
import { reviewReasonSchema } from '../schemas/review-actions.schema'
import type { Responsible, ResultItem } from '../types'

const { item, current, responsibles, pending = false, error = null } = defineProps<{
  item: Pick<ResultItem, 'item' | 'round_number'>
  /** The responsible of the execution, marked "(atual)". */
  current: { id: string; name: string }
  responsibles: Responsible[]
  pending?: boolean
  error?: string | null
}>()

const open = defineModel<boolean>('open', { default: false })
/** responsibleId null keeps the current one: the body goes without responsible_id. */
const emit = defineEmits<{ confirm: [reason: string, responsibleId: string | null, responsibleName: string] }>()

const reason = ref('')
const touched = ref(false)
const chosen = ref<string>(current.id)
const check = computed(() => reviewReasonSchema.safeParse(reason.value))
const reasonError = computed(() => (touched.value && !check.value.success ? check.value.error.issues[0]?.message : undefined))

const ROLE_LABELS: Record<Responsible['role'], string> = { admin: 'Administrador', stockist: 'Estoquista' }
const options = computed<SelectOption[]>(() => [
  { value: current.id, label: `${current.name} (atual)` },
  ...responsibles.filter((person) => person.id !== current.id).map((person) => ({ value: person.id, label: `${person.name} (${ROLE_LABELS[person.role]})` })),
])

function confirm(): void {
  if (!check.value.success) return
  const changed = chosen.value !== current.id
  const name = changed ? (responsibles.find((person) => person.id === chosen.value)?.name ?? current.name) : current.name
  emit('confirm', check.value.data, changed ? chosen.value : null, name)
}

watch(open, (isOpen) => {
  if (isOpen) return
  reason.value = ''
  touched.value = false
  chosen.value = current.id
})
</script>

<template>
  <BaseDialog v-model:open="open" title="Pedir recontagem do item" :description="`${item.item.name} · Rodada ${item.round_number} → ${item.round_number + 1}`" :dismissible="!pending">
    <div class="flex flex-col gap-4">
      <BaseField label="Motivo" :error="reasonError" required>
        <BaseTextarea v-model="reason" name="reason" :rows="3" counter :maxlength="REASON_MAX" placeholder="Explique por que o item será recontado..." @blur="touched = true" />
      </BaseField>
      <BaseField label="Responsável pela recontagem" hint="Trocar o responsável reatribui a contagem inteira.">
        <BaseSelect :model-value="chosen" :options="options" @update:model-value="chosen = ($event as string | null) ?? current.id" />
      </BaseField>
      <p class="text-sm text-text-muted">
        Quem recontar refaz todo o conjunto de medições do item. A rodada anterior fica guardada. Em contagem cega, a nova rodada não mostra saldo nem diferença.
      </p>
      <BaseAlert v-if="error" tone="danger" live>{{ error }}</BaseAlert>
    </div>
    <template #footer>
      <BaseButton variant="secondary" :disabled="pending" @click="open = false">Voltar</BaseButton>
      <BaseButton :disabled="!check.success" :loading="pending" @click="confirm">Pedir recontagem</BaseButton>
    </template>
  </BaseDialog>
</template>
