<script setup lang="ts">
import { computed, ref, watch } from 'vue'

import { BaseAlert, BaseButton, BaseCheckbox, BaseDialog, BaseField, BaseSelect, BaseTextarea, type SelectOption } from '@/shared/components'

import { RESPONSIBLE_ROLE_LABELS, TEXT_MAX } from '../constants'
import { correctionFormSchema } from '../schemas/correction-form.schema'
import type { Modality, Responsible, ResultItem } from '../types'
import { adjustmentTone } from '../utils'
import CountNameField from './CountNameField.vue'
import ModalityCards from './ModalityCards.vue'

const { code, items, responsibles, selfId, pending = false, error = null } = defineProps<{
  code: string
  /** Every counted item of the original (the excluded ones are not counted again). */
  items: ResultItem[]
  responsibles: Responsible[]
  selfId: string
  pending?: boolean
  error?: string | null
}>()

const open = defineModel<boolean>('open', { default: false })
const emit = defineEmits<{ confirm: [values: { name: string; itemIds: string[]; responsibleId: string | null; modality: Modality; instructions: string }] }>()

const name = ref('')
const chosen = ref<string[]>([])
const responsibleId = ref<string | null>(selfId)
const modality = ref<Modality>('blind')
const instructions = ref('')

const options = computed<SelectOption[]>(() => responsibles.map((person) => ({ value: person.id, label: `${person.name} (${RESPONSIBLE_ROLE_LABELS[person.role]})` })))
const check = computed(() => correctionFormSchema.safeParse({ name: name.value, itemIds: chosen.value, responsibleId: responsibleId.value, modality: modality.value, instructions: instructions.value }))

const toggle = (id: string, value: boolean) => (chosen.value = value ? [...chosen.value, id] : chosen.value.filter((entry) => entry !== id))
const onlyDivergent = () => (chosen.value = items.filter((item) => adjustmentTone(item.difference) !== 'neutral').map((item) => item.id))

function confirm(): void {
  if (check.value.success) emit('confirm', { name: name.value.trim(), itemIds: chosen.value, responsibleId: responsibleId.value, modality: modality.value, instructions: instructions.value })
}

// Each opening starts with every item marked (§9.5)
watch(
  open,
  (isOpen) => {
    if (!isOpen) return
    name.value = ''
    chosen.value = items.map((item) => item.id)
    responsibleId.value = selfId
    modality.value = 'blind'
    instructions.value = ''
  },
  { immediate: true },
)
// The items are read when the dialog opens: they arrive after it, and come in all marked
watch(
  () => items,
  (next) => {
    if (open.value && chosen.value.length === 0) chosen.value = next.map((item) => item.id)
  },
)
</script>

<template>
  <BaseDialog
    v-model:open="open"
    title="Abrir uma contagem corretiva?"
    :description="`Uma nova contagem avulsa, ligada a ${code}, com os itens abaixo. O resultado original não muda.`"
    size="lg"
    :dismissible="!pending"
  >
    <div class="flex flex-col gap-4">
      <CountNameField v-model="name" />
      <div class="flex flex-wrap items-center justify-between gap-2">
        <span data-part="chosen-count" class="text-sm font-semibold text-text">{{ chosen.length }} de {{ items.length }} itens</span>
        <BaseButton variant="ghost" size="sm" @click="onlyDivergent">Marcar com divergência</BaseButton>
      </div>
      <ul class="flex max-h-60 flex-col divide-y divide-divider overflow-y-auto rounded-xl border border-border">
        <li v-for="item in items" :key="item.id" data-part="correction-item" class="px-3 py-2">
          <BaseCheckbox :model-value="chosen.includes(item.id)" @update:model-value="toggle(item.id, $event)">{{ item.item.name }}</BaseCheckbox>
        </li>
      </ul>
      <div class="grid grid-cols-1 gap-4 sm:grid-cols-2">
        <BaseField label="Responsável">
          <BaseSelect :model-value="responsibleId" :options="options" @update:model-value="responsibleId = $event as string | null" />
        </BaseField>
        <div class="flex flex-col gap-1.5 sm:col-span-2" data-field="modality">
          <p class="text-xs font-semibold tracking-wider text-text-body uppercase" aria-hidden="true">Modalidade</p>
          <ModalityCards v-model="modality" />
        </div>
      </div>
      <BaseField label="Instruções para quem conta (opcional)">
        <BaseTextarea v-model="instructions" :rows="2" counter :maxlength="TEXT_MAX" />
      </BaseField>
      <BaseAlert v-if="error" tone="danger" live>{{ error }}</BaseAlert>
    </div>
    <template #footer>
      <BaseButton variant="secondary" :disabled="pending" @click="open = false">Voltar</BaseButton>
      <BaseButton :disabled="!check.success" :loading="pending" @click="confirm">Criar contagem corretiva</BaseButton>
    </template>
  </BaseDialog>
</template>
