<script setup lang="ts">
import { ClipboardList } from '@lucide/vue'

import { BaseCard, BaseField, BaseInput, BaseSectionHeader, BaseTextarea } from '@/shared/components'

import { PURCHASE_DESCRIPTION_MAX, PURCHASE_NAME_MAX } from '../schemas/purchase.schema'

const { nameError, descriptionError, disabled = false } = defineProps<{
  nameError?: string
  descriptionError?: string
  disabled?: boolean
}>()

const name = defineModel<string>('name', { required: true })
const description = defineModel<string>('description', { required: true })

const emit = defineEmits<{ editName: []; editDescription: [] }>()
</script>

<template>
  <BaseCard>
    <BaseSectionHeader title="Dados da compra" :icon="ClipboardList" />
    <div class="mt-5 flex flex-col gap-4">
      <BaseField label="Nome da compra" :error="nameError" required>
        <BaseInput
          v-model="name"
          name="purchase-name"
          autocomplete="off"
          :maxlength="PURCHASE_NAME_MAX"
          placeholder="Ex.: Compra da semana"
          :disabled="disabled"
          @update:model-value="emit('editName')"
        />
      </BaseField>
      <BaseField label="Descrição" :error="descriptionError">
        <BaseTextarea
          v-model="description"
          name="purchase-description"
          :rows="4"
          :maxlength="PURCHASE_DESCRIPTION_MAX"
          counter
          placeholder="Ex.: Reposição de secos e laticínios para o fim de semana."
          :disabled="disabled"
          @update:model-value="emit('editDescription')"
        />
      </BaseField>
    </div>
  </BaseCard>
</template>
