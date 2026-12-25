<script setup lang="ts">
// "Contar os que faltaram" (Stock-Count 32 §10.4): a late count of the closing, for the items it left
// without a measurement. There is no list to pick from: after the validation the screen has only the count,
// and the server takes every missing item when none is sent. Title, description and buttons are proposed.
import { computed, ref, watch } from 'vue'

import { BaseAlert, BaseButton, BaseCheckbox, BaseDialog, BaseField, BaseSelect, type SelectOption } from '@/shared/components'

import { RESPONSIBLE_ROLE_LABELS } from '../constants'
import { lateCountFormSchema, type LateCountFormValues } from '../schemas/late-count-form.schema'
import type { Modality, Responsible } from '../types'
import CountNameField from './CountNameField.vue'
import ModalityCards from './ModalityCards.vue'

const { code, missing, responsibles, selfId, pending = false, error = null } = defineProps<{
  code: string
  /** Items the closing left without a measurement. */
  missing: number
  responsibles: Responsible[]
  selfId: string
  pending?: boolean
  error?: string | null
}>()

const open = defineModel<boolean>('open', { default: false })
const emit = defineEmits<{ confirm: [values: LateCountFormValues] }>()

const name = ref('')
const responsibleId = ref<string | null>(selfId)
const modality = ref<Modality>('blind')
const start = ref(false)

const options = computed<SelectOption[]>(() => responsibles.map((person) => ({ value: person.id, label: `${person.name} (${RESPONSIBLE_ROLE_LABELS[person.role]})` })))
const plural = computed(() => (missing === 1 ? 'insumo' : 'insumos'))
const valid = computed(() => lateCountFormSchema.safeParse({ name: name.value, responsibleId: responsibleId.value, modality: modality.value, start: start.value }).success)

function confirm(): void {
  const values = { name: name.value.trim(), responsibleId: responsibleId.value, modality: modality.value, start: start.value }
  if (lateCountFormSchema.safeParse(values).success) emit('confirm', values)
}

// Each opening starts without a name, as the admin, blind, not started
watch(open, (isOpen) => {
  if (!isOpen) return
  name.value = ''
  responsibleId.value = selfId
  modality.value = 'blind'
  start.value = false
})
</script>

<template>
  <BaseDialog
    v-model:open="open"
    title="Contar os que faltaram"
    :description="`Conta os insumos que ficaram sem medição em ${code}. O ciclo fica incompleto até a contagem tardia ser validada.`"
    size="lg"
    :dismissible="!pending"
  >
    <div class="flex flex-col gap-4">
      <CountNameField v-model="name" />
      <p data-part="missing-count" class="text-sm font-semibold text-text">Faltam {{ missing }} {{ plural }} sem medição.</p>
      <div class="grid grid-cols-1 gap-4 sm:grid-cols-2">
        <BaseField label="Responsável">
          <BaseSelect :model-value="responsibleId" :options="options" @update:model-value="responsibleId = $event as string | null" />
        </BaseField>
        <div class="flex flex-col gap-1.5 sm:col-span-2" data-field="modality">
          <p class="text-xs font-semibold tracking-wider text-text-body uppercase" aria-hidden="true">Modalidade</p>
          <ModalityCards v-model="modality" />
        </div>
      </div>
      <BaseCheckbox v-model="start">Iniciar agora</BaseCheckbox>
      <BaseAlert v-if="error" tone="danger" live>{{ error }}</BaseAlert>
    </div>
    <template #footer>
      <BaseButton variant="secondary" :disabled="pending" @click="open = false">Voltar</BaseButton>
      <BaseButton :disabled="!valid" :loading="pending" @click="confirm">Criar contagem tardia</BaseButton>
    </template>
  </BaseDialog>
</template>
