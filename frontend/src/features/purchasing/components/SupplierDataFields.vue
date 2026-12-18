<script setup lang="ts">
import { useId } from 'vue'

import { BaseField, BaseInput, BaseTextarea } from '@/shared/components'

import { SUPPLIER_DESCRIPTION_MAX, SUPPLIER_NAME_MAX } from '../schemas/supplier.schema'

const { nameError, descriptionError, disabled = false } = defineProps<{
  nameError?: string
  descriptionError?: string
  disabled?: boolean
}>()

const name = defineModel<string>('name', { required: true })
const description = defineModel<string>('description', { required: true })

const emit = defineEmits<{ blurName: []; blurDescription: []; editName: []; editDescription: [] }>()

defineSlots<{
  /** After the description: the edit form puts the "Situação" here (Purchasing 03). */
  extra?: () => unknown
}>()

const nameHintId = useId()
</script>

<template>
  <div class="flex flex-col gap-4">
    <BaseField label="Nome do fornecedor" :error="nameError" required>
      <BaseInput
        v-model="name"
        name="name"
        autocomplete="off"
        :maxlength="SUPPLIER_NAME_MAX"
        placeholder="Ex.: Distribuidora Alvorada"
        :disabled="disabled"
        :aria-describedby="nameHintId"
        @update:model-value="emit('editName')"
        @blur="emit('blurName')"
      />
      <!-- The hint stays under the field; with an error the message of the field replaces it (Figma) -->
      <p v-if="!nameError" :id="nameHintId" class="text-2xs text-text-muted">De 2 a 120 caracteres.</p>
    </BaseField>

    <BaseField label="Descrição (opcional)" :error="descriptionError">
      <BaseTextarea
        v-model="description"
        name="description"
        :rows="3"
        :maxlength="SUPPLIER_DESCRIPTION_MAX"
        counter
        placeholder="Ex.: Entregas às terças e sextas pela manhã."
        :disabled="disabled"
        @update:model-value="emit('editDescription')"
        @blur="emit('blurDescription')"
      />
    </BaseField>

    <slot name="extra" />
  </div>
</template>
